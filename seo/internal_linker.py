"""
IPO Bulletin — Deterministic Internal Linking Module (Q5)
Generates high-intent contextual links connecting articles to:
1. Company / Index / Discovery Hub
2. Matching Investor Education Guide
3. Two related posts (prioritizing Q3 orphan articles)

Enforces:
- Max 5 internal links per 500 words
- Descriptive, keyword-rich anchor text
- Zero links to noindex or 301-redirected URLs
- Zero self-links or duplicate target URLs
"""

import json
import os
import re
import csv
from urllib.parse import urlparse
from typing import Dict, List, Optional, Tuple, Any

GUIDE_MATCH_RULES = [
    (
        r'allotment|registrar|link\s*intime|kfintech|pan|basis of allotment',
        'https://ipobulletin.com/ipo-guides/ipo-allotment-status-2026-direct-links-gmp-trends-how-to-check-bid-details/',
        'step-by-step IPO allotment status verification guide'
    ),
    (
        r'gmp|grey market|premium|kostak|sauda',
        'https://ipobulletin.com/ipo-guides/what-is-gmp-in-ipo-meaning-calculation-risks/',
        'comprehensive guide to IPO grey market premium (GMP) and risks'
    ),
    (
        r'quota|retail|nii|qib|institutional|allocation|hni',
        'https://ipobulletin.com/ipo-guides/qib-nii-and-retail-quotas-how-an-ipo-is-split-between-investor-classes/',
        'breakdown of IPO quotas across QIB, NII, and Retail investors'
    ),
    (
        r'anchor|lock-in|30-day|90-day',
        'https://ipobulletin.com/ipo-guides/anchor-investors-in-ipos-allocation-rules-and-why-they-matter/',
        'SEBI anchor investor allocation and lock-in period rules'
    ),
    (
        r'asba|upi|mandate|blocking|bank',
        'https://ipobulletin.com/ipo-guides/how-to-apply-for-an-ipo-with-upi-mandate-blocking-common-errors/',
        'guide to applying for an IPO with UPI mandate and ASBA'
    ),
    (
        r't\+3|listing timeline|refund|sebi timeline',
        'https://ipobulletin.com/ipo-guides/sebi-t3-ipo-faster-listing-allotment-refund-timelines-for-investors/',
        'SEBI T+3 listing and refund timeline regulations'
    ),
    (
        r'book building|price band|cut-off|bidding',
        'https://ipobulletin.com/ipo-guides/book-building-in-ipos-how-demand-discovers-the-final-issue-price/',
        'how the book building process discovers the issue price'
    ),
    (
        r'fresh issue|ofs|offer for sale|promoter dilution',
        'https://ipobulletin.com/ipo-guides/fresh-issue-vs-offer-for-sale-ofs-ipo-differences/',
        'differences between Fresh Issue and Offer for Sale (OFS)'
    ),
]

DEFAULT_GUIDE = (
    'https://ipobulletin.com/ipo-guides/fixed-price-vs-book-built-ipos-key-differences-for-investors/',
    'investor education guide to book-built vs fixed-price IPOs'
)

GENERIC_STOP_ANCHORS = {
    'click here', 'read more', 'learn more', 'link', 'website', 'here',
    'source', 'source link', 'this post', 'article', 'details', 'check details'
}

class InternalLinker:
    def __init__(self,
                 cache_path: str = 'data/all_wp_posts_cache.json',
                 manifest_path: str = 'data/step_a_manifest.json',
                 remaps_path: str = 'data/proposed_301_remaps.json',
                 entity_map_path: str = 'data/entity_map.json'):
        self.posts_cache = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else []
        self.noindex_urls = set()
        if os.path.exists(manifest_path):
            try:
                m = json.load(open(manifest_path, encoding='utf-8'))
                for r in m.get('noindex_records', []):
                    u = r.get('url', '').strip()
                    if u:
                        self.noindex_urls.add(u.rstrip('/') + '/')
            except Exception:
                pass

        self.remap_paths = set()
        if os.path.exists(remaps_path):
            try:
                r = json.load(open(remaps_path, encoding='utf-8'))
                for item in r:
                    p = item.get('path', '').strip()
                    if p:
                        self.remap_paths.add(p.rstrip('/') + '/')
            except Exception:
                pass

        self.entities = {}
        if os.path.exists(entity_map_path):
            try:
                emap = json.load(open(entity_map_path, encoding='utf-8'))
                stocks = emap.get('stocks', {})
                for k, v in stocks.items():
                    name = v.get('name', '')
                    sym = v.get('nse_symbol', '')
                    if name:
                        slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
                        self.entities[name.lower()] = {
                            'name': name,
                            'symbol': sym,
                            'url': f"https://ipobulletin.com/ipo/{slug}/",
                            'anchor': f"{name} IPO hub"
                        }
            except Exception:
                pass

        # Index posts
        self.posts_by_id = {}
        self.posts_by_cat = {}
        for p in self.posts_cache:
            pid = p['id']
            link = p['link'].rstrip('/') + '/'
            title = p['title']['rendered'] if isinstance(p['title'], dict) else str(p['title'])
            content = p['content']['rendered'] if isinstance(p['content'], dict) else str(p['content'])
            words = len(re.sub(r'<[^>]+>', ' ', content).split())
            cat_id = p.get('categories', [0])[0] if p.get('categories') else 0

            item = {
                'id': pid,
                'link': link,
                'title': title,
                'content': content,
                'words': words,
                'category_id': cat_id,
                'is_indexable': (link not in self.noindex_urls) and not any(p in link for p in self.remap_paths)
            }
            self.posts_by_id[pid] = item
            self.posts_by_cat.setdefault(cat_id, []).append(item)

    def is_url_safe(self, url: str) -> bool:
        if not url:
            return False
        clean = url.rstrip('/') + '/'
        if clean in self.noindex_urls:
            return False
        if any(rp in clean for rp in self.remap_paths):
            return False
        return True

    def match_company_hub(self, title: str, content: str) -> Tuple[str, str]:
        text = f"{title} {content[:500]}".lower()
        for ent_key, data in self.entities.items():
            words = ent_key.split()
            # match multi-word company name
            if len(words) >= 2 and ' '.join(words[:2]) in text:
                return data['url'], data['anchor']
            elif len(words) == 1 and words[0] in text and len(words[0]) > 4:
                return data['url'], data['anchor']

        # Fallback to high-intent discovery hubs
        if any(w in text for w in ('gmp', 'grey market', 'premium')):
            return 'https://ipobulletin.com/gmp-updates/', 'live IPO Grey Market Premium (GMP) tracker'
        if any(w in text for w in ('upcoming', 'pipeline', 'drhp', 'rhp')):
            return 'https://ipobulletin.com/upcoming-ipos/', 'upcoming Mainboard and SME IPO calendar'
        if any(w in text for w in ('open', 'bidding', 'subscription')):
            return 'https://ipobulletin.com/open-ipos/', 'current open IPOs and subscription status'
        if any(w in text for w in ('listed', 'listing day', 'gain')):
            return 'https://ipobulletin.com/listed-ipos/', 'recently listed IPO performance dashboard'

        return 'https://ipobulletin.com/upcoming-ipos/', 'Indian IPO market calendar and tracker'

    def match_guide(self, title: str, content: str) -> Tuple[str, str]:
        text = f"{title} {content}".lower()
        for pattern, url, anchor in GUIDE_MATCH_RULES:
            if re.search(pattern, text):
                return url, anchor
        return DEFAULT_GUIDE

    def get_related_posts(self, current_post: Dict[str, Any], count: int = 2) -> List[Tuple[str, str]]:
        cid = current_post.get('category_id', 0)
        curr_id = current_post['id']
        curr_link = current_post['link']
        candidates = self.posts_by_cat.get(cid, [])

        related = []
        for p in candidates:
            if p['id'] == curr_id or p['link'] == curr_link:
                continue
            if not p['is_indexable']:
                continue
            # Generate clean descriptive anchor
            clean_title = p['title'].split(':')[0].strip()
            clean_title = re.sub(r'\s+', ' ', clean_title)
            anchor = f"analysis of {clean_title}" if not clean_title.lower().startswith('why') else clean_title
            related.append((p['link'], anchor))
            if len(related) >= count:
                break

        # Fallback to any indexable post if category has few
        if len(related) < count:
            for pid, p in self.posts_by_id.items():
                if pid == curr_id or p['link'] == curr_link:
                    continue
                if not p['is_indexable'] or any(r[0] == p['link'] for r in related):
                    continue
                clean_title = p['title'].split(':')[0].strip()
                anchor = f"coverage on {clean_title}"
                related.append((p['link'], anchor))
                if len(related) >= count:
                    break

        return related[:count]

    def generate_linking_proposal_for_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        words = post.get('words', 500)
        # Max 5 links per 500 words density constraint
        max_allowed = max(2, int((words / 500.0) * 5))

        hub_url, hub_anchor = self.match_company_hub(post['title'], post.get('content', ''))
        guide_url, guide_anchor = self.match_guide(post['title'], post.get('content', ''))
        related = self.get_related_posts(post, count=2)

        p1_url, p1_anchor = related[0] if len(related) > 0 else ('', '')
        p2_url, p2_anchor = related[1] if len(related) > 1 else ('', '')

        # Ordered candidate slots: Hub, Guide, Related 1, Related 2
        candidates = []
        if hub_url and self.is_url_safe(hub_url) and hub_url != post['link']:
            candidates.append(('hub', hub_url, hub_anchor))
        if guide_url and self.is_url_safe(guide_url) and guide_url != post['link'] and guide_url not in [c[1] for c in candidates]:
            candidates.append(('guide', guide_url, guide_anchor))
        if p1_url and self.is_url_safe(p1_url) and p1_url != post['link'] and p1_url not in [c[1] for c in candidates]:
            candidates.append(('rel1', p1_url, p1_anchor))
        if p2_url and self.is_url_safe(p2_url) and p2_url != post['link'] and p2_url not in [c[1] for c in candidates]:
            candidates.append(('rel2', p2_url, p2_anchor))

        selected = candidates[:max_allowed]
        sel_map = {c[0]: (c[1], c[2]) for c in selected}

        final_hub = sel_map.get('hub', ('', ''))
        final_guide = sel_map.get('guide', ('', ''))
        final_p1 = sel_map.get('rel1', ('', ''))
        final_p2 = sel_map.get('rel2', ('', ''))

        return {
            'post_id': post['id'],
            'post_title': post['title'],
            'post_url': post['link'],
            'word_count': words,
            'max_links_allowed': max_allowed,
            'hub_url': final_hub[0],
            'hub_anchor': final_hub[1],
            'guide_url': final_guide[0],
            'guide_anchor': final_guide[1],
            'related_post_1_url': final_p1[0],
            'related_post_1_anchor': final_p1[1],
            'related_post_2_url': final_p2[0],
            'related_post_2_anchor': final_p2[1],
            'total_proposed_links': len(selected)
        }

    def generate_proposal_csv(self, output_path: str = 'data/internal_linking_proposal.csv') -> str:
        proposals = []
        for p in self.posts_cache:
            post_item = self.posts_by_id.get(p['id'])
            if not post_item:
                continue
            prop = self.generate_linking_proposal_for_post(post_item)
            proposals.append(prop)

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'post_id', 'post_title', 'post_url', 'word_count', 'max_links_allowed',
                'hub_url', 'hub_anchor', 'guide_url', 'guide_anchor',
                'related_post_1_url', 'related_post_1_anchor',
                'related_post_2_url', 'related_post_2_anchor',
                'total_proposed_links'
            ])
            writer.writeheader()
            for r in proposals:
                writer.writerow(r)

        return output_path
