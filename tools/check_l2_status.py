import os
import requests
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "")
auth = (WP_USER, WP_PASS)

# 1. Test generate-evergreen dry run
print("Checking L2 WordPress Fallback endpoint...")
try:
    resp = requests.post(f"{WP_URL}/wp-json/ipob-publisher/v1/generate-evergreen?dry_run=1", auth=auth, timeout=15)
    print(f"Status Code: {resp.status_code}")
    print(f"Response: {resp.text[:300]}")
except Exception as e:
    print(f"Error checking endpoint: {e}")

# 2. Check observer status
try:
    resp = requests.get(f"{WP_URL}/wp-json/ipob-publisher/v1/observer", auth=auth, timeout=15)
    print(f"\nObserver Status Code: {resp.status_code}")
    print(f"Observer Response: {resp.text[:300]}")
except Exception as e:
    print(f"Error checking observer: {e}")
