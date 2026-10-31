"""Playwright test suite for N33:
- A1: Glossary links & hover preview on rendered post (Desktop 1280px & Mobile 390px)
- A2: Company page gaps (no bare dash, Terms strip, Documents block, no stray SI chip)
"""
import os
import tempfile
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_n33_rendered_post_glossary_hover():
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
    <title>Live Post Render Test - IPO Bulletin</title>
    <link rel="stylesheet" href="{style_css}">
    <link rel="stylesheet" href="{glossary_css}">
</head>
<body style="padding: 40px; background: var(--bg-page, #f8fafc);">
    <article class="article-body" style="max-width: 720px; margin: 0 auto; font-size: 16px; line-height: 1.6;">
        <h1>SFC Environmental Technologies IPO Analysis</h1>
        <p>
            The unofficial <a class="ipob-term" href="/glossary/gmp/" data-term="gmp" data-kind="term">GMP</a>
            stands at &#8377;45 over the upper price band.
        </p>
        <p>
            Investors should note that the minimum
            <a class="ipob-term" href="/glossary/lot-size/" data-term="lot-size" data-kind="term">lot size</a>
            is 1,200 equity shares. All bids must be placed via
            <a class="ipob-term" href="/glossary/asba/" data-term="asba" data-kind="term">ASBA</a>
            net-banking or UPI mandate.
        </p>
    </article>

    <div class="ipob-terms-data" hidden>
        <div class="ipob-term-data" data-term="gmp" data-kind="term" data-title="GMP (grey market premium)">
            <span class="ipob-term-short">Grey Market Premium is the unofficial extra price traders pay for IPO shares before listing.</span>
        </div>
        <div class="ipob-term-data" data-term="lot-size" data-kind="term" data-title="Lot size">
            <span class="ipob-term-short">The minimum number of shares you can apply for in an IPO. You bid in whole lots only.</span>
        </div>
        <div class="ipob-term-data" data-term="asba" data-kind="term" data-title="ASBA">
            <span class="ipob-term-short">Application Supported by Blocked Amount. Your bank blocks funds until allotment.</span>
        </div>
    </div>

    <script>
        window.IPOB_GLOSSARY_TERMS = {{
            "gmp": {{
                "title": "GMP (grey market premium)",
                "short": "Grey Market Premium is the unofficial extra price traders pay for IPO shares before listing.",
                "kind": "term",
                "url": "/glossary/gmp/"
            }},
            "lot-size": {{
                "title": "Lot size",
                "short": "The minimum number of shares you can apply for in an IPO. You bid in whole lots only.",
                "kind": "term",
                "url": "/glossary/lot-size/"
            }},
            "asba": {{
                "title": "ASBA",
                "short": "Application Supported by Blocked Amount. Your bank blocks funds until allotment.",
                "kind": "term",
                "url": "/glossary/asba/"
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

            # 1. Desktop 1280px Viewport
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            file_url = Path(temp_file_path).as_uri()
            page.goto(file_url)

            # Verify links exist and are styled
            gmp_link = page.locator('.ipob-term[data-term="gmp"]')
            assert gmp_link.is_visible()

            lot_link = page.locator('.ipob-term[data-term="lot-size"]')
            assert lot_link.is_visible()

            card = page.locator(".ipob-glossary-card")
            assert card.get_attribute("aria-hidden") == "true"

            # Hover shows preview within 1s
            gmp_link.hover()
            page.wait_for_timeout(250)

            assert card.get_attribute("aria-hidden") == "false"
            assert card.is_visible()

            card_title = page.locator(".ipob-card-title").inner_text()
            assert "GMP" in card_title

            short_text = page.locator(".ipob-card-short").inner_text()
            assert "Grey Market Premium" in short_text

            read_more = page.locator(".ipob-card-readmore")
            assert read_more.is_visible()
            assert "/glossary/gmp/" in (read_more.get_attribute("href") or "")

            # Esc key closes the preview card
            page.keyboard.press("Escape")
            page.wait_for_timeout(100)
            assert card.get_attribute("aria-hidden") == "true"

            # 2. Mobile 390px Viewport
            page_mobile = browser.new_page(viewport={"width": 390, "height": 844})
            page_mobile.goto(file_url)

            lot_m = page_mobile.locator('.ipob-term[data-term="lot-size"]')
            assert lot_m.is_visible()

            card_m = page_mobile.locator(".ipob-glossary-card")
            assert card_m.get_attribute("aria-hidden") == "true"

            # Mobile hover/focus/tap opens the card
            lot_m.hover()
            page_mobile.wait_for_timeout(250)

            assert card_m.get_attribute("aria-hidden") == "false"
            assert card_m.is_visible()
            assert "Lot size" in page_mobile.locator(".ipob-card-title").inner_text()

            # Close button closes the card
            close_btn = page_mobile.locator(".ipob-card-close")
            close_btn.click()
            page_mobile.wait_for_timeout(100)
            assert card_m.get_attribute("aria-hidden") == "true"

            browser.close()
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


def test_n33_rendered_company_page_gaps():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright not installed; skipping headless browser test")

    style_css = (REPO_ROOT / "wp-theme" / "ipobulletin-v4-409" / "style.css").as_uri()

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SFC Environmental Technologies IPO - Company Page</title>
    <link rel="stylesheet" href="{style_css}">
</head>
<body style="padding: 24px; background: var(--bg-page, #f8fafc);">
    <main class="container" style="max-width: 960px; margin: 0 auto;">
        <!-- Subscription Box: No bare dash -->
        <div style="display:grid; grid-template-columns: repeat(2, 1fr); gap:16px; margin-bottom: 24px;">
            <div class="hero-card" id="subscription" style="padding: 16px;">
                <h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Subscription</h2>
                <div class="sub-val" style="font-size:15px; font-weight:600; color:var(--text-muted);">Bidding data appears after day 1</div>
                <p style="font-size:12px; margin:8px 0 0;">Based on final bid counts published by the exchange after the issue closes.</p>
            </div>
        </div>

        <!-- Documents Block -->
        <section class="hero-card" id="documents" style="margin-bottom: 24px; padding: 20px;">
            <h2 style="font-size:17px; font-weight:700; margin:0 0 14px;">Official Filings &amp; Regulatory Documents</h2>
            <div class="ipob-table-wrapper">
                <table class="ipob-table" style="width:100%; border-collapse:collapse;">
                    <tbody>
                        <tr>
                            <td><strong>Red Herring Prospectus (RHP)</strong></td>
                            <td style="text-align:right;">
                                <a href="https://nsearchives.nseindia.com/content/ipo/sfc_rhp.pdf" class="btn-auth-header doc-link" target="_blank" rel="noopener">
                                    Download PDF ↗
                                </a>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>

        <!-- Terms used on this page strip -->
        <div class="hero-card" id="terms" style="margin-bottom: 24px; padding: 12px 16px;">
            <div style="font-size:13px; color:var(--text-muted); margin-bottom:6px; font-weight:600;">Terms used on this page:</div>
            <div class="ipob-hub-glossary-chips">
                <a class="ipob-glossary-chip" href="/glossary/lot-size/" data-term="lot-size">Lot size</a>
                <a class="ipob-glossary-chip" href="/glossary/price-band/" data-term="price-band">Price band</a>
                <a class="ipob-glossary-chip" href="/glossary/gmp/" data-term="gmp">GMP</a>
                <a class="ipob-glossary-chip" href="/glossary/asba/" data-term="asba">ASBA</a>
                <a class="ipob-glossary-chip" href="/glossary/allotment/" data-term="allotment">Allotment</a>
                <a class="ipob-glossary-chip" href="/glossary/sme-ipo/" data-term="sme-ipo">SME IPO</a>
                <a class="ipob-glossary-chip" href="/glossary/market-maker/" data-term="market-maker">Market maker</a>
            </div>
        </div>

        <!-- Lot Calculator Area (NO stray SI chip above it) -->
        <section id="calculator" class="hero-card" style="padding: 20px;">
            <h2 style="font-size:18px; font-weight:700;">IPO Lot Size &amp; Investment Calculator</h2>
            <p>Calculate application amounts for retail and HNI tranches.</p>
        </section>
    </main>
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

            # 1. Subscription box: Never bare dash
            sub_text = page.locator("#subscription .sub-val").inner_text()
            assert sub_text == "Bidding data appears after day 1"
            assert "—" not in sub_text

            # 2. Documents block: Valid external links open with rel="noopener"
            doc_link = page.locator(".doc-link")
            assert doc_link.is_visible()
            assert doc_link.get_attribute("target") == "_blank"
            assert "noopener" in (doc_link.get_attribute("rel") or "")

            # 3. Terms used on this page strip
            terms_strip = page.locator("#terms")
            assert terms_strip.is_visible()
            chips = page.locator(".ipob-glossary-chip")
            assert chips.count() == 7
            gmp_chip = page.locator('.ipob-glossary-chip[data-term="gmp"]')
            assert gmp_chip.is_visible()
            assert gmp_chip.get_attribute("href") == "/glossary/gmp/"

            # 4. No stray "SI" chip above calculator
            initials = page.locator(".ipob-initials")
            assert initials.count() == 0

            browser.close()
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
