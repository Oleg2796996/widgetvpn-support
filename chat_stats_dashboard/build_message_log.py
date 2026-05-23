#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import OrderedDict
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_DIR = ROOT / 'agents/main/sessions'
SESSIONS_JSON = SESSIONS_DIR / 'sessions.json'
MEMORY_DIR = Path('/home/oleg/.openclaw/workspace/memory')
ROLLUP = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/rollup.json')
WINDOW_DAYS = 30

BLOCK_RE = re.compile(
    r'Conversation info \(untrusted metadata\):\n```json\n(?P<conv>\{.*?\})\n```\n\nSender \(untrusted metadata\):\n```json\n(?P<sender>\{.*?\})\n```',
    re.S,
)


def iter_transcript_paths():
    paths = sorted(p for p in SESSIONS_DIR.glob('*.jsonl') if p.name != 'sessions.json')
    if not paths and SESSIONS_JSON.exists():
        session = json.loads(SESSIONS_JSON.read_text(encoding='utf-8')).get('agent:main:main')
        if session and session.get('sessionFile'):
            paths = [Path(session['sessionFile'])]
    return paths


def extract_text(content):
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
    rows = []
    for m in BLOCK_RE.finditer(text):
        try:
            conv = json.loads(m.group('conv'))
            sender = json.loads(m.group('sender'))
        except Exception:
            continue
        label = sender.get('label') or conv.get('sender')
        if not label:
            continue
        rows.append({
            'source': source,
            'message_id': str(conv.get('message_id') or ''),
            'sender_id': str(conv.get('sender_id') or ''),
            'sender': label,
            'timestamp': conv.get('timestamp') or '',
        })
    return rows


def parse_dt(value):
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
            m = re.match(r'^[A-Za-z]{3}\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+GMT([+-]\d{1,2})$', value)
            if m:
                date_s, time_s, off_s = m.groups()
                sign = 1 if off_s.startswith('+') else -1
                hours = int(off_s[1:])
                tz = timezone(sign * timedelta(hours=hours))
                return datetime.fromisoformat(f'{date_s}T{time_s}:00').replace(tzinfo=tz)
    return None


def load_rollup():
    if not ROLLUP.exists():
        return {'events': []}
    try:
        data = json.loads(ROLLUP.read_text(encoding='utf-8'))
        if isinstance(data, dict) and isinstance(data.get('events'), list):
            return data
    except Exception:
        pass
    return {'events': []}


def collect_rows():
    seen = set()
    rows = []

    def add_rows(source, text):
        for row in parse_blocks(text, source):
            key = (row['source'], row['message_id'], row['sender_id'], row['timestamp'])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    for transcript in iter_transcript_paths():
        if not transcript.exists():
            continue
        for line in transcript.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get('type') != 'message':
                continue
            msg = obj.get('message', {})
            if msg.get('role') != 'user':
                continue
            text = extract_text(msg.get('content'))
            if text.strip():
                add_rows(transcript.name, text)

    for md in sorted(MEMORY_DIR.glob('2026-*.md')):
        add_rows(md.name, md.read_text(encoding='utf-8'))

    return rows


def main():
    cutoff = datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)
    rollup = load_rollup()
    existing = OrderedDict()
    for ev in rollup.get('events', []):
        key = (ev.get('source', ''), ev.get('message_id', ''), ev.get('sender_id', ''), ev.get('timestamp', ''))
        existing[key] = ev

    for row in collect_rows():
        key = (row.get('source', ''), row.get('message_id', ''), row.get('sender_id', ''), row.get('timestamp', ''))
        existing[key] = row

    events = []
    for ev in existing.values():
        dt = parse_dt(ev.get('timestamp'))
        if dt is None or dt < cutoff:
            continue
        events.append(ev)

    events.sort(key=lambda r: (r.get('timestamp') or '', r.get('source') or '', r.get('message_id') or ''))
    out = {
        'windowDays': WINDOW_DAYS,
        'generatedAt': datetime.now(timezone.utc).astimezone(timezone.utc).isoformat(),
        'events': events,
    }
    ROLLUP.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
