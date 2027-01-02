"""Master Pipeline Runner for IPO Bulletin AI Content Engine."""

import sys
import os
import re
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# Soft time budget for the research + verification phase, in seconds. The whole run has a
# hard 25-minute ceiling on GitHub Actions (see .github/workflows/publish.yml). If finding
# verified candidates alone is allowed to run unbounded, a batch with a low verification
# pass-rate (many stale/duplicate/unverifiable candidates in a row) can consume the entire
# budget searching for a 3rd story and leave nothing to generate or publish -- worse, a run
# can end with ZERO posts published even though 1 or 2 perfectly good verified stories were
# found early on. Once this budget is spent, stop looking for MORE candidates and generate +
# publish whatever was already verified, rather than gambling the whole run on finding all 3.
VERIFICATION_TIME_BUDGET_SECONDS = 12 * 60

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from config import MAX_POSTS_PER_RUN, PUBLISH_STATUS, DATA_DIR
from research.rss_fetcher import get_all_rss_articles
from research.google_news import get_all_google_news_topics
from research.trending_scraper import get_google_trends_topics
from research.social_pulse import get_social_trending_topics
from research.verifier import verify_and_ground_topic
from content.dedup import is_duplicate, record_published, extract_core_keywords, is_entity_match, get_wp_recent_titles
from content.article_generator import generate_article, sanitize_html_for_dark_mode, validate_article_facts
from media.featured_image import get_or_generate_image, get_inline_reference_html
from research.market_data import detect_ticker, fetch_live_quote, generate_live_ticker_card_html
from publisher.wp_client import test_connection, upload_featured_image, upload_media_asset, publish_post, wait_for_pending_notifications, sync_author_profile
from seo.ai_schema_builder import AUTHOR_NAME, AUTHOR_DESCRIPTION
from quality import publish_rules as rules
from content import publish_pace as pace
from content import run_outcome

def slugify(text: str) -> str:
    try:
        from quality.seo_element_gate import build_clean_slug
        return build_clean_slug(text)
    except Exception:
        cleaned = re.sub(r"[^\w\s-]", "", text.lower())
        return re.sub(r"[-\s]+", "-", cleaned).strip("-")

def stale_reason(item) -> str:
    """'source story is N hours old (limit M)' when the item's source is too old to write up, else ''."""
    try:
        from datetime import datetime as _dtm
        from quality.prepublish_gate import check_freshness, IST as _GIST
        stale = [i for i in check_freshness(item.get("title", ""), "", item, _dtm.now(_GIST)) if "source story" in i]
    except Exception:
        stale = []
    return stale[0] if stale else ""


def is_fallback_item(item) -> bool:
    """Evergreen / research-desk topics from research/fallback_topics.py (never breaking news)."""
    return item.get("source") == "IPO Bulletin Research Bureau" or "/research-desk/" in str(item.get("url", ""))


def nse_upcoming_items() -> list:
    """Recovery mode: NSE's own upcoming-issues list as candidates (exchange data, so dates / prices are grounded)."""
    from datetime import datetime, timezone
    try:
        from research.ipo_calendar_updater import fetch_nse_json, parse_nse_upcoming
        rows = parse_nse_upcoming(fetch_nse_json())
    except Exception as e:
        print(f"[RECOVERY] NSE upcoming issues unavailable ({type(e).__name__})")
        return []
    out = []
    for r in rows:
        band = r.get("priceBand") or {}
        price = (f"₹{band['min']:,.0f}-₹{band['max']:,.0f}" if band.get("min") else
                 f"₹{band['max']:,.0f}" if band.get("max") else "price band to be announced")
        seg = "SME" if r.get("series") == "SME" else "mainboard"
        out.append({
            "title": f"{r['companyName']} IPO: Price Band, Issue Dates & What Investors Should Know",
            "source": "NSE", "category": "IPO News & Analysis", "company": r["companyName"],
            "url": "https://www.nseindia.com/market-data/all-upcoming-issues-ipo",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "summary": (f"{r['companyName']} ({seg}, NSE symbol {r.get('symbol') or 'n/a'}) public issue: opens "
                        f"{r.get('issueStartDate')}, closes {r.get('issueEndDate')}, {price} (NSE upcoming issues list)."),
        })
    print(f"[RECOVERY] {len(out)} upcoming issue(s) from NSE added as candidates")
    return out


def _news_time(item) -> float:
    from quality.prepublish_gate import _parse_item_date
    try:
        d = _parse_item_date(item)
        return d.timestamp() if d else 0.0
    except Exception:
        return 0.0


_IPO_BID_KEYWORDS = (
    "ipo", "gmp", "grey market", "allotment", "subscription", "drhp", "rhp",
    "price band", "listing gain", "listing price", "sme ipo", "mainboard",
    "anchor book", "lot size", "sebi nod", "sebi approval",
)
_INDIAN_EQUITY_KEYWORDS = (
    "nse", "bse", "sebi", "q1", "q2", "q3", "q4", "results", "dividend",
    "ofs", "offer for sale", "quarterly", "share price", "rupee",
)


def score_topic_bid_priority(item: dict) -> int:
    """Scores candidates by Ahrefs BID formula (Business potential, Intent, Difficulty):
    0 = Core IPO / GMP / Allotment / DRHP / Guide (highest winnable intent for ipobulletin.com)
    1 = Indian listed equity filings / earnings / corporate actions
    2 = General market / global macro wire news (lowest priority)
    """
    cat = (item.get("category") or "").lower()
    text = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    if any(k in cat for k in ("ipo", "gmp", "allotment", "listing")):
        return 0
    if any(k in text for k in _IPO_BID_KEYWORDS):
        return 0
    if any(k in text for k in _INDIAN_EQUITY_KEYWORDS):
        return 1
    return 2


def evergreen_items(n: int) -> list:
    """Recovery mode, last resort: topics from research/evergreen_bank.py (7-day repeat window, title check)."""
    try:
        from research import evergreen_bank as bank
        from quality.prepublish_gate import near_duplicate
        items = bank.candidates(n, bank.recent_titles(), near_dup=near_duplicate)
    except Exception as e:
        print(f"[RECOVERY] evergreen bank unavailable ({type(e).__name__})")
        return []
    for it in items:
        print(f"[RECOVERY] evergreen topic: '{it['title'][:70]}'")
    return items


def _fresh_evergreen(n: int, taken: set) -> list:
    """Up to n evergreen topics whose topic this run hasn't tried yet (and remember them as tried)."""
    out = []
    for it in evergreen_items(n + len(taken)):
        if it["company"] in taken:
            continue
        taken.add(it["company"])
        out.append(it)
        if len(out) >= n:
            break
    return out


def get_site_total_published_count() -> int:
    """Returns total published articles recorded in database to ensure seamless cadence across runs."""
    try:
        import sqlite3
        conn = sqlite3.connect(DATA_DIR / "published.db")
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM published_articles")
        cnt = cur.fetchone()[0]
        conn.close()
        return cnt
    except Exception:
        return 0

def run():
    """One publish run; always ends with one structured outcome in h-a-exchange/tracker.json (run_outcome.py)."""
    try:
        _run()
    except Exception as e:
        run_outcome.note_api_error(f"pipeline crashed: {type(e).__name__}: {str(e)[:120]}")
        raise
    finally:
        run_outcome.finish()


def _run():
    print("=" * 60)
    print("  IPO BULLETIN AI CONTENT ENGINE - AUTOMATION PIPELINE")
    print("=" * 60)
    if MAX_POSTS_PER_RUN <= 0:
        print("[PACE] Nothing to publish this run (daily cap reached or not due yet; content/publish_pace.py).")
        run_outcome.note("pace", pace.slot()[1])
        return

    # Starvation recovery (publishing guarantee, item 2): 2 empty runs in a row inside the window -> widen the
    # search this run (all news, newest first, NSE upcoming issues, more verified candidates, evergreen bank).
    from datetime import datetime as _now_dt
    _today_n = pace.posts_today(_now_dt.now(pace.IST))
    recovery = run_outcome.recovery_due(below_cap=_today_n < 0 or _today_n < pace.daily_cap())
    run_outcome.note("recovery", recovery)
    if recovery:
        print("[RECOVERY] The last 2 runs inside the window published nothing: recovery mode for this run.")

    # 0. Synchronize with Cloud
    print("\n[0/5] Synchronizing latest cloud state from GitHub...")
    from content.cloud_local_sync import git_pull_latest, update_handoff_state, git_commit_and_push
    if os.getenv("SKIP_GIT_SYNC") != "1":           # Cloud Run (L3) has no checkout and must not need GitHub
        git_pull_latest()

    # 1. Test WordPress Connection
    print("\n[1/5] Testing WordPress API connection...")
    conn = test_connection()
    if not conn.get("success"):
        run_outcome.note_api_error(f"WordPress connection failed: {str(conn.get('error'))[:120]}")
        print(f"[!] WordPress connection failed: {conn.get('error')}")
        print("[!] Please verify your .env file credentials using 'python setup_credentials.py'")
        return
    print(f"[OK] Connected to WordPress as user: {conn.get('user')} (ID: {conn.get('id')})")

    # Slot lock (content/slot_control.py): another layer (WordPress observer / Cloud Run) may own this hour.
    from content import slot_control
    granted, lock_why = slot_control.acquire()
    print(f"[SLOT] {lock_why}")
    if not granted:
        run_outcome.note("pace", f"not due: {lock_why}")
        return

    # 1.05 Keep the public author profile honest (Raj's 2026-09-21 E-E-A-T directive: the
    # /author/... page was empty -- "admin" with no bio, no named person). Idempotent --
    # only writes when the live profile actually differs, so this is a no-op most cycles.
    try:
        if os.getenv("SYNC_AUTHOR_PROFILE", "off").lower() != "on":
            raise RuntimeError("author profile sync disabled (site publishes as Team IPO Bulletin; set SYNC_AUTHOR_PROFILE=on to re-enable)")
        profile_result = sync_author_profile(AUTHOR_NAME, AUTHOR_DESCRIPTION, slug="team-ipo-bulletin")
        if profile_result.get("changed"):
            print(f"[OK] Author profile updated to reflect honest named identity ({AUTHOR_NAME}).")
        elif not profile_result.get("success"):
            print(f"[WARN] Author profile sync skipped: {profile_result.get('error')}")
    except Exception as e_profile:
        print(f"[WARN] Author profile sync encountered an issue: {e_profile}")

    # 1.1 Automated Financial Results & Earnings Scorecard Sync (/financial-results/)
    try:
        from research.financial_results_updater import check_and_update_financial_results
        check_and_update_financial_results(force=False)
    except Exception as e_res:
        print(f"[WARN] Financial Results auto-update check encountered an issue: {e_res}")

    # 1.15 Live Market Pulse Dashboard Sync (/market-pulse/) -- Raj's 2026-09-21 directive:
    # zero tolerance for stale content, live price movement with interactive charts.
    # Refreshes every cycle by design (see market_pulse_dashboard.py's docstring for why
    # this doesn't use the daily/new-data gate the financial-results updater above uses).
    try:
        from research.market_pulse_dashboard import check_and_update_market_pulse
        check_and_update_market_pulse()
    except Exception as e_pulse:
        print(f"[WARN] Market Pulse dashboard sync encountered an issue: {e_pulse}")

    # 1.2 IPO Calendar, GMP Tracker & Subscription Tracker Sync (/ipo-calendar/,
    # /gmp-tracker/, /subscription-tracker/) -- Antigravity's utility-page engine
    # (research/ipo_calendar_updater.py), wired in here so these pages actually refresh
    # every cycle instead of only reflecting whatever was true the one time this gets run
    # by hand -- the exact failure mode that left /gmp-updates/, /open-ipos/ and
    # /listed-ipos/ stuck showing 2026-09-13 data for 8 straight days (see the note to
    # Antigravity in collaboration/inbox_antigravity.md).
    try:
        from research.ipo_calendar_updater import update_all_utility_trackers
        update_all_utility_trackers()
    except Exception as e_cal:
        print(f"[WARN] IPO Calendar/GMP/Subscription tracker sync encountered an issue: {e_cal}")

    # 2. Gather Research Data (Hermes Directives, Google Trends, Social Buzz, Breaking News & RSS)
    # Official NSE / BSE listed-company register (work order A): refreshed daily by listed-register.yml; refresh
    # here too when the committed copy is missing or more than 2 days old.
    try:
        from research import listed_register as _reg
        _nse = [a for s, a in _reg.source_ages().items() if s.startswith("nse")]   # BSE may be blocked: don't retry it every run
        if not _nse or any(a is None or a > 2 for a in _nse):
            _reg.refresh()
    except Exception as e_reg:
        print(f"[REGISTER] refresh skipped ({type(e_reg).__name__}); using the last good copy")

    print("\n[2/5] Scanning trending topics, social buzz, financial media & Hermes inbox...")
    from content.hermes_connector import fetch_hermes_pending_directives, mark_hermes_directive_completed
    # Hermes directives are a local file read (fast); Trends/Google News/RSS/Social Pulse are
    # four independent network fetches that were previously run one after another. Each
    # already parallelizes its own sub-fetches internally (see google_news.py / rss_fetcher.py
    # / social_pulse.py), so running these four concurrently too is a further, compounding
    # win rather than redundant with those internal changes.
    hermes_items = fetch_hermes_pending_directives()
    if recovery:
        os.environ["RSS_ITEMS_PER_FEED"] = os.getenv("RECOVERY_RSS_ITEMS_PER_FEED", "40")
    with ThreadPoolExecutor(max_workers=4) as pool:
        trending_future = pool.submit(get_google_trends_topics)
        google_future = pool.submit(get_all_google_news_topics)
        rss_future = pool.submit(get_all_rss_articles)
        social_future = pool.submit(get_social_trending_topics)
        trending_items = trending_future.result()
        google_items = google_future.result()
        rss_items = rss_future.result()
        social_items = social_future.result()

    total_found = len(hermes_items) + len(trending_items) + len(google_items) + len(rss_items) + len(social_items)
    print(f"[OK] Found {len(hermes_items)} Hermes directives, {len(trending_items)} Google Trends topics, {len(google_items)} Buzzing News topics, {len(rss_items)} RSS stories, and {len(social_items)} social pulse items ({total_found} total)")

    # Prioritize Hermes directives first, then sort news by Ahrefs BID priority (IPO/GMP/Allotment first,
    # Indian equity filings second, general macro/global wire last) and recency within each tier.
    news = sorted(
        trending_items + google_items + rss_items + social_items,
        key=lambda it: (score_topic_bid_priority(it), -_news_time(it)),
    )
    all_items = hermes_items + news
    if recovery:
        all_items = hermes_items + news + nse_upcoming_items()
    verify_target = max(3, MAX_POSTS_PER_RUN) if recovery else MAX_POSTS_PER_RUN
    run_outcome.note("candidates", len(all_items))

    # 3. Deduplication and Multi-Source Fact Verification
    print("\n[3/5] Deduplicating and cross-verifying facts across primary financial sources...")
    fresh_items = []
    batch_entities: Set[str] = set()
    batch_keyword_sets: List[Set[str]] = []

    # Refresh live WordPress remote titles cache at start of run
    get_wp_recent_titles(force_refresh=True)

    verification_deadline = time.monotonic() + VERIFICATION_TIME_BUDGET_SECONDS
    budget_exhausted = False

    for item in all_items:
        if time.monotonic() > verification_deadline:
            budget_exhausted = True
            print(f"[TIME BUDGET] Verification phase hit its {VERIFICATION_TIME_BUDGET_SECONDS}s budget "
                  f"with {len(fresh_items)} verified so far -- moving on to generate & publish those "
                  f"rather than risk the run ending with nothing published.")
            break

        url = item.get("url", "")
        title = item.get("title", "")
        if is_duplicate(url, title):
            continue

        # A stale story would only be held at generation time; drop it here so the next fresh story takes the slot
        # (a stale first story used to fill the run's only slot, leaving nothing but fallback topics).
        stale = stale_reason(item)
        if stale:
            print(f"[SKIP STALE] {stale}: '{title[:50]}'")
            continue

        cand_kw = extract_core_keywords(title)
        # Check intra-batch keyword collision
        if any(len(cand_kw.intersection(b_kw)) >= 2 for b_kw in batch_keyword_sets):
            print(f"[SKIP BATCH DUPE] '{title[:50]}' overlaps with an item already selected in this run.")
            continue

        # Ground truth verification across primary sources
        is_verified, reason, dossier = verify_and_ground_topic(item)
        if not is_verified:
            print(f"[REJECTED] {title[:60]}... -> {reason}")
            continue

        entity = (dossier.get('entity') or '').strip()
        # Check intra-batch entity collision
        if entity and any(is_entity_match(entity, be) for be in batch_entities):
            print(f"[SKIP BATCH DUPE] Entity '{entity}' already selected in this run.")
            continue

        # Check if entity was already published recently
        if entity and is_duplicate(url, title, entity=entity):
            print(f"[SKIP RECENT DUPE] Entity '{entity}' was already covered recently.")
            continue

        # Check if entity is already listed on BSE/NSE and being proposed as upcoming IPO
        ok_not_listed, listed_why = rules.check_not_already_listed(title, "", entity, item.get("category", ""))
        if not ok_not_listed:
            print(f"[SKIP ALREADY LISTED] {listed_why}")
            continue

        # Check if entity was already covered within same_company_hours window (prevent wasting AI tokens)
        if entity and rules.same_company_hours() > 0:     # manual / phone runs follow the same rule (B8)
            earlier = rules.same_company_posts(entity, title, rules.recent_site_posts(rules.same_company_hours()))
            if earlier and not rules.looks_like_hard_news(item):
                print(f"[SKIP SAME COMPANY WINDOW] Entity '{entity}' already covered in last {rules.same_company_hours()}h.")
                continue

        print(f"[VERIFIED] '{dossier.get('entity')}' corroborated across primary sources")
        item["verified_dossier"] = dossier
        if entity:
            batch_entities.add(entity)
        if cand_kw:
            batch_keyword_sets.append(cand_kw)
        fresh_items.append(item)
        if len(fresh_items) >= verify_target:
            break

    # Prioritize manual custom topic if dispatched via Mobile App or GitHub Action
    force_topic = os.getenv("FORCE_TOPIC", "").strip()
    # ipob-publisher <= 1.3.0's watchdog sent its status line as a "topic"; it is not news (it produced #4706).
    if re.match(r"(?i)watchdog\b|auto-?recovery\b", force_topic):
        print(f"[MANUAL DISPATCH] Ignoring watchdog status text as a topic: '{force_topic}'")
        force_topic = ""
    if force_topic:
        # A phone/manual topic follows the same rules as any other topic (no force).
        ok_topic, topic_why = rules.check_not_already_listed(force_topic, "", force_topic, "")
        if not ok_topic:
            print(f"[SKIP MANUAL TOPIC] {topic_why}")
            force_topic = ""
        elif rules.same_company_hours() > 0 and rules.same_company_posts(
                force_topic, force_topic, rules.recent_site_posts(rules.same_company_hours())):
            print(f"[SKIP MANUAL TOPIC] '{force_topic}' already covered in last {rules.same_company_hours()}h.")
            force_topic = ""
    if force_topic:
        import urllib.parse
        from datetime import datetime, timezone
        print(f"\n[MANUAL DISPATCH] Injecting custom mobile-requested topic: '{force_topic}'")
        fresh_items.insert(0, {
            "title": force_topic,
            "url": f"https://ipobulletin.com/?s={urllib.parse.quote(force_topic)}",
            "source": "Mobile Dispatch",
            "published_at": datetime.now(timezone.utc).isoformat(),
            "verified_dossier": {
                "entity": force_topic,
                "corroborated": True,
                "sources": ["Mobile Admin Dispatch"],
                "facts": [f"Custom user-requested post on {force_topic}"],
            }
        })

    # 3.5 Backfill with high-conviction fallback topics if quota not reached
    if len(fresh_items) < MAX_POSTS_PER_RUN:
        shortfall = MAX_POSTS_PER_RUN - len(fresh_items)
        print(f"\n[FALLBACK QUEUE] News wire yielded {len(fresh_items)}/{MAX_POSTS_PER_RUN} topics. Backfilling {shortfall} topic(s) from autonomous high-conviction queue...")
        try:
            from research.fallback_topics import get_fallback_topics
            fallback_items = get_fallback_topics(count_needed=shortfall + 2)
            for fb_item in fallback_items:
                fb_ent = fb_item.get("company", "")
                if fb_ent and any(is_entity_match(fb_ent, be) for be in batch_entities):
                    continue
                fresh_items.append(fb_item)
                if fb_ent:
                    batch_entities.add(fb_ent)
                print(f"[FALLBACK QUEUE INJECTED] '{fb_item.get('title')[:60]}' (Entity: {fb_ent})")
                if len(fresh_items) >= MAX_POSTS_PER_RUN:
                    break
        except Exception as fbe:
            print(f"[WARN] Fallback queue retrieval failed: {fbe}")

    budget_note = " (stopped early: verification time budget reached)" if budget_exhausted else ""
    print(f"[OK] Final queue: {len(fresh_items)} verified topics to process (Target: {MAX_POSTS_PER_RUN}){budget_note}")

    if not fresh_items and recovery:
        fresh_items = _fresh_evergreen(3, batch_entities)
    if not fresh_items:
        print("[i] No verified topics to publish right now. All caught up!")
        return

    # 4. Generate and Publish (Guarantees strictly MAX_POSTS_PER_RUN = 3 posts per run)
    print("\n[4/5] Generating AI articles and publishing to ipobulletin.com...")
    published_count = 0
    living_updates_count = 0
    MAX_LIVING_UPDATES_PER_RUN = int(os.getenv("MAX_LIVING_UPDATES_PER_RUN", "2"))
    newly_published = []
    candidate_queue = list(fresh_items)
    max_attempts = int(os.getenv("MAX_GENERATION_ATTEMPTS", "10" if recovery else "6"))
    attempts = 0
    consecutive_gen_failures = 0

    pace_mode = ""
    while published_count < MAX_POSTS_PER_RUN and attempts < max_attempts:
        attempts += 1
        pace_mode, pace_why = pace.slot(current_batch_count=published_count)
        if not pace_mode:
            print(f"[PACE] {pace_why}. Stopping.")
            run_outcome.note("pace", pace_why)
            break

        # Dedicated UPDATE slots (and the update half of a "dual" slot) run in-place living refreshes.
        if pace_mode in ("update", "dual"):
            print(f"[PACE] Slot type is {pace_mode.upper()} ({pace_why}). Checking for active IPO updates...")
            update_done = False
            try:
                from publisher.living_article import refresh_active_ipo_living_article
                updated_info = refresh_active_ipo_living_article()
                if updated_info:
                    wp_id = updated_info.get("id")
                    title = updated_info.get("title", "")
                    reason_desc = updated_info.get("reason", "active ipo refresh")
                    pace.log_published(title, wp_id, "living-update", reason_desc)
                    run_outcome.note_published(wp_id, f"[LIVING UPDATE] {title}")
                    newly_published.append({"id": wp_id, "title": f"[LIVING UPDATE] {title}", "link": updated_info.get("url", "")})
                    published_count += 1
                    update_done = True
                    print(f"[OK] Completed living update for post #{wp_id} ('{title}')")
                else:
                    print("[PACE] No active IPO update due this hour (none due, or blocked by the content-safety guard). "
                          "N42 fix: falling back to a new post instead of ending the run empty-handed.")
                    run_outcome.note("pace", "no update due; falling back to new post (N42)")
            except Exception as e_up:
                print(f"[WARN] Error executing update slot: {e_up}. N42 fix: falling back to a new post instead.")
                run_outcome.note("pace", f"update slot error: {e_up}; falling back to new post (N42)")
            if update_done and pace_mode == "update":
                break
            if update_done:
                print("[PACE] Dual slot: update half done; continuing to publish one new post in this run.")
            # N42 fix: an update-slot miss (nothing due, or safety-blocked) no longer ends the run;
            # fall through to the normal candidate-queue new-post path below.

        if not candidate_queue:
            shortfall = MAX_POSTS_PER_RUN - published_count
            print(f"\n[REPLENISH] Candidate queue empty ({published_count}/{MAX_POSTS_PER_RUN} published). Backfilling {shortfall} topic(s) from autonomous fallback engine...")
            try:
                from research.fallback_topics import get_fallback_topics
                replenish_items = get_fallback_topics(count_needed=shortfall + 2)
                for r_item in replenish_items:
                    r_ent = r_item.get("company", "")
                    if r_ent and any(is_entity_match(r_ent, be) for be in batch_entities):
                        continue
                    candidate_queue.append(r_item)
                    if r_ent:
                        batch_entities.add(r_ent)
                    print(f"[REPLENISH INJECTED] '{r_item.get('title')[:60]}' (Entity: {r_ent})")
            except Exception as re_err:
                print(f"[WARN] Replenish failed: {re_err}")
            if not candidate_queue and recovery:
                candidate_queue.extend(_fresh_evergreen(3, batch_entities))

            if not candidate_queue:
                # Claude Orders (17 Oct): A NEW slot with no good IPO topic may swap with an update slot (still <= 8 new)
                print("[SWAP] Candidate queue empty: attempting to swap NEW slot with an active IPO living update...")
                try:
                    from publisher.living_article import refresh_active_ipo_living_article
                    updated_info = refresh_active_ipo_living_article()
                    if updated_info:
                        wp_id = updated_info.get("id")
                        title = updated_info.get("title", "")
                        reason_desc = updated_info.get("reason", "swapped new slot for living update")
                        pace.log_published(title, wp_id, "living-update", reason_desc)
                        run_outcome.note_published(wp_id, f"[LIVING UPDATE] {title}")
                        newly_published.append({"id": wp_id, "title": f"[LIVING UPDATE] {title}", "link": updated_info.get("url", "")})
                        published_count += 1
                        print(f"[OK] Successfully swapped NEW slot with living update on post #{wp_id} ('{title}')")
                    else:
                        print("[WARN] No candidate topics available and no active IPO update due. Exiting publish loop.")
                except Exception as e_swap:
                    print(f"[WARN] Swap attempt failed: {e_swap}")
                break


        item = candidate_queue.pop(0)
        if pace_mode == "cap-exempt" and (is_fallback_item(item) or not rules.looks_like_hard_news(item)):
            print(f"[PACE] Daily cap reached: '{(item.get('title') or '')[:60]}' is not breaking IPO news; not generated.")
            continue
        curr_story_num = published_count + 1
        print(f"\n--- Processing Story {curr_story_num}/{MAX_POSTS_PER_RUN} (Attempt {attempts}/{max_attempts}) ---")
        print(f"Source: {item.get('source')} | Title: {item.get('title')[:60]}...")

        # Stale source story: the quality gate would hold the article as a draft, so don't spend tokens on it.
        stale = stale_reason(item)
        if stale:
            print(f"[SKIP STALE] {stale}: '{(item.get('title') or '')[:60]}' not generated.")
            rules.log_skip(item.get("title", ""), stale, source_url=item.get("url", ""))
            continue

        # Off-mission topic: European equities, investor biography, or generic global macro
        ok_mission, mission_why = rules.check_off_mission_topic(item.get("title", ""), item.get("summary", ""))
        if not ok_mission:
            print(f"[SKIP OFF-MISSION] {mission_why}: '{(item.get('title') or '')[:60]}' not generated.")
            rules.log_skip(item.get("title", ""), mission_why, source_url=item.get("url", ""))
            continue

        # A. AI Content Generation Grounded in Verified Dossier
        dossier = item.get("verified_dossier")
        article_data = generate_article(item, dossier=dossier)
        if not article_data:
            consecutive_gen_failures += 1
            print("[!] Skipping: AI generation returned empty result.")
            rules.log_skip(item.get("title", ""), "AI generation returned no article", source_url=item.get("url", ""))
            if consecutive_gen_failures >= 3:
                print("[WARN] 3 consecutive AI generation failures across all providers. Aborting cycle to avoid retry storm.")
                break
            continue
        consecutive_gen_failures = 0

        # Pre-publish fact & format validation
        is_valid, val_msg = validate_article_facts(article_data, dossier, source_item=item)
        if not is_valid:
            print(f"[!] Validation failed for {item.get('title')[:50]}: {val_msg}. Retrying with next topic.")
            rules.log_skip(item.get("title", ""), f"fact validation failed: {val_msg}", source_url=item.get("url", ""))
            continue

        title = article_data.get("title", item.get("title"))
        category = article_data.get("category", "IPO News & Analysis")
        tags = article_data.get("tags", ["IPO", "Stock Market", "Investment"])
        excerpt = article_data.get("excerpt", "")
        content_html = article_data.get("content_html", "")
        image_query = article_data.get("image_query", title)
        entity_name = dossier.get("entity") if dossier else ""
        skills_ran = article_data.get("_skills_executed", [])
        if skills_ran:
            print(f"[SKILLS] Executed: {', '.join(skills_ran)} | Editor Score: {article_data.get('_editor_score', 'N/A')}/10")

        # Hard gate: Block generation failure phrases, refusal text, insufficient length, or low financial relevance
        ok_gen, gen_why = rules.check_generation_failure(title, content_html)
        if not ok_gen:
            print(f"[BLOCKED GENERATION FAILURE] {gen_why}: '{title[:60]}'")
            rules.log_skip(title, f"BLOCKED_FAILURE_MESSAGE: {gen_why}", entity_name, source_url=item.get("url", ""))
            continue

        # Pre-publish collision check: Ensure title or entity was not published by a concurrent process
        if is_duplicate(item.get("url", ""), title, entity=entity_name):
            print(f"[BLOCKED COLLISION] Title '{title[:50]}' was already published. Retrying with next topic.")
            rules.log_skip(title, "duplicate of a post published in the last hours (title / company)", entity_name,
                           source_url=item.get("url", ""))
            continue

        # Already-listed check: Prevent already listed companies from being published as upcoming IPOs
        ok_not_listed, listed_why = rules.check_not_already_listed(title, content_html, entity_name, category)
        if not ok_not_listed:
            print(f"[BLOCKED ALREADY LISTED] {listed_why}")
            rules.log_skip(title, listed_why, entity_name, source_url=item.get("url", ""))
            continue

        # Same IPO / company in the last 48 h: only with a new milestone fact (quality/publish_rules.py)
        ok, why, details = rules.check_same_company(title, content_html, entity_name,
                                                    rules.recent_site_posts(rules.same_company_hours()))
        if not ok:
            rules.log_skip(title, why, entity_name, details, item.get("url", ""))
            continue
        if why:
            print(f"[RULES] Same company covered recently, allowed: {why}")
        exempt_reason = ""
        if pace_mode == "cap-exempt":
            hard = rules.hard_new_facts(title, content_html, entity_name,
                                        rules.recent_site_posts(rules.same_company_hours()), category)
            if not hard:
                rules.log_skip(title, "daily cap reached and no new hard IPO fact (allotment / listing / final "
                               "subscription / price band) for a cap-exempt post", entity_name,
                               source_url=item.get("url", ""))
                continue
            exempt_reason = "new hard fact: " + ", ".join(hard)

        # 1. Detect stock ticker and inject real-time LTP snapshot card & historical price chart
        detected_sym = detect_ticker(title, item.get("summary", ""))
        ticker_widget_html = ""
        inline_chart_html = ""

        if detected_sym:
            quote_data = fetch_live_quote(detected_sym)
            if quote_data:
                # Reconcile sentiment vs real-time price change (Zero contradictory headlines)
                pct = quote_data.get("pct_change", 0.0)
                is_bullish = any(w in title.lower() for w in ["surge", "surging", "surges", "jumps", "jump", "rallies", "rally", "soars", "skyrockets", "multibagger"])
                is_bearish = any(w in title.lower() for w in ["fall", "falls", "slips", "slip", "drops", "drop", "plunges", "plunge", "tanks", "crashes", "crash"])

                if is_bullish and pct < -0.5:
                    title = re.sub(r"\b(are surging|is surging|surges|surging|jumps|rallies|soars)\b", "in Focus", title, flags=re.I)
                    print(f"[SENTIMENT RECONCILED] Adjusted title to reflect market reality ({pct:+.2f}%): '{title}'")
                elif is_bearish and pct > 0.5:
                    title = re.sub(r"\b(falls|slips|drops|plunges|tanks)\b", "in Focus", title, flags=re.I)
                    print(f"[SENTIMENT RECONCILED] Adjusted title to reflect market reality ({pct:+.2f}%): '{title}'")

                ticker_widget_html = generate_live_ticker_card_html(quote_data, company_display=title.split(":")[0].strip())
                print(f"[OK] Fetched real-time LTP for {detected_sym}: Rs.{quote_data['ltp']} ({quote_data['pct_change']:+.2f}%)")

            # Generate real historical price trend chart via headless Matplotlib engine (Rule 1: Never fake charts)
            try:
                from media.chart_generator import generate_price_trend_chart
                chart_slug = slugify(f"{title}-price-trend")[:45]
                chart_path = DATA_DIR / f"{chart_slug}.png"
                company_label = title.split(":")[0].strip()
                chart_title = f"{company_label} — 1-Month Price Trend"
                rendered_chart = generate_price_trend_chart(detected_sym, chart_title, chart_path, period="1mo")
                if rendered_chart and rendered_chart.exists():
                    chart_asset = upload_media_asset(rendered_chart, alt_text=chart_title)
                    if chart_asset and chart_asset.get("url"):
                        chart_url = chart_asset["url"]
                        inline_chart_html = f"""
<figure class="wp-block-image size-large" style="margin: 28px 0; text-align: left;">
  <img src="{chart_url}" alt="{chart_title}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.15);" />
  <figcaption style="font-size: 0.82rem; color: #94a3b8; margin-top: 8px; text-align: left;">
    {chart_title} <span style="display: block; font-size: 0.74rem; color: #64748b; margin-top: 2px;">Data Source: NSE / BSE Historical Market Feeds (Matplotlib Engine)</span>
  </figcaption>
</figure>
"""
                        print(f"[OK] Uploaded and linked real-data price chart to article (URL: {chart_url})")
            except Exception as ce:
                print(f"[INFO] Price trend chart generation skipped: {ce}")

        if ticker_widget_html:
            if "<h2" in content_html:
                parts = content_html.split("<h2", 1)
                content_html = parts[0] + "\n" + ticker_widget_html + "\n<h2" + parts[1]
            else:
                content_html = ticker_widget_html + "\n" + content_html

        # 2. Embed contextual human-captured reference image with caption inside article body
        inline_photo_html = get_inline_reference_html(title, category, search_hint=image_query)
        if inline_photo_html:
            if "</h2>" in content_html:
                parts = content_html.split("</h2>", 1)
                content_html = parts[0] + "</h2>\n" + inline_photo_html + "\n" + parts[1]
            else:
                content_html = inline_photo_html + "\n" + content_html

        # 3. Embed real historical price chart below the second heading if available
        if inline_chart_html:
            headings = content_html.split("</h2>")
            if len(headings) >= 3:
                content_html = headings[0] + "</h2>" + headings[1] + "</h2>\n" + inline_chart_html + "\n" + "</h2>".join(headings[2:])
            else:
                content_html = content_html + "\n" + inline_chart_html

        # 4. Final Dark-Mode and Typography Sanitization
        content_html = sanitize_html_for_dark_mode(content_html)

        print(f"[OK] AI Article Generated: '{title}' ({len(content_html)} chars)")

        # A2. Pre-publish quality & compliance gate (quality/prepublish_gate.py):
        # auto-removes verdict boxes / fake verification claims / placeholder tables, then checks
        # freshness, facts against api.ipobulletin.com, advice language and duplicates.
        post_status = PUBLISH_STATUS
        hold_reasons = []
        try:
            from quality.prepublish_gate import review_article
            gate = review_article(title=title, content_html=content_html, item=item, dossier=dossier, category=category)
            content_html = gate.html
            print(f"[QUALITY] {gate.summary()}")
            if gate.status == "reject":
                # Check if this post can be routed as an update to an existing canonical living post
                is_gen_failure = any("generation failure" in b for b in (gate.blocks or []))
                living_block = not is_gen_failure and any("update living post instead" in b for b in (gate.blocks or []))
                if living_block:
                    try:
                        from publisher.living_article import (
                            find_canonical_ipo_post, get_post_content, build_living_article_update, update_living_post
                        )
                        from content.dedup import extract_entity_from_title
                        target_entity = entity_name or extract_entity_from_title(title)
                        canonical = find_canonical_ipo_post(target_entity, max_days=30)
                        if canonical and canonical.get("id"):
                            wp_id = canonical["id"]
                            existing_content = get_post_content(wp_id)
                            if existing_content:
                                merged_content = build_living_article_update(existing_content, content_html)
                                from quality.publish_rules import hard_new_facts, looks_like_hard_news
                                facts_list = hard_new_facts(title, content_html, target_entity, [])
                                facts_changed = bool(facts_list or looks_like_hard_news(item))
                                what_changed_desc = f"Lifecycle update: {title}"
                                new_facts_str = ", ".join(facts_list) if facts_list else (title if facts_changed else "Lifecycle progress")
                                if living_updates_count >= MAX_LIVING_UPDATES_PER_RUN:
                                    print(f"[LIVING UPDATE] Cap reached ({living_updates_count}/{MAX_LIVING_UPDATES_PER_RUN}) for this run. Skipping living update for #{wp_id}.")
                                    rules.log_skip(title, f"living update cap reached ({MAX_LIVING_UPDATES_PER_RUN}/run)", target_entity, source_url=item.get("url", ""))
                                    continue
                                if update_living_post(
                                    wp_id,
                                    merged_content,
                                    facts_changed=facts_changed,
                                    existing_content=existing_content,
                                    what_changed=what_changed_desc,
                                    old_facts="Prior lifecycle milestone",
                                    new_facts=new_facts_str
                                ):
                                    print(f"[OK] Routed incremental story to living post #{wp_id} for '{target_entity}'.")
                                    living_updates_count += 1
                                    pace.log_published(title, wp_id, "living-update", "incremental lifecycle update")
                                    run_outcome.note_published(wp_id, f"[LIVING UPDATE] {title}")
                                    newly_published.append({"id": wp_id, "title": f"[LIVING UPDATE] {title}", "link": canonical.get("url", "")})
                                    # Living-article updates must not consume new-post slots
                                    if item.get("source") == "Hermes Editorial Directive":
                                        mark_hermes_directive_completed(item.get("company") or item.get("title"), wp_id, canonical.get("url", ""))
                                    continue
                    except Exception as e_living:
                        print(f"[WARN] Living article routing failed: {e_living}")
                print(f"[QUALITY] Skipping '{title[:60]}' - blocked by quality gate.")
                rules.log_skip(title, "quality gate: " + "; ".join(gate.blocks or gate.issues), entity_name,
                               source_url=item.get("url", ""))
                continue
            if gate.status == "draft":
                post_status = "draft"
                hold_reasons.append("quality gate: " + "; ".join(gate.issues or gate.blocks)[:160])
                print(f"[QUALITY] Saving '{title[:60]}' as DRAFT for human review.")
        except Exception as e_gate:
            print(f"[WARN] Quality gate unavailable ({e_gate}) - publishing with default status")

        # IPO articles need a primary source (NSE / BSE issue page, RHP / DRHP, SEBI); never invented
        # Every IPO date (open / close / allotment / listing / refund) must come from the dossier or exchange feed;
        # otherwise the article is held as a draft and the reason logged (work order A4).
        ok_dates, dates_why = rules.check_dates_grounded(title, content_html, category, item, dossier,
                                                         entity=entity_name)
        if not ok_dates:
            # When date check fails on feed data, fall back to confirmed dates from dossier or article generator and retry once before drafting
            print(f"[RULES] Date check failed ({dates_why}). Rebuilding article with strict grounding constraint and retrying once...")
            retry_item = dict(item)
            retry_item["summary"] = (item.get("summary") or "") + f"\nCRITICAL CORRECTION: Do not invent or include ungrounded date(s) ({dates_why}). Only use verified timeline dates from the dossier or explicitly state 'Pending announcement'."
            retry_art = generate_article(retry_item, dossier)
            if retry_art and retry_art.get("content_html"):
                retry_html = sanitize_html_for_dark_mode(retry_art["content_html"])
                ok_retry, retry_why = rules.check_dates_grounded(
                    retry_art.get("title") or title, retry_html, category, item, dossier, entity=entity_name
                )
                if ok_retry:
                    print("[RULES] Date gate passed after regeneration from confirmed dossier dates.")
                    content_html = retry_html
                    title = retry_art.get("title") or title
                    ok_dates = True
                else:
                    dates_why = retry_why
            if not ok_dates:
                post_status = "draft"
                hold_reasons.append(dates_why)
                rules.log_skip(title, dates_why, entity_name, source_url=item.get("url", ""))
                print(f"[RULES] {dates_why}")

        # A primary link is always added when one is known; PRIMARY_SOURCE_RULE decides what happens without one.
        rule = rules.primary_source_rule()
        content_html, ok, note = rules.ensure_primary_source(title, content_html, category, item, dossier,
                                                             entity=entity_name)
        if not ok and rule == "skip":
            rules.log_skip(title, note, entity_name, source_url=item.get("url", ""))
            continue
        if not ok and rule == "draft":
            post_status = "draft"
            hold_reasons.append(note)
            print(f"[RULES] {note} - saving as DRAFT")
        elif not ok:
            print(f"[RULES] {note} - published anyway (PRIMARY_SOURCE_RULE=off)")
        elif note.startswith("added"):
            print(f"[RULES] {note}")

        # B. Media / Featured Graphic (NDTV-style 3D plinth strictly on every third post across the website)
        slug = slugify(title)
        site_total = get_site_total_published_count()
        next_post_num = site_total + 1
        is_ndtv_style = (next_post_num % 3 == 0)
        if is_ndtv_style:
            print(f"[IMAGE CADENCE] Site Post #{next_post_num} (Every-Third-Post Trigger): Using NDTV-Style 3D Sector Plinth Engine.")
        else:
            print(f"[IMAGE CADENCE] Site Post #{next_post_num}: Using standard Brand Identity Card.")

        image_path = get_or_generate_image(
            title, category, slug, ticker=detected_sym, search_hint=image_query, is_ndtv_style=is_ndtv_style,
            article_text=content_html,
        )
        featured_media_id = None
        if image_path:
            from media.featured_image import image_alt_caption
            img_alt, img_caption = image_alt_caption(image_path, title, category)
            featured_media_id = upload_featured_image(image_path, alt_text=img_alt, caption=img_caption)
            if featured_media_id:
                print(f"[OK] Uploaded featured media (ID: {featured_media_id})")

        # Ensure excerpt conforms to 140-160 char target and derive AIOSEO focus keyword
        focus_keyword = ""
        try:
            from quality.seo_element_gate import repair_meta_description, build_focus_keyword
            excerpt = repair_meta_description(excerpt, title=title, entity=entity_name)
            focus_keyword = build_focus_keyword(title=title, entity=entity_name, category=category)
        except Exception:
            pass

        # C. Publish Post
        post_result = publish_post(
            title=title,
            content_html=content_html,
            category_name=category,
            tags=tags,
            excerpt=excerpt,
            featured_media_id=featured_media_id,
            status=post_status,
            slug=slug,
            focus_keyword=focus_keyword,
        )

        if post_result and post_status == "draft":
            # Held for review: recorded (so the same story isn't regenerated) but not a published post, so it
            # doesn't use this run's slot or the hourly pace; the loop moves on to the next candidate.
            wp_id = post_result.get("id")
            print(f"[DRAFT] Saved for review, not published: WP ID {wp_id}. Trying the next candidate.")
            run_outcome.note_draft(wp_id, "; ".join(hold_reasons) or "held for review")
            record_published(item.get("url", ""), title, wp_id, category, entity=entity_name, status="draft")
            continue
        if post_result:
            wp_id = post_result.get("id")
            wp_link = post_result.get("link")
            print(f"[OK] SUCCESSFULLY PUBLISHED! WP ID: {wp_id} | Link: {wp_link}")
            record_published(item.get("url", ""), title, wp_id, category, entity=entity_name)
            pace.log_published(title, wp_id, pace_mode or "regular", exempt_reason)
            run_outcome.note_published(wp_id, title)
            if item.get("evergreen"):
                from research import evergreen_bank
                evergreen_bank.mark_used(item.get("company") or item.get("title", ""))
            if pace_mode == "cap-exempt":
                print(f"[PACE] Published as cap-exempt ({exempt_reason})")
            # Hub pages (ipob-hubs plugin): tag the post with its IPO / stock / index terms.
            if os.getenv("HUB_TERMS", "on").lower() not in ("off", "0", "false", "no"):
                try:
                    from publisher.hub_terms import tag_published_post
                    tag_published_post(wp_id, title, content_html, company=entity_name or None, category=category)
                except Exception as e_hub:
                    print(f"[HUBS] hub tagging skipped: {type(e_hub).__name__}")
            newly_published.append({"id": wp_id, "title": title, "link": wp_link})
            if item.get("source") == "Hermes Editorial Directive":
                mark_hermes_directive_completed(item.get("company") or item.get("title"), wp_id, wp_link)
            published_count += 1
        else:
            print("[!] Failed to publish post to WordPress.")

    # 5. Summary & State Sync
    print("\n" + "=" * 60)
    print(f"  PIPELINE COMPLETE: {published_count} articles published.")
    print("=" * 60)

    # Give background SEO-ping threads (see publisher/wp_client.py) one bounded grace period
    # to finish before this process exits -- they were intentionally not awaited per-post so
    # they never eat into the per-post publish budget, but leaving them zero chance to finish
    # would silently drop the instant-indexing side effect on every single post.
    wait_for_pending_notifications(timeout=20.0)

    if published_count > 0:
        env_label = "cloud (github-actions)" if os.getenv("GITHUB_ACTIONS") else "localhost (pc)"
        print(f"\n[SYNC] Updating exchange handoff and synchronizing state to GitHub ({env_label})...")
        update_handoff_state(env_label, new_publishes=newly_published)
        if os.getenv("SKIP_GIT_SYNC") != "1":
            git_commit_and_push(env_label)

if __name__ == "__main__":
    run()
