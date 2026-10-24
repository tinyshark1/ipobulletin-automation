import asyncio
import base64
import json
import os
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

for p in [BRAIN_SCREENSHOTS, DESKTOP_SCREENSHOTS, REVIEW_SCREENSHOTS]:
    p.mkdir(parents=True, exist_ok=True)

PAGES = [
    {
        "key": "home",
        "url": "http://127.0.0.1:8888/",
        "full_page": True,
    },
    {
        "key": "footer",
        "url": "http://127.0.0.1:8888/",
        "full_page": False,
        "is_footer": True,
    },
    {
        "key": "article",
        "url": "http://127.0.0.1:8888/?p=5950",
        "full_page": True,
    },
]

VIEWPORTS = [
    {"name": "mobile_390", "width": 390, "height": 844, "is_mobile": True},
    {"name": "desktop_1366", "width": 1366, "height": 768, "is_mobile": False},
]

def stamp_version_label(image_path: Path, version_text: str = "v4.0.0-rc15"):
    try:
        im = Image.open(image_path).convert("RGBA")
        draw = ImageDraw.Draw(im)
        try:
            font = ImageFont.truetype("arial.ttf", 14)
        except Exception:
            font = ImageFont.load_default()

        text = f"IPO Bulletin Theme {version_text}"
        bbox = draw.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0] + 16
        h = bbox[3] - bbox[1] + 10

        draw.rectangle([10, 10, 10 + w, 10 + h], fill=(13, 148, 136, 230), outline=(255, 255, 255, 180), width=1)
        draw.text((18, 14), text, fill=(255, 255, 255, 255), font=font)
        im.save(image_path)
    except Exception as e:
        print(f"Warning: stamp_version_label failed: {e}")

async def send_cmd(ws, msg_id, method, params=None):
    payload = {"id": msg_id, "method": method}
    if params:
        payload["params"] = params
    await ws.send(json.dumps(payload))
    while True:
        r = json.loads(await ws.recv())
        if r.get("id") == msg_id:
            return r

async def capture_target(ws, url, out_path, vp, full_page=True, is_footer=False):
    width = vp["width"]
    height = vp["height"]

    # 1. Device metrics
    await send_cmd(ws, 101, "Emulation.setDeviceMetricsOverride", {
        "width": width,
        "height": height,
        "deviceScaleFactor": 1,
        "mobile": vp["is_mobile"],
    })

    # 2. Navigate
    await send_cmd(ws, 102, "Page.navigate", {"url": url})
    await asyncio.sleep(2.0)

    # 3. Handle footer clip or full page clip
    if is_footer:
        footer_js = """
        (() => {
            const f = document.querySelector('footer.site-footer');
            if (f) {
                const rect = f.getBoundingClientRect();
                return {x: 0, y: Math.max(0, rect.top + window.scrollY), width: window.innerWidth, height: rect.height};
            }
            return null;
        })()
        """
        r = await send_cmd(ws, 103, "Runtime.evaluate", {"expression": footer_js, "returnByValue": True})
        box = r.get("result", {}).get("result", {}).get("value")

        if box and box.get("height", 0) > 50:
            clip = {
                "x": 0,
                "y": int(box["y"]),
                "width": width,
                "height": int(box["height"]),
                "scale": 1
            }
            shot = await send_cmd(ws, 104, "Page.captureScreenshot", {"format": "png", "clip": clip, "captureBeyondViewport": True})
        else:
            shot = await send_cmd(ws, 104, "Page.captureScreenshot", {"format": "png"})
    else:
        doc_h_js = "Math.max(document.body.scrollHeight, document.documentElement.scrollHeight, window.innerHeight)"
        r = await send_cmd(ws, 103, "Runtime.evaluate", {"expression": doc_h_js, "returnByValue": True})
        doc_h = int(r.get("result", {}).get("result", {}).get("value", height))

        clip = {
            "x": 0,
            "y": 0,
            "width": width,
            "height": doc_h if full_page else height,
            "scale": 1
        }
        shot = await send_cmd(ws, 104, "Page.captureScreenshot", {"format": "png", "clip": clip, "captureBeyondViewport": full_page})

    img_bytes = base64.b64decode(shot["result"]["data"])
    Path(out_path).write_bytes(img_bytes)

    stamp_version_label(Path(out_path), "v4.0.0-rc15")
    print(f"[OK] Captured: {out_path.name} ({len(Path(out_path).read_bytes()):,} bytes)")

async def run_all_captures():
    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9230",
        "--hide-scrollbars",
        "--user-data-dir=C:\\temp\\chrome_rc15_cdp",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        with urllib.request.urlopen("http://127.0.0.1:9230/json") as r:
            targets = json.loads(r.read().decode())
            page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
            ws_url = page_target["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=100*1024*1024) as ws:
            await send_cmd(ws, 1, "Page.enable")

            for page in PAGES:
                for vp in VIEWPORTS:
                    fname = f"rc15_{page['key']}_{vp['name']}.png"
                    out_file = BRAIN_SCREENSHOTS / fname
                    print(f"Capturing {fname}...")
                    await capture_target(
                        ws=ws,
                        url=page["url"],
                        out_path=out_file,
                        vp=vp,
                        full_page=page.get("full_page", True),
                        is_footer=page.get("is_footer", False)
                    )

                    shutil.copy2(out_file, DESKTOP_SCREENSHOTS / fname)
                    shutil.copy2(out_file, REVIEW_SCREENSHOTS / fname)

    finally:
        chrome_proc.terminate()
        print("Chrome process terminated.")

if __name__ == "__main__":
    asyncio.run(run_all_captures())
