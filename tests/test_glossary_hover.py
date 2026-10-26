"""Test for N27 §5 and N31 §8: Glossary hover preview and archive card visibility using Playwright."""
import os
import tempfile
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_glossary_hover_preview():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright not installed; skipping headless browser test")

    style_css = (REPO_ROOT / "wp-theme" / "ipobulletin-v4-409" / "style.css").as_uri()
    glossary_css = (REPO_ROOT / "wp-plugin" / "ipob-glossary" / "assets" / "glossary.css").as_uri()
    glossary_js = (REPO_ROOT / "wp-plugin" / "ipob-glossary" / "assets" / "glossary.js").as_uri()

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Glossary Hover Test</title>
    <link rel="stylesheet" href="{style_css}">
    <link rel="stylesheet" href="{glossary_css}">
</head>
<body style="padding: 60px;">
    <article class="entry-content" style="max-width: 680px; margin: 0 auto; font-size: 16px; line-height: 1.6;">
        <h1>IPO Allocation Mechanisms</h1>
        <p>
            When applying for shares, institutional participation is heavily influenced by the
            <a href="/glossary/anchor-investor/" class="ipob-term" data-term="anchor-investor" style="color:#0073aa; text-decoration:underline;">Anchor Investor</a>
            bidding tranche completed prior to the retail subscription opening date.
        </p>
    </article>

    <div class="ipob-terms-data" hidden>
        <div class="ipob-term-data" data-term="anchor-investor" data-title="Anchor Investor" data-kind="term">
            <span class="ipob-term-short">An institutional buyer allocated shares a day before the public IPO opens to build book confidence and anchor demand.</span>
        </div>
    </div>

    <script>
        window.IPOB_GLOSSARY_TERMS = {{
            "anchor-investor": {{
                "title": "Anchor Investor",
                "short": "An institutional buyer allocated shares a day before the public IPO opens to build book confidence and anchor demand.",
                "kind": "term",
                "url": "/glossary/anchor-investor/"
            }}
        }};
    </script>
    <script src="{glossary_js}"></script>
</body>
</html>"""

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_content)
        temp_file_path = f.name

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
            except Exception as e:
                pytest.skip(f"Could not launch Chromium: {e}")

            # Desktop 1280px
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            file_url = Path(temp_file_path).as_uri()
            page.goto(file_url)

            link = page.locator(".ipob-term")
            assert link.is_visible()

            card = page.locator(".ipob-glossary-card")
            assert card.get_attribute("aria-hidden") == "true"

            link.hover()
            page.wait_for_timeout(300)

            assert card.get_attribute("aria-hidden") == "false"
            assert card.is_visible()

            title = page.locator(".ipob-card-title").inner_text()
            assert title == "Anchor Investor"

            short_text = page.locator(".ipob-card-short").inner_text()
            word_count = len(short_text.split())
            assert 15 <= word_count <= 35, f"Expected 18-30 words, got {word_count}: '{short_text}'"

            read_more = page.locator(".ipob-card-readmore")
            assert read_more.is_visible()
            assert "Read full entry" in read_more.inner_text()
            assert "/glossary/anchor-investor/" in (read_more.get_attribute("href") or "")

            # Mobile 390px
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto(file_url)
            link_m = page_mobile.locator(".ipob-term")
            assert link_m.is_visible()
            link_m.hover()
            page_mobile.wait_for_timeout(300)
            card_m = page_mobile.locator(".ipob-glossary-card")
            assert card_m.is_visible()

            browser.close()
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


def test_archive_card_visibility_desktop_and_mobile():
    """Verify archive card visibility, height, and title link at 1280px desktop and 390px phone."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright not installed; skipping headless browser test")

    style_css = (REPO_ROOT / "wp-theme" / "ipobulletin-v4-409" / "style.css").as_uri()

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Archive Card Visibility Test</title>
    <link rel="stylesheet" href="{style_css}">
</head>
<body style="padding: 20px; background: var(--bg-page, #f8fafc);">
    <div class="archive-grid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px;">
        <article class="archive-card ipo-card" data-post-id="101">
            <div class="archive-card-media" style="height: 120px; background: #e2e8f0;"></div>
            <div class="archive-card-body" style="padding: 16px;">
                <div class="archive-card-meta">
                    <span class="badge badge-teal">IPO Analysis</span>
                    <span class="archive-card-date">26 Oct 2026</span>
                </div>
                <h3 class="archive-card-title ipo-name">
                    <a href="https://ipobulletin.com/test-ipo-guide/">Comprehensive Guide to Indian IPO Valuation</a>
                </h3>
            </div>
        </article>
    </div>
</body>
</html>"""

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_content)
        temp_file_path = f.name

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(headless=True)
            except Exception as e:
                pytest.skip(f"Could not launch Chromium: {e}")

            # Desktop 1280px
            page_d = browser.new_page(viewport={"width": 1280, "height": 800})
            file_url = Path(temp_file_path).as_uri()
            page_d.goto(file_url)

            card_d = page_d.locator(".archive-card")
            assert card_d.is_visible()
            box_d = card_d.bounding_box()
            assert box_d is not None
            assert box_d["height"] >= 200, f"Desktop card height {box_d['height']} < 200px"

            title_d = page_d.locator(".archive-card-title a")
            assert title_d.is_visible()
            assert "Comprehensive Guide" in title_d.inner_text()

            # Mobile 390px
            page_m = browser.new_page(viewport={"width": 390, "height": 844})
            page_m.goto(file_url)

            card_m = page_m.locator(".archive-card")
            assert card_m.is_visible()
            box_m = card_m.bounding_box()
            assert box_m is not None
            assert box_m["height"] >= 200, f"Mobile card height {box_m['height']} < 200px"

            title_m = page_m.locator(".archive-card-title a")
            assert title_m.is_visible()
            assert "Comprehensive Guide" in title_m.inner_text()

            browser.close()
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
