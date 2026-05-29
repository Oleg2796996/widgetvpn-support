#!/usr/bin/env bash
set -euo pipefail

cd /home/oleg/.openclaw/workspace/chat_stats_dashboard

# Serve dashboard and regenerate stats.json on every request.
nohup env CHAT_STATS_PORT=8088 python3 serve_dashboard.py >/tmp/chat_stats_dashboard_server.log 2>&1 &
server_pid=$!

# Public tunnel.
# Keep the tunnel fully detached so it survives the shell that started it.
nohup npx --yes localtunnel --port 8088 --subdomain oleg-chatstats >/tmp/chat_stats_dashboard_tunnel.log 2>&1 &
tunnel_pid=$!

echo "server_pid=$server_pid"
echo "tunnel_pid=$tunnel_pid"
echo "server_log=/tmp/chat_stats_dashboard_server.log"
echo "tunnel_log=/tmp/chat_stats_dashboard_tunnel.log"
