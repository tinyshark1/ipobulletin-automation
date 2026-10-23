"""
Unit and regression tests for HTML sanitisation and end-of-content gate (ORDERS H2).
Verifies:
1. Malformed style attributes (background- color, font- size, etc.) are automatically sanitized.
2. Unclosed tables block publishing.
3. Abruptly ending sentences block publishing.
4. EAAA India Alternatives fixture passes through sanitisation cleanly.
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from content.article_generator import sanitize_html_for_dark_mode
from quality.prepublish_gate import auto_fix, review_article
from tools.clean_exported_posts import sanitize_html_content


def test_sanitize_malformed_style_attributes():
    dirty_html = '<div style="background- color: #ffffff; font- size: 14px; border- radius: 8px;">Content</div>'
    cleaned = sanitize_html_for_dark_mode(dirty_html)
    assert "background- color" not in cleaned
    assert "background-color" in cleaned
    assert "font- size" not in cleaned
    assert "font-size" in cleaned
    assert "border- radius" not in cleaned
    assert "border-radius" in cleaned


def test_gate_blocks_unclosed_table():
    html_unclosed = "<p>Some text.</p><table><tr><td>Cell</td></tr>"
    res = review_article("Valid Title For Post With Unclosed Table", html_unclosed, category="IPO Guides", item={}, dossier={})
    assert any("unclosed table" in b for b in res.blocks), f"Expected unclosed table block, got: {res.blocks}"


def test_gate_blocks_abrupt_end():
    html_cut_off = "<p>The market opened higher and the main reasons were</p>"
    res = review_article("Valid Title For Cutoff Post Here", html_cut_off, category="IPO Guides", item={}, dossier={})
    assert any("abrupt end" in b for b in res.blocks), f"Expected abrupt end block, got: {res.blocks}"


def test_eaaa_india_alternatives_fixture():
    # EAAA fixture containing background- color and sample table
    eaaa_sample = """
    <div style="background- color: rgba(15, 23, 42, 0.65); padding: 12px;">
      <h2>EAAA India Alternatives IPO Details</h2>
      <p>EAAA India Alternatives has filed its offer document setting a price band of ₹1,585 to ₹1,665 per share.</p>
      <table>
        <thead><tr><th>Detail</th><th>Value</th></tr></thead>
        <tbody><tr><td>Price Band</td><td>₹1,585–₹1,665</td></tr></tbody>
      </table>
      <p>Investors should review the RHP risk factors before applying for the public offering.</p>
    </div>
    """
    cleaned, fixes, unclosed_tbl, abrupt = sanitize_html_content(eaaa_sample)
    assert not unclosed_tbl
    assert not abrupt
    assert any("background- color" in f for f in fixes)
    assert "background- color" not in cleaned
    assert "background-color" in cleaned
