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
    php_proc = subprocess.Popen([str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(ROUTER)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(WP_DIR))
    time.sleep(1.5)

    test_html = WP_DIR / "test_debug.html"
    # Fetch home page HTML
    with urllib.request.urlopen("http://127.0.0.1:8888/") as resp:
        html = resp.read().decode("utf-8")

    # Inject inspection script right before </body>
    inspect_script = """
    <script>
    window.addEventListener('load', () => {
        const report = {
            windowInner: window.innerWidth,
            windowOuter: window.outerWidth,
            docScrollWidth: document.documentElement.scrollWidth,
            docClientWidth: document.documentElement.clientWidth,
            bodyScrollWidth: document.body.scrollWidth,
            bodyClientWidth: document.body.clientWidth,
            badElements: []
        };
        document.querySelectorAll('*').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.right > window.innerWidth || el.scrollWidth > window.innerWidth) {
                let tag = el.tagName.toLowerCase();
                if (el.id) tag += '#' + el.id;
                if (el.className) tag += '.' + String(el.className).trim().split(/\\s+/).slice(0, 2).join('.');
                report.badElements.push({
                    tag,
                    left: Math.round(r.left),
                    right: Math.round(r.right),
                    width: Math.round(r.width),
                    scrollWidth: el.scrollWidth
                });
            }
        });
        const out = document.createElement('pre');
        out.id = 'debug-report';
        out.textContent = JSON.stringify(report, null, 2);
        document.body.appendChild(out);
    });
    </script>
    """
    test_html.write_text(html.replace("</body>", inspect_script + "</body>"), encoding="utf-8")

    cmd = [
        CHROME_EXE,
        "--headless=new",
        "--disable-gpu",
        "--window-size=390,844",
        "--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        "--dump-dom",
        "http://127.0.0.1:8888/test_debug.html"
    ]
    res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=str(WP_DIR))
    test_html.unlink(missing_ok=True)
    php_proc.terminate()

    if '<pre id="debug-report">' in res.stdout:
        report_text = res.stdout.split('<pre id="debug-report">')[1].split('</pre>')[0]
        print("=== REPORT ===")
        print(report_text)
    else:
        print("[ERROR] No report found in stdout")

if __name__ == "__main__":
    main()
