import asyncio, json, websockets, urllib.request, subprocess, time, sys
sys.stdout.reconfigure(encoding='utf-8')

CHROME_EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
chrome_cmd = [
    CHROME_EXE,
    '--headless=new',
    '--remote-debugging-port=9228',
    '--hide-scrollbars',
    '--user-data-dir=C:\\temp\\chrome_test_9228',
    'about:blank'
]
proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2.0)

async def run():
    with urllib.request.urlopen('http://127.0.0.1:9228/json') as r:
        targets = json.loads(r.read().decode())
        ws_url = targets[0]['webSocketDebuggerUrl']
    async with websockets.connect(ws_url) as ws:
        await ws.send(json.dumps({'id': 1, 'method': 'Page.enable'}))
        await ws.recv()
        await ws.send(json.dumps({'id': 2, 'method': 'Page.navigate', 'params': {'url': 'http://127.0.0.1:8888/'}}))
        await ws.recv()
        await asyncio.sleep(2)
        check_js = '''
        (() => {
            const cards = document.querySelectorAll('article.ipo-card');
            return Array.from(cards).map(c => {
                const h3 = c.querySelector('h3');
                const img = c.querySelector('img');
                return (h3 ? h3.innerText.slice(0, 30) : '') + ' --> ' + (img ? img.src : 'NO_IMG');
            });
        })()
        '''
        await ws.send(json.dumps({'id': 3, 'method': 'Runtime.evaluate', 'params': {'expression': check_js, 'returnByValue': True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get('id') == 3:
                res = msg.get('result', {}).get('result', {}).get('value', [])
                for line in res:
                    print(line)
                break

try:
    asyncio.run(run())
finally:
    proc.terminate()
