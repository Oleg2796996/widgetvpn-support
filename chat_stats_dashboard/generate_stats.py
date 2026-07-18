#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROLLUP = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/event_ledger.jsonl')
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/stats.json')
SUBSCRIBERS = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/subscribers.json')
MOSCOW = ZoneInfo('Europe/Moscow')
WINDOW_DAYS = 30

RENAMES = {
    'D J': 'Руслан Мифтахов',
    'Ирина Коновалова Irina Konovalova': 'Ирина Коновалова',
    'Tatiana (6353090771)': 'Tatiana',
    'kamashk (868147219)': 'kamashk',
    'Mariya (653868707)': 'Mariya',
    '435335913': 'Ирина Коновалова',
    '6353090771': 'Tatiana',
    '868147219': 'kamashk',
    '653868707': 'Mariya',
    '1039144159': 'Руслан Мифтахов',
    'Олег (338690918)': 'Олег',
    '338690918': 'Олег',
}
COLORS = {
    'Олег': '#4f8cff',
    'Christophe Madelon': '#2ecc71',
    'Ирина Коновалова': '#a855f7',
    'Руслан Мифтахов': '#f59e0b',
}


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
            m = re.match(r'^[A-Za-z]{3}\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+GMT([+-]\d{1,4})$', value)
            if m:
                date_s, time_s, off_s = m.groups()
                sign = 1 if off_s.startswith('+') else -1
                # Handle both +3, +03, +0300
                hours = int(off_s[1:3])
                tz = timezone(sign * timedelta(hours=hours))
                return datetime.fromisoformat(f'{date_s}T{time_s}:00').replace(tzinfo=tz)
    return None


def norm_sender(sender: str) -> str:
    sender = (sender or '').strip()
    sender = re.sub(r'\s*\(\d+\)$', '', sender)
    return RENAMES.get(sender, sender)


def load_subscribers():
    if not SUBSCRIBERS.exists():
        return []
    try:
        data = json.loads(SUBSCRIBERS.read_text(encoding='utf-8'))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def load_rollup():
    if not ROLLUP.exists():
        return []
    events = []
    for line in ROLLUP.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            continue
    return events


def main():
    cutoff = datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)
    subscribers = load_subscribers()
    events = load_rollup()

    counts_30d = defaultdict(int)
    last_seen_30d = {}
    by_day_30d = defaultdict(lambda: defaultdict(int))
    counts_all = defaultdict(int)
    last_seen_all = {}
    latest_30d = None
    latest_all = None

    for ev in events:
        sender = norm_sender(ev.get('sender') or '')
        if not sender:
            continue
        dt = parse_dt(ev.get('timestamp'))
        if dt is None:
            continue

        counts_all[sender] += 1
        if sender not in last_seen_all or dt > last_seen_all[sender]:
            last_seen_all[sender] = dt
        if latest_all is None or dt > latest_all:
            latest_all = dt

        if dt < cutoff:
            continue

        day = dt.astimezone(MOSCOW).date().isoformat()
        by_day_30d[day][sender] += 1
        counts_30d[sender] += 1
        if sender not in last_seen_30d or dt > last_seen_30d[sender]:
            last_seen_30d[sender] = dt
        if latest_30d is None or dt > latest_30d:
            latest_30d = dt

    participants = []
    seen = set()
    for sub in subscribers:
        name = sub.get('name')
        if not name:
            continue
        seen.add(name)
        participants.append({
            'name': name,
            'color': sub.get('color') or COLORS.get(name, '#9ca3af'),
            'count': counts_30d.get(name, 0),
            'last': (last_seen_30d[name].astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M') if last_seen_30d.get(name) else '—'),
            'status': 'high' if counts_30d.get(name, 0) > 10 else 'medium' if counts_30d.get(name, 0) > 3 else 'low',
        })

    for name, count in sorted(counts_30d.items(), key=lambda kv: (-kv[1], kv[0])):
        if name in seen:
            continue
        participants.append({
            'name': name,
            'color': COLORS.get(name, '#9ca3af'),
            'count': count,
            'last': (last_seen_30d[name].astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M') if last_seen_30d.get(name) else '—'),
            'status': 'high' if count > 10 else 'medium' if count > 3 else 'low',
        })

    days_sorted = sorted(by_day_30d.items())[-14:]
    days = []
    for day, per_user in days_sorted:
        stacks = [per_user.get(p['name'], 0) for p in participants]
        days.append({'label': day, 'total': sum(per_user.values()), 'stacks': stacks})

    updated = (latest_30d or datetime.now(timezone.utc)).astimezone(MOSCOW)
    out = {
        'updatedAt': updated.strftime('%Y-%m-%d %H:%M'),
        'updatedAtLabel': updated.strftime('%d.%m.%Y %H:%M'),
        'periodDays': 30,
        'participants': participants,
        'allTime': {
            'updatedAt': (latest_all or updated).astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M'),
            'counts': dict(sorted(counts_all.items(), key=lambda kv: (-kv[1], kv[0]))),
        },
        'days': days,
        'note': 'Показатели берутся за последние 30 дней из накопительного ledger-лога.',
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
