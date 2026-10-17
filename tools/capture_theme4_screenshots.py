import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME4_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "theme4"
SHOTS_DIR = THEME4_DIR / "shots"
SHOTS_DIR.mkdir(parents=True, exist_ok=True)

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

PAGES = [
    ("mockup_home.html", "home"),
    ("mockup_ipo_hub.html", "ipo_hub"),
    ("mockup_article.html", "article"),
]

VIEWPORTS = [
    ("desktop", 1366, 1100),
    ("mobile", 390, 844),
]


def capture():
    for page_file, label in PAGES:
        html_path = THEME4_DIR / page_file
        file_url = html_path.as_uri()

        for vp_label, width, height in VIEWPORTS:
            out_file = SHOTS_DIR / f"{label}_{vp_label}_{width}.png"
            with tempfile.TemporaryDirectory() as td:
                cmd = [
                    CHROME_EXE,
                    "--headless=new",
                    "--no-sandbox",
                    "--disable-gpu",
                    f"--user-data-dir={td}",
                    f"--window-size={width},{height}",
                    f"--screenshot={out_file}",
                    file_url,
                ]
                print(f"[CAPTURE] {label} ({vp_label} {width}x{height}) -> {out_file.name}...")
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if not out_file.exists():
                    print(f"[ERROR] Failed to capture {out_file.name}: {res.stderr}")
                else:
                    print(f"[OK] Saved {out_file.name} ({out_file.stat().st_size:,} bytes)")


if __name__ == "__main__":
    capture()
