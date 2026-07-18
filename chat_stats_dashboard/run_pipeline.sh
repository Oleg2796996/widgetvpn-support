#!/bin/bash
set -euo pipefail
cd /home/oleg/.openclaw/workspace/chat_stats_dashboard

# Log start
echo "$(date '+%Y-%m-%d %H:%M:%S') Pipeline start" >> /home/oleg/.openclaw/workspace/chat_stats_dashboard/pipeline.log

# Step 1: Ingest (fast, no trajectory parsing)
python3 -u ingest_incoming_telegram.py 2>&1 | tee -a ingest.log || echo "$(date '+%Y-%m-%d %H:%M:%S') ingest failed" >> pipeline.log

# Step 2: Build message log
python3 -u build_message_log.py 2>&1 | tee -a build.log || echo "$(date '+%Y-%m-%d %H:%M:%S') build failed" >> pipeline.log

# Step 3: Generate stats
python3 -u generate_stats.py 2>&1 | tee -a generate.log || echo "$(date '+%Y-%m-%d %H:%M:%S') generate failed" >> pipeline.log

echo "$(date '+%Y-%m-%d %H:%M:%S') Pipeline done" >> /home/oleg/.openclaw/workspace/chat_stats_dashboard/pipeline.log
