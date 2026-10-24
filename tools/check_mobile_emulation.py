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

async def check():
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        ws_url = targets[0]["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url) as ws:
        msg_id = 1
        async def evaluate(expr):
            nonlocal msg_id
            msg_id += 1
            await ws.send(json.dumps({"id": msg_id, "method": "Runtime.evaluate", "params": {"expression": expr, "returnByValue": True}}))
            while True:
                resp = await ws.recv()
                d = json.loads(resp)
                if d.get("id") == msg_id:
                    return d.get("result", {}).get("result", {}).get("value")

        dims = await evaluate("({ innerWidth: window.innerWidth, outerWidth: window.outerWidth, scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth })")
        print("DIMS:", json.dumps(dims))

def main():
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--window-size=390,844",
        "--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        "--user-data-dir=C:\\temp\\chrome_debug3",
        "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    try:
        asyncio.run(check())
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
