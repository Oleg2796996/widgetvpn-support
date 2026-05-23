#!/usr/bin/env bash
set -euo pipefail

cd /home/oleg/.openclaw/workspace/chat_stats_dashboard

# Static dashboard server
python3 -m http.server 8088 >/tmp/chat_stats_dashboard_server.log 2>&1 &
server_pid=$!

# Public tunnel
npx --yes localtunnel --port 8088 --subdomain oleg-chatstats >/tmp/chat_stats_dashboard_tunnel.log 2>&1 &
tunnel_pid=$!

cleanup() {
  kill "$server_pid" "$tunnel_pid" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait -n "$server_pid" "$tunnel_pid"
