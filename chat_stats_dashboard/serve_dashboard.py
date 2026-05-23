#!/usr/bin/env python3
from __future__ import annotations

import mimetypes
import os
from functools import lru_cache
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from subprocess import run

BASE = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard')
GEN = BASE / 'generate_stats.py'


@lru_cache(maxsize=1)
def regenerate() -> None:
    # Always rebuild before serving stats.json so a browser refresh gets fresh data.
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
        if self.path.split('?', 1)[0] == '/stats.json':
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
            self.send_header('Pragma', 'no-cache')
        super().end_headers()


if __name__ == '__main__':
    regenerate()
    server = ThreadingHTTPServer(('127.0.0.1', 8088), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
