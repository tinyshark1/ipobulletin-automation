import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_PASS = os.getenv("WORDPRESS_APP_PASSWORD", "").replace(" ", "")
auth = (WP_USER, WP_PASS)

def main():
    print(f"Connecting to {WP_URL} as {WP_USER}...")
    
    # Check current widget
    get_res = requests.get(f"{WP_URL}/wp-json/wp/v2/widgets/custom_html-4", auth=auth)
    if get_res.status_code == 200:
        w = get_res.json()
        print(f"Found widget: {w.get('id')} in sidebar {w.get('sidebar')}")
        
        # Delete the widget
        del_res = requests.delete(f"{WP_URL}/wp-json/wp/v2/widgets/custom_html-4?force=true", auth=auth)
        print(f"Delete response status: {del_res.status_code}")
        try:
            print("Delete response body:", del_res.json())
        except Exception:
            print("Delete response text:", del_res.text[:200])
            
        # Verify deletion
        verify_res = requests.get(f"{WP_URL}/wp-json/wp/v2/widgets/custom_html-4", auth=auth)
        if verify_res.status_code == 404:
            print("[SUCCESS] Widget custom_html-4 has been completely deleted!")
        else:
            print(f"[NOTE] Widget status after delete: {verify_res.status_code}")
    elif get_res.status_code == 404:
        print("[ALREADY DELETED] Widget custom_html-4 not found (404).")
    else:
        print(f"Error checking widget: {get_res.status_code} - {get_res.text[:200]}")

if __name__ == "__main__":
    main()
