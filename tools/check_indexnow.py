import requests

keys = [
    "8b214e03477da894176ae9ff4afc0556.txt",
    "49e59f81d119426f8d16788db3d14217.txt" # testing common pattern if exists
]

for k in keys:
    url = f"https://ipobulletin.com/{k}"
    try:
        resp = requests.get(url, timeout=10)
        print(f"URL: {url} -> Status: {resp.status_code}")
        if resp.status_code == 200:
            print(f"  Content: {resp.text.strip()}")
    except Exception as e:
        print(f"URL: {url} -> Error: {e}")
