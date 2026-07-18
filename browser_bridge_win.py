#!/usr/bin/env python3
"""
OpenClaw browser bridge for Windows Chrome via CDP.
Run on Windows near Chrome.

Requires:
  pip install websocket-client

Usage:
  python browser_bridge_win.py list
  python browser_bridge_win.py open <url>
  python browser_bridge_win.py goto <url> [tab]
  python browser_bridge_win.py text [tab]
  python browser_bridge_win.py click <selector> [tab]
  python browser_bridge_win.py type <selector> <text> [tab]
  python browser_bridge_win.py screenshot [tab]
"""

import sys
import json
import urllib.request
from websocket import create_connection

PORT = 18800
HOST = "127.0.0.1"


def api_url(path):
    return f"http://{HOST}:{PORT}{path}"


def get_json(path):
    with urllib.request.urlopen(api_url(path), timeout=10) as resp:
        return json.loads(resp.read())


def list_pages():
    data = get_json("/json/list")
    return [t for t in data if t.get("type") == "page"]


def browser_ws_url():
    return get_json("/json/version")["webSocketDebuggerUrl"]


class BrowserCDP:
    def __init__(self, ws_url):
        self.ws = create_connection(ws_url, timeout=15, suppress_origin=True)
        self._id = 0

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass

    def send(self, method, params=None):
        self._id += 1
        payload = {"id": self._id, "method": method}
        if params:
            payload["params"] = params
        self.ws.send(json.dumps(payload))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})


class PageCDP:
    def __init__(self, ws_url):
        self.ws = create_connection(ws_url, timeout=15, suppress_origin=True)
        self._id = 0

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass

    def send(self, method, params=None):
        self._id += 1
        payload = {"id": self._id, "method": method}
        if params:
            payload["params"] = params
        self.ws.send(json.dumps(payload))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})


def browser():
    return BrowserCDP(browser_ws_url())


def open_new_tab(url):
    b = browser()
    try:
        res = b.send("Target.createTarget", {"url": url})
        return res.get("targetId")
    finally:
        b.close()



def ws_for_tab(tab=0):
    pages = list_pages()
    if not pages:
        raise RuntimeError("No page targets available")
    if tab >= len(pages):
        tab = 0
    return pages[tab]["webSocketDebuggerUrl"]



def use_page(tab=0):
    page = PageCDP(ws_for_tab(tab))
    page.send("Page.enable")
    page.send("Runtime.enable")
    return page


def safe_print(text):
    sys.stdout.buffer.write((text or "").encode("utf-8", errors="replace") + b"\n")


def main():
    if len(sys.argv) < 2:
        safe_print(__doc__)
        return 1

    cmd = sys.argv[1].lower()

    try:
        if cmd == "list":
            pages = list_pages()
            if not pages:
                safe_print("No pages")
                return 0
            for i, p in enumerate(pages):
                safe_print(f"[{i}] {p.get('title','')}")
                safe_print(f"    {p.get('url','')}")
            return 0

        if cmd == "open":
            if len(sys.argv) < 3:
                safe_print("Usage: open <url>")
                return 1
            target_id = open_new_tab(sys.argv[2])
            safe_print(target_id)
            return 0

        if cmd == "goto":
            if len(sys.argv) < 3:
                safe_print("Usage: goto <url> [tab]")
                return 1
            tab = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            page = use_page(tab)
            page.send("Page.navigate", {"url": sys.argv[2]})
            safe_print(sys.argv[2])
            page.close()
            return 0

        if cmd == "text":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            page = use_page(tab)
            out = page.send("Runtime.evaluate", {
                "expression": "document.body ? document.body.innerText : ''",
                "returnByValue": True,
            })
            safe_print(out.get("result", {}).get("value", ""))
            page.close()
            return 0

        if cmd == "click":
            if len(sys.argv) < 3:
                safe_print("Usage: click <selector> [tab]")
                return 1
            tab = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            page = use_page(tab)
            selector = json.dumps(sys.argv[2])
            page.send("Runtime.evaluate", {"expression": f"document.querySelector({selector})?.click()"})
            page.close()
            return 0

        if cmd == "type":
            if len(sys.argv) < 4:
                safe_print("Usage: type <selector> <text> [tab]")
                return 1
            tab = int(sys.argv[4]) if len(sys.argv) > 4 else 0
            page = use_page(tab)
            selector = json.dumps(sys.argv[2])
            text = json.dumps(sys.argv[3])
            expr = (
                f"(()=>{{const el=document.querySelector({selector});"
                f" if(!el) return false; el.focus(); el.value={text};"
                f" el.dispatchEvent(new Event('input',{{bubbles:true}})); return true;}})()"
            )
            page.send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
            page.close()
            return 0

        if cmd == "screenshot":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            page = use_page(tab)
            res = page.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            import base64
            with open("page.png", "wb") as f:
                f.write(base64.b64decode(res["data"]))
            safe_print("page.png")
            page.close()
            return 0

        safe_print("Unknown command")
        return 1
    finally:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
