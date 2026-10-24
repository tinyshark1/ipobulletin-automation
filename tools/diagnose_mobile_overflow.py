import subprocess
import time
import tempfile
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"
ROUTER = WP_DIR / "router.php"

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if not Path(CHROME_EXE).exists():
    CHROME_EXE = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

def main():
    print("[START] Diagnosing mobile overflow on living article page...")
    server_cmd = [str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)]
    proc = subprocess.Popen(server_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(2)

    url = "http://127.0.0.1:8888/tonbo-imaging-ipo-day-2-subscription-live/"

    # JavaScript snippet to find overflowing elements
    js = """
    (() => {
        const docWidth = document.documentElement.offsetWidth;
        const bodyWidth = document.body.offsetWidth;
        const scrollWidth = document.documentElement.scrollWidth;
        const overflows = [];
        document.querySelectorAll('*').forEach(el => {
            const rect = el.getBoundingClientRect();
            if (rect.right > 390.5 || el.scrollWidth > 390.5) {
                overflows.push({
                    tag: el.tagName,
                    id: el.id,
                    className: (el.className || '').toString().slice(0, 50),
                    right: rect.right,
                    width: rect.width,
                    scrollWidth: el.scrollWidth
                });
            }
        });
        return JSON.stringify({ docWidth, bodyWidth, scrollWidth, overflows: overflows.slice(0, 15) });
    })()
    """

    try:
        with tempfile.TemporaryDirectory() as td:
            cmd = [
                CHROME_EXE,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
                "--window-size=390,844",
                f"--user-data-dir={td}",
                url,
                "--dump-dom"
            ]
            # Instead of dump-dom, let's use Chrome DevTools Protocol or CDP script if available
    finally:
        proc.terminate()

if __name__ == "__main__":
    main()
