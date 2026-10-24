import json
from pathlib import Path

for pid in [5766, 5813, 5826]:
    fpath = Path(f"scratch/before_posts/post_{pid}.json")
    data = json.loads(fpath.read_text(encoding="utf-8"))
    print(f"\n==================== POST {pid} ====================")
    print(f"Title: {data['title']['rendered']}")
    print(f"Date: {data.get('date')}")
    print(f"Link: {data.get('link')}")
    # print first 500 chars of content
    print("Content Preview:")
    print(data['content']['rendered'][:600])
