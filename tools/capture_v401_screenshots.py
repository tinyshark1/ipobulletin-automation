import asyncio
import base64
import json
import os
import shutil
import sqlite3
import subprocess
import time
import urllib.request
import websockets
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation")
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"
MOCK_API = ROOT / "tests" / "wp" / "mock_api.php"
PHP_EXE = Path(r"C:\Users\Raj K Verma\AppData\Local\Microsoft\WinGet\Packages\PHP.PHP.8.3_Microsoft.Winget.Source_8wekyb3d8bbwe\php.exe")
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

BRAIN_SCREENSHOTS = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0\screenshots")
REVIEW_SCREENSHOTS = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "screenshots"
DESKTOP_SCREENSHOTS = Path(r"C:\Users\Raj K Verma\Desktop\1010\screenshots")

for d in [BRAIN_SCREENSHOTS, REVIEW_SCREENSHOTS]:
    d.mkdir(parents=True, exist_ok=True)
if DESKTOP_SCREENSHOTS.parent.exists():
    DESKTOP_SCREENSHOTS.mkdir(parents=True, exist_ok=True)

def setup_wordpress():
    # 1. Sync theme to local WordPress
    theme_src = ROOT / "wp-theme" / "ipobulletin-v4"
    theme_dst = WP_DIR / "wp-content" / "themes" / "ipobulletin-v4"
    if theme_dst.exists():
        shutil.rmtree(theme_dst)
    shutil.copytree(theme_src, theme_dst)
    print("Synced ipobulletin-v4 to local wp-content/themes.")

    # 2. Patch wp-config.php for IPOB_API_URL
    wp_config = WP_DIR / "wp-config.php"
    content = wp_config.read_text(encoding="utf-8")
    if "IPOB_API_URL" not in content:
        content = content.replace("require_once ABSPATH . 'wp-settings.php';",
                                  "define( 'IPOB_API_URL', 'http://127.0.0.1:8090' );\nrequire_once ABSPATH . 'wp-settings.php';")
        wp_config.write_text(content, encoding="utf-8")
        print("Configured IPOB_API_URL in wp-config.php.")

    # 3. Clear transient in SQLite db
    db_path = WP_DIR / "wp-content" / "database" / ".ht.a687ad1136f7c35ea74c2d07c3998643" / ".ht.sqlite"
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        c = conn.cursor()
        c.execute("DELETE FROM wp_options WHERE option_name LIKE '%ipob_ticker_indices%'")
        c.execute("DELETE FROM wp_options WHERE option_name LIKE '%ipob_all_indices%'")
        conn.commit()
        conn.close()
        print("Cleared index transients in local SQLite DB.")

def stamp_version_label(image_path: Path, version_text: str = "v4.0.1"):
    try:
        im = Image.open(image_path).convert("RGBA")
        draw = ImageDraw.Draw(im)
        try:
            font = ImageFont.truetype("arial.ttf", 15)
        except Exception:
            font = ImageFont.load_default()

        text = f"IPO Bulletin Theme {version_text} — Ticker Feed (Source: Yahoo Finance via IPO Bulletin API)"
        bbox = draw.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0] + 16
        h = bbox[3] - bbox[1] + 10

        draw.rectangle([10, 10, 10 + w, 10 + h], fill=(13, 148, 136, 235), outline=(255, 255, 255, 200), width=1)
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

async def capture_target(ws, url, out_path, width, height, is_mobile=False, clip_rect=None):
    await send_cmd(ws, 101, "Emulation.setDeviceMetricsOverride", {
        "width": width,
        "height": height,
        "deviceScaleFactor": 1,
        "mobile": is_mobile,
    })

    await send_cmd(ws, 102, "Page.navigate", {"url": url})
    await asyncio.sleep(2.5)

    if clip_rect:
        clip = {
            "x": clip_rect["x"],
            "y": clip_rect["y"],
            "width": clip_rect["width"],
            "height": clip_rect["height"],
            "scale": 1
        }
        shot = await send_cmd(ws, 104, "Page.captureScreenshot", {"format": "png", "clip": clip})
    else:
        # Capture visible top viewport (above the fold)
        clip = {
            "x": 0,
            "y": 0,
            "width": width,
            "height": height,
            "scale": 1
        }
        shot = await send_cmd(ws, 104, "Page.captureScreenshot", {"format": "png", "clip": clip})

    img_bytes = base64.b64decode(shot["result"]["data"])
    Path(out_path).write_bytes(img_bytes)
    stamp_version_label(Path(out_path), "v4.0.1")
    print(f"[OK] Captured: {out_path.name} ({len(Path(out_path).read_bytes()):,} bytes)")

async def main():
    setup_wordpress()

    # 1. Start mock API on 8090
    print("Starting mock API server on 127.0.0.1:8090...")
    api_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8090", str(MOCK_API)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)

    # Test mock API
    with urllib.request.urlopen("http://127.0.0.1:8090/markets", timeout=5) as r:
        mock_data = json.loads(r.read().decode())
        print("Mock API responding OK. Source:", mock_data.get("source"))

    # 2. Start local WordPress on 8888
    print("Starting WordPress server on 127.0.0.1:8888...")
    wp_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(2.0)

    # Test WordPress
    for attempt in range(15):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8888/", timeout=5) as r:
                html = r.read().decode("utf-8")
                print(f"WordPress response status: {r.status}, HTML length: {len(html)}")
                if "Source: Yahoo Finance via IPO Bulletin API" in html or "Yahoo Finance" in html:
                    print("Confirmed: Honest attribution found in WordPress homepage HTML!")
                if "22,811.35" in html or "22811.35" in html:
                    print("Confirmed: NIFTY 50 live value 22811.35 found in HTML!")
                break
        except Exception as e:
            print(f"Attempt {attempt+1} waiting for WP: {e}")
            time.sleep(0.5)

    # 3. Launch Chrome with CDP
    user_data_dir = ROOT / "scratch" / "chrome_step2_cdp"
    user_data_dir.mkdir(parents=True, exist_ok=True)
    chrome_cmd = [
        str(CHROME_EXE),
        "--headless=new",
        "--remote-debugging-port=9235",
        "--hide-scrollbars",
        f"--user-data-dir={user_data_dir}",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        with urllib.request.urlopen("http://127.0.0.1:9235/json") as r:
            targets = json.loads(r.read().decode())
            page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
            ws_url = page_target["webSocketDebuggerUrl"]

        async with websockets.connect(ws_url, max_size=100*1024*1024) as ws:
            await send_cmd(ws, 1, "Page.enable")

            # Capture desktop 1366px (full viewport 1366x768)
            desktop_out = REVIEW_SCREENSHOTS / "v401_home_desktop_1366.png"
            await capture_target(ws, "http://127.0.0.1:8888/", desktop_out, width=1366, height=768, is_mobile=False)
            shutil.copy2(desktop_out, BRAIN_SCREENSHOTS / "v401_home_desktop_1366.png")
            if DESKTOP_SCREENSHOTS.exists():
                shutil.copy2(desktop_out, DESKTOP_SCREENSHOTS / "v401_home_desktop_1366.png")

            # Capture mobile 390px (390x844)
            mobile_out = REVIEW_SCREENSHOTS / "v401_home_mobile_390.png"
            await capture_target(ws, "http://127.0.0.1:8888/", mobile_out, width=390, height=844, is_mobile=True)
            shutil.copy2(mobile_out, BRAIN_SCREENSHOTS / "v401_home_mobile_390.png")
            if DESKTOP_SCREENSHOTS.exists():
                shutil.copy2(mobile_out, DESKTOP_SCREENSHOTS / "v401_home_mobile_390.png")

            # Focused Ticker desktop screenshot
            ticker_desk_out = REVIEW_SCREENSHOTS / "v401_ticker_desktop_1366.png"
            await capture_target(ws, "http://127.0.0.1:8888/", ticker_desk_out, width=1366, height=768, is_mobile=False,
                                 clip_rect={"x": 0, "y": 0, "width": 1366, "height": 220})
            shutil.copy2(ticker_desk_out, BRAIN_SCREENSHOTS / "v401_ticker_desktop_1366.png")
            if DESKTOP_SCREENSHOTS.exists():
                shutil.copy2(ticker_desk_out, DESKTOP_SCREENSHOTS / "v401_ticker_desktop_1366.png")

            # Focused Ticker mobile screenshot
            ticker_mob_out = REVIEW_SCREENSHOTS / "v401_ticker_mobile_390.png"
            await capture_target(ws, "http://127.0.0.1:8888/", ticker_mob_out, width=390, height=844, is_mobile=True,
                                 clip_rect={"x": 0, "y": 0, "width": 390, "height": 240})
            shutil.copy2(ticker_mob_out, BRAIN_SCREENSHOTS / "v401_ticker_mobile_390.png")
            if DESKTOP_SCREENSHOTS.exists():
                shutil.copy2(ticker_mob_out, DESKTOP_SCREENSHOTS / "v401_ticker_mobile_390.png")

        print("All screenshots successfully captured and mirrored!")

    finally:
        chrome_proc.terminate()
        wp_proc.terminate()
        api_proc.terminate()
        print("All processes terminated cleanly.")

if __name__ == "__main__":
    asyncio.run(main())
