import requests

url = "https://ipobulletin.com/8b214e03477da894176ae9ff4afc0556.txt"
try:
    resp = requests.get(url, timeout=10)
    print("Status:", resp.status_code)
    print("Content:", resp.text.strip())
except Exception as e:
    print("Error:", e)
