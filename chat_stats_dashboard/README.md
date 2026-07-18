# Chat Stats Dashboard — Architecture & Runbook

## Overview

A real-time Telegram chat statistics dashboard that collects messages from
OpenClaw, aggregates them per user, and serves interactive charts.

**Frontend**: `https://sensify.duckdns.org/chatstats/` (nginx proxy → Tailscale → :8091)

## Architecture

```
Telegram → OpenClaw → dispatch JSON ──────┐
                                    ingest_incoming_telegram.py
Session .jsonl ────────────────────────┐  │
                              build_message_log.py  →  event_ledger.jsonl
Memory *.md ─────────────────────────┘              │
                                            generate_stats.py  →  stats.json
                                                        serve_dashboard.py (port 8091)
```

### Pipeline Steps

| # | Script | Input | Output | Notes |
|---|--------|-------|--------|-------|
| 1 | `ingest_incoming_telegram.py` | dispatch JSON + memory/*.md | `incoming_telegram.jsonl` | Parses real-time dispatch only. **No trajectory parsing** (see below). |
| 2 | `build_message_log.py` | incoming_telegram.jsonl + recent .jsonl + dispatch | `event_ledger.jsonl` | Deduplicates, prunes 30-day window. |
| 3 | `generate_stats.py` | event_ledger.jsonl | `stats.json` | Computes per-user counts, daily stacks, last-seen timestamps. |
| 4 | `serve_dashboard.py` | stats.json + index.html | HTTP on :8091 | Serves dashboard + handles `/refresh`. |

### Data Flow

1. **OpenClaw** writes incoming Telegram messages to
   `sessions.json.telegram-message-dispatch-default.json` (dict keyed by
   `["message",sender_id,msg_id]` with epoch-ms values).
2. **`ingest_incoming_telegram.py`** reads this file and appends new messages to
   `incoming_telegram.jsonl`. It also checks memory markdown files as legacy fallback.
3. **`build_message_log.py`** reads incoming + recent session .jsonl + dispatch,
   deduplicates, and writes new entries to `event_ledger.jsonl`.
4. **`generate_stats.py`** reads the ledger and produces `stats.json` for the
   frontend (participants, counts, daily stacks, last-seen timestamps).
5. **`serve_dashboard.py`** serves `index.html` + `stats.json` over HTTP.

## Key Design Decisions

### No trajectory file parsing

Trajectory files (`*.trajectory.jsonl`) grew to 10+ MB per session (150+ files).
The old code parsed every single line of every file on each ingest run — this
was O(n²) in total bytes and caused 100% CPU hangs for 30+ seconds.

**Fix**: Removed all trajectory parsing. All real-time data comes from the
dispatch JSON file. Sender names are resolved via a hardcoded `KNOWN_SENDERS`
dictionary (mirrored in both `ingest_incoming_telegram.py` and
`build_message_log.py`).

### Automation

**Primary** (current): Cron job runs `run_pipeline.sh` every 2 minutes.

```bash
# See cron:
crontab -l | grep pipeline

# Manual run:
/home/oleg/.openclaw/workspace/chat_stats_dashboard/run_pipeline.sh
```

**Optional** (requires sudo): systemd timer for more reliable scheduling.
Files are in the workspace directory — install manually:

```bash
sudo cp chat-stats-pipeline.service /etc/systemd/system/
sudo cp chat-stats-pipeline.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now chat-stats-pipeline.timer
```

### `/refresh` endpoint

`GET /refresh` runs the full pipeline **synchronously** (ingest → build → generate)
with a 30-second timeout per step. Returns structured JSON:

```json
{
  "ok": true,
  "last_regen": 1781725338,
  "timestamp": "2026-06-17 22:42",
  "steps": [
    {"step": "ingest_incoming_telegram.py", "ok": true, "return_code": 0, "output": "...", "error": ""},
    {"step": "build_message_log.py", "ok": true, "return_code": 0, "output": "...", "error": ""},
    {"step": "generate_stats.py", "ok": true, "return_code": 0, "output": "...", "error": ""}
  ]
}
```

If any step fails, `ok` is `false` and the error is reported per-step.

## Points of Failure & Debugging

### Symptom: `updatedAt` stuck on old time

1. Check if pipeline ran recently:
   ```bash
   tail -3 /home/oleg/.openclaw/workspace/chat_stats_dashboard/pipeline.log
   ```
2. Check if server is running:
   ```bash
   ps aux | grep serve_dashboard | grep -v grep
   ```
3. Force a refresh:
   ```bash
   curl -s http://localhost:8091/refresh | python3 -m json.tool
   ```
4. Check for errors in logs:
   ```bash
   tail -20 /home/oleg/.openclaw/workspace/chat_stats_dashboard/serve.log
   tail -20 /home/oleg/.openclaw/workspace/chat_stats_dashboard/ingest.log
   tail -20 /home/oleg/.openclaw/workspace/chat_stats_dashboard/build.log
   tail -20 /home/oleg/.openclaw/workspace/chat_stats_dashboard/generate.log
   ```

### Symptom: No new messages appearing

1. Check if dispatch file is being written:
   ```bash
   ls -la /home/oleg/.openclaw/agents/main/sessions/sessions.json.telegram-message-dispatch-default.json
   ```
2. Check if new messages are in dispatch:
   ```bash
   python3 -c "
   import json; d=json.load(open('/home/oleg/.openclaw/agents/main/sessions/sessions.json.telegram-message-dispatch-default.json'));
   print(f'Dispatch keys: {len(d)}')
   "
   ```
3. Check incoming vs ledger:
   ```bash
   wc -l incoming_telegram.jsonl event_ledger.jsonl
   ```
4. Run pipeline manually:
   ```bash
   /home/oleg/.openclaw/workspace/chat_stats_dashboard/run_pipeline.sh
   ```

### Symptom: Dashboard 504 / timeout

1. Check nginx/Tailscale:
   ```bash
   curl -m 5 -o /dev/null -w "%{http_code}" https://sensify.duckdns.org/chatstats/
   ```
2. Check if server responds directly:
   ```bash
   curl -m 5 -o /dev/null -w "%{http_code}" http://localhost:8091/
   ```

## Files

| File | Purpose |
|------|---------|
| `ingest_incoming_telegram.py` | Reads dispatch JSON → `incoming_telegram.jsonl` |
| `build_message_log.py` | Deduplicates + prunes → `event_ledger.jsonl` |
| `generate_stats.py` | Aggregates → `stats.json` |
| `serve_dashboard.py` | HTTP server on :8091 |
| `run_pipeline.sh` | Runs all 3 scripts in sequence |
| `run_dashboard.sh` | Launches server (legacy, not used) |
| `incoming_telegram.jsonl` | Raw incoming messages |
| `event_ledger.jsonl` | Cleaned message log (30-day window) |
| `stats.json` | Frontend data (participants, counts, daily stacks) |
| `index.html` | Dashboard frontend |
| `subscribers.json` | Registered subscribers |
| `translations.json` | i18n strings |

## Manual Commands Reference

```bash
# Run full pipeline
/home/oleg/.openclaw/workspace/chat_stats_dashboard/run_pipeline.sh

# Force refresh via HTTP
curl -s http://localhost:8091/refresh | python3 -m json.tool

# Check latest stats
python3 -c "import json; print(json.dumps(json.load(open('stats.json')), indent=2, ensure_ascii=False))"

# Check last messages in ledger
tail -n 5 event_ledger.jsonl

# Check pipeline log
tail -n 10 pipeline.log

# Restart server
pkill -f serve_dashboard.py
python3 serve_dashboard.py &

# Check server
ps aux | grep serve_dashboard | grep -v grep
```

## Cron vs systemd

The cron job (`*/2 * * * *`) is the current primary automation. If sudo becomes
available, install the systemd timer for more reliable scheduling:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now chat-stats-pipeline.timer
```

The cron job will still work alongside systemd (no conflict — both just run the
same `run_pipeline.sh` script).
