from playwright.sync_api import sync_playwright

endpoint = 'http://127.0.0.1:18800'
print('ENDPOINT', endpoint, flush=True)
p = sync_playwright().start()
print('started', flush=True)
b = p.chromium.connect_over_cdp(endpoint)
print('connected', len(b.contexts), flush=True)
for i, c in enumerate(b.contexts):
    print('ctx', i, 'pages', len(c.pages), [pg.url for pg in c.pages], flush=True)
p.stop()
print('done', flush=True)
