import requests

resp = requests.get("https://ipobulletin.com/", headers={"User-Agent": "Mozilla/5.0"})
html = resp.text

pos = 0
while True:
    idx = html.find("Live IPO GMP Today, Upcoming Mainboard", pos)
    if idx == -1:
        break
    print(f"\n--- Match at index {idx} ---")
    print(html[idx-100:idx+250])
    pos = idx + 1
