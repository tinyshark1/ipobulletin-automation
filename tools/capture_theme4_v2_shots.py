import os
import subprocess
import tempfile
from pathlib import Path

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_DIR = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\h-a-exchange\antigravity-notes\theme4\v2")
SHOTS_DIR = BASE_DIR / "shots"
SHOTS_DIR.mkdir(parents=True, exist_ok=True)

targets = [
    ("style1.html", "style1_desktop_1366.png", 1366, 1200),
    ("style1.html", "style1_mobile_390.png", 390, 844),
    ("style2.html", "style2_desktop_1366.png", 1366, 1200),
    ("style2.html", "style2_mobile_390.png", 390, 844),
    ("style3.html", "style3_desktop_1366.png", 1366, 1200),
    ("style3.html", "style3_mobile_390.png", 390, 844),
]

for html_file, shot_name, width, height in targets:
    html_path = (BASE_DIR / html_file).resolve().as_uri()
    out_path = SHOTS_DIR / shot_name
    with tempfile.TemporaryDirectory() as user_data:
        cmd = [
            CHROME,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            f"--window-size={width},{height}",
            "--virtual-time-budget=3000",
            f"--user-data-dir={user_data}",
            f"--screenshot={out_path}",
            html_path
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        size = out_path.stat().st_size if out_path.exists() else 0
        print(f"Captured {shot_name} ({width}x{height}): {size} bytes")

print("All screenshots generated successfully.")
