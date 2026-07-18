#!/usr/bin/env python3
"""Ingest chat messages from OpenClaw session trajectories into incoming_telegram.jsonl.

Data source priority (all messages):
1. Dispatch JSON (real-time, authoritative feed from OpenClaw)
2. Memory files (legacy fallback, for messages not yet in dispatch)

Trajectory files are NOT parsed for messages anymore. They only served as a
sender-name enrichment map, which is now replaced by hardcoded known-mappings
in the dispatch handler. This avoids the O(n) parsing of multi-MB trajectory
files that caused 100% CPU hangs.

Why trajectory files are excluded:
- Each session creates a *.trajectory.jsonl file that can grow to 10+ MB.
- There are 150+ such files across all sessions.
- The old code did `for line in f: json.loads(line)` on every file on every
  ingest run — that's O(total_bytes) per run and easily hangs for 30+ seconds.
- All real-time data comes from the dispatch file now; trajectory files are
  only historical artifacts that don't need to be re-parsed.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

MEMORY_DIR = Path('/home/oleg/.openclaw/workspace/memory')
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/incoming_telegram.jsonl')

# OpenClaw dispatch file (highest priority — real-time feed)
DISPATCH = Path('/home/oleg/.openclaw/agents/main/sessions/sessions.json.telegram-message-dispatch-default.json')

PATTERN = re.compile(
    r'Conversation info \(untrusted metadata\):\n```json\n(?P<conv>\{.*?\})\n```\n\nSender \(untrusted metadata\):\n```json\n(?P<sender>\{.*?\})\n```',
    re.S,
)


def _parse_meta(text: str) -> list[dict]:
    """Extract sender metadata from a prompt text block."""
    blocks = []
    for m in PATTERN.finditer(text):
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
        blocks.append({
            'sender_id': sender_id,
            'message_id': message_id,
            'timestamp': timestamp,
            'sender': label,
            'username': username,
        })
    return blocks


def load_existing_keys() -> set:
    """Load message keys already in incoming to avoid duplicates."""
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


def ingest_memory(existing: set) -> list[dict]:
    """Legacy: parse memory markdown files (fallback)."""
    new_rows = []
    for md in sorted(MEMORY_DIR.glob('2026-*.md')):
        text = md.read_text(encoding='utf-8')
        for row in _parse_meta(text):
            key = (row['sender_id'], row['message_id'], row['timestamp'])
            if key in existing:
                continue
            existing.add(key)
            row['source'] = md.name
            new_rows.append(row)
    return new_rows


# Known sender mappings — mirrors the enrichment that used to come from
# parsing trajectory files. Kept as the canonical name-resolution source.
KNOWN_SENDERS = {
    '338690918': 'Олег',
    '1039144159': 'Руслан Мифтахов',
    '6353090771': 'Tatiana',
    '868147219': 'kamashk',
    '653868707': 'Mariya',
    '435335913': 'Ирина Коновалова',
}


def ingest_dispatch(existing: set) -> list[dict]:
    """Read real-time message dispatch file from OpenClaw.

    Format: dict keyed by JSON-array string like '["message",sender_id,msg_id]'
    with epoch-ms values.
    """
    new_rows = []
    if not DISPATCH.exists():
        return new_rows

    try:
        data = json.loads(DISPATCH.read_text(encoding='utf-8'))
    except Exception:
        return new_rows

    # Legacy: list of message objects (older format)
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            sender_id = str(item.get('sender_id', '')).strip()
            message_id = str(item.get('message_id', '')).strip()
            timestamp = str(item.get('timestamp', '')).strip()
            label = (item.get('sender_label') or item.get('sender', '')).strip()
            username = str(item.get('username', '')).strip()
            if not sender_id or not message_id or not timestamp or not label:
                continue
            key = (sender_id, message_id, timestamp)
            if key in existing:
                continue
            existing.add(key)
            new_rows.append({
                'sender_id': sender_id,
                'message_id': message_id,
                'timestamp': timestamp,
                'sender': label,
                'username': username,
                'source': 'dispatch',
            })
        return new_rows

    # Modern: dict keyed by JSON-array string with epoch-ms values
    if isinstance(data, dict):
        for raw_key, ts_val in data.items():
            try:
                parsed = json.loads(raw_key)
            except Exception:
                continue
            if not (isinstance(parsed, list) and len(parsed) >= 3):
                continue
            if parsed[0] != 'message':
                continue
            sender_id = str(parsed[1]).strip()
            message_id = str(parsed[2]).strip()

            # timestamp from value (epoch ms)
            if isinstance(ts_val, (int, float)):
                dt = datetime.fromtimestamp(ts_val / 1000.0, tz=timezone.utc)
                timestamp = dt.strftime('%a %Y-%m-%d %H:%M GMT%z')
            else:
                timestamp = ''

            # Resolve sender name from known mappings (replaces trajectory parsing)
            resolved_name = KNOWN_SENDERS.get(sender_id, sender_id)
            key = (sender_id, message_id, timestamp)
            if key in existing:
                continue
            existing.add(key)
            new_rows.append({
                'sender_id': sender_id,
                'message_id': message_id,
                'timestamp': timestamp,
                'sender': resolved_name,
                'username': '',
                'source': 'dispatch',
            })
    return new_rows


def main():
    existing = load_existing_keys()

    # Priority 1: real-time dispatch file (no trajectory parsing needed)
    disp_rows = ingest_dispatch(existing)
    # Priority 2: memory markdown files (legacy fallback)
    mem_rows = ingest_memory(existing)

    all_new = disp_rows + mem_rows

    if not all_new:
        return

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('a', encoding='utf-8') as fh:
        for row in all_new:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')

    print(f"Added {len(disp_rows)} from dispatch, {len(mem_rows)} from memory (total new: {len(all_new)})")


if __name__ == '__main__':
    main()
