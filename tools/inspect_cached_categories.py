import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cache_file = ROOT / "data" / "all_wp_posts_cache.json"

if cache_file.exists():
    posts = json.loads(cache_file.read_text(encoding="utf-8"))
    print(f"Loaded {len(posts)} posts from cache.")
    cat_counter = Counter()
    sample_links = {}
    for p in posts:
        cats = tuple(p.get("categories", []))
        cat_counter[cats] += 1
        link = p.get("link", "")
        # Extract section from link: e.g. https://ipobulletin.com/market-analysis/...
        parts = link.replace("https://ipobulletin.com/", "").split("/")
        section = parts[0] if len(parts) > 1 else "root"
        sample_links[cats] = section

    print("\nCategory IDs distribution:")
    for cats, count in cat_counter.most_common():
        print(f"  Categories {cats}: {count} posts (URL section: {sample_links.get(cats)})")
