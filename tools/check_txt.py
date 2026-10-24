import requests

for path in ["robots.txt", "llms.txt", "8b214e03477da894176ae9ff4afc0556.txt", "indexnow.txt"]:
    url = f"https://ipobulletin.com/{path}"
    resp = requests.get(url, timeout=10)
    print(f"{url} -> {resp.status_code} ({len(resp.text)} bytes)")
