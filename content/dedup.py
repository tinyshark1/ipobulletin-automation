"""Deduplication tracker using SQLite database."""

import sqlite3
import hashlib
from datetime import datetime
from config import DATA_DIR

DB_PATH = DATA_DIR / "published.db"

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

def is_duplicate(url: str, title: str) -> bool:
    """Checks whether the URL or title has already been processed."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    t_hash = compute_hash(title)
    cursor.execute("""
        SELECT id FROM published_articles 
        WHERE source_url = ? OR title_hash = ?
    """, (url, t_hash))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def record_published(url: str, title: str, wp_post_id: int, category: str):
    """Records a newly published post in the database."""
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
