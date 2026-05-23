#!/usr/bin/env python3
from __future__ import annotations

from functools import lru_cache
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from subprocess import run

BASE = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard')
BUILD_LOG = BASE / 'build_message_log.py'
INGEST = BASE / 'ingest_incoming_telegram.py'
GEN = BASE / 'generate_stats.py'


@lru_cache(maxsize=1)
def regenerate() -> None:
    run([str(INGEST)], cwd=str(BASE), check=False)
    run([str(BUILD_LOG)], cwd=str(BASE), check=False)
    run([str(GEN)], cwd=str(BASE), check=False)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE), **kwargs)

    def do_GET(self):
        if self.path.split('?', 1)[0] == '/stats.json':
            regenerate.cache_clear()
            regenerate()
        return super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()


if __name__ == '__main__':
    regenerate()
    server = ThreadingHTTPServer(('127.0.0.1', 8088), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
