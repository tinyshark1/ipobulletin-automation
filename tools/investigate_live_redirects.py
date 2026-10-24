import urllib.request
import urllib.error
import http.client
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def check_live_url(url):
    print(f"\n--- Checking Live: {url} ---")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = opener.open(req, timeout=12)
        print(f"Status: {resp.status}")
        for k, v in resp.headers.items():
            if k.lower() in ["location", "server", "x-redirect-by", "content-type", "x-litespeed-cache"]:
                print(f"  {k}: {v}")
    except urllib.error.HTTPError as e:
        print(f"Status: {e.code}")
        for k, v in e.headers.items():
            if k.lower() in ["location", "server", "x-redirect-by", "content-type", "x-litespeed-cache"]:
                print(f"  {k}: {v}")
    except Exception as ex:
        print(f"Error: {ex}")

def search_repo_for_redirects():
    print("\n--- Searching Codebase for Author & GMP Redirects ---")
    patterns = [
        r'author',
        r'about-us',
        r'gmp-update',
        r'template_redirect',
        r'wp_redirect',
    ]
    # Check plugins and themes
    search_dirs = [
        ROOT / "wp-plugin",
        ROOT / "wp-theme",
    ]
    for d in search_dirs:
        for p in d.rglob("*.php"):
            text = p.read_text(encoding="utf-8", errors="replace")
            if "author" in text and ("about-us" in text or "wp_redirect" in text):
                print(f"Found in {p.relative_to(ROOT)}:")
                for i, line in enumerate(text.splitlines(), 1):
                    if "author" in line.lower() and ("about-us" in line.lower() or "redirect" in line.lower()):
                        print(f"  Line {i}: {line.strip()}")

            if "gmp-update" in text:
                print(f"Found 'gmp-update' in {p.relative_to(ROOT)}:")
                for i, line in enumerate(text.splitlines(), 1):
                    if "gmp-update" in line.lower():
                        print(f"  Line {i}: {line.strip()}")

if __name__ == "__main__":
    check_live_url("https://ipobulletin.com/author/raj-verma/")
    check_live_url("https://ipobulletin.com/gmp-update/")
    check_live_url("https://ipobulletin.com/gmp-updates/")
    search_repo_for_redirects()
