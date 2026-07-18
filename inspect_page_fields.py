import json
import urllib.request
from websocket import create_connection

pages = json.loads(urllib.request.urlopen('http://127.0.0.1:18800/json/list').read())
page = next(p for p in pages if 'birthdaygender' in p.get('url',''))
conn = create_connection(page['webSocketDebuggerUrl'], timeout=15, suppress_origin=True)
conn.send(json.dumps({'id': 1, 'method': 'Runtime.enable'}))
while True:
    msg = json.loads(conn.recv())
    if msg.get('id') == 1:
        break
expr = "(() => { const els = [...document.querySelectorAll('input, select, button, [role]')]; return els.map((e,i)=>({i,tag:e.tagName,role:e.getAttribute('role')||'',name:e.getAttribute('name')||'',id:e.id||'',aria:e.getAttribute('aria-label')||'',ph:e.getAttribute('placeholder')||'',txt:(e.innerText||e.value||'').trim().slice(0,120)})); })()"
conn.send(json.dumps({'id': 2, 'method': 'Runtime.evaluate', 'params': {'expression': expr, 'returnByValue': True}}))
while True:
    msg = json.loads(conn.recv())
    if msg.get('id') == 2:
        data = msg.get('result',{}).get('result',{}).get('value',[])
        with open('fields.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        break
conn.close()
