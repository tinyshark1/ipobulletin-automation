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
        "key": "article",
        "url": "http://127.0.0.1:8888/tata-capital-ipo-listing-debut-analysis/",
        "full_page": True,
    },
    {
        "key": "upcoming",
        "url": "http://127.0.0.1:8888/upcoming-ipos/",
        "full_page": True,
    },
    {
        "key": "allotment",
        "url": "http://127.0.0.1:8888/check-allotment/",
        "full_page": True,
    },
    {
        "key": "footer",
        "url": "http://127.0.0.1:8888/",
        "full_page": False,
        "is_footer": True,
    },
]

VIEWPORTS = [
    {"name": "mobile_390", "width": 390, "height": 844, "is_mobile": True},
    {"name": "desktop_1366", "width": 1366, "height": 768, "is_mobile": False},
    {"name": "desktop_1920", "width": 1920, "height": 1080, "is_mobile": False},
]

def stamp_version_label(image_path: Path, version_text: str = "v4.0.0-rc10"):
    """Adds a small, high-contrast corner badge indicating theme version."""
    try:
        im = Image.open(image_path).convert("RGBA")
        overlay = Image.new("RGBA", im.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        badge_w, badge_h = 130, 32
        margin = 16
        x1 = im.width - badge_w - margin
        y1 = margin
        x2 = x1 + badge_w
        y2 = y1 + badge_h

        # Draw dark slate rounded badge with teal accent
        draw.rounded_rectangle([x1, y1, x2, y2], radius=6, fill=(15, 23, 42, 230), outline=(56, 189, 248, 255), width=2)

        # Draw text
        try:
            font = ImageFont.truetype("arial.ttf", 15)
        except Exception:
            font = ImageFont.load_default()

        # Center text inside badge
        draw.text((x1 + 18, y1 + 7), version_text, fill=(248, 250, 252, 255), font=font)

        out = Image.alpha_composite(im, overlay).convert("RGB")
        out.save(image_path, "PNG")
    except Exception as e:
        print(f"[WARN] Failed to stamp version label: {e}")

async def capture_target(ws, url, out_path, vp, full_page=True, is_footer=False):
    width = vp["width"]
    height = vp["height"]
    is_mobile = vp["is_mobile"]

    # 1. Reset metrics & set viewport
    if is_mobile:
        await ws.send(json.dumps({
            "id": 10,
            "method": "Emulation.setDeviceMetricsOverride",
            "params": {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": True}
        }))
        await ws.recv()
        await ws.send(json.dumps({
            "id": 11,
            "method": "Network.setUserAgentOverride",
            "params": {"userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"}
        }))
        await ws.recv()
    else:
        await ws.send(json.dumps({
            "id": 10,
            "method": "Emulation.setDeviceMetricsOverride",
            "params": {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False}
        }))
        await ws.recv()

    # 2. Navigate
    await ws.send(json.dumps({"id": 12, "method": "Page.navigate", "params": {"url": url}}))
    await ws.recv()
    await asyncio.sleep(2)

    # 3. Trigger lazy load by scrolling down and back up
    scroll_js = """
    (async () => {
        const totalHeight = document.body.scrollHeight;
        const step = 400;
        for (let y = 0; y < totalHeight; y += step) {
            window.scrollTo(0, y);
            await new Promise(r => setTimeout(r, 60));
        }
        window.scrollTo(0, 0);
        await new Promise(r => setTimeout(r, 200));
    })()
    """
    await ws.send(json.dumps({
        "id": 13,
        "method": "Runtime.evaluate",
        "params": {"expression": scroll_js, "awaitPromise": True}
    }))
    await ws.recv()
    await asyncio.sleep(1)

    # 4. Handle footer specific clip
    if is_footer:
        # Get footer bounding box or scroll to bottom
        footer_js = """
        (() => {
            const f = document.querySelector('footer');
            if (f) {
                const rect = f.getBoundingClientRect();
                return {x: Math.max(0, rect.left + window.scrollX), y: Math.max(0, rect.top + window.scrollY), width: rect.width, height: rect.height};
            }
            return null;
        })()
        """
        await ws.send(json.dumps({
            "id": 14,
            "method": "Runtime.evaluate",
            "params": {"expression": footer_js, "returnByValue": True}
        }))
        box = None
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 14:
                box = r.get("result", {}).get("result", {}).get("value")
                break

        if box and box.get("height", 0) > 50:
            clip = {
                "x": 0,
                "y": int(box["y"]),
                "width": width,
                "height": int(box["height"]),
                "scale": 1
            }
            await ws.send(json.dumps({
                "id": 15,
                "method": "Page.captureScreenshot",
                "params": {"format": "png", "clip": clip, "captureBeyondViewport": True}
            }))
        else:
            # Fallback: capture standard bottom viewport
            await ws.send(json.dumps({
                "id": 15,
                "method": "Page.captureScreenshot",
                "params": {"format": "png"}
            }))
    else:
        # Full page with exact width clip
        doc_h_js = "Math.max(document.body.scrollHeight, document.documentElement.scrollHeight, window.innerHeight)"
        await ws.send(json.dumps({"id": 14, "method": "Runtime.evaluate", "params": {"expression": doc_h_js, "returnByValue": True}}))
        doc_h = height
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == 14:
                doc_h = int(r.get("result", {}).get("result", {}).get("value", height))
                break
        clip = {
            "x": 0,
            "y": 0,
            "width": width,
            "height": doc_h if full_page else height,
            "scale": 1
        }
        await ws.send(json.dumps({
            "id": 15,
            "method": "Page.captureScreenshot",
            "params": {"format": "png", "clip": clip, "captureBeyondViewport": full_page}
        }))

    while True:
        r = json.loads(await ws.recv())
        if r.get("id") == 15:
            img_bytes = base64.b64decode(r["result"]["data"])
            Path(out_path).write_bytes(img_bytes)
            break

    # Stamp version label
    stamp_version_label(Path(out_path), "v4.0.0-rc10")
    print(f"[OK] Captured: {out_path.name} ({len(Path(out_path).read_bytes()):,} bytes)")

async def run_all_captures():
    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9225",
        "--hide-scrollbars",
        "--user-data-dir=C:\\temp\\chrome_rc10_cdp",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        with urllib.request.urlopen("http://127.0.0.1:9225/json") as r:
            targets = json.loads(r.read().decode())
            page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
            ws_url = page_target["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=100*1024*1024) as ws:
            await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
            await ws.recv()

            for page in PAGES:
                for vp in VIEWPORTS:
                    fname = f"rc10_{page['key']}_{vp['name']}.png"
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

                    # Mirror to Desktop and Review dirs
                    shutil.copy2(out_file, DESKTOP_SCREENSHOTS / fname)
                    shutil.copy2(out_file, REVIEW_SCREENSHOTS / fname)

    finally:
        chrome_proc.terminate()
        print("Chrome process terminated.")

if __name__ == "__main__":
    asyncio.run(run_all_captures())
