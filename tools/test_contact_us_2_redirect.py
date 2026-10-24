import requests
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

print("--- Testing /contact-us-2/ redirect on Local WordPress (http://127.0.0.1:8888) ---")
try:
    r_local = requests.get("http://127.0.0.1:8888/contact-us-2/", allow_redirects=False, timeout=10)
    print("Local status code:", r_local.status_code)
    print("Local Location header:", r_local.headers.get("Location"))
    if r_local.status_code == 301 and "/contact-us/" in r_local.headers.get("Location", ""):
        print("✅ Local 301 redirect /contact-us-2/ -> /contact-us/ verified successfully!")
    else:
        print("❌ Local redirect did not match expected 301 /contact-us/!")
except Exception as e:
    print("Local test error:", e)

print("\n--- Testing /contact-us-2/ on Live WordPress (https://ipobulletin.com) ---")
try:
    r_live = requests.get("https://ipobulletin.com/contact-us-2/", allow_redirects=False, timeout=10)
    print("Live status code:", r_live.status_code)
    print("Live Location header:", r_live.headers.get("Location"))
except Exception as e:
    print("Live test error:", e)
