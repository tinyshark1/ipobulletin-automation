import urllib.request
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PAGES = [
    ("contact-us", "http://127.0.0.1:8888/contact-us/"),
    ("contact-us-2", "http://127.0.0.1:8888/contact-us-2/"),
    ("about-us", "http://127.0.0.1:8888/about-us/"),
    ("corrections-policy", "http://127.0.0.1:8888/corrections-policy/"),
]

all_passed = True

for slug, url in PAGES:
    print(f"\nChecking {slug} -> {url}...")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
            html = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"  ❌ Error fetching {url}: {e}")
        all_passed = False
        continue

    # 1. No raw shortcode
    has_raw_shortcode = "[ipob_contact_form]" in html
    print(f"  Raw shortcode present: {has_raw_shortcode} (Expected False)")
    if has_raw_shortcode:
        all_passed = False

    # 2. Form rendered
    has_form = 'class="ipob-contact-form"' in html
    print(f"  Contact form rendered: {has_form} (Expected True)")
    if not has_form:
        all_passed = False

    # 3. Honeypot present
    has_honeypot = 'name="ipob_contact_website"' in html
    print(f"  Honeypot present: {has_honeypot} (Expected True)")
    if not has_honeypot:
        all_passed = False

    # 4. Nonce present
    has_nonce = 'name="ipob_contact_nonce"' in html
    print(f"  Nonce present: {has_nonce} (Expected True)")
    if not has_nonce:
        all_passed = False

    # 5. Consent line present
    has_consent = "We use your details only to reply" in html
    print(f"  Consent line present: {has_consent} (Expected True)")
    if not has_consent:
        all_passed = False

    # 6. Mojibake check
    has_mojibake = "â€”" in html
    print(f"  Mojibake â€” present: {has_mojibake} (Expected False)")
    if has_mojibake:
        all_passed = False

if all_passed:
    print("\n✅ ALL 4 PAGES PASSED CONTACT FORM VERIFICATION!")
else:
    print("\n❌ SOME CHECKS FAILED!")
