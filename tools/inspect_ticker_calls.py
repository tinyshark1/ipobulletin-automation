import os

root = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-theme\ipobulletin-v4'
targets = [
    'ipob_get_ticker_feed_items',
    'ipob_render_subscription_hero_section',
    'ipob_render_post_listing_heatmap',
    'ipob_render_hero_kpis',
    'ipob_render_listed_ipos_content',
    'get_listed_ipos',
    'ipob_get_ipo_performance'
]

for r, d, files in os.walk(root):
    for f in files:
        if f.endswith('.php'):
            p = os.path.join(r, f)
            content = open(p, encoding='utf-8').read()
            for fn in targets:
                if fn in content:
                    print(f'{f}: {fn} ({content.count(fn)})')

