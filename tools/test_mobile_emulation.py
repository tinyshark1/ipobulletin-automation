import subprocess
import time
import json
import urllib.request
import websockets
import asyncio
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

IPHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"

async def test_viewport():
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        ws_url = targets[0]["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url) as ws:
        msg_id = 1
        # Set mobile emulation properly via CDP
        await ws.send(json.dumps({
            "id": msg_id,
            "method": "Emulation.setDeviceMetricsOverride",
            "params": {
                "width": 390,
                "height": 844,
                "deviceScaleFactor": 1,
                "mobile": True,
                "screenWidth": 390,
                "screenHeight": 844
            }
        }))
        await ws.recv()

        # Reload page so media queries re-evaluate under new viewport!
        msg_id += 1
        await ws.send(json.dumps({
            "id": msg_id,
            "method": "Page.reload",
            "params": {}
        }))
        await ws.recv()
        await asyncio.sleep(1.5)

        # Evaluate innerWidth and media query matching
        msg_id += 1
        await ws.send(json.dumps({
            "id": msg_id,
            "method": "Runtime.evaluate",
            "params": {
                "expression": """({
                    innerWidth: window.innerWidth,
                    matches480: window.matchMedia('(max-width: 480px)').matches,
                    matches640: window.matchMedia('(max-width: 640px)').matches,
                    docScrollWidth: document.documentElement.scrollWidth,
                    heroTitleFontSize: window.getComputedStyle(document.querySelector('.hero-title')).fontSize,
                    heroTitleWidth: document.querySelector('.hero-title').getBoundingClientRect().width,
                    heroCardRight: document.querySelector('.hero-card').getBoundingClientRect().right,
                    headerActionsRight: document.querySelector('.header-actions').getBoundingClientRect().right
                })""",
                "returnByValue": True
            }
        }))
        while True:
            resp = await ws.recv()
            data = json.loads(resp)
            if data.get("id") == msg_id:
                print("Result with proper CDP mobile emulation:")
                print(json.dumps(data.get("result", {}).get("result", {}).get("value"), indent=2))
                break

def main():
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        f"--user-agent={IPHONE_UA}",
        "--window-size=390,844",
        "--user-data-dir=C:\\temp\\chrome_debug4",
        "http://127.0.0.1:8888/"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    try:
        asyncio.run(test_viewport())
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
