#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_DIR = ROOT / 'agents/main/sessions'
SESSIONS_JSON = SESSIONS_DIR / 'sessions.json'
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/message_log.jsonl')


def iter_transcript_paths():
    paths = sorted(p for p in SESSIONS_DIR.glob('*.jsonl') if p.name != 'sessions.jsonl')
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
        return '\n'.join([p for p in parts if p])
    return ''


def main():
    seen = set()
    rows = []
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
            content = msg.get('content')
            text = extract_text(content)
            if not text.strip():
                continue
            key = (transcript.name, obj.get('id') or '', obj.get('timestamp') or '')
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                'source': transcript.name,
                'message_id': obj.get('id'),
                'timestamp': obj.get('timestamp'),
                'text': text,
            })
    rows.sort(key=lambda r: (r.get('timestamp') or '', r.get('source') or '', r.get('message_id') or ''))
    OUT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


if __name__ == '__main__':
    main()
