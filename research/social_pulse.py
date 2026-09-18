"""Social sentiment / trending-topic pulse from public, no-auth-required community sources.

Raj asked for social media (Twitter/X, Instagram, Facebook, LinkedIn) to be part of what
feeds story selection -- "gather views... what is going to pop." Checked against .env /
.env.example / config.py: there are no Twitter/X, Meta, or LinkedIn API credentials
configured anywhere in this project, and all three now require paid or approval-gated
developer access to pull data programmatically -- that's a real gap that needs Raj's
decision (see h-a-exchange/claude-notes handoff), not something safe to fake or scrape
around.

What IS available today with zero new credentials: Reddit's public JSON listing endpoints
(https://www.reddit.com/r/<sub>/hot.json) are read-only, unauthenticated, and already named
as relevant forums in config.MASTER_PLATFORMS (r/IndianStockMarket, r/IndiaInvestments).
This module surfaces what's actually trending there as one more research signal alongside
Google Trends/News/RSS -- so a topic gaining real retail attention has a chance to reach the
pipeline even before mainstream financial media covers it.

This is explicitly a widen-the-funnel signal, not a trust signal: every item surfaced here
still goes through the exact same verify_and_ground_topic() cross-check against primary
financial media (Moneycontrol/Livemint/Chittorgarh/etc.) before anything is generated or
published. Reddit chatter alone never bypasses the 5-10 source verification standard.
"""

import json
import urllib.request
from datetime import datetime, timezone
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed

# Reddit's API etiquette explicitly asks for a descriptive, app-identifying User-Agent
# rather than a spoofed browser string -- generic/browser UAs get rate-limited far more
# aggressively. Being honest about what this is also happens to be the more reliable path.
HEADERS = {
    "User-Agent": "IPOBulletinResearchBot/1.0 (India market news aggregator; ipobulletin.com)"
}

FETCH_TIMEOUT = 8
MAX_WORKERS = 2

# Kept deliberately narrow to genuinely India-market-relevant, already-vetted communities
# (see config.MASTER_PLATFORMS "Open Discussion Platforms & Forums" section) -- not the
# broader/global r/WallStreetBets, which would mostly inject US-stock noise into an
# India-focused pipeline.
SUBREDDITS = ["IndianStockMarket", "IndiaInvestments"]


def _fetch_subreddit_hot(subreddit: str, limit: int = 10) -> List[Dict[str, str]]:
    """Fetches hot/trending post titles from a subreddit's public JSON listing (no auth)."""
    url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}"
    req = urllib.request.Request(url, headers=HEADERS)
    results = []
    try:
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        for child in data.get("data", {}).get("children", []):
            post = child.get("data", {})
            title = (post.get("title") or "").strip()
            if not title or post.get("stickied"):
                continue

            created = post.get("created_utc")
            pub_date = ""
            if created:
                try:
                    pub_date = datetime.fromtimestamp(created, tz=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
                except Exception:
                    pub_date = ""

            selftext = (post.get("selftext") or "").strip()
            if not selftext or selftext in ("[removed]", "[deleted]"):
                selftext = f"Trending discussion on r/{subreddit} ({post.get('score', 0)} upvotes, {post.get('num_comments', 0)} comments)."

            permalink = post.get("permalink", "")
            results.append({
                "source": f"Reddit r/{subreddit}",
                "title": title,
                "url": f"https://www.reddit.com{permalink}" if permalink else "",
                "summary": selftext[:400],
                "pub_date": pub_date,
                "social_score": post.get("score", 0),
                "social_comments": post.get("num_comments", 0),
            })
    except Exception as e:
        print(f"[INFO] Skipping social pulse for r/{subreddit}: {e}")
    return results


def get_social_trending_topics() -> List[Dict[str, str]]:
    """Scans configured public subreddits concurrently for trending India market/IPO chatter.

    Best-effort, no-auth signal only. Reddit can rate-limit or block unauthenticated/
    datacenter traffic (including from GitHub Actions runner IP ranges) without notice --
    every failure here degrades to an empty list rather than raising, exactly like every
    other research fetcher in this pipeline (rss_fetcher.py, google_news.py). NOT verified
    against the live network from this sandbox; needs Antigravity's local + GitHub Actions
    test to confirm it actually returns data rather than silently no-op'ing forever.
    """
    all_results = []
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(SUBREDDITS) or 1)) as pool:
        futures = {pool.submit(_fetch_subreddit_hot, sub, 10): sub for sub in SUBREDDITS}
        for future in as_completed(futures):
            sub = futures[future]
            try:
                all_results.extend(future.result())
            except Exception as e:
                print(f"[INFO] Skipping social pulse for r/{sub}: {e}")
    return all_results
