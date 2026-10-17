import re
import urllib.request
import urllib.error
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REDIRECTS_FILE = ROOT / "wp-plugin" / "ipob-hubs" / "includes" / "redirects.php"

def extract_map():
    content = REDIRECTS_FILE.read_text(encoding="utf-8")
    m = re.search(r"const\s+IPOB_HUBS_LEGACY_301_MAP\s*=\s*array\s*\((.*?)\);", content, re.DOTALL)
    if not m:
        raise ValueError("Could not find IPOB_HUBS_LEGACY_301_MAP in redirects.php")
    
    entries = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        em = re.search(r"'([^']+)'\s*=>\s*'([^']+)'", line)
        if em:
            entries[em.group(1)] = em.group(2)
    return entries

def verify_all_targets():
    entries = extract_map()
    print(f"Loaded {len(entries)} redirect entries from redirects.php.")
    
    unique_targets = sorted(set(entries.values()))
    print(f"Testing {len(unique_targets)} unique target endpoints on ipobulletin.com...")
    
    failed = []
    for target in unique_targets:
        url = f"https://ipobulletin.com/{target.strip('/')}/"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                print(f"  [OK 200] /{target}/ -> Final: {resp.url}")
        except urllib.error.HTTPError as e:
            print(f"  [FAILED {e.code}] /{target}/")
            failed.append((target, e.code))
        except Exception as ex:
            print(f"  [FAILED ERROR] /{target}/: {ex}")
            failed.append((target, str(ex)))
            
    if failed:
        print(f"\n[FAIL] {len(failed)} targets did not return 200:")
        for t, err in failed:
            print(f"  - /{t}/: {err}")
        return False
    else:
        print("\n[SUCCESS] All redirect targets returned HTTP 200!")
        return True

if __name__ == "__main__":
    ok = verify_all_targets()
    sys.exit(0 if ok else 1)
