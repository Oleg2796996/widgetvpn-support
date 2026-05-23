#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_JSON = ROOT / 'agents/main/sessions/sessions.json'
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/stats.json')

RENAMES = {
    'D J': 'Руслан Мифтахов',
    'Ирина Коновалова Irina Konovalova': 'Ирина Коновалова',
}
ORDER = ['Олег', 'Christophe Madelon', 'Ирина Коновалова', 'Руслан Мифтахов']
COLORS = {
    'Олег': '#4f8cff',
    'Christophe Madelon': '#2ecc71',
    'Ирина Коновалова': '#a855f7',
    'Руслан Мифтахов': '#f59e0b',
}
MOSCOW = ZoneInfo('Europe/Moscow')


def parse_dt(value):
    if not value:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    if isinstance(value, str):
        try:
            # '2026-05-23T10:03:55.365Z'
            if value.endswith('Z'):
                return datetime.fromisoformat(value.replace('Z', '+00:00'))
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def norm_sender(sender: str) -> str:
    sender = (sender or '').strip()
    sender = re.sub(r'\s*\(\d+\)$', '', sender)
    return RENAMES.get(sender, sender)


def extract_sender_from_text(text: str) -> str | None:
    # Prefer the sender label from the embedded Sender block.
    m = re.search(r'Sender \(untrusted metadata\):.*?\n```json\n\{.*?"label":\s*"([^"]+)"', text, re.S)
    if m:
        return m.group(1)
    m = re.search(r'"label":\s*"([^"]+)"', text)
    if m:
        return m.group(1)
    return None


def main():
    sessions = json.loads(SESSIONS_JSON.read_text(encoding='utf-8'))
    session = sessions.get('agent:main:main')
    transcript = Path(session['sessionFile']) if session and session.get('sessionFile') else Path('/home/oleg/.openclaw/agents/main/sessions/73fa12d7-6b10-4f4c-abd5-1359a8e81072.jsonl')

    counts = defaultdict(int)
    last_seen = {}
    by_day = defaultdict(lambda: defaultdict(int))
    latest_dt = None

    for line in transcript.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        if obj.get('type') != 'message':
            continue
        msg = obj.get('message', {})
        if msg.get('role') != 'user':
            continue
        content = msg.get('content') or []
        text_block = content[0].get('text', '') if content else ''
        sender = norm_sender(extract_sender_from_text(text_block) or msg.get('senderLabel') or msg.get('sender') or '')
        if not sender:
            continue
        dt = parse_dt(obj.get('timestamp'))
        if dt is not None:
            day = dt.astimezone(MOSCOW).date().isoformat()
            by_day[day][sender] += 1
            if latest_dt is None or dt > latest_dt:
                latest_dt = dt
        counts[sender] += 1
        last_seen[sender] = dt or last_seen.get(sender)

    participants = []
    seen = set()
    for name in ORDER:
        if name in counts:
            seen.add(name)
            participants.append({
                'name': name,
                'color': COLORS.get(name, '#9ca3af'),
                'count': counts[name],
                'last': (last_seen[name].astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M') if last_seen.get(name) else '—'),
                'status': 'high' if counts[name] > 10 else 'medium' if counts[name] > 3 else 'low',
            })

    for name, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if name in seen:
            continue
        participants.append({
            'name': name,
            'color': COLORS.get(name, '#9ca3af'),
            'count': count,
            'last': (last_seen[name].astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M') if last_seen.get(name) else '—'),
            'status': 'high' if count > 10 else 'medium' if count > 3 else 'low',
        })

    # keep only the last 14 days with activity
    days_sorted = sorted(by_day.items())[-14:]
    days = []
    for day, per_user in days_sorted:
        stacks = [per_user.get(p['name'], 0) for p in participants]
        days.append({'label': day, 'total': sum(per_user.values()), 'stacks': stacks})

    updated = (latest_dt or datetime.now(timezone.utc)).astimezone(MOSCOW)
    out = {
        'updatedAt': updated.strftime('%Y-%m-%d %H:%M'),
        'updatedAtLabel': updated.strftime('%d.%m.%Y %H:%M'),
        'participants': participants,
        'days': days,
        'note': 'Показатели берутся из истории сообщений текущего Telegram-чата OpenClaw.',
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
