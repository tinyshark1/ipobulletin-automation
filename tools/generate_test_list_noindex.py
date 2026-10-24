import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
manifest = json.load(open(ROOT / 'data' / 'step_a_manifest.json', encoding='utf-8'))
records = manifest['noindex_records'][:10]

lines = [
    '# 10-URL Noindex Verification Test List',
    '',
    'Check these 10 representative URLs after Raj uploads `ipob-hubs 1.3.9`:',
    ''
]
for i, r in enumerate(records, 1):
    pid = r['post_id']
    url = r['url']
    slug = url.strip('/').split('/')[-1]
    title = slug.replace('-', ' ').title()
    lines.append(f"{i}. Post #{pid}: [{title}]({url})")

lines.extend([
    '',
    '### Expected Signals on Each Post (Live Verification):',
    '- **HTTP Status**: `200 OK` (article remains readable, zero broken links)',
    '- **HTML Meta Tag**: `<meta name="robots" content="noindex, follow" />`',
    '- **HTTP Response Header**: `X-Robots-Tag: noindex, follow`',
    '- **XML Sitemap**: Excluded from `post-sitemap.xml`',
    '',
    '### Undo Test:',
    '- Click "Clear All Noindex Rules" in WP Admin (**Tools > IPOB Noindex**) or call `DELETE /wp-json/ipob/v1/post-noindex`.',
    '- All 10 posts immediately revert to default `index,follow`.'
])

out_p = ROOT / 'for-review' / 'TEST_LIST_NOINDEX_10.md'
out_p.write_text('\n'.join(lines), encoding='utf-8')
print('Successfully wrote', out_p)
