"""Test for N27 §5: Glossary hover preview using Playwright headless browser."""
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

    style_css = (REPO_ROOT / "wp-theme" / "ipobulletin-v4" / "style.css").as_uri()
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

            page = browser.new_page(viewport={"width": 1280, "height": 800})
            file_url = Path(temp_file_path).as_uri()
            page.goto(file_url)

            link = page.locator(".ipob-term")
            assert link.is_visible()

            card = page.locator(".ipob-glossary-card")
            # Card should initially be hidden
            assert card.get_attribute("aria-hidden") == "true"

            # Hover over the glossary link
            link.hover()
            page.wait_for_timeout(300)

            # Assert card is visible and aria-hidden is false
            assert card.get_attribute("aria-hidden") == "false"
            assert card.is_visible()

            # Verify card content
            title = page.locator(".ipob-card-title").inner_text()
            assert title == "Anchor Investor"

            short_text = page.locator(".ipob-card-short").inner_text()
            word_count = len(short_text.split())
            assert 15 <= word_count <= 35, f"Expected 18-30 words, got {word_count}: '{short_text}'"

            # Verify read more link
            read_more = page.locator(".ipob-card-readmore")
            assert read_more.is_visible()
            assert "Read full entry" in read_more.inner_text()
            assert "/glossary/anchor-investor/" in (read_more.get_attribute("href") or "")

            # Save screenshot in n27/
            n27_dir = REPO_ROOT / "n27"
            n27_dir.mkdir(exist_ok=True)
            screenshot_path = n27_dir / "glossary_hover_preview.png"
            page.screenshot(path=str(screenshot_path))
            assert screenshot_path.exists()
            assert screenshot_path.stat().st_size > 1000

            browser.close()
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
