import json
import sys
from pathlib import Path
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import bs4

for pid in [5766, 5813, 5826]:
    fpath = Path(f"scratch/before_posts/post_{pid}.json")
    data = json.loads(fpath.read_text(encoding="utf-8"))
    soup = bs4.BeautifulSoup(data['content']['rendered'], "html.parser")
    # strip styles
    for s in soup(["style", "script"]):
        s.decompose()
    text = soup.get_text()
    print(f"\n==================== POST {pid} TEXT ====================")
    print(f"Title: {data['title']['rendered']}")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:20]:
        print(f"  {line[:120]}")
