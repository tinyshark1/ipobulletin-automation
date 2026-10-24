import asyncio
import json
import subprocess
import time
import urllib.request
import websockets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

async def cdp_eval(ws, expr):
    msg_id = int(time.time() * 1000) % 100000
    req = {
        "id": msg_id,
        "method": "Runtime.evaluate",
        "params": {
            "expression": expr,
            "returnByValue": True
        }
    }
    await ws.send(json.dumps(req))
    while True:
        resp = await ws.recv()
        data = json.loads(resp)
        if data.get("id") == msg_id:
            return data.get("result", {}).get("result", {}).get("value")

async def run_diagnostics():
    print("[1] Fetching CDP target...")
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
        ws_url = page_target["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url) as ws:
        # 1. Set device metrics override to exact 390x844 mobile viewport
        await ws.send(json.dumps({
            "id": 1,
            "method": "Emulation.setDeviceMetricsOverride",
            "params": {
                "width": 390,
                "height": 844,
                "deviceScaleFactor": 1,
                "mobile": True
            }
        }))
        await ws.recv()

        # Navigate to target page
        await ws.send(json.dumps({"id": 2, "method": "Page.enable"}))
        await ws.recv()
        await ws.send(json.dumps({
            "id": 3,
            "method": "Page.navigate",
            "params": {"url": "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/"}
        }))
        await ws.recv()
        await asyncio.sleep(2)

        # 2. Inspect window and document dimensions
        dims = await cdp_eval(ws, """({
            href: window.location.href,
            title: document.title,
            innerWidth: window.innerWidth,
            innerHeight: window.innerHeight,
            docClientWidth: document.documentElement.clientWidth,
            docScrollWidth: document.documentElement.scrollWidth,
            bodyClientWidth: document.body.clientWidth,
            bodyScrollWidth: document.body.scrollWidth,
            titleRect: (() => {
                const h1 = document.querySelector('h1.article-title');
                if (!h1) return null;
                const r = h1.getBoundingClientRect();
                return { left: r.left, right: r.right, width: r.width, text: h1.innerText };
            })(),
            articleRect: (() => {
                const a = document.querySelector('.article-container');
                if (!a) return null;
                const r = a.getBoundingClientRect();
                return { left: r.left, right: r.right, width: r.width };
            })(),
            elementFromPointRight: (() => {
                const el = document.elementFromPoint(370, 220);
                return el ? (el.tagName + '.' + el.className) : 'null';
            })(),
            elementFromPointFarRight: (() => {
                const el = document.elementFromPoint(385, 220);
                return el ? (el.tagName + '.' + el.className) : 'null';
            })(),
            elementFromPointMid: (() => {
                const el = document.elementFromPoint(200, 220);
                return el ? (el.tagName + '.' + el.className) : 'null';
            })()
        })""")
        print("\n=== VIEWPORT & DOC DIMENSIONS ===")
        print(json.dumps(dims, indent=2))

        # Check all child elements of article-header
        header_diag = await cdp_eval(ws, """(() => {
            const h1 = document.querySelector('h1.article-title');
            if (!h1) return 'no h1';
            
            // Get line boxes or range text
            const range = document.createRange();
            range.selectNodeContents(h1);
            const rects = Array.from(range.getClientRects()).map(r => ({
                top: Math.round(r.top),
                bottom: Math.round(r.bottom),
                left: Math.round(r.left),
                right: Math.round(r.right),
                width: Math.round(r.width),
                height: Math.round(r.height)
            }));
            return {
                text: h1.innerText,
                lineCount: rects.length,
                rects: rects
            };
        })()""")
        print("\n=== HEADER LINE RECTS ===")
        print(json.dumps(header_diag, indent=2))

def main():
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--window-size=450,900",
        "--user-data-dir=C:\\temp\\chrome_debug2",
        "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    try:
        asyncio.run(run_diagnostics())
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
