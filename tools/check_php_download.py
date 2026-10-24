import urllib.request

urls = [
    "https://windows.php.net/downloads/releases/php-8.3.13-nts-Win32-vs16-x64.zip",
    "https://windows.php.net/downloads/releases/php-8.2.24-nts-Win32-vs16-x64.zip",
    "https://windows.php.net/downloads/releases/archives/php-8.2.20-nts-Win32-vs16-x64.zip"
]

for url in urls:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            print(f"AVAILABLE: {url} (Content-Length: {resp.headers.get('Content-Length')})")
            break
    except Exception as e:
        print(f"FAILED {url}: {e}")
