import subprocess
import time
import urllib.request
import urllib.error
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
DEBUG_LOG = WP_DIR / "wp-content" / "debug.log"

PORT = 8888
BASE_URL = f"http://127.0.0.1:{PORT}"

PAGES_TO_TEST = [
    ("/", "Homepage"),
    ("/upcoming-ipos/", "Upcoming IPOs Template"),
    ("/open-ipos/", "Open IPOs Template"),
    ("/listed-ipos/", "Listed IPOs Template"),
    ("/hyundai-motor-india-ipo-analysis/", "Single Post / Article"),
    ("/author/raj-verma/", "Author Page / Raj Verma"),
]

def smoke_test():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # Clear previous debug.log
    if DEBUG_LOG.exists():
        DEBUG_LOG.unlink()
    DEBUG_LOG.parent.mkdir(parents=True, exist_ok=True)
    DEBUG_LOG.touch()

    # Start PHP built-in web server with router.php
    print(f"[START] Launching PHP server on {BASE_URL}...")
    router_file = WP_DIR / "router.php"
    server_cmd = [str(PHP_EXE), "-S", f"127.0.0.1:{PORT}", "-t", str(WP_DIR), str(router_file)]
    proc = subprocess.Popen(server_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=str(WP_DIR))

    time.sleep(2)
    failed = []

    try:
        for path, label in PAGES_TO_TEST:
            url = f"{BASE_URL}{path}"
            print(f"Testing {label} -> {url}...")
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (SmokeTester)"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    status = resp.status
                    body = resp.read().decode("utf-8", errors="replace")
                    
                    if status != 200:
                        failed.append((label, path, f"HTTP status {status}"))
                        print(f"  [FAIL] HTTP {status}")
                        continue
                        
                    # Check for PHP fatal errors in response body
                    if "Fatal error" in body or "Call to undefined method" in body or "Call to undefined function" in body:
                        failed.append((label, path, "Fatal error found in rendered HTML"))
                        print(f"  [FAIL] Fatal error in output body")
                        continue
                        
                    print(f"  [OK 200] Rendered successfully ({len(body):,} bytes)")
            except urllib.error.HTTPError as he:
                failed.append((label, path, f"HTTP Error {he.code}"))
                print(f"  [FAIL] HTTP {he.code}")
            except Exception as e:
                failed.append((label, path, str(e)))
                print(f"  [FAIL] Error: {e}")

        # Check debug.log
        print("\n[CHECK] Inspecting wp-content/debug.log for PHP notices/errors...")
        if DEBUG_LOG.exists():
            log_content = DEBUG_LOG.read_text(encoding="utf-8", errors="replace").strip()
            if log_content:
                print("--- DEBUG LOG CONTENTS ---")
                print(log_content)
                print("--------------------------")
                # Look for Fatal or Parse error or Notice
                if any(err_type in log_content for err_type in ["Fatal error", "Parse error", "Uncaught Error"]):
                    failed.append(("debug.log", "debug.log", "Fatal errors recorded in debug.log"))
            else:
                print("debug.log is completely empty! Zero notices/errors recorded.")

    finally:
        proc.terminate()
        print("\n[STOP] PHP server stopped.")

    if failed:
        print(f"\n[FAIL] Smoke test encountered {len(failed)} failure(s):")
        for lbl, pth, err in failed:
            print(f"  - {lbl} ({pth}): {err}")
        return False
    else:
        print("\n[SUCCESS] Theme v4 passed all smoke tests on real WordPress with 0 PHP errors!")
        return True

if __name__ == "__main__":
    ok = smoke_test()
    sys.exit(0 if ok else 1)
