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

SHOTS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "theme4-style2-shots"
SHOTS_DIR.mkdir(parents=True, exist_ok=True)

PAGES = [
    ("home", "http://127.0.0.1:8888/"),
    ("single", "http://127.0.0.1:8888/hyundai-motor-india-ipo-analysis/"),
    ("footer", "http://127.0.0.1:8888/"),
    ("upcoming", "http://127.0.0.1:8888/upcoming-ipos/"),
    ("open", "http://127.0.0.1:8888/open-ipos/"),
    ("listed", "http://127.0.0.1:8888/listed-ipos/"),
    ("living_article", "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/"),
    ("hub_open", "http://127.0.0.1:8888/ipo/tonbo-imaging-ipo/"),
    ("hub_upcoming", "http://127.0.0.1:8888/ipo/vans-electro-ipo/"),
    ("hub_listed", "http://127.0.0.1:8888/ipo/tata-capital-ipo/"),
]

VIEWPORTS = [
    ("desktop", 1366, 900, False),
    ("phone390", 390, 844, True),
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
    async with websockets.connect(ws_url, max_size=25_000_000) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await ws.recv()

        call_id = 10
        print("Warming up Chrome renderer...")
        call_id += 1
        await ws.send(json.dumps({
            "id": call_id,
            "method": "Page.navigate",
            "params": {"url": "http://127.0.0.1:8888/"}
        }))
        await ws.recv()
        await asyncio.sleep(2.0)

        for p_name, url in PAGES:
            for vp_name, width, height, is_mobile in VIEWPORTS:
                out_name = f"{p_name}_{vp_name}_{width}.png"
                out_file = SHOTS_DIR / out_name
                print(f"[CAPTURE] Rendering {out_name} from {url}...")

                # 1. Set device metrics
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Emulation.setDeviceMetricsOverride",
                    "params": {
                        "width": width,
                        "height": height,
                        "deviceScaleFactor": 1,
                        "mobile": is_mobile,
                        "fitWindow": False
                    }
                }))
                await ws.recv()

                # 2. Set user agent
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Network.setUserAgentOverride",
                    "params": {
                        "userAgent": MOBILE_UA if is_mobile else DESKTOP_UA
                    }
                }))
                await ws.recv()

                # 3. Navigate
                call_id += 1
                await ws.send(json.dumps({
                    "id": call_id,
                    "method": "Page.navigate",
                    "params": {"url": url}
                }))
                await ws.recv()

                # Wait for layout & webfonts to settle
                await asyncio.sleep(1.8)

                # Scroll to bottom if footer
                if p_name == "footer":
                    call_id += 1
                    await ws.send(json.dumps({
                        "id": call_id,
                        "method": "Runtime.evaluate",
                        "params": {"expression": "window.scrollTo(0, document.body.scrollHeight);"}
                    }))
                    await ws.recv()
                    await asyncio.sleep(0.5)

                # 4. Capture screenshot
                call_id += 1
                shot_id = call_id
                await ws.send(json.dumps({
                    "id": shot_id,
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
                    if data.get("id") == shot_id:
                        img_bytes = base64.b64decode(data["result"]["data"])
                        out_file.write_bytes(img_bytes)
                        stamp_watermark(out_file)
                        print(f"  [OK] Saved & Watermarked {out_name} ({len(img_bytes):,} bytes)")
                        captured.append(out_file)
                        break

    return captured

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # 1. Sync theme and accounts plugin into local WordPress
    theme_src = ROOT / "wp-theme" / "ipobulletin-v4"
    theme_dst = WP_DIR / "wp-content" / "themes" / "ipobulletin-v4"
    if theme_dst.exists():
        shutil.rmtree(theme_dst)
    shutil.copytree(theme_src, theme_dst)
    print("Synced ipobulletin-v4 into local wp-content/themes.")

    accounts_src = ROOT / "wp-plugin" / "ipob-accounts"
    accounts_dst = WP_DIR / "wp-content" / "plugins" / "ipob-accounts"
    if accounts_dst.exists():
        shutil.rmtree(accounts_dst)
    shutil.copytree(accounts_src, accounts_dst)
    print("Synced ipob-accounts into local wp-content/plugins.")

    # 2. Launch PHP server
    print("[START] Launching PHP server for real WordPress screenshots...")
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(2.0)
    for attempt in range(15):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8888/", timeout=5) as r:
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

    # 4. Mirror to other review directories
    review_shots = ROOT / "for-review" / "theme4-style2-shots"
    review_shots.mkdir(parents=True, exist_ok=True)
    desktop_shots = Path(r"C:\Users\Raj K Verma\Desktop\1010\theme4-style2-shots")
    desktop_shots.mkdir(parents=True, exist_ok=True)

    for f in captured:
        safe_copy(f, review_shots / f.name)
        safe_copy(f, desktop_shots / f.name)

    # Copy top-level review images for Home, Single, and Footer
    top_level_mappings = [
        ("home_desktop_1366.png", "theme4-style2-desktop-1366.png"),
        ("home_phone390_390.png", "theme4-style2-mobile-390.png"),
        ("single_desktop_1366.png", "theme4-single-desktop-1366.png"),
        ("single_phone390_390.png", "theme4-single-mobile-390.png"),
        ("footer_desktop_1366.png", "theme4-footer-desktop-1366.png"),
        ("footer_phone390_390.png", "theme4-footer-mobile-390.png"),
    ]

    for src_name, dst_name in top_level_mappings:
        src_path = review_shots / src_name
        if src_path.exists():
            safe_copy(src_path, ROOT / "for-review" / dst_name)
            safe_copy(src_path, Path(r"C:\Users\Raj K Verma\Desktop\1010") / dst_name)

    print(f"\n[SUCCESS] Successfully captured, watermarked, and synced {len(captured)} real WordPress screenshots!")

if __name__ == "__main__":
    main()
