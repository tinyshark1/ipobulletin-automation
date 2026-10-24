"""
Test that all hard-coded header and footer links in Theme 4.0 return HTTP 200 on the live site.
"""

import urllib.request
import urllib.error
import ssl
import sys

HEADER_LINKS = [
    "/",
    "/upcoming-ipos/",
    "/open-ipos/",
    "/listed-ipos/",
    "/ipo-calendar/",
    "/gmp-updates/",
    "/check-allotment/",
    "/category/subscription-update/",
    "/category/ipo-guides/",
    "/category/ipo-news-analysis/",
]

FOOTER_LINKS = [
    "/about-us/",
    "/contact-us/",
    "/privacy-policy/",
    "/terms-and-conditions/",
    "/disclaimer/",
    "/author/raj-verma/",
]

# Note: /editorial-policy/ and /comment-policy/ are hidden via get_page_by_path until Raj creates them.
# What about corrections? Let's check both /corrections/ and /corrections-policy/
OPTIONAL_LINKS = [
    "/corrections-policy/",
    "/editorial-policy/",
    "/comment-policy/",
]

def check_url(path):
    url = f"https://ipobulletin.com{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
            code = resp.getcode()
            final_url = resp.geturl()
            return code, final_url, None
    except urllib.error.HTTPError as e:
        return e.code, e.url, str(e)
    except Exception as e:
        return None, url, str(e)

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("=== TESTING HEADER LINKS ON LIVE SITE ===")
    header_failed = False
    for path in HEADER_LINKS:
        code, final_url, err = check_url(path)
        status = "PASS" if code == 200 else "FAIL"
        if status == "FAIL":
            header_failed = True
        print(f"[{status}] {path} -> {code} ({final_url})")

    print("\n=== TESTING FOOTER MANDATORY LINKS ON LIVE SITE ===")
    footer_failed = False
    for path in FOOTER_LINKS:
        code, final_url, err = check_url(path)
        status = "PASS" if code == 200 else "FAIL"
        if status == "FAIL":
            footer_failed = True
        print(f"[{status}] {path} -> {code} ({final_url})")

    print("\n=== TESTING OPTIONAL / DRAFT LINKS ON LIVE SITE ===")
    for path in OPTIONAL_LINKS:
        code, final_url, err = check_url(path)
        print(f"[INFO] {path} -> {code} ({final_url})")

    if header_failed or footer_failed:
        print("\n[ERROR] One or more mandatory navigation links failed!")
        sys.exit(1)
    else:
        print("\n[SUCCESS] All live navigation links returned HTTP 200!")

if __name__ == "__main__":
    main()
