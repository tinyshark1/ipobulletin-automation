import requests

resp = requests.get("https://ipobulletin.com/", headers={"User-Agent": "Mozilla/5.0"})
html = resp.text
idx = html.find("Live IPO GMP Today, Upcoming Mainboard")
if idx != -1:
    print(html[idx-300:idx+400])
else:
    print("Not found")
