import json
import re

posts = json.load(open('data/all_wp_posts_cache.json', encoding='utf-8'))
sample_ids = [5851, 5450, 5412, 4890, 4855, 3215, 3012, 2984, 5304, 3105]

for pid in sample_ids:
    p = [x for x in posts if x['id'] == pid][0]
    c = p['content']['rendered'] if isinstance(p['content'], dict) else p['content']
    # Check for FAQ headings or accordions
    faq_match = re.search(r'(faq|frequently asked questions)', c, re.IGNORECASE)
    h2s = re.findall(r'<h[23][^>]*>(.*?)</h[23]>', c, re.IGNORECASE)
    print(f"Post {pid}: Title: {p['title']['rendered'][:45]}... | Link: {p['link']}")
    print(f"  Headings ({len(h2s)}): {[h[:30] for h in h2s[:4]]}")
    print(f"  Has FAQ mention: {bool(faq_match)}")
    if faq_match:
        # show snippet around FAQ
        pos = faq_match.start()
        snippet = c[max(0, pos-50):min(len(c), pos+300)]
        print(f"  FAQ snippet: {snippet[:150]}...")
