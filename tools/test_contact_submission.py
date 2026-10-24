import urllib.request
import urllib.parse
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:8888"

# 1. Fetch contact page to extract nonce
req = urllib.request.Request(f"{BASE_URL}/contact-us/", headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req).read().decode("utf-8")

nonce_match = re.search(r'name="ipob_contact_nonce"\s+value="([^"]+)"', html)
if not nonce_match:
    print("❌ Could not extract nonce from page!")
    sys.exit(1)

nonce = nonce_match.group(1)
print(f"✅ Extracted contact nonce: {nonce}")

class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = urllib.request.build_opener(NoRedirectHandler)

def submit(name, email, msg, honeypot=""):
    data = {
        "action": "ipob_contact_submit",
        "ipob_contact_nonce": nonce,
        "ipob_contact_website": honeypot,
        "ipob_contact_name": name,
        "ipob_contact_email": email,
        "ipob_contact_message": msg,
    }
    r = urllib.request.Request(
        f"{BASE_URL}/wp-admin/admin-post.php",
        data=urllib.parse.urlencode(data).encode("utf-8"),
        headers={
            "User-Agent": "Mozilla/5.0",
            "Referer": f"{BASE_URL}/contact-us/",
            "Content-Type": "application/x-www-form-urlencoded",
        }
    )
    try:
        resp = opener.open(r)
        return resp.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.headers.get("Location")

# We already had 1 submission above. Let's do 4 more to hit 5, then 6th should rate limit.
for i in range(2, 6):
    loc = submit(f"Test Reader {i}", f"reader{i}@test.local", f"Test message {i}")
    print(f"Submission {i} redirect: {loc}")

# 6th submission should be rate limited!
loc6 = submit("Test Reader 6", "reader6@test.local", "Test message 6")
print(f"Submission 6 redirect (rate limit test): {loc6}")
if loc6 and "contact=rate_limit" in loc6:
    print("✅ Verified 5/hour rate limit triggered (contact=rate_limit)!")
    # Check page alert
    alert_req = urllib.request.Request(loc6, headers={"User-Agent": "Mozilla/5.0"})
    alert_html = urllib.request.urlopen(alert_req).read().decode("utf-8")
    if "Too many messages sent" in alert_html:
        print("✅ Verified rate limit alert message rendered properly!")
    else:
        print("❌ Rate limit alert message not found on page!")
else:
    print(f"❌ Rate limit not triggered as expected! (Location: {loc6})")
