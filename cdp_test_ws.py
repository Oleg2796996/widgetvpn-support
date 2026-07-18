import json
import urllib.request
from websocket import create_connection

ws = json.loads(urllib.request.urlopen('http://127.0.0.1:18800/json/version').read())['webSocketDebuggerUrl']
print('WS', ws, flush=True)
conn = create_connection(ws, timeout=10, suppress_origin=True)
print('connected', flush=True)
conn.send(json.dumps({'id': 1, 'method': 'Browser.getVersion'}))
while True:
    msg = json.loads(conn.recv())
    print('MSG', msg, flush=True)
    if msg.get('id') == 1:
        break
conn.close()
print('done', flush=True)
