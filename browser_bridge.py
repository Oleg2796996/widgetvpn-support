#!/usr/bin/env python3
"""
browser_bridge.py — Connect to Chrome via CDP for OpenClaw automation.
Connects to Chrome running with --remote-debugging-port=18800

Usage:
  python browser_bridge.py list                # List open tabs
  python browser_bridge.py open <url>         # Open URL in new tab
  python browser_bridge.py content [tab]      # Get page HTML
  python browser_bridge.py text [tab]         # Get visible text
  python browser_bridge.py click <selector> [tab]   # Click element
  python browser_bridge.py type <selector> <text> [tab]  # Type text
  python browser_bridge.py goto <url> [tab]   # Navigate tab
  python browser_bridge.py screenshot [tab]   # Save screenshot
  python browser_bridge.py close [tab]        # Close tab
  python browser_bridge.py quit               # Disconnect

Examples:
  python browser_bridge.py list
  python browser_bridge.py open https://example.com
  python browser_bridge.py text 0
  python browser_bridge.py click "#submit"
  python browser_bridge.py type "#q" "search query"
"""

import sys
import json
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Install: pip install playwright && playwright install chromium")
    sys.exit(1)

# Global state
_pw = None
_browser = None
_active_page = None


def get_ws_url():
    """Get WebSocket URL from debug port."""
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:18800/json/version", timeout=5) as resp:
            data = json.loads(resp.read())
            return data.get("webSocketDebuggerUrl")
    except Exception as e:
        print(f"Can't connect to Chrome at port 18800: {e}")
        print("Make sure Chrome is running with: chrome --remote-debugging-port=18800")
        return None


def connect():
    """Connect to Chrome via CDP."""
    global _pw, _browser
    
    ws_url = get_ws_url()
    if not ws_url:
        sys.exit(1)
    
    _pw = sync_playwright().start()
    _browser = _pw.chromium.connect_over_cdp(ws_url)
    print(f"Connected to Chrome ({len(_browser.contexts)} contexts)")


def get_tab(index=0):
    """Get tab by index or create new."""
    if not _browser.contexts:
        ctx = _browser.new_context()
    else:
        ctx = _browser.contexts[0]
    
    pages = ctx.pages
    if index < len(pages):
        return pages[index]
    else:
        # Create new tab
        return ctx.new_page()


def cmd_list():
    """List open tabs."""
    if not _browser.contexts:
        print("No tabs open")
        return
    
    for i, page in enumerate(_browser.contexts[0].pages):
        title = page.title()[:60]
        url = page.url[:80] if page.url else "(empty)"
        print(f"[{i}] {title}")
        print(f"    {url}")


def cmd_open(url):
    """Open URL in new tab."""
    page = get_tab()
    page.goto(url)
    print(f"Opened: {page.url}")
    return page


def cmd_content(tab=0):
    """Print page HTML."""
    page = get_tab(tab)
    print(page.content())


def cmd_text(tab=0):
    """Print visible text."""
    page = get_tab(tab)
    print(page.inner_text("body"))


def cmd_click(selector, tab=0):
    """Click element."""
    page = get_tab(tab)
    page.click(selector)
    print(f"Clicked: {selector}")


def cmd_type(selector, text, tab=0):
    """Type text into element."""
    page = get_tab(tab)
    page.fill(selector, text)
    print(f"Typed into: {selector}")


def cmd_goto(url, tab=0):
    """Navigate to URL."""
    page = get_tab(tab)
    page.goto(url)
    print(f"Navigated to: {page.url}")


def cmd_screenshot(tab=0):
    """Save screenshot."""
    page = get_tab(tab)
    page.screenshot(path="page.png")
    print("Screenshot saved: page.png")


def cmd_close(tab=0):
    """Close tab."""
    if not _browser.contexts:
        return
    
    pages = _browser.contexts[0].pages
    if tab < len(pages):
        pages[tab].close()
        print(f"Closed tab [{tab}]")


def disconnect():
    """Disconnect from Chrome."""
    global _pw, _browser
    if _browser:
        _browser.close()
    if _pw:
        _pw.stop()
    print("Disconnected")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[1].lower()
    
    # Connect if not connected
    global _browser
    if not _browser and cmd != "quit":
        connect()
    
    try:
        if cmd == "list":
            cmd_list()
        
        elif cmd == "open":
            if len(sys.argv) < 3:
                print("Usage: open <url>")
                sys.exit(1)
            cmd_open(sys.argv[2])
        
        elif cmd == "content":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            cmd_content(tab)
        
        elif cmd == "text":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            cmd_text(tab)
        
        elif cmd == "click":
            if len(sys.argv) < 3:
                print("Usage: click <selector> [tab]")
                sys.exit(1)
            tab = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            cmd_click(sys.argv[2], tab)
        
        elif cmd == "type":
            if len(sys.argv) < 4:
                print("Usage: type <selector> <text> [tab]")
                sys.exit(1)
            tab = int(sys.argv[4]) if len(sys.argv) > 4 else 0
            cmd_type(sys.argv[2], sys.argv[3], tab)
        
        elif cmd == "goto":
            if len(sys.argv) < 3:
                print("Usage: goto <url> [tab]")
                sys.exit(1)
            tab = int(sys.argv[3]) if len(sys.argv) > 3 else 0
            cmd_goto(sys.argv[2], tab)
        
        elif cmd == "screenshot":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            cmd_screenshot(tab)
        
        elif cmd == "close":
            tab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
            cmd_close(tab)
        
        elif cmd == "quit":
            disconnect()
        
        else:
            print(f"Unknown command: {cmd}")
            print(__doc__)
            sys.exit(1)
    
    finally:
        # Keep connection open for subsequent commands
        pass


if __name__ == "__main__":
    main()
