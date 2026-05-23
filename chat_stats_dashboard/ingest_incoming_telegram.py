#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path

MEMORY_DIR = Path('/home/oleg/.openclaw/workspace/memory')
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/incoming_telegram.jsonl')

PATTERN = re.compile(
    r'Conversation info \(untrusted metadata\):\n```json\n(?P<conv>\{.*?\})\n```\n\nSender \(untrusted metadata\):\n```json\n(?P<sender>\{.*?\})\n```',
    re.S,
)


def extract_blocks(text: str):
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


def load_existing_keys():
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


def main():
    existing = load_existing_keys()
    new_rows = []
    for md in sorted(MEMORY_DIR.glob('2026-*.md')):
        text = md.read_text(encoding='utf-8')
        for row in extract_blocks(text):
            key = (row['sender_id'], row['message_id'], row['timestamp'])
            if key in existing:
                continue
            existing.add(key)
            row['source'] = md.name
            new_rows.append(row)

    if not new_rows:
        return

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('a', encoding='utf-8') as fh:
        for row in new_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
