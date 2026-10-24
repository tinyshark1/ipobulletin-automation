import asyncio
import base64
import json
import subprocess
import time
import urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "screenshots"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DESKTOP_DIR = Path(r"C:\Users\Raj K Verma\Desktop\1010\screenshots")
DESKTOP_DIR.mkdir(parents=True, exist_ok=True)

BRAIN_DIR = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0\screenshots")
BRAIN_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    ("live_home", "https://ipobulletin.com/"),
    ("live_article", "https://ipobulletin.com/ipo-guides/shareholder-quota-in-ipos-how-parent-company-investors-get-a-separate-pool/"),
]

VIEWPORTS = [
    ("mobile_390", 390, 844, True),
    ("desktop_1366", 1366, 900, False),
    ("desktop_1920", 1920, 1080, False),
]

def ensure_chrome():
    try:
        with urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=2) as r:
            return
    except Exception:
        pass
    print("Launching headless Chrome on port 9222...")
    subprocess.Popen([
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--window-size=1920,1080",
    ])
    for _ in range(15):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=2) as r:
                print("Chrome CDP ready!")
                return
        except Exception:
            pass
    raise RuntimeError("Could not connect to Chrome CDP")

async def send_cmd(ws, call_id, method, params=None):
    payload = {"id": call_id, "method": method}
    if params is not None:
        payload["params"] = params
    await ws.send(json.dumps(payload))
    while True:
        resp_raw = await ws.recv()
        resp = json.loads(resp_raw)
        if resp.get("id") == call_id:
            return resp

async def capture_screenshots():
    ensure_chrome()
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
        ws_url = page_target["webSocketDebuggerUrl"]

    async with websockets.connect(ws_url, max_size=50_000_000) as ws:
        call_id = 1
        await send_cmd(ws, call_id, "Page.enable")

        for page_name, url in TARGETS:
            for vp_name, width, height, is_mobile in VIEWPORTS:
                file_name = f"{page_name}_{vp_name}.png"
                print(f"\n[CAPTURE] {page_name} at {width}px ({vp_name}) from {url}...")

                call_id += 1
                ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1" if is_mobile else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
                await send_cmd(ws, call_id, "Network.setUserAgentOverride", {"userAgent": ua})

                call_id += 1
                await send_cmd(ws, call_id, "Emulation.setDeviceMetricsOverride", {
                    "width": width,
                    "height": height,
                    "deviceScaleFactor": 1,
                    "mobile": is_mobile,
                    "fitWindow": False
                })

                call_id += 1
                await send_cmd(ws, call_id, "Page.navigate", {"url": url})

                # Allow page to fully load resources and execute webfonts
                await asyncio.sleep(4.0)

                # Measure actual scroll height
                call_id += 1
                eval_res = await send_cmd(ws, call_id, "Runtime.evaluate", {
                    "expression": "Math.max(document.body.scrollHeight, document.documentElement.scrollHeight, document.body.offsetHeight, document.documentElement.offsetHeight, 800)"
                })
                scroll_height = int(eval_res.get("result", {}).get("result", {}).get("value", height))
                print(f"  Page scroll height: {scroll_height}px")

                # Override metrics to full scroll height to render entire document
                call_id += 1
                await send_cmd(ws, call_id, "Emulation.setDeviceMetricsOverride", {
                    "width": width,
                    "height": scroll_height,
                    "deviceScaleFactor": 1,
                    "mobile": is_mobile,
                    "fitWindow": False
                })
                await asyncio.sleep(1.0)

                # Capture full page screenshot
                call_id += 1
                shot_res = await send_cmd(ws, call_id, "Page.captureScreenshot", {
                    "format": "png",
                    "clip": {
                        "x": 0,
                        "y": 0,
                        "width": width,
                        "height": scroll_height,
                        "scale": 1
                    },
                    "captureBeyondViewport": True,
                    "fromSurface": True
                })

                img_bytes = base64.b64decode(shot_res["result"]["data"])
                p1 = OUTPUT_DIR / file_name
                p2 = DESKTOP_DIR / file_name
                p3 = BRAIN_DIR / file_name
                for p in [p1, p2, p3]:
                    p.write_bytes(img_bytes)
                print(f"  [OK] Saved full-length {file_name} ({len(img_bytes):,} bytes, {width}x{scroll_height}px)")

if __name__ == "__main__":
    asyncio.run(capture_screenshots())
