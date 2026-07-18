#!/usr/bin/env python3
"""Build event_ledger.jsonl from incoming_telegram.jsonl and other sources.

Pipeline step: incoming_telegram.jsonl → event_ledger.jsonl

Data sources (in order, deduped):
1. Dispatch JSON (real-time, always latest)
2. Incoming telegram JSONL (from ingest)
3. Recent session .jsonl transcripts (last 1 hour only)
4. Memory markdown files (legacy fallback)

Trajectory files (.trajectory.jsonl) are NOT parsed — they grew to 10+ MB
and are replaced by the dispatch file for real-time data and by .jsonl
session transcripts for older messages.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
import time

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_DIR = ROOT / 'agents/main/sessions'
DISPATCH_JSON = SESSIONS_DIR / 'sessions.json.telegram-message-dispatch-default.json'
MEMORY_DIR = Path('/home/oleg/.openclaw/workspace/memory')
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/event_ledger.jsonl')
INCOMING = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/incoming_telegram.jsonl')
WINDOW_DAYS = 30

BLOCK_RE = re.compile(
    r'Conversation info \(untrusted metadata\):\n```json\n(?P<conv>\{.*?\})\n```\n\nSender \(untrusted metadata\):\n```json\n(?P<sender>\{.*?\})\n```',
    re.S,
)


def parse_dt(value):
    """Parse timestamp string/epoch into datetime (UTC)."""
    if not value:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    if isinstance(value, str):
        try:
            if value.endswith('Z'):
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            return datetime.fromisoformat(value)
        except ValueError:
            pass
        # Try format: "Wed 2026-06-17 22:35 GMT+3"
        m = re.match(r'^[A-Za-z]{3}\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+GMT([+-]\d{1,2})$', value)
        if m:
            date_s, time_s, off_s = m.groups()
            sign = 1 if off_s.startswith('+') else -1
            hours = int(off_s[1:])
            tz = timezone(timedelta(hours=sign * hours))
            return datetime.fromisoformat(f'{date_s}T{time_s}:00').replace(tzinfo=tz)
    return None


def load_existing_keys():
    """Load message keys already in event_ledger."""
    keys = set()
    if not OUT.exists():
        return keys
    for line in OUT.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception:
            continue
        keys.add((row.get('sender_id', ''), row.get('message_id', ''), row.get('timestamp', '')))
    return keys


def extract_text(content):
    """Extract text from content (string or list of text blocks)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                if item.get('type') == 'text':
                    parts.append(item.get('text', ''))
                elif 'text' in item:
                    parts.append(str(item.get('text', '')))
        return '\n'.join(p for p in parts if p)
    return ''


def parse_blocks(text: str, source: str):
    """Extract message rows from a prompt text block."""
    rows = []
    for m in BLOCK_RE.finditer(text):
        try:
            conv = json.loads(m.group('conv'))
            sender = json.loads(m.group('sender'))
        except Exception:
            continue
        sender_id = str(conv.get('sender_id') or '').strip()
        message_id = str(conv.get('message_id') or '').strip()
        timestamp = str(conv.get('timestamp') or '').strip()
        label = (sender.get('label') or conv.get('sender') or '').strip()
        username = str(sender.get('username') or '').strip()
        if not sender_id or not message_id or not timestamp or not label:
            continue
        rows.append({
            'source': source,
            'message_id': message_id,
            'sender_id': sender_id,
            'sender': label,
            'username': username,
            'timestamp': timestamp,
        })
    return rows


def collect_rows():
    """Collect all rows from all sources, deduped."""
    rows = []
    seen = set()

    def add_rows(source, text):
        for row in parse_blocks(text, source):
            key = (row['sender_id'], row['message_id'], row['timestamp'])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    # 1. Recent session .jsonl transcripts (last hour only — NOT trajectory files)
    _recent_cutoff = time.time() - 3600  # last hour
    for transcript in sorted(SESSIONS_DIR.glob('*.jsonl')):
        if transcript.name == 'sessions.json':
            continue
        if not transcript.exists():
            continue
        # Only read recent files (not old closed sessions — covered by dispatch)
        try:
            if transcript.stat().st_mtime < _recent_cutoff:
                continue
        except OSError:
            continue
        try:
            content = transcript.read_text(encoding='utf-8')
        except Exception:
            continue
        for line in content.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get('type') == 'message':
                msg = obj.get('message', {})
                if msg.get('role') != 'user':
                    continue
                text = extract_text(msg.get('content'))
                if text.strip():
                    add_rows(transcript.name, text)
            if obj.get('type') == 'prompt.submitted':
                prompt_text = obj.get('data', {}).get('prompt', '')
                if prompt_text.strip():
                    add_rows(transcript.name, prompt_text)

    # 2. Telegram dispatch file (real-time, always up-to-date)
    # First build sender_id → name map from incoming
    sender_names = {}
    if INCOMING.exists():
        for line in INCOMING.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            sid = r.get('sender_id', '')
            name = r.get('sender', '')
            if sid and name:
                # Strip ID suffix like "Олег (338690918)" → "Олег"
                clean = re.sub(r'\s*\(\d+\)\s*$', '', name).strip()
                if clean:
                    sender_names[sid] = clean

    # Fallback known mappings (mirrors ingest_incoming_telegram.py)
    sender_names.setdefault('338690918', 'Олег')
    sender_names.setdefault('1039144159', 'Руслан Мифтахов')
    sender_names.setdefault('6353090771', 'Tatiana')
    sender_names.setdefault('868147219', 'kamashk')
    sender_names.setdefault('653868707', 'Mariya')
    sender_names.setdefault('435335913', 'Ирина Коновалова')

    if DISPATCH_JSON.exists():
        try:
            dispatch = json.loads(DISPATCH_JSON.read_text(encoding='utf-8'))
            for key_json, ts_ms in dispatch.items():
                try:
                    parts = json.loads(key_json)
                except Exception:
                    continue
                if not isinstance(parts, list) or len(parts) < 3:
                    continue
                _, sender_id, message_id = parts[0], str(parts[1]), str(parts[2])
                if not sender_id or not message_id:
                    continue
                dt = datetime.fromtimestamp(ts_ms / 1000, tz=timezone(timedelta(hours=3)))
                ts_str = dt.strftime('%a %Y-%m-%d %H:%M GMT+3')
                row_key = (sender_id, message_id, ts_str)
                if row_key in seen:
                    continue
                seen.add(row_key)
                resolved_name = sender_names.get(sender_id, sender_id)
                rows.append({
                    'source': 'dispatch',
                    'message_id': message_id,
                    'sender_id': sender_id,
                    'sender': resolved_name,
                    'username': '',
                    'timestamp': ts_str,
                })
        except Exception:
            pass

    # 3. Memory markdown files (legacy fallback)
    for md in sorted(MEMORY_DIR.glob('2026-*.md')):
        add_rows(md.name, md.read_text(encoding='utf-8'))

    # 4. Incoming telegram JSONL (from ingest — includes dispatch entries)
    if INCOMING.exists():
        for line in INCOMING.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            key = (row.get('sender_id', ''), row.get('message_id', ''), row.get('timestamp', ''))
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    rows.sort(key=lambda r: (r.get('timestamp') or '', r.get('source') or '', r.get('message_id') or ''))
    return rows


def main():
    cutoff = datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)
    existing = load_existing_keys()
    new_rows = []
    for row in collect_rows():
        key = (row['sender_id'], row['message_id'], row['timestamp'])
        if key in existing:
            continue
        existing.add(key)
        new_rows.append(row)

    if new_rows:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with OUT.open('a', encoding='utf-8') as fh:
            for row in new_rows:
                fh.write(json.dumps(row, ensure_ascii=False) + '\n')

    # Prune ledger to only 30-day window for all downstream calculations
    if OUT.exists():
        kept = []
        for line in OUT.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            dt = parse_dt(row.get('timestamp'))
            if dt is None or dt < cutoff:
                continue
            kept.append(row)
        OUT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in kept), encoding='utf-8')


if __name__ == '__main__':
    main()
