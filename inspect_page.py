import json
import urllib.request
from websocket import create_connection

pages = json.loads(urllib.request.urlopen('http://127.0.0.1:18800/json/list').read())
print('pages', len(pages), flush=True)
for i, p in enumerate(pages):
    print(i, p.get('title'), p.get('url'), p.get('webSocketDebuggerUrl'), flush=True)

ws = pages[0]['webSocketDebuggerUrl']
print('WS', ws, flush=True)
conn = create_connection(ws, timeout=15, suppress_origin=True)
print('connected', flush=True)
conn.send(json.dumps({'id': 1, 'method': 'Runtime.enable'}))
while True:
    msg = json.loads(conn.recv())
    if msg.get('id') == 1:
        print('runtime enabled', msg, flush=True)
        break
expr = "(() => [...document.querySelectorAll('input, select, button, textarea')].map((e,i)=>({i,tag:e.tagName,type:e.type||'',name:e.name||'',id:e.id||'',aria:e.getAttribute('aria-label')||'',placeholder:e.getAttribute('placeholder')||'',value:e.value||'',text:e.innerText||''})))()"
conn.send(json.dumps({'id': 2, 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}))
while True:
    msg = json.loads(conn.recv())
    print('MSG', msg, flush=True)
    if msg.get('id') == 2:
        break
conn.close()
