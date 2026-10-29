import json
import re

with open('n33/sample_live_post.json', 'r', encoding='utf-8') as f:
    p = json.load(f)

c = p.get('content', {}).get('rendered', '')
links = re.findall(r'<a[^>]*class=["\'][^"\']*ipob-term[^"\']*["\'][^>]*>.*?</a>', c, re.DOTALL)
print('Total ipob-term links in rendered content:', len(links))
for l in links[:10]:
    print(' ', l)

all_links = re.findall(r'<a[^>]*href=["\'][^"\']*["\'][^>]*>.*?</a>', c, re.DOTALL)
print('Total all links in rendered content:', len(all_links))
glossary_links = [l for l in all_links if '/glossary/' in l]
print('Total glossary links in rendered content:', len(glossary_links))
for l in glossary_links[:10]:
    print('  GLOSSARY LINK:', l)
