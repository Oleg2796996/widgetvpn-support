from playwright.sync_api import sync_playwright
import json, urllib.request

ws = json.loads(urllib.request.urlopen('http://127.0.0.1:18800/json/version').read())['webSocketDebuggerUrl']
p = sync_playwright().start()
b = p.chromium.connect_over_cdp(ws)
page = b.contexts[0].pages[0]
print('URL', page.url)
print('TITLE', page.title())
items = page.evaluate('''() => {
  const els = [...document.querySelectorAll('input, select, button')];
  return els.map((e, i) => ({i, tag: e.tagName, type: e.type || '', name: e.name || '', id: e.id || '', aria: e.getAttribute('aria-label') || '', placeholder: e.getAttribute('placeholder') || '', text: e.innerText || e.value || ''}));
}''')
print(json.dumps(items, ensure_ascii=False, indent=2))
b.close()
p.stop()
