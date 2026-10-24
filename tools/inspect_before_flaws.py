import json

for pid in [5766, 5813, 5826]:
    with open(f"scratch/before_posts/post_{pid}.json", encoding="utf-8") as f:
        data = json.load(f)
    print(f"=== POST {pid}: {data['title']['rendered']} ===")
    print(f"Excerpt: {data.get('excerpt', {}).get('rendered', '')[:160]}")
    content = data.get('content', {}).get('rendered', '')
    print(f"Content Length: {len(content)} chars")
    # Check for specific flaws mentioned by Claude
    for check in ['Lot Economics', 'Issue & Valuation', 'Q3', 'HCLTech', 'returning confidence']:
        if check.lower() in content.lower():
            print(f"   [FOUND FLAW] '{check}' present in content!")
    print()
