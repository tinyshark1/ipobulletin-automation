import json
import re
import sys
from datetime import datetime

def strip_tags(html):
    if not html:
        return ""
    return ' '.join(re.sub(r'<[^>]+>', ' ', html).split())

def extract_visible_faqs(content):
    if not content or not isinstance(content, str):
        return []
    faqs = []
    # 1. details/summary
    for m in re.finditer(r'<details[^>]*>\s*<summary[^>]*>(.*?)</summary>\s*(.*?)\s*</details>', content, re.DOTALL | re.IGNORECASE):
        q = strip_tags(m.group(1))
        a = strip_tags(m.group(2))
        if len(q) > 5 and len(a) > 15:
            faqs.append({'question': q, 'answer': a})
    # 2. H2/H3 FAQ section
    if not faqs:
        sec = re.search(r'<h[23][^>]*>[^<]*(?:Frequently Asked Questions|FAQ)[^<]*</h[23]>(.*?)(?=<h[12]|$|</article|</main)', content, re.DOTALL | re.IGNORECASE)
        if sec:
            faq_block = sec.group(1)
            for it in re.finditer(r'<h[34][^>]*>(.*?)</h[34]>\s*<p[^>]*>(.*?)</p>', faq_block, re.DOTALL | re.IGNORECASE):
                q = strip_tags(it.group(1))
                a = strip_tags(it.group(2))
                if len(q) > 8 and len(a) > 20:
                    faqs.append({'question': q, 'answer': a})
    # 3. .faq-item blocks
    if not faqs:
        for d in re.finditer(r'<div[^>]*class=["\'][^"\']*faq-item[^"\']*["\'][^>]*>.*?<h[34][^>]*>(.*?)</h[34]>.*?<p[^>]*>(.*?)</p>.*?</div>', content, re.DOTALL | re.IGNORECASE):
            q = strip_tags(d.group(1))
            a = strip_tags(d.group(2))
            if len(q) > 8 and len(a) > 20:
                faqs.append({'question': q, 'answer': a})
    return faqs if len(faqs) >= 2 else []

def build_schema_for_post(post):
    pid = post['id']
    link = post['link']
    title = post['title']['rendered'] if isinstance(post['title'], dict) else str(post['title'])
    content = post['content']['rendered'] if isinstance(post['content'], dict) else str(post['content'])
    date_str = post.get('date', '2026-10-18T00:00:00')

    # Category determination
    is_guide = '/ipo-guides/' in link
    article_type = 'Article' if is_guide else 'NewsArticle'

    # Description
    clean_desc = strip_tags(content)[:160] + '...'

    # Breadcrumbs
    crumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': 'https://ipobulletin.com/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'IPO Guides' if is_guide else 'IPO News & Analysis', 'item': 'https://ipobulletin.com/ipo-guides/' if is_guide else 'https://ipobulletin.com/ipo-news-analysis/'},
        {'@type': 'ListItem', 'position': 3, 'name': title, 'item': link}
    ]

    graph = [
        {
            '@type': ['NewsMediaOrganization', 'Organization'],
            '@id': 'https://ipobulletin.com/#organization',
            'name': 'IPO Bulletin',
            'url': 'https://ipobulletin.com/',
            'logo': {
                '@type': 'ImageObject',
                '@id': 'https://ipobulletin.com/#logo',
                'url': 'https://ipobulletin.com/wp-content/themes/ipobulletin-v4/assets/logo-icon.png'
            }
        },
        {
            '@type': 'WebSite',
            '@id': 'https://ipobulletin.com/#website',
            'name': 'IPO Bulletin',
            'url': 'https://ipobulletin.com/',
            'publisher': {'@id': 'https://ipobulletin.com/#organization'}
        },
        {
            '@type': 'WebPage',
            '@id': f"{link}#webpage",
            'url': link,
            'name': title,
            'description': clean_desc,
            'inLanguage': 'en-IN',
            'isPartOf': {'@id': 'https://ipobulletin.com/#website'},
            'breadcrumb': {'@id': f"{link}#breadcrumb"},
            'datePublished': date_str,
            'dateModified': date_str
        },
        {
            '@type': 'BreadcrumbList',
            '@id': f"{link}#breadcrumb",
            'itemListElement': crumbs
        },
        {
            '@type': article_type,
            '@id': f"{link}#article",
            'isPartOf': {'@id': f"{link}#webpage"},
            'headline': title,
            'description': clean_desc,
            'mainEntityOfPage': link,
            'datePublished': date_str,
            'dateModified': date_str,
            'inLanguage': 'en-IN',
            'publisher': {'@id': 'https://ipobulletin.com/#organization'},
            'author': {
                '@type': 'Person',
                'name': 'Rajesh Verma',
                'jobTitle': 'Lead Financial Researcher & Editor',
                'url': 'https://ipobulletin.com/about-us/'
            },
            'image': {
                '@type': 'ImageObject',
                'url': 'https://ipobulletin.com/wp-content/themes/ipobulletin-v4/assets/logo-icon.png'
            }
        }
    ]

    visible_faqs = extract_visible_faqs(content)
    if visible_faqs:
        faq_items = [
            {'@type': 'Question', 'name': f['question'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['answer']}}
            for f in visible_faqs
        ]
        graph.append({
            '@type': 'FAQPage',
            '@id': f"{link}#faq",
            'mainEntity': faq_items
        })

    payload = {
        '@context': 'https://schema.org',
        '@graph': graph
    }
    return payload, visible_faqs

def validate_schema(payload, visible_faqs, post):
    errors = []
    if payload.get('@context') != 'https://schema.org':
        errors.append("Missing or invalid @context")

    graph = payload.get('@graph', [])
    types = [n.get('@type') for n in graph]

    # Verify Organization
    org_nodes = [n for n in graph if 'Organization' in (n.get('@type') if isinstance(n.get('@type'), list) else [n.get('@type')])]
    if len(org_nodes) != 1:
        errors.append(f"Expected 1 Organization node, found {len(org_nodes)}")
    elif org_nodes[0].get('name') != 'IPO Bulletin':
        errors.append("Invalid organization name")

    # Verify WebSite
    ws_nodes = [n for n in graph if n.get('@type') == 'WebSite']
    if len(ws_nodes) != 1:
        errors.append(f"Expected 1 WebSite node, found {len(ws_nodes)}")

    # Verify Article or NewsArticle
    art_nodes = [n for n in graph if n.get('@type') in ('Article', 'NewsArticle')]
    if len(art_nodes) != 1:
        errors.append(f"Expected 1 Article/NewsArticle node, found {len(art_nodes)}")
    else:
        art = art_nodes[0]
        for field in ('headline', 'description', 'datePublished', 'dateModified', 'publisher', 'author', 'mainEntityOfPage'):
            if not art.get(field):
                errors.append(f"Article missing required field: {field}")

    # Verify BreadcrumbList
    bc_nodes = [n for n in graph if n.get('@type') == 'BreadcrumbList']
    if len(bc_nodes) != 1:
        errors.append(f"Expected 1 BreadcrumbList node, found {len(bc_nodes)}")
    else:
        items = bc_nodes[0].get('itemListElement', [])
        if len(items) != 3:
            errors.append(f"Expected 3 breadcrumb items, found {len(items)}")

    # Verify FAQPage (Strict condition)
    faq_nodes = [n for n in graph if n.get('@type') == 'FAQPage']
    if len(visible_faqs) >= 2:
        if len(faq_nodes) != 1:
            errors.append("Visible FAQs present but FAQPage schema missing")
        else:
            q_count = len(faq_nodes[0].get('mainEntity', []))
            if q_count != len(visible_faqs):
                errors.append(f"FAQPage question count {q_count} != visible questions {len(visible_faqs)}")
    else:
        if len(faq_nodes) > 0:
            errors.append("FAQPage schema emitted without visible FAQs in content!")

    return errors

def main():
    print("Loading posts cache...")
    posts = json.load(open('data/all_wp_posts_cache.json', encoding='utf-8'))
    indices = [0, 10, 25, 50, 100, 200, 350, 500, 800, 1100]
    sample_posts = [posts[i] for i in indices]

    print(f"Validating Schema JSON-LD on {len(sample_posts)} sample posts across diverse categories...\n")
    results = []
    all_passed = True

    for idx, p in enumerate(sample_posts, 1):
        payload, visible_faqs = build_schema_for_post(p)
        errors = validate_schema(payload, visible_faqs, p)

        # JSON serialization validation
        json_str = json.dumps(payload, indent=2, ensure_ascii=False)
        assert json.loads(json_str) == payload

        status = "PASS" if not errors else "FAIL"
        if errors:
            all_passed = False

        types_in_graph = [n.get('@type') for n in payload['@graph']]
        art_type = [t for t in types_in_graph if t in ('Article', 'NewsArticle')][0]
        has_faq = 'FAQPage' in types_in_graph

        res = {
            'sample_num': idx,
            'id': p['id'],
            'url': p['link'],
            'title': p['title']['rendered'][:40] + '...',
            'article_type': art_type,
            'has_visible_faqs': len(visible_faqs) >= 2,
            'faq_count': len(visible_faqs),
            'status': status,
            'errors': errors
        }
        results.append(res)
        print(f"Sample {idx:2d} [ID {p['id']:4d}] | {status} | Type: {art_type:11s} | FAQs: {len(visible_faqs)} | {p['link']}")
        if errors:
            for err in errors:
                print(f"   ERROR: {err}")

    # Output detailed validation json
    with open('data/schema_validation_10_samples.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)

    print(f"\nAll 10 samples passed: {all_passed}")
    if not all_passed:
        sys.exit(1)

if __name__ == '__main__':
    main()
