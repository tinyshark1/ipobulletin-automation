import asyncio
import base64
import json
import shutil
import subprocess
import time
import urllib.request
import websockets
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation")
BRAIN_SCREENSHOTS = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0\screenshots")
DESKTOP_SCREENSHOTS = Path(r"C:\Users\Raj K Verma\Desktop\1010\screenshots")
REVIEW_SCREENSHOTS = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "screenshots"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def stamp_version_label(image_path: Path, version_text: str = "v4.0.0-rc10"):
    im = Image.open(image_path).convert("RGBA")
    overlay = Image.new("RGBA", im.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    badge_w, badge_h = 130, 32
    margin = 16
    x1 = im.width - badge_w - margin
    y1 = margin
    x2 = x1 + badge_w
    y2 = y1 + badge_h
    draw.rounded_rectangle([x1, y1, x2, y2], radius=6, fill=(15, 23, 42, 230), outline=(56, 189, 248, 255), width=2)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    draw.text((x1 + 18, y1 + 7), version_text, fill=(248, 250, 252, 255), font=font)
    out = Image.alpha_composite(im, overlay).convert("RGB")
    out.save(image_path, "PNG")

async def run():
    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9224",
        "--hide-scrollbars",
        "--window-size=390,844",
        "--user-data-dir=C:\\temp\\chrome_rc10_cdp_9224",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        with urllib.request.urlopen("http://127.0.0.1:9224/json") as r:
            targets = json.loads(r.read().decode())
            ws_url = targets[0]["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=100*1024*1024) as ws:
            await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
            await ws.recv()
            await ws.send(json.dumps({
                "id": 2,
                "method": "Emulation.setDeviceMetricsOverride",
                "params": {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True}
            }))
            await ws.recv()
            await ws.send(json.dumps({
                "id": 3,
                "method": "Network.setUserAgentOverride",
                "params": {"userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"}
            }))
            await ws.recv()
            await asyncio.sleep(0.5)

            # Navigate
            await ws.send(json.dumps({"id": 4, "method": "Page.navigate", "params": {"url": "http://127.0.0.1:8888/"}}))
            await ws.recv()
            await asyncio.sleep(2.5)

            # Capture
            await ws.send(json.dumps({
                "id": 5,
                "method": "Page.captureScreenshot",
                "params": {"format": "png", "captureBeyondViewport": True}
            }))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == 5:
                    img_bytes = base64.b64decode(r["result"]["data"])
                    out_path = BRAIN_SCREENSHOTS / "rc10_home_mobile_390.png"
                    out_path.write_bytes(img_bytes)
                    stamp_version_label(out_path, "v4.0.0-rc10")
                    shutil.copy2(out_path, DESKTOP_SCREENSHOTS / "rc10_home_mobile_390.png")
                    shutil.copy2(out_path, REVIEW_SCREENSHOTS / "rc10_home_mobile_390.png")
                    im = Image.open(out_path)
                    print(f"[OK] Successfully captured rc10_home_mobile_390.png! Dimensions: {im.size}, File size: {len(img_bytes):,} bytes")
                    break
    finally:
        chrome_proc.terminate()

if __name__ == "__main__":
    asyncio.run(run())
