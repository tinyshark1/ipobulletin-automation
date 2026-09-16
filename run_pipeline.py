"""Master Pipeline Runner for IPO Bulletin AI Content Engine."""

import sys
import os
import re
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from config import MAX_POSTS_PER_RUN, PUBLISH_STATUS
from research.rss_fetcher import get_all_rss_articles
from research.google_news import get_all_google_news_topics
from research.trending_scraper import get_google_trends_topics
from research.verifier import verify_and_ground_topic
from content.dedup import is_duplicate, record_published
from content.article_generator import generate_article, sanitize_html_for_dark_mode, validate_article_facts
from media.featured_image import get_or_generate_image, get_inline_reference_html
from research.market_data import detect_ticker, fetch_live_quote, generate_live_ticker_card_html
from publisher.wp_client import test_connection, upload_featured_image, publish_post

def slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "-", cleaned).strip("-")

def run():
    print("=" * 60)
    print("  IPO BULLETIN AI CONTENT ENGINE - AUTOMATION PIPELINE")
    print("=" * 60)

    # 0. Synchronize with Cloud
    print("\n[0/5] Synchronizing latest cloud state from GitHub...")
    from content.cloud_local_sync import git_pull_latest, update_handoff_state, git_commit_and_push
    git_pull_latest()

    # 1. Test WordPress Connection
    print("\n[1/5] Testing WordPress API connection...")
    conn = test_connection()
    if not conn.get("success"):
        print(f"[!] WordPress connection failed: {conn.get('error')}")
        print("[!] Please verify your .env file credentials using 'python setup_credentials.py'")
        return
    print(f"[OK] Connected to WordPress as user: {conn.get('user')} (ID: {conn.get('id')})")

    # 2. Gather Research Data (Hermes Directives, Google Trends, Social Buzz, Breaking News & RSS)
    print("\n[2/5] Scanning trending topics, social buzz, financial media & Hermes inbox...")
    from content.hermes_connector import fetch_hermes_pending_directives, mark_hermes_directive_completed
    hermes_items = fetch_hermes_pending_directives()
    trending_items = get_google_trends_topics()
    google_items = get_all_google_news_topics()
    rss_items = get_all_rss_articles()
    
    total_found = len(hermes_items) + len(trending_items) + len(google_items) + len(rss_items)
    print(f"[OK] Found {len(hermes_items)} Hermes directives, {len(trending_items)} Google Trends topics, {len(google_items)} Buzzing News topics, and {len(rss_items)} RSS stories ({total_found} total)")

    # Prioritize Hermes editorial directives FIRST!
    all_items = hermes_items + trending_items + google_items + rss_items

    # 3. Deduplication and Multi-Source Fact Verification
    print("\n[3/5] Deduplicating and cross-verifying facts across primary financial sources...")
    fresh_items = []
    for item in all_items:
        url = item.get("url", "")
        title = item.get("title", "")
        if is_duplicate(url, title):
            continue

        # Ground truth verification across primary sources
        is_verified, reason, dossier = verify_and_ground_topic(item)
        if not is_verified:
            print(f"[REJECTED] {title[:60]}... -> {reason}")
            continue

        print(f"[VERIFIED] '{dossier.get('entity')}' corroborated across primary sources")
        item["verified_dossier"] = dossier
        fresh_items.append(item)
        if len(fresh_items) >= MAX_POSTS_PER_RUN:
            break

    print(f"[OK] Selected {len(fresh_items)} verified topics to process (Cap: {MAX_POSTS_PER_RUN})")

    if not fresh_items:
        print("[i] No new verified topics to publish right now. All caught up!")
        return

    # 4. Generate and Publish
    print("\n[4/5] Generating AI articles and publishing to ipobulletin.com...")
    published_count = 0
    newly_published = []

    for idx, item in enumerate(fresh_items, 1):
        print(f"\n--- Processing Story {idx}/{len(fresh_items)} ---")
        print(f"Source: {item.get('source')} | Title: {item.get('title')[:60]}...")

        # A. AI Content Generation Grounded in Verified Dossier
        dossier = item.get("verified_dossier")
        article_data = generate_article(item, dossier=dossier)
        if not article_data:
            print("[!] Skipping: AI generation returned empty result.")
            continue

        # Pre-publish fact & format validation
        is_valid, val_msg = validate_article_facts(article_data, dossier, source_item=item)
        if not is_valid:
            print(f"[!] Validation failed for {item.get('title')[:50]}: {val_msg}. Skipping publication.")
            continue

        title = article_data.get("title", item.get("title"))
        category = article_data.get("category", "IPO News & Analysis")
        tags = article_data.get("tags", ["IPO", "Stock Market", "Investment"])
        excerpt = article_data.get("excerpt", "")
        content_html = article_data.get("content_html", "")
        image_query = article_data.get("image_query", title)

        # 1. Detect stock ticker and inject real-time LTP snapshot card
        detected_sym = detect_ticker(title, item.get("summary", ""))
        ticker_widget_html = ""
        if detected_sym:
            quote_data = fetch_live_quote(detected_sym)
            if quote_data:
                ticker_widget_html = generate_live_ticker_card_html(quote_data, company_display=title.split(":")[0])
                print(f"[OK] Fetched real-time LTP for {detected_sym}: Rs.{quote_data['ltp']} ({quote_data['pct_change']:+.2f}%)")

        if ticker_widget_html:
            # Place live ticker card near the top, right before or after the first heading
            if "<h2" in content_html:
                parts = content_html.split("<h2", 1)
                content_html = parts[0] + "\n" + ticker_widget_html + "\n<h2" + parts[1]
            else:
                content_html = ticker_widget_html + "\n" + content_html

        # 2. Embed contextual human-captured reference image with caption inside article body
        inline_photo_html = get_inline_reference_html(title, category, search_hint=image_query)
        if "</h2>" in content_html:
            parts = content_html.split("</h2>", 1)
            content_html = parts[0] + "</h2>\n" + inline_photo_html + "\n" + parts[1]
        else:
            content_html = inline_photo_html + "\n" + content_html

        # 3. Final Dark-Mode and Typography Sanitization
        content_html = sanitize_html_for_dark_mode(content_html)

        print(f"[OK] AI Article Generated: '{title}' ({len(content_html)} chars)")

        # B. Media / Featured Graphic
        slug = slugify(title)
        image_path = get_or_generate_image(title, category, slug, ticker=detected_sym, search_hint=image_query)
        featured_media_id = None
        if image_path:
            featured_media_id = upload_featured_image(image_path, alt_text=title)
            if featured_media_id:
                print(f"[OK] Uploaded featured media (ID: {featured_media_id})")

        # C. Publish Post
        post_result = publish_post(
            title=title,
            content_html=content_html,
            category_name=category,
            tags=tags,
            excerpt=excerpt,
            featured_media_id=featured_media_id,
            status=PUBLISH_STATUS,
        )

        if post_result:
            wp_id = post_result.get("id")
            wp_link = post_result.get("link")
            print(f"[OK] SUCCESSFULLY PUBLISHED! WP ID: {wp_id} | Link: {wp_link}")
            record_published(item.get("url", ""), item.get("title", ""), wp_id, category)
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

    if published_count > 0:
        import os
        env_label = "cloud (github-actions)" if os.getenv("GITHUB_ACTIONS") else "localhost (pc)"
        print(f"\n[SYNC] Updating exchange handoff and synchronizing state to GitHub ({env_label})...")
        update_handoff_state(env_label, new_publishes=newly_published)
        git_commit_and_push(env_label)

if __name__ == "__main__":
    run()
