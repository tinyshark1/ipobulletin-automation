"""
Immediate On-Demand Publisher for IPOBulletin.com.

Usage in PowerShell:
    python publish_now.py                      # Publishes 1 top verified story immediately
    python publish_now.py "Tata Capital"       # Instantly researches, verifies, and publishes for a specific company/topic
    python publish_now.py "IRFC" "OFS Review"  # Custom headline / topic targeting
"""

import sys
import re
import os
from pathlib import Path
from datetime import datetime

# Setup project root and unbuffered utf-8 output
BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from config import PUBLISH_STATUS, DATA_DIR
from publisher.wp_client import test_connection, publish_post, upload_featured_image, upload_media_asset, wait_for_pending_notifications
from content.dedup import is_duplicate, record_published
from content.article_generator import generate_article, validate_article_facts, sanitize_html_for_dark_mode
from media.featured_image import get_or_generate_image, get_inline_reference_html
from research.verifier import verify_and_ground_topic
from research.market_data import detect_ticker, fetch_live_quote, generate_live_ticker_card_html
from content.hermes_connector import fetch_hermes_pending_directives, mark_hermes_directive_completed
from content.cloud_local_sync import update_handoff_state, git_commit_and_push

def slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "-", cleaned).strip("-")

def publish_single(target_topic: str = None):
    print("=" * 65)
    print("  IPOBULLETIN.COM — IMMEDIATE ON-DEMAND PUBLISHER")
    print("=" * 65)

    # 1. Test WordPress Connection
    print("\n[1/4] Verifying WordPress connection...")
    conn = test_connection()
    if not conn.get("success"):
        print(f"[!] WordPress connection failed: {conn.get('error')}")
        return False
    print(f"[OK] Connected to WordPress as: {conn.get('user')} (ID: {conn.get('id')})")

    # 2. Determine Story to Process
    selected_item = None
    if target_topic:
        print(f"\n[2/4] Targeting on-demand topic: '{target_topic}'")
        is_ipo_req = "ipo" in target_topic.lower()
        clean_company = re.sub(r"\bIPO\b", "", target_topic, flags=re.IGNORECASE).strip()
        item = {
            "source": "On-Demand Editorial Request",
            "company": clean_company or target_topic,
            "title": f"{target_topic}: Valuation Analysis, GMP & Listing Metrics" if is_ipo_req else f"{target_topic} Shares: Valuation Analysis & Key Catalysts",
            "summary": f"In-depth analysis, valuation multiples, balance sheet health and market outlook for {target_topic}.",
            "url": f"https://ipobulletin.com/on-demand/{slugify(target_topic)}",
        }
        verified, rej_reason, dossier = verify_and_ground_topic(item)
        if not verified:
            print(f"[!] Topic '{target_topic}' could not be verified across primary financial sources.")
            print(f"[!] Reason: {rej_reason}")
            return False
        item["verified_dossier"] = dossier
        selected_item = item
    else:
        print("\n[2/4] Scanning Hermes inbox and trending financial media for top priority...")
        hermes_items = fetch_hermes_pending_directives()
        if hermes_items:
            print(f"[HERMES] Found {len(hermes_items)} pending directive(s). Taking top directive!")
            selected_item = hermes_items[0]
            # Cross-verify Hermes directive
            verified, rej_reason, dossier = verify_and_ground_topic(selected_item)
            if verified:
                selected_item["verified_dossier"] = dossier
            else:
                print(f"[WARN] Hermes directive verification note: {rej_reason}")
                selected_item["verified_dossier"] = dossier
        else:
            from research.trending_scraper import get_google_trends_topics
            from research.google_news import get_all_google_news_topics
            from research.rss_fetcher import get_all_rss_articles
            from research.social_pulse import get_social_trending_topics
            from content.dedup import filter_unprocessed_articles

            trending = get_google_trends_topics()
            buzzing = get_all_google_news_topics()
            rss = get_all_rss_articles()
            social = get_social_trending_topics()
            all_found = trending + buzzing + rss + social

            for cand in all_found:
                v, rej_reason, dos = verify_and_ground_topic(cand)
                if v:
                    cand["verified_dossier"] = dos
                    selected_item = cand
                    break

    if not selected_item:
        print("[!] No verified topics found to publish right now.")
        return False

    # 3. Generate Content & Visuals
    print(f"\n[3/4] Generating AI article and sourcing visuals for: {selected_item.get('title')[:60]}...")
    dossier = selected_item.get("verified_dossier")
    article_data = generate_article(selected_item, dossier=dossier)
    if not article_data:
        print("[!] Content generation failed.")
        return False

    is_valid, val_msg = validate_article_facts(article_data, dossier, source_item=selected_item)
    if not is_valid:
        print(f"[!] Validation gate rejected article: {val_msg}")
        return False

    title = article_data.get("title", selected_item.get("title"))
    category = article_data.get("category", "IPO News & Analysis")
    tags = article_data.get("tags", ["IPO", "Stock Market", "Investment"])
    excerpt = article_data.get("excerpt", "")
    content_html = article_data.get("content_html", "")
    image_query = article_data.get("image_query", title)

    # LTP Snapshot Card & Real Price Chart
    detected_sym = detect_ticker(title, selected_item.get("summary", ""))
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
            print(f"[OK] Fetched live price for {detected_sym}: Rs.{quote_data['ltp']} ({quote_data['pct_change']:+.2f}%)")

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

    # Inline reference photo
    inline_photo_html = get_inline_reference_html(title, category, search_hint=image_query)
    if inline_photo_html:
        if "</h2>" in content_html:
            parts = content_html.split("</h2>", 1)
            content_html = parts[0] + "</h2>\n" + inline_photo_html + "\n" + parts[1]
        else:
            content_html = inline_photo_html + "\n" + content_html

    # Embed real historical price chart below the second heading if available
    if inline_chart_html:
        headings = content_html.split("</h2>")
        if len(headings) >= 3:
            content_html = headings[0] + "</h2>" + headings[1] + "</h2>\n" + inline_chart_html + "\n" + "</h2>".join(headings[2:])
        else:
            content_html = content_html + "\n" + inline_chart_html

    content_html = sanitize_html_for_dark_mode(content_html)

    # Featured image
    slug = slugify(title)
    image_path = get_or_generate_image(title, category, slug, ticker=detected_sym, search_hint=image_query)
    featured_media_id = None
    if image_path:
        from media.featured_image import image_alt_caption
        img_alt, img_caption = image_alt_caption(image_path, title, category)
        featured_media_id = upload_featured_image(image_path, alt_text=img_alt, caption=img_caption)
        if featured_media_id:
            print(f"[OK] Uploaded featured media card (ID: {featured_media_id})")

    # 4. Publish to WordPress
    print("\n[4/4] Publishing directly to ipobulletin.com...")
    entity_name = dossier.get("entity") if dossier else ""
    if is_duplicate(selected_item.get("url", ""), title, entity=entity_name):
        print(f"[!] Aborting: '{title}' is already published on WordPress or local DB.")
        return False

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
        print("\n" + "=" * 65)
        print(f"  SUCCESSFULLY PUBLISHED IMMEDIATELY!")
        print(f"  Post ID  : {wp_id}")
        print(f"  Live URL : {wp_link}")
        print("=" * 65)

        record_published(selected_item.get("url", ""), title, wp_id, category, entity=entity_name)
        if selected_item.get("source") == "Hermes Editorial Directive":
            mark_hermes_directive_completed(selected_item.get("company") or selected_item.get("title"), wp_id, wp_link)

        # Sync back to GitHub
        env_label = "localhost (on-demand)"
        update_handoff_state(env_label, new_publishes=[{"id": wp_id, "title": title, "link": wp_link}])
        git_commit_and_push(env_label)
        wait_for_pending_notifications(timeout=20.0)
        return True
    else:
        print("[!] Publication failed.")
        return False

if __name__ == "__main__":
    if "--image-test" in sys.argv:
        from media.scene_image_engine import run_image_test
        args = [a for a in sys.argv[1:] if a != "--image-test"]
        title_arg = " ".join(args).strip() if args else None
        sys.exit(run_image_test(title_arg))
    target = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else None
    publish_single(target)
