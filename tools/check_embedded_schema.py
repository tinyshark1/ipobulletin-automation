import json
import re

posts = json.load(open('data/all_wp_posts_cache.json', encoding='utf-8'))
p0 = [p for p in posts if p['id'] == 5450][0]
c = p0['content']['rendered']
scripts = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', c, re.DOTALL)

for i, s in enumerate(scripts, 1):
    d = json.loads(s.strip())
    print(f"=== SCRIPT {i} ===")
    if '@graph' in d:
        for node in d['@graph']:
            t = node.get('@type')
            nid = node.get('@id')
            print(f"  Node type: {t} | id: {nid}")
            if t in ('NewsArticle', 'Article', 'FAQPage', 'BreadcrumbList', 'WebSite', 'Organization'):
                print(f"    Keys: {list(node.keys())}")
                if t == 'NewsArticle':
                    print(f"    headline: {node.get('headline')[:50]}...")
                    print(f"    author: {node.get('author')}")
                    print(f"    publisher: {node.get('publisher')}")
                    print(f"    datePublished: {node.get('datePublished')}")
                    print(f"    dateModified: {node.get('dateModified')}")
                elif t == 'FAQPage':
                    print(f"    FAQ questions: {len(node.get('mainEntity', []))}")
    else:
        print(f"  Single node type: {d.get('@type')}")
