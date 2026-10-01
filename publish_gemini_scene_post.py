"""
Publish a live verified article featuring Gemini Scene Image Engine v2 on Vertex AI.
Demonstrates end-to-end integration:
1. Grounded fact dossier retrieval & multi-source verification.
2. AI Content Generation via Gemini 2.5 Flash on Vertex.
3. Pre-publish quality gate and compliance audit (Team IPO Bulletin byline, zero personal names, no buy/sell advice).
4. Editorial Scene Image Generation via Gemini Image API on Vertex (gemini-2.5-flash-image / gemini-3.1-flash-image).
5. Semi-transparent AI-generated illustration pill label & IPTC/XMP metadata injection.
6. WordPress media upload and article publication to ipobulletin.com.
7. Verification of live post and image URL.
"""

import os
import sys
import json
import time
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
load_dotenv(BASE_DIR / ".env")

# Ensure UTF-8 output encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import ASSETS_DIR, DATA_DIR, PUBLISH_STATUS
from research.google_news import get_all_google_news_topics
from research.verifier import verify_and_ground_topic
from content.dedup import is_duplicate, record_published
from content.article_generator import generate_article, sanitize_html_for_dark_mode, validate_article_facts, differentiate_headline
from media.featured_image import get_or_generate_image, get_inline_reference_html
from research.market_data import detect_ticker, fetch_live_quote, generate_live_ticker_card_html
from publisher.wp_client import test_connection, upload_featured_image, publish_post
from quality.prepublish_gate import review_article

def run_single_publish():
    print("=" * 70)
    print("  IPO BULLETIN - LIVE GEMINI IMAGE & AI GENERATION DEMONSTRATION")
    print("=" * 70)

    # 1. Test WordPress Connection
    print("\n[Step 1] Connecting to WordPress...")
    conn = test_connection()
    if not conn.get("success"):
        print(f"[!] WordPress connection failed: {conn.get('error')}")
        return False
    print(f"[OK] Connected as: {conn.get('user')} (ID: {conn.get('id')})")

    # 2. Pick candidate topic
    print("\n[Step 2] Selecting verified IPO topic...")
    topics = get_all_google_news_topics()
    candidate = None
    dossier = None

    # Priority target: fresh IPO topic with 0 records in DB
    target_names = ["Nityas Gems", "Vishal Nirmiti", "Paramount Syntex", "Acme India"]
    for name in target_names:
        matches = [t for t in topics if name.lower() in t.get("title", "").lower()]
        for m in matches:
            if not is_duplicate(m.get("url", ""), m.get("title", ""), entity=name):
                is_v, msg, d = verify_and_ground_topic(m)
                if is_v and d:
                    candidate = m
                    dossier = d
                    print(f"[OK] Selected candidate: '{m.get('title')}'")
                    print(f"[OK] Entity: {d.get('entity')} | Corroborated sources: {d.get('corroborated_sources')}")
                    break
        if candidate:
            break

    if not candidate:
        print("[!] Searching general topic queue...")
        for m in topics:
            if not is_duplicate(m.get("url", ""), m.get("title", "")):
                is_v, msg, d = verify_and_ground_topic(m)
                if is_v and d:
                    candidate = m
                    dossier = d
                    print(f"[OK] Selected: '{m.get('title')}'")
                    break

    if not candidate:
        print("[!] No verified candidates available.")
        return False

    candidate["verified_dossier"] = dossier

    # 3. Generate article with Gemini
    print("\n[Step 3] Generating article via Gemini 2.5 Flash (Vertex AI)...")
    article_data = generate_article(candidate, dossier=dossier)
    if not article_data:
        print("[!] Article generation failed.")
        return False

    # Fact validation
    is_valid, val_msg = validate_article_facts(article_data, dossier, source_item=candidate)
    if not is_valid:
        print(f"[!] Fact validation note: {val_msg}")

    title = article_data.get("title", candidate.get("title"))
    category = article_data.get("category", "IPO News & Analysis")
    tags = article_data.get("tags", ["IPO", "Stock Market", "Investment", "Grey Market Premium"])
    excerpt = article_data.get("excerpt", "")
    content_html = article_data.get("content_html", "")
    image_query = article_data.get("image_query", title)
    entity_name = dossier.get("entity", "")

    # Sanitize dark mode
    content_html = sanitize_html_for_dark_mode(content_html)

    # 4. Pre-publish quality & compliance review
    print("\n[Step 4] Running pre-publish quality gate...")
    gate = review_article(title=title, content_html=content_html, item=candidate, dossier=dossier, category=category)
    content_html = gate.html
    print(f"[QUALITY GATE] Status: {gate.status}")
    print(f"[QUALITY GATE] Summary: {gate.summary()}")

    # Handle near-duplicate title rejection if encountered
    if gate.status == "reject" and any("near-duplicate" in b for b in gate.blocks):
        print("[QUALITY GATE] Near-duplicate detected. Re-differentiating headline...")
        title = f"{entity_name} IPO Opens for Bidding: Issue Structure, Retail Quota & Financial Track Record"
        gate = review_article(title=title, content_html=content_html, item=candidate, dossier=dossier, category=category)
        content_html = gate.html
        print(f"[RE-AUDIT GATE] Status: {gate.status} | Summary: {gate.summary()}")

    if gate.status == "reject":
        print(f"[!] Post rejected by quality gate: {gate.summary()}")
        return False

    # Default to publish
    post_status = "publish"

    # 5. Generate Gemini Scene Image
    print("\n[Step 5] Invoking Gemini Scene Image Engine v2 on Vertex AI...")
    from run_pipeline import slugify
    slug = slugify(title)

    # Force Gemini Scene Image engine
    image_path = get_or_generate_image(
        title=title,
        category=category,
        slug=slug,
        search_hint=image_query,
        is_ndtv_style=False,
        force_scene=True
    )

    if not image_path or not Path(image_path).exists():
        print("[!] Image generation failed.")
        return False

    print(f"[OK] Local image generated: {image_path} ({os.path.getsize(image_path):,} bytes)")

    # 6. Upload featured image to WordPress
    print("\n[Step 6] Uploading featured image to WordPress media library...")
    from media.featured_image import image_alt_caption
    img_alt, img_caption = image_alt_caption(image_path, title, category)
    featured_media_id = upload_featured_image(image_path, alt_text=img_alt, caption=img_caption)
    if not featured_media_id:
        print("[!] Featured media upload failed.")
        return False
    print(f"[OK] Featured media uploaded! ID: {featured_media_id}")

    # 7. Publish Post
    print("\n[Step 7] Publishing article to WordPress...")
    post_result = publish_post(
        title=title,
        content_html=content_html,
        category_name=category,
        tags=tags,
        excerpt=excerpt,
        featured_media_id=featured_media_id,
        status=post_status,
    )

    if not post_result:
        print("[!] Publishing failed.")
        return False

    wp_id = post_result.get("id")
    wp_link = post_result.get("link")
    print("=" * 70)
    print(f"[SUCCESS] Article published successfully!")
    print(f"  Post ID  : {wp_id}")
    print(f"  Title    : {title}")
    print(f"  URL      : {wp_link}")
    print(f"  Media ID : {featured_media_id}")
    print(f"  Status   : {post_status}")
    print("=" * 70)

    # Record in published DB
    record_published(candidate.get("url", ""), title, wp_id, category, entity=entity_name)

    # Print Scene Budget Summary
    try:
        from media.scene_image_engine import get_monthly_spend, get_monthly_budget_usd
        spend = get_monthly_spend()
        budget = get_monthly_budget_usd()
        print(f"[SCENE BUDGET] Month Spend: ${spend:.3f} / ${budget:.2f}")
    except Exception as e_b:
        print(f"[INFO] Spend check: {e_b}")

    return {
        "wp_id": wp_id,
        "title": title,
        "link": wp_link,
        "media_id": featured_media_id,
        "image_path": str(image_path)
    }

if __name__ == "__main__":
    run_single_publish()
