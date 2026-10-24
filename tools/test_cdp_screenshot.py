import asyncio
import json
import subprocess
import time
import urllib.request
import base64
import websockets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

async def capture_page_cdp(url, out_path, width, height, is_mobile=False):
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
        ws_url = page_target["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await ws.recv()

        # Set mobile emulation if requested
        if is_mobile:
            await ws.send(json.dumps({
                "id": 2,
                "method": "Emulation.setDeviceMetricsOverride",
                "params": {
                    "width": width,
                    "height": height,
                    "deviceScaleFactor": 1,
                    "mobile": True
                }
            }))
            await ws.recv()
            await ws.send(json.dumps({
                "id": 3,
                "method": "Network.setUserAgentOverride",
                "params": {
                    "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"
                }
            }))
            await ws.recv()
        else:
            await ws.send(json.dumps({
                "id": 2,
                "method": "Emulation.setDeviceMetricsOverride",
                "params": {
                    "width": width,
                    "height": height,
                    "deviceScaleFactor": 1,
                    "mobile": False
                }
            }))
            await ws.recv()

        # Navigate
        await ws.send(json.dumps({
            "id": 4,
            "method": "Page.navigate",
            "params": {"url": url}
        }))
        await ws.recv()

        # Wait 2 seconds for webfonts, CSS animations, and layout
        await asyncio.sleep(2)

        # Capture screenshot
        msg_id = 5
        await ws.send(json.dumps({
            "id": msg_id,
            "method": "Page.captureScreenshot",
            "params": {
                "format": "png",
                "clip": {
                    "x": 0,
                    "y": 0,
                    "width": width,
                    "height": height,
                    "scale": 1
                }
            }
        }))
        while True:
            resp = await ws.recv()
            data = json.loads(resp)
            if data.get("id") == msg_id:
                img_data = base64.b64decode(data["result"]["data"])
                Path(out_path).write_bytes(img_data)
                print(f"[OK] Captured via CDP: {out_path} ({len(img_data):,} bytes)")
                break

def main():
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--hide-scrollbars",
        "--user-data-dir=C:\\temp\\chrome_cdp_shot",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        out_file = ROOT / "scratch" / "test_living_mobile.png"
        asyncio.run(capture_page_cdp(
            "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/",
            str(out_file),
            390,
            844,
            is_mobile=True
        ))
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
