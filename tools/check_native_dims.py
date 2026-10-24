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
    msg_id = 999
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

async def test_native():
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        ws_url = targets[0]["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url) as ws:
        dims = await cdp_eval(ws, "({ innerWidth: window.innerWidth, outerWidth: window.outerWidth, innerHeight: window.innerHeight, outerHeight: window.outerHeight, devicePixelRatio: window.devicePixelRatio })")
        print("Native dimensions:", dims)

def main():
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--window-size=390,844",
        "--user-data-dir=C:\\temp\\chrome_debug3",
        "http://127.0.0.1:8888/"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    try:
        asyncio.run(test_native())
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
