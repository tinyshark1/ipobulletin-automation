import subprocess
import os
import shutil
import time

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
BASE_URL = 'http://127.0.0.1:8888'

PAGES = [
    ('home', '/'),
    ('upcoming', '/upcoming-ipos/'),
    ('open', '/open-ipos/'),
    ('listed', '/listed-ipos/'),
    ('gmp_updates', '/gmp-updates/'),
    ('check_allotment', '/check-allotment/'),
    ('search', '/?s=tata'),
]

VIEWPORTS = [
    ('desktop_1366', 1366, 1080),
    ('mobile_390', 390, 844),
]

DEST_DIRS = [
    os.path.abspath(r'h-a-exchange\antigravity-notes\for-review\screenshots'),
    r'C:\Users\Raj K Verma\Desktop\1010\screenshots',
    r'C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0\screenshots',
]

for d in DEST_DIRS:
    os.makedirs(d, exist_ok=True)

temp_dir = os.path.abspath(r'scratch\screenshots_tmp')
os.makedirs(temp_dir, exist_ok=True)
profile_dir = os.path.abspath(r'scratch\chrome_scr_profile')
os.makedirs(profile_dir, exist_ok=True)

print(f"Starting real screenshot capture for {len(PAGES)} pages across {len(VIEWPORTS)} viewports...")

captured = []
for name, path in PAGES:
    url = BASE_URL + path
    for vp_name, width, height in VIEWPORTS:
        fname = f"{name}_{vp_name}.png"
        tmp_file = os.path.join(temp_dir, fname)
        
        cmd = [
            CHROME,
            '--headless=new',
            '--disable-gpu',
            '--no-sandbox',
            f'--user-data-dir={profile_dir}',
            f'--window-size={width},{height}',
            '--virtual-time-budget=3000',
            f'--screenshot={tmp_file}',
            url
        ]
        
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if os.path.exists(tmp_file) and os.path.getsize(tmp_file) > 0:
            sz = os.path.getsize(tmp_file)
            print(f"[OK] {fname} ({width}x{height}) - {sz} bytes")
            # Copy to all destinations
            for d in DEST_DIRS:
                shutil.copy2(tmp_file, os.path.join(d, fname))
            captured.append(fname)
        else:
            print(f"[FAIL] {fname}: {res.stderr}")

print(f"\nCaptured {len(captured)} of {len(PAGES)*len(VIEWPORTS)} screenshots successfully.")
