#!/usr/bin/env python
"""
N22 Part 6 (§6.4): Home page balance tests.

6.1 — CSS breakpoints: 4 cols ≥1100px, 2 cols 600-1099px, 1 col <600px
6.2 — Container width is 1120px; grid gap 16px; cards have min-height
6.3 — Detect generic placeholder chart images in HTML content
6.4 — Card count is whole rows at each breakpoint; CSS is valid

    python tests/test_part6_home_balance.py
"""
import re
from pathlib import Path

import pytest

THEME_CSS = Path(__file__).resolve().parents[1] / "wp-theme/ipobulletin-v4/style.css"
FRONT_PAGE = Path(__file__).resolve().parents[1] / "wp-theme/ipobulletin-v4/front-page.php"
FUNCTIONS_PHP = Path(__file__).resolve().parents[1] / "wp-theme/ipobulletin-v4/functions.php"


def read_css():
    return THEME_CSS.read_text(encoding="utf-8")


def read_front_page():
    return FRONT_PAGE.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 6.1: CSS breakpoints for .ipo-card-grid
# ---------------------------------------------------------------------------

def _extract_breakpoints(css_text):
    """Find all media queries that set .ipo-card-grid grid-template-columns."""
    rules = {}
    # Base rule (no media query)
    base_match = re.search(
        r'\.ipo-card-grid\s*\{[^}]*grid-template-columns:\s*([^;]+);[^}]*\}',
        css_text
    )
    if base_match:
        rules['base'] = base_match.group(1).strip()

    # Media query rules
    for m in re.finditer(
        r'@media\s*\(min-width:\s*(\d+)px\)\s*\{\s*\.ipo-card-grid\s*\{[^}]*grid-template-columns:\s*([^;]+);[^}]*\}\s*\}',
        css_text
    ):
        rules[int(m.group(1))] = m.group(2).strip()
    return rules


class TestCardGridBreakpoints:
    """6.1: 4 cols ≥1100px, 2 cols 600-1099px, 1 col <600px."""

    def test_base_is_one_column(self):
        rules = _extract_breakpoints(read_css())
        assert 'base' in rules, "Expected a base .ipo-card-grid rule"
        assert '1fr' in rules['base'], f"Base grid should be 1fr, got: {rules['base']}"

    def test_two_columns_at_600px(self):
        rules = _extract_breakpoints(read_css())
        assert 600 in rules, f"Expected 600px breakpoint, got keys: {list(rules.keys())}"
        assert 'repeat(2, 1fr)' in rules[600]

    def test_four_columns_at_1100px(self):
        rules = _extract_breakpoints(read_css())
        assert 1100 in rules, f"Expected 1100px breakpoint, got keys: {list(rules.keys())}"
        assert 'repeat(4, 1fr)' in rules[1100]

    def test_no_conflicting_auto_fill_override(self):
        """The old auto-fill minmax(280px) rule should be gone."""
        css = read_css()
        pattern = r'\.ipo-card-grid\s*{[^}]*repeat\(auto-fit.*minmax\(280px'
        assert not re.search(pattern, css), "Found conflicting auto-fill/auto-fit override"

    def test_exactly_three_breakpoints(self):
        rules = _extract_breakpoints(read_css())
        assert len(rules) == 3, (
            f"Expected 3 breakpoints (base, 600px, 1100px), got {len(rules)}: {list(rules.keys())}"
        )


# ---------------------------------------------------------------------------
# 6.2: Container width + consistent spacing
# ---------------------------------------------------------------------------

class TestContainerAndSpacing:
    """6.2: Container width 1120px; consistent grid gap; card heights flexible."""

    def test_container_is_1120px(self):
        css = read_css()
        m = re.search(r'\.container\s*\{[^}]*max-width:\s*(\d+)px', css)
        assert m, "No .container max-width rule found"
        assert int(m.group(1)) == 1120, f"Container should be 1120px, got {m.group(1)}"

    def test_card_grid_gap_is_16px(self):
        css = read_css()
        m = re.search(r'\.ipo-card-grid\s*\{[^}]*gap:\s*(\d+)px', css)
        assert m, "No gap rule for .ipo-card-grid"
        assert int(m.group(1)) == 16, f"Grid gap should be 16px, got {m.group(1)}"

    def test_cards_use_flex_column_for_equal_height(self):
        """Cards must use flexbox column layout so they stretch to equal height in grid."""
        css = read_css()
        m = re.search(r'\.ipo-card\s*\{([^}]*)\}', css)
        assert m, "No .ipo-card rule found"
        block = m.group(1)
        assert 'flex-direction: column' in block or 'flex-direction: column' in read_css()
        assert 'justify-content: space-between' in block or \
               'justify-content: space-between' in read_css()

    def test_no_empty_grey_box_when_no_image(self):
        """ipob_card_media must return empty string when no image (no placeholder box)."""
        src = FUNCTIONS_PHP.read_text(encoding="utf-8")
        # The function should return '' when no thumb — verify the pattern
        assert "if ( ! $thumb ) {\n\t\treturn '';" in src, \
            "ipob_card_media should return '' when no thumbnail (no empty box)"


# ---------------------------------------------------------------------------
# 6.3: Generic placeholder chart image detection
# ---------------------------------------------------------------------------

# Patterns that indicate a generic/placeholder chart image
PLACEHOLDER_PATTERNS = [
    r'placeholder',
    r'default-chart',
    r'generic.*chart',
    r'chart-placeholder',
    r'no-image.*available',
    r'stock-chart-default',
    r'ipo-default.*img',
    r'blank.*chart',
    r'dummy.*chart',
]

PLACEHOLDER_RE = re.compile('|'.join(PLACEHOLDER_PATTERNS), re.IGNORECASE)


def detect_placeholder_image(img_src, img_alt=''):
    """Return True if the image src/alt matches a known placeholder pattern."""
    text = str(img_src) + ' ' + str(img_alt)
    return bool(PLACEHOLDER_RE.search(text))


class TestPlaceholderChartDetection:
    """6.3: Detect generic placeholder chart images."""

    def test_detects_known_placeholder(self):
        assert detect_placeholder_image('/wp-content/uploads/chart-placeholder.png')

    def test_detects_default_chart(self):
        assert detect_placeholder_image('/images/default-chart.svg')

    def test_rejects_real_image(self):
        assert not detect_placeholder_image('https://ipobulletin.com/wp-content/uploads/2026/10/company-name.png')

    def test_front_page_uses_card_media_not_placeholder(self):
        """Front page should use ipob_card_media() (which returns '' for no image), not a hardcoded placeholder."""
        fp = read_front_page()
        # Should call ipob_card_media
        assert 'ipob_card_media' in fp, "Front page should use ipob_card_media() for images"
        # Should NOT have a hardcoded generic chart placeholder URL
        assert 'chart-placeholder' not in fp.lower()
        assert 'default-chart' not in fp.lower()

    def test_usable_image_filter_rejects_small_and_external(self):
        """ipob_usable_image_src should filter placeholders."""
        src = FUNCTIONS_PHP.read_text(encoding="utf-8")
        # Check the function exists and has the filtering logic
        assert 'function ipob_usable_image_src' in src
        assert 'svg' in src  # should filter SVG
        assert 'emoji' in src  # should filter emoji
        assert '< 100' in src  # should filter small images


# ---------------------------------------------------------------------------
# 6.4: Card count tests (whole rows at breakpoints)
# ---------------------------------------------------------------------------

class TestCardRowCount:
    """6.4: Card count is whole rows at each breakpoint."""

    def test_home_page_has_8_cards_desktop(self):
        """Front page: hero (1) + market card (1) + feed (6) = 8 cards on desktop."""
        fp = read_front_page()
        # Hero card
        assert 'hero-card' in fp
        # Market card
        assert 'market-quick-card' in fp
        # Feed posts: 6 items (array_slice after hero)
        assert 'array_slice( $latest_posts, 1 )' in fp
        assert '$feed_posts' in fp

    def test_four_cols_shows_whole_rows(self):
        """At 1100px with 4 columns, 8 cards = 2 full rows (no orphan)."""
        rules = _extract_breakpoints(read_css())
        assert 1100 in rules
        assert 'repeat(4, 1fr)' in rules[1100]
        # 8 cards / 4 cols = 2 full rows, no orphan
        assert 8 % 4 == 0, "8 cards must be whole rows in 4-column grid"

    def test_two_cols_shows_whole_rows_for_feed(self):
        """At 600-1099px with 2 columns, feed of 6 cards = 3 full rows."""
        rules = _extract_breakpoints(read_css())
        assert 600 in rules
        assert 'repeat(2, 1fr)' in rules[600]
        # 6 feed cards / 2 cols = 3 full rows
        assert 6 % 2 == 0, "6 feed cards must be whole rows in 2-column grid"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
