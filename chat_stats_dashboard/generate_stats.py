#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from datetime import timedelta as td
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path('/home/oleg/.openclaw')
SESSIONS_DIR = ROOT / 'agents/main/sessions'
SESSIONS_JSON = SESSIONS_DIR / 'sessions.json'
OUT = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/stats.json')
SUBSCRIBERS = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/subscribers.json')
MESSAGE_LOG = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard/message_log.jsonl')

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
            pass
        m = re.match(r'^[A-Za-z]{3}\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+GMT([+-]\d{1,2})$', value)
        if m:
            date_s, time_s, off_s = m.groups()
            sign = 1 if off_s.startswith('+') else -1
            hours = int(off_s[1:])
            tz = timezone(sign * td(hours=hours))
            return datetime.fromisoformat(f'{date_s}T{time_s}:00').replace(tzinfo=tz)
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


def iter_transcript_paths():
    paths = sorted(p for p in SESSIONS_DIR.glob('*.jsonl') if p.name != 'sessions.jsonl')
    if not paths:
        session = json.loads(SESSIONS_JSON.read_text(encoding='utf-8')).get('agent:main:main')
        if session and session.get('sessionFile'):
            paths = [Path(session['sessionFile'])]
    return paths


def load_subscribers():
    if not SUBSCRIBERS.exists():
        return []
    try:
        data = json.loads(SUBSCRIBERS.read_text(encoding='utf-8'))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def load_message_log():
    if not MESSAGE_LOG.exists():
        return []
    rows = []
    for line in MESSAGE_LOG.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows


def main():
    subscribers = load_subscribers()
    rows = load_message_log()
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    if not rows:
        # Fallback to live transcript parsing if the durable log has not been built yet.
        for transcript in iter_transcript_paths():
            if not transcript.exists():
                continue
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
                rows.append({
                    'timestamp': obj.get('timestamp'),
                    'text': text_block,
                    'sender': sender,
                })

    counts = defaultdict(int)
    last_seen = {}
    by_day = defaultdict(lambda: defaultdict(int))
    latest_dt = cutoff

    for row in rows:
        sender = norm_sender(row.get('sender') or extract_sender_from_text(row.get('text', '')) or '')
        if not sender:
            continue
        if not row.get('timestamp') and row.get('source', '').endswith('.md'):
            # memory markdown rows are not timed in a way we can reliably aggregate here
            dt = None
        else:
            dt = parse_dt(row.get('timestamp'))
        if dt is None or dt < cutoff:
            continue
        day = dt.astimezone(MOSCOW).date().isoformat()
        by_day[day][sender] += 1
        if latest_dt is None or dt > latest_dt:
            latest_dt = dt
        counts[sender] += 1
        if sender not in last_seen or dt > last_seen[sender]:
            last_seen[sender] = dt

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
            'count': counts.get(name, 0),
            'last': (last_seen[name].astimezone(MOSCOW).strftime('%Y-%m-%d %H:%M') if last_seen.get(name) else '—'),
            'status': 'high' if counts.get(name, 0) > 10 else 'medium' if counts.get(name, 0) > 3 else 'low',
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
        'periodDays': 30,
        'participants': participants,
        'days': days,
        'note': 'Показатели берутся за последние 30 дней из истории сообщений Telegram-чата OpenClaw.',
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
