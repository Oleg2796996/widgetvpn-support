#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_DIR = ROOT / 'agents/main/sessions'
SESSIONS_JSON = SESSIONS_DIR / 'sessions.json'
MEMORY_DIR = Path('/home/oleg/.openclaw/workspace/memory')
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/message_log.jsonl')


def iter_transcript_paths():
    paths = sorted(p for p in SESSIONS_DIR.glob('*.jsonl') if p.name != 'sessions.jsonl')
    if not paths and SESSIONS_JSON.exists():
        session = json.loads(SESSIONS_JSON.read_text(encoding='utf-8')).get('agent:main:main')
        if session and session.get('sessionFile'):
            paths = [Path(session['sessionFile'])]
    return paths


BLOCK_RE = re.compile(
    r'Conversation info \(untrusted metadata\):\n```json\n(?P<conv>\{.*?\})\n```\n\nSender \(untrusted metadata\):\n```json\n(?P<sender>\{.*?\})\n```',
    re.S,
)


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
        return '\n'.join([p for p in parts if p])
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
            'text': label,
        })
    return rows


def main():
    seen = set()
    rows = []

    # Session transcripts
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
            if not text.strip():
                continue
            for row in parse_blocks(text, transcript.name):
                key = (row['sender_id'], row['message_id'])
                if key in seen:
                    continue
                seen.add(key)
                rows.append(row)

    # Durable memory archives
    for md in sorted(MEMORY_DIR.glob('2026-*.md')):
        text = md.read_text(encoding='utf-8')
        for row in parse_blocks(text, md.name):
            key = (row['sender_id'], row['message_id'])
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    rows.sort(key=lambda r: (r.get('timestamp') or '', r.get('source') or '', r.get('message_id') or ''))
    OUT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


if __name__ == '__main__':
    main()
