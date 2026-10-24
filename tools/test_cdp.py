import subprocess
import time
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

def main():
    print("[1] Launching local PHP server...")
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    print("[2] Launching Chrome with remote debugging port 9222...")
    chrome_cmd = [
        CHROME_EXE,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--window-size=390,844",
        "--user-data-dir=C:\\temp\\chrome_debug",
        "http://127.0.0.1:8888/"
    ]
    chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)

    try:
        # Get CDP websocket target
        with urllib.request.urlopen("http://127.0.0.1:9222/json") as r:
            targets = json.loads(r.read().decode())
            ws_url = targets[0]["webSocketDebuggerUrl"]
            print("[OK] Connected to Chrome DevTools target:", ws_url)
    except Exception as e:
        print("[ERROR] Could not connect to Chrome debugging:", e)
    finally:
        chrome_proc.terminate()
        php_proc.terminate()

if __name__ == "__main__":
    main()
