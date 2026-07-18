#!/usr/bin/env python3
"""Serve the chat stats dashboard and trigger pipeline regeneration.

HTTP endpoints:
- GET /           → index.html
- GET /stats.json → current stats (triggers background regen if stale >5min)
- GET /refresh    → runs full pipeline synchronously, returns structured result
- GET /translations.json → translations

Automation:
- A systemd timer (chat-stats-pipeline.service.timer) runs the full pipeline
  every 2 minutes. The /refresh endpoint can force an extra run at any time.
"""
from __future__ import annotations

import json
import os
import threading
import time
from functools import lru_cache
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from subprocess import run, Popen, PIPE

BASE = Path('/home/oleg/.openclaw/workspace/chat_stats_dashboard')
BUILD_LOG = BASE / 'build_message_log.py'
INGEST = BASE / 'ingest_incoming_telegram.py'
GEN = BASE / 'generate_stats.py'
PORT = int(os.environ.get('CHAT_STATS_PORT', '8091'))

# Background regeneration state
_last_regen = 0.0
_regen_lock = threading.Lock()
_regen_proc = None


def _run_script(script: Path, timeout: int = 30) -> tuple[int, str, str]:
    """Run a single script with a hard timeout. Returns (rc, stdout, stderr)."""
    proc = Popen(
        ['python3', '-u', str(script)],
        cwd=str(BASE), stdout=PIPE, stderr=PIPE
    )
    try:
        out, err = proc.communicate(timeout=timeout)
        return proc.returncode, out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace')
    except Exception as e:
        try:
            proc.kill()
            proc.communicate(timeout=5)
        except Exception:
            pass
        return -9, '', f'killed after {timeout}s: {e}'


def _regenerate_background():
    """Run the full pipeline in a background thread (non-blocking)."""
    global _last_regen, _regen_proc
    with _regen_lock:
        if _regen_proc is not None and _regen_proc.poll() is None:
            return  # already running
        try:
            for script in (INGEST, BUILD_LOG, GEN):
                _regen_proc = Popen(
                    ['python3', '-u', str(script)],
                    cwd=str(BASE), stdout=PIPE, stderr=PIPE
                )
                _regen_proc.wait(timeout=60)
            _last_regen = time.time()
        except Exception:
            pass
        finally:
            _regen_proc = None


def _regenerate_sync() -> dict:
    """Run the full pipeline synchronously, returning per-step results."""
    global _last_regen
    results = []
    all_ok = True

    with _regen_lock:
        for script in (INGEST, BUILD_LOG, GEN):
            rc, out, err = _run_script(script, timeout=30)
            ok = rc == 0
            out_display = out.strip()[:500] if out.strip() else '(no output — no new messages or script completed silently)'
            err_display = err.strip()[:500] if err.strip() else ''
            results.append({
                'step': script.name,
                'ok': ok,
                'return_code': rc,
                'output': out_display,
                'error': err_display if not ok else '',
            })
            if not ok:
                all_ok = False

        _last_regen = time.time()

    return {
        'ok': all_ok,
        'last_regen': _last_regen,
        'timestamp': time.strftime('%Y-%m-%d %H:%M', time.localtime(_last_regen)),
        'steps': results,
    }


@lru_cache(maxsize=1)
def regenerate():
    """Entry point for the cached wrapper. First call triggers background thread."""
    t = threading.Thread(target=_regenerate_background, daemon=True)
    t.start()
    return time.time()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE), **kwargs)

    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        # Normalize: strip leading/trailing slashes and collapse multiple slashes
        path = '/' + '/'.join(p for p in path.split('/') if p)

        if path == '/refresh':
            # Synchronous regen — block until pipeline finishes, then respond
            result = _regenerate_sync()
            return self._send_json(result)

        if path == '/translations.json':
            return super().do_GET()

        if path == '/stats.json':
            # If data is stale (> 5 min), trigger background regen
            if time.time() - _last_regen > 300:
                regenerate.cache_clear()
                regenerate()

        # For any other path, serve from BASE or redirect to index.html
        if path not in ('/', '/index.html', '/stats.json', '/translations.json'):
            self.path = '/index.html'

        return super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def do_POST(self):
        return self.do_GET()


if __name__ == '__main__':
    # Start background refresher thread (every 60 seconds)
    def _background_refresher():
        while True:
            time.sleep(60)
            regenerate.cache_clear()
            regenerate()

    threading.Thread(target=_background_refresher, daemon=True).start()

    addr = ('0.0.0.0', PORT)
    httpd = ThreadingHTTPServer(addr, Handler)
    print(f"Chat stats serving on http://0.0.0.0:{PORT}")
    httpd.serve_forever()
