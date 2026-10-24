import subprocess
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

server_cmd = [str(PHP_EXE), "-S", "127.0.0.1:8888", "-t", str(WP_DIR), str(WP_DIR / "router.php")]
proc = subprocess.Popen(server_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=str(WP_DIR))
time.sleep(2)

class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = urllib.request.build_opener(NoRedirectHandler)

urls = [
    "http://127.0.0.1:8888/upcoming-ipos/",
    "http://127.0.0.1:8888/?p=9",
    "http://127.0.0.1:8888/?author=2"
]

for url in urls:
    try:
        resp = opener.open(url)
        print(f"{url} -> HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        print(f"{url} -> HTTP {e.code}, Location: {e.headers.get('Location')}")

proc.terminate()
