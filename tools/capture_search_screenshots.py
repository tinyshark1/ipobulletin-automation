import asyncio
import base64
import json
import shutil
import subprocess
import sys
import time
import urllib.request
import websockets
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not Path(CHROME_EXE).exists():
    CHROME_EXE = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

PAGES = [
    ("search_results", "http://127.0.0.1:8888/?s=ipo"),
    ("search_empty", "http://127.0.0.1:8888/?s="),
    ("home", "http://127.0.0.1:8888/"),
]

VIEWPORTS = [
    ("desktop", 1366, 900, False),
    ("mobile", 390, 844, True),
]

MOBILE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"
DESKTOP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"

def safe_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(5):
        try:
            shutil.copy2(src, dst)
            return True
        except PermissionError:
            time.sleep(0.3)
        except Exception:
            return False
    return False

def stamp_watermark(img_path: Path):
    try:
        img = Image.open(img_path).convert("RGBA")
        w, h = img.size
        overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)

        banner_text = "TEST DATA — PREVIEW ONLY"
        try:
            font_size = 28 if w > 600 else 16
            font = ImageFont.truetype("arial.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), banner_text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x = 20 if w > 600 else 10
        pad_y = 10 if w > 600 else 6
        x1 = w - tw - pad_x * 2 - 20
        y1 = 20
        x2 = w - 20
        y2 = y1 + th + pad_y * 2
        draw.rounded_rectangle([x1, y1, x2, y2], radius=6, fill=(220, 38, 38, 230), outline=(255, 255, 255, 255), width=2)
        draw.text((x1 + pad_x, y1 + pad_y), banner_text, fill=(255, 255, 255, 255), font=font)

        center_text = "TEST DATA"
        try:
            cfont = ImageFont.truetype("arialbd.ttf", 72 if w > 600 else 36)
        except Exception:
            try:
                cfont = ImageFont.truetype("arial.ttf", 48 if w > 600 else 24)
            except Exception:
                cfont = ImageFont.load_default()

        cbbox = draw.textbbox((0, 0), center_text, font=cfont)
        ctw, cth = cbbox[2] - cbbox[0], cbbox[3] - cbbox[1]
        cx = (w - ctw) // 2
        cy = (h - cth) // 2
        draw.rounded_rectangle([cx - 30, cy - 15, cx + ctw + 30, cy + cth + 15], radius=10, fill=(220, 38, 38, 180), outline=(255, 255, 255, 220), width=3)
        draw.text((cx, cy), center_text, fill=(255, 255, 255, 240), font=cfont)

        final_img = Image.alpha_composite(img, overlay).convert("RGB")
        final_img.save(img_path, "PNG")
    except Exception as e:
        print(f"Warning: Failed to watermark {img_path}: {e}")

async def capture_all_cdp():
    with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
        targets = json.loads(r.read().decode())
        page_target = next((t for t in targets if t.get("type") == "page"), targets[0])
        ws_url = page_target["webSocketDebuggerUrl"]

    captured = []
    out_dir = ROOT / "scratch" / "search_shots"
    out_dir.mkdir(parents=True, exist_ok=True)

    async with websockets.connect(ws_url, max_size=25_000_000) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await ws.recv()

        call_id = 10
        for page_key, url in PAGES:
            for vp_label, width, height, is_mobile in VIEWPORTS:
                out_name = f"theme4-{page_key.replace('_', '-')}-{vp_label}-{width}.png"
                out_file = out_dir / out_name

                # Emulate device metrics
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Emulation.setDeviceMetricsOverride",
                    "params": {
                        "width": width,
                        "height": height,
                        "deviceScaleFactor": 1,
                        "mobile": is_mobile,
                        "screenOrientation": {"angle": 0, "type": "portraitPrimary" if is_mobile else "landscapePrimary"}
                    }
                }))
                await ws.recv()

                # User agent
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Network.setUserAgentOverride",
                    "params": {
                        "userAgent": MOBILE_UA if is_mobile else DESKTOP_UA
                    }
                }))
                await ws.recv()

                # Navigate
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Page.navigate",
                    "params": {"url": url}
                }))
                await ws.recv()

                # Wait for render
                await asyncio.sleep(2.5)

                # Capture viewport
                call_id += 1
                shot_id = call_id
                await ws.send(json.dumps({
                    "id": shot_id,
                    "method": "Page.captureScreenshot",
                    "params": {
                        "format": "png",
                        "captureBeyondViewport": False
                    }
                }))

                while True:
                    resp = await ws.recv()
                    data = json.loads(resp)
                    if data.get("id") == shot_id:
                        img_bytes = base64.b64decode(data["result"]["data"])
                        out_file.write_bytes(img_bytes)
                        stamp_watermark(out_file)
                        print(f"  [OK] Captured & Watermarked {out_name} ({len(img_bytes):,} bytes)")
                        captured.append((out_name, out_file))
                        break

    return captured

def main():
    # 1. Sync theme into local WordPress
    theme_src = ROOT / "wp-theme" / "ipobulletin-v4"
    theme_dst = WP_DIR / "wp-content" / "themes" / "ipobulletin-v4"
    if theme_dst.exists():
        shutil.rmtree(theme_dst)
    shutil.copytree(theme_src, theme_dst)
    print("Synced ipobulletin-v4 into local wp-content/themes.")

    # 2. Launch PHP server
    print("[START] Launching PHP server for real WordPress search screenshots...")
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(2.0)
    for attempt in range(15):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8888/?s=ipo", timeout=5) as r:
                if r.status == 200:
                    print(f"PHP server ready and responding 200 (attempt {attempt+1})!")
                    break
        except Exception:
            time.sleep(0.4)

    # 3. Launch Chrome with CDP
    user_data_dir = ROOT / "scratch" / "chrome_cdp_profile"
    user_data_dir.mkdir(parents=True, exist_ok=True)
    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--hide-scrollbars",
        f"--user-data-dir={user_data_dir}",
        "about:blank"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)

    try:
        captured = asyncio.run(capture_all_cdp())
    finally:
        try:
            chrome_proc.kill()
        except Exception:
            pass
        try:
            php_proc.kill()
        except Exception:
            pass
        print("[STOP] Headless Chrome and PHP server stopped.")

    # 4. Mirror to review destinations
    destinations = [
        ROOT / "for-review",
        ROOT / "h-a-exchange" / "antigravity-notes" / "for-review",
        Path(r"C:\Users\Raj K Verma\Desktop\1010"),
    ]

    for d in destinations:
        d.mkdir(parents=True, exist_ok=True)

    for out_name, out_file in captured:
        for d in destinations:
            safe_copy(out_file, d / out_name)
            print(f"Copied {out_name} -> {d}")

    print(f"\n[SUCCESS] Captured and synced {len(captured)} screenshots to review folders!")

if __name__ == "__main__":
    main()
