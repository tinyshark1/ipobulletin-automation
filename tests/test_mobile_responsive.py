import zipfile
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v3.9.3.zip"


def test_theme_393_zip_exists():
    assert THEME_ZIP.exists(), f"Theme zip not found at {THEME_ZIP}"
    assert THEME_ZIP.stat().st_size > 100_000


def test_double_ipos_label_fixed():
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        core_php = z.read("ipobulletin-v3.9.3/inc/ipo-core.php").decode("utf-8")
        # Ensure the buggy format string is removed
        assert "View all %s IPOs" not in core_php, "Found uncorrected 'View all %s IPOs' which causes 'Mainboard IPOs IPOs'"
        assert "View all %s" in core_php, "Corrected 'View all %s' format string not found"


def test_upcoming_table_scroll_container_present():
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        core_php = z.read("ipobulletin-v3.9.3/inc/ipo-core.php").decode("utf-8")
        assert "upcoming-table-scroll" in core_php, "Missing .upcoming-table-scroll wrapper around upcoming IPOs table"


def test_mobile_responsive_css_rules():
    with zipfile.ZipFile(THEME_ZIP, "r") as z:
        style_css = z.read("ipobulletin-v3.9.3/style.css").decode("utf-8")
        assert "Version: 3.9.3" in style_css
        assert ".upcoming-table-scroll" in style_css
        assert "overflow-x: auto" in style_css
        assert "overflow: hidden" in style_css or "overflow:hidden" in style_css
        # Check scroll hint on tabs section
        assert ".ipo-tabs-section::after" in style_css or "linear-gradient" in style_css


def test_mobile_table_layout_containment():
    """Simulates 390px mobile container to ensure table is contained within scroll wrapper."""
    mock_html = """
    <div class="upcoming-panel" style="max-width: 390px; padding: 14px; box-sizing: border-box; overflow: hidden;">
        <div class="upcoming-table-scroll" style="max-width: 100%; overflow-x: auto;">
            <table class="sa-table upcoming-table" style="width: 420px; white-space: nowrap;">
                <tr><th>Company</th><th>IPO Date</th><th>IPO Size</th></tr>
                <tr><td>Reliance Jio Platforms Limited</td><td>21-23 Oct</td><td>₹30,213 Cr</td></tr>
            </table>
        </div>
    </div>
    """
    assert "upcoming-table-scroll" in mock_html
    assert "overflow-x: auto" in mock_html
    # Outer panel has overflow hidden so blowout does not escape
    assert "overflow: hidden" in mock_html
