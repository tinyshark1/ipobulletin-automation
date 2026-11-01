"""Deduplication tracker using SQLite database and live WordPress API cross-checking."""

import sqlite3
import hashlib
import re
import time
from datetime import datetime
from typing import List, Set, Optional, Dict, Any
from config import DATA_DIR

DB_PATH = DATA_DIR / "published.db"
_WP_RECENT_TITLES_CACHE: Optional[List[str]] = None
_WP_CACHE_TIMESTAMP: float = 0.0
_WP_CACHE_TTL: float = 60.0  # 60 seconds TTL

STOPWORDS: Set[str] = {
    'ipo', 'gmp', 'today', 'share', 'shares', 'price', 'target', 'targets', 'stock', 'stocks',
    'analysis', 'review', 'news', 'day', '1', '2', '3', 'ltd',
    'limited', 'live', 'grey', 'market', 'markets', 'premium', 'defying', 'amid',
    'despite', 'surges', 'surge', 'slips', 'slip', 'rallies', 'rally', 'status', 'dates', 'details',
    'and', 'the', 'on', 'in', 'at', 'for', 'of', 'to', 'with', 'from', 'as', 'by',
    'bull', 'bear', 'outlook', 'listing', 'subscription', 'allotment',
    'band', 'trends', 'slump', 'weakness', 'upper', 'circuit', 'hits', 'hit',
    'ofs', 'fpo', 'qip', 'adr', 'gdr',
    'capital', 'investor', 'investors', 'trading', 'company', 'companies',
    'finance', 'financial', 'growth', 'holding', 'holdings', 'performance',
    'exchange', 'disinvestment', 'management', 'billion', 'million', 'crore', 'crores',
    'fund', 'funds', 'hedge', 'says', 'bofa', 'report', 'reports', 'stake', 'sale',
    'offer', 'gains', 'gain', 'drop', 'drops', 'fall', 'falls', 'rise', 'rises',
    'high', 'low', 'record', 'deal', 'deals', 'buy', 'sell', 'hold', 'invest',
    'investment', 'investments', 'investing', 'valuation', 'public', 'private',
    'equity', 'debt', 'quarter', 'results', 'fy25', 'fy26', 'fy27', 'q1', 'q2', 'q3', 'q4',
    'update', 'updates', 'guide', 'explained', 'deep', 'dive', 'what', 'know',
    'need', 'heres', 'why', 'how', 'worth', 'plan', 'plans', 'open', 'opens',
    'close', 'closes', 'soon', 'issue', 'issues', 'key', 'risks', 'metrics',
    'pre', 'placement', 'anchor', 'fresh', 'sec', 'sebi', 'govt', 'government',
    'balance', 'sheet', 'impact', 'credit', 'upgrade', 'downgrade', 'cuts', 'lifts', 'bolsters',
    'overhauls', 'overhaul', 'refinancing', 'ncd', 'ecb', 'acquisition', 'merger', 'catalyst',
    'catalysts', 'signals', 'signal', 'triggers', 'trigger', 'surge', 'plunge', 'slump', 'rally',
    'tumble', 'crash', 'trade', 'trading', 'session', 'sessions', 'intraday', 'guidance',
    'estimates', 'view', 'analyst', 'brokerage', 'reasons', 'reason', 'behind',
    'where', 'stand', 'stands', 'now', 'do', 'does', 'post', 'check', 'checks', 'look', 'looks',
    'ahead', 'review', 'reviews', 'preview', 'previews', 'road', 'path', 'focus', 'active',
    'inside', 'soars', 'soar', 'jumps', 'jump', 'falls', 'fall', 'slips', 'slip',
    'sector', 'sectors', 'peer', 'peers', 'benchmark', 'benchmarks', 'comparison',
    'multiple', 'multiples', 'ratio', 'ratios', 'pe', 'pb', 'listing'
}

CORPORATE_STRUCTURE_WORDS: Set[str] = {
    'limited', 'ltd', 'pvt', 'private', 'public', 'corp', 'corporation',
    'co', 'company', 'companies', 'holdings', 'holding', 'group', 'india', 'bharat',
    'international', 'global', 'ventures'
}

CONGLOMERATE_GROUP_NAMES: Set[str] = {
    'tata', 'reliance', 'adani', 'birla', 'bajaj', 'godrej', 'mahindra',
    'jsw', 'vedanta', 'piramal', 'hinduja', 'murugappa', 'larsen', 'toubro',
    'shree', 'kotak', 'hdfc', 'icici', 'axis', 'sbi'
}

GENERIC_COMPANY_WORDS: Set[str] = {
    'india', 'bharat', 'limited', 'ltd', 'pvt', 'private', 'public', 'corp', 'corporation',
    'co', 'company', 'companies', 'holdings', 'holding', 'group', 'industries', 'industry',
    'enterprises', 'enterprise', 'services', 'solutions', 'systems', 'technologies', 'tech',
    'technology', 'engineering', 'logistics', 'infra', 'infrastructure', 'international',
    'global', 'ventures', 'capital', 'finance', 'financial', 'properties', 'realty',
    'developers', 'laboratories', 'labs', 'telecom', 'media', 'digital', 'metals', 'metal',
    'minerals', 'textiles', 'textile', 'foods', 'food', 'consumer', 'products',
    'consultancy', 'consulting', 'security', 'securities', 'management', 'advisory',
    'advisors', 'associates'
}

MACRO_CLUSTERS: Dict[str, Set[str]] = {
    'crude_oil': {'crude', 'brent', 'wti', 'opec', 'oil prices', 'petroleum'},
    'gold_silver': {'gold price', 'silver price', 'bullion', 'mcx gold', 'sovereign gold'},
    'us_fed_cpi': {'federal reserve', 'us fed', 'fomc', 'powell', 'us cpi', 'rate cut', 'fed rate'},
    'rupee_dollar': {'rupee', 'usd inr', 'usdinr', 'forex reserves'},
    'fii_dii_flows': {'fii', 'fpi', 'dii', 'foreign institutional', 'foreign inflows', 'fii selling'},
}


def extract_macro_cluster(title: str) -> Optional[str]:
    """Identifies if a headline belongs to a recurring macro-commodity/rates cluster."""
    if not title:
        return None
    t_low = re.sub(r'[^\w\s]', ' ', title.lower())
    t_low = re.sub(r'\s+', ' ', t_low).strip()
    words = set(t_low.split())
    for cluster_name, triggers in MACRO_CLUSTERS.items():
        for trig in triggers:
            if ' ' in trig:
                if trig in t_low:
                    return cluster_name
            elif trig in words:
                return cluster_name
    return None

def init_db():
    """Initializes the published articles database table and ensures schema migrations."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS published_articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_url TEXT UNIQUE,
            title_hash TEXT UNIQUE,
            title TEXT,
            wp_post_id INTEGER,
            category TEXT,
            entity TEXT,
            published_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'publish'
        )
    """)
    for col in ("entity TEXT", "status TEXT DEFAULT 'publish'"):
        try:
            cursor.execute(f"ALTER TABLE published_articles ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass
    conn.commit()
    conn.close()

def compute_hash(text: str) -> str:
    """Computes a normalized SHA-256 hash for a title to catch duplicates."""
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum() or ch.isspace()).strip()
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

def extract_core_keywords(title: str) -> Set[str]:
    """Extracts distinctive named entity words from a title."""
    if not title:
        return set()
    words = re.findall(r'[a-zA-Z0-9]+', title.lower())
    title_lower = title.lower()
    is_exchange_entity = any(k in title_lower for k in ["nse ipo", "bse ipo", "nse valuation", "bse valuation", "nse share", "bse share"])
    
    result = set()
    for w in words:
        if len(w) < 2:
            continue
        if w in ('nse', 'bse'):
            if is_exchange_entity:
                result.add(w)
        elif w not in STOPWORDS:
            result.add(w)
    return result

def get_wp_recent_titles(force_refresh: bool = False) -> List[str]:
    """Fetches titles of the latest 40 posts directly from WordPress REST API."""
    global _WP_RECENT_TITLES_CACHE, _WP_CACHE_TIMESTAMP
    now = time.time()
    if not force_refresh and _WP_RECENT_TITLES_CACHE is not None and (now - _WP_CACHE_TIMESTAMP < _WP_CACHE_TTL):
        return _WP_RECENT_TITLES_CACHE
    try:
        from publisher.wp_client import get_auth_header
        from config import WP_URL
        import urllib.request
        import json
        import html
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=40&_fields=id,title,slug&status=publish"
        req = urllib.request.Request(url, headers=get_auth_header())
        with urllib.request.urlopen(req, timeout=15) as resp:
            posts = json.loads(resp.read().decode('utf-8'))
            _WP_RECENT_TITLES_CACHE = [html.unescape(p.get('title', {}).get('rendered', '')) for p in posts]
            _WP_CACHE_TIMESTAMP = now
            return _WP_RECENT_TITLES_CACHE
    except Exception as e:
        print(f"[INFO] Could not fetch remote WP posts for dedup ({e}), relying on local DB.")
        if _WP_RECENT_TITLES_CACHE is None:
            _WP_RECENT_TITLES_CACHE = []
        return _WP_RECENT_TITLES_CACHE

def extract_entity_from_title(title: str) -> str:
    """Infers the primary company or ticker name from a headline."""
    if not title:
        return ""
    clean = re.sub(r'^(?:Why\s+|Inside\s+|Stocks in News Today:\s*)', '', title, flags=re.IGNORECASE)
    parts = re.split(r'[:–—|]|(?:\s+(?:IPO|Debuts|Shares|OFS|Opens|Closes))', clean, flags=re.IGNORECASE)
    res = parts[0].strip() if parts else ""
    if res.lower() in ('september', 'october', 'november', 'december', 'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'ipo', 'gmp', 'stocks in news'):
        return ""
    return res

def is_entity_match(entity_a: str, entity_b: str) -> bool:
    """Checks if two entity names refer to the same company without false positives on generic company terms,
    and ensures distinct conglomerate subsidiaries (e.g. Tata Steel vs Tata Motors, Reliance Retail vs Reliance Power,
    Adani Power vs Adani Energy) do not match."""
    if not entity_a or not entity_b:
        return False
    a = re.sub(r'[^\w\s]', '', entity_a.lower()).strip()
    b = re.sub(r'[^\w\s]', '', entity_b.lower()).strip()
    if not a or not b:
        return False
    if a == b:
        return True

    # Extract distinctive brand & business tokens (excluding stopwords and corporate legal structure suffixes)
    tokens_a = set(w for w in a.split() if w not in STOPWORDS and w not in CORPORATE_STRUCTURE_WORDS and len(w) >= 3)
    tokens_b = set(w for w in b.split() if w not in STOPWORDS and w not in CORPORATE_STRUCTURE_WORDS and len(w) >= 3)

    if not tokens_a or not tokens_b:
        return False
    if tokens_a == tokens_b:
        return True

    common = tokens_a.intersection(tokens_b)
    if not common:
        return False

    # Conglomerate groups must not match on group/conglomerate prefix alone
    if common.issubset(CONGLOMERATE_GROUP_NAMES):
        return False

    diff_a = tokens_a - tokens_b
    diff_b = tokens_b - tokens_a

    # If both sides have different distinguishing tokens (e.g. Steel vs Motors, Retail vs Power), they are distinct companies
    if diff_a and diff_b:
        return False

    # Otherwise one is a subset of the other (e.g. 'Maxwell Engineering' vs 'Maxwell Engineering Solutions')
    # Common tokens cannot be purely generic industry descriptors
    generic_industry = {'engineering', 'solutions', 'technologies', 'services', 'systems', 'enterprises', 'industries', 'logistics'}
    if common.issubset(generic_industry):
        return False

    return True

def is_duplicate(url: str, title: str, entity: Optional[str] = None) -> bool:
    """Checks whether the URL, title, macro cluster, or company subject has already been published."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Exact URL or Title Hash in local DB
    t_hash = compute_hash(title)
    cursor.execute("""
        SELECT id, title FROM published_articles 
        WHERE source_url = ? OR title_hash = ?
    """, (url, t_hash))
    row = cursor.fetchone()
    if row:
        conn.close()
        return True

    target_entity = (entity or extract_entity_from_title(title)).strip()
    candidate_keywords = extract_core_keywords(title)
    cand_entity_words = set(w for w in re.findall(r'[a-zA-Z0-9]+', target_entity.lower()) if w not in STOPWORDS and len(w) >= 2)
    cand_macro = extract_macro_cluster(title)

    # 2. Check local DB within recent window (last 48 hours or last 40 posts)
    cursor.execute("""
        SELECT entity, title FROM published_articles 
        WHERE published_at >= datetime('now', '-48 hours')
        ORDER BY id DESC LIMIT 40
    """)
    for db_entity, db_title in cursor.fetchall():
        row_entity = (db_entity or extract_entity_from_title(db_title or "")).strip()
        if target_entity and row_entity and is_entity_match(target_entity, row_entity):
            conn.close()
            return True
        if db_title:
            if cand_macro and extract_macro_cluster(db_title) == cand_macro:
                conn.close()
                return True
            # If both entities are known and distinctly different, do not trigger false positive on generic keyword overlap
            if target_entity and row_entity and not is_entity_match(target_entity, row_entity):
                continue
            lt_kw = extract_core_keywords(db_title)
            overlap = candidate_keywords.intersection(lt_kw)
            if len(overlap) >= 2:
                conn.close()
                return True
            if len(overlap) == 1 and cand_entity_words:
                matched = next(iter(overlap))
                if matched in cand_entity_words:
                    conn.close()
                    return True
    conn.close()

    # 3. Direct WordPress Cloud Cross-Check (last 40 live articles)
    wp_titles = get_wp_recent_titles()[:40]
    for wt in wp_titles:
        if cand_macro and extract_macro_cluster(wt) == cand_macro:
            return True
        wt_entity = extract_entity_from_title(wt)
        if target_entity and wt_entity and is_entity_match(target_entity, wt_entity):
            return True
        # If both entities are known and distinctly different, do not trigger false positive on generic keyword overlap
        if target_entity and wt_entity and not is_entity_match(target_entity, wt_entity):
            continue
        wt_kw = extract_core_keywords(wt)
        overlap = candidate_keywords.intersection(wt_kw)
        if len(overlap) >= 2:
            return True
        if len(overlap) == 1 and cand_entity_words:
            matched = next(iter(overlap))
            if matched in cand_entity_words:
                return True

    return False

def record_published(url: str, title: str, wp_post_id: int, category: str, entity: Optional[str] = None,
                     status: str = "publish"):
    """Records a newly published post (or a draft held for review: status "draft") and updates the cache.
    Drafts count for duplicate checks, not for the publishing pace (content/publish_pace.py)."""
    global _WP_RECENT_TITLES_CACHE
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    t_hash = compute_hash(title)
    
    cursor.execute("""
        INSERT OR IGNORE INTO published_articles (source_url, title_hash, title, wp_post_id, category, entity, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (url, t_hash, title, wp_post_id, category, entity or "", status))
    conn.commit()
    conn.close()

    if _WP_RECENT_TITLES_CACHE is not None:
        _WP_RECENT_TITLES_CACHE.insert(0, title)

def filter_unprocessed_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filters out articles that have already been published or covered recently, including intra-batch dupes."""
    unprocessed = []
    batch_keywords: List[Set[str]] = []
    batch_entities: Set[str] = set()
    batch_macros: Set[str] = set()

    for art in articles:
        url = art.get("url", "")
        title = art.get("title", "")
        entity = art.get("entity", "")
        if is_duplicate(url, title, entity=entity):
            continue

        cand_macro = extract_macro_cluster(title)
        if cand_macro and cand_macro in batch_macros:
            continue

        cand_kw = extract_core_keywords(title)
        # Check against items already accepted in this batch
        if any(len(cand_kw.intersection(b_kw)) >= 2 for b_kw in batch_keywords):
            continue
        if any(len(cand_kw.intersection(b_kw)) == 1 and len(next(iter(cand_kw.intersection(b_kw)))) >= 5 for b_kw in batch_keywords):
            continue
        if entity and any(is_entity_match(entity, be) for be in batch_entities):
            continue

        if cand_kw:
            batch_keywords.append(cand_kw)
        if entity:
            batch_entities.add(entity.lower())
        if cand_macro:
            batch_macros.add(cand_macro)
        unprocessed.append(art)

    return unprocessed
