"""Deduplication tracker using SQLite database and live WordPress API cross-checking."""

import sqlite3
import hashlib
import re
from datetime import datetime
from typing import List, Set, Optional, Dict, Any
from config import DATA_DIR

DB_PATH = DATA_DIR / "published.db"
_WP_RECENT_TITLES_CACHE: Optional[List[str]] = None

STOPWORDS: Set[str] = {
    'ipo', 'gmp', 'today', 'share', 'shares', 'price', 'target', 'targets', 'stock', 'stocks',
    'analysis', 'review', 'news', 'day', '1', '2', '3', 'bse', 'nse', 'ltd',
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
    'pre', 'placement', 'anchor', 'fresh', 'sec', 'sebi', 'govt', 'government'
}

def init_db():
    """Initializes the published articles database table."""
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
            published_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def compute_hash(text: str) -> str:
    """Computes a normalized SHA-256 hash for a title to catch duplicates."""
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum() or ch.isspace()).strip()
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

def extract_core_keywords(title: str) -> Set[str]:
    """Extracts distinctive named entity words from a title."""
    words = re.findall(r'[a-zA-Z0-9]+', title.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}

def get_wp_recent_titles() -> List[str]:
    """Fetches titles of the latest 30 posts directly from WordPress REST API."""
    global _WP_RECENT_TITLES_CACHE
    if _WP_RECENT_TITLES_CACHE is not None:
        return _WP_RECENT_TITLES_CACHE
    try:
        from publisher.wp_client import get_auth_header
        from config import WP_URL
        import urllib.request
        import json
        url = f"{WP_URL}/wp-json/wp/v2/posts?per_page=30&_fields=id,title,slug"
        req = urllib.request.Request(url, headers=get_auth_header())
        with urllib.request.urlopen(req, timeout=15) as resp:
            posts = json.loads(resp.read().decode('utf-8'))
            _WP_RECENT_TITLES_CACHE = [p.get('title', {}).get('rendered', '') for p in posts]
            return _WP_RECENT_TITLES_CACHE
    except Exception as e:
        print(f"[INFO] Could not fetch remote WP posts for dedup ({e}), relying on local DB.")
        _WP_RECENT_TITLES_CACHE = []
        return _WP_RECENT_TITLES_CACHE

def is_duplicate(url: str, title: str) -> bool:
    """Checks whether the URL, title, or company subject has already been published."""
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

    # 2. Check local DB for core keyword overlap within recent window (last 48 hours or last 40 posts)
    candidate_keywords = extract_core_keywords(title)
    if candidate_keywords:
        cursor.execute("""
            SELECT title FROM published_articles 
            WHERE published_at >= datetime('now', '-2 days')
            ORDER BY id DESC LIMIT 40
        """)
        local_titles = [r[0] for r in cursor.fetchall() if r[0]]
        for lt in local_titles:
            lt_kw = extract_core_keywords(lt)
            overlap = candidate_keywords.intersection(lt_kw)
            # Duplicate only if 2 or more distinct core named entity keywords match (e.g. {'hero', 'motors'})
            if len(overlap) >= 2:
                conn.close()
                return True
    conn.close()

    # 3. Direct WordPress Cloud Cross-Check (last 30 live articles)
    wp_titles = get_wp_recent_titles()
    for wt in wp_titles:
        wt_kw = extract_core_keywords(wt)
        overlap = candidate_keywords.intersection(wt_kw)
        if len(overlap) >= 2:
            return True

    return False

def record_published(url: str, title: str, wp_post_id: int, category: str):
    """Records a newly published post in the database and updates cache."""
    global _WP_RECENT_TITLES_CACHE
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    t_hash = compute_hash(title)
    
    cursor.execute("""
        INSERT OR IGNORE INTO published_articles (source_url, title_hash, title, wp_post_id, category)
        VALUES (?, ?, ?, ?, ?)
    """, (url, t_hash, title, wp_post_id, category))
    conn.commit()
    conn.close()

    if _WP_RECENT_TITLES_CACHE is not None:
        _WP_RECENT_TITLES_CACHE.insert(0, title)

def filter_unprocessed_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filters out articles that have already been published or covered recently."""
    unprocessed = []
    for art in articles:
        url = art.get("url", "")
        title = art.get("title", "")
        if not is_duplicate(url, title):
            unprocessed.append(art)
    return unprocessed
