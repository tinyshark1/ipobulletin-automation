import os
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "h-a-exchange" / "antigravity-notes" / "theme4" / "v2"

def test_research_document():
    research = BASE / "RESEARCH.md"
    assert research.exists(), "RESEARCH.md must exist in theme4/v2"
    content = research.read_text(encoding="utf-8")
    assert "Financial Times" in content
    assert "Groww" in content
    assert "Zerodha" in content
    assert "Five Common Patterns" in content or "common patterns" in content.lower()

def test_three_styles_exist():
    for f in ["style1.html", "style2.html", "style3.html"]:
        path = BASE / f
        assert path.exists(), f"{f} must exist"
        html = path.read_text(encoding="utf-8")
        # Check light theme default
        assert 'data-theme="light"' in html
        # Check real live ticker numbers
        assert "23,146" in html
        assert "74,729" in html
        assert "94.96" in html
        # Check charts
        assert "niftyChart" in html
        assert "subChart" in html
        assert "Chart.js" in html or "chart.umd.min.js" in html
        # Check brand headline
        assert "Fast, verified IPO news, in plain English" in html
        # Check no emojis
        emoji_matches = re.findall(r"[\U0001F300-\U0001F9FF]", html)
        assert len(emoji_matches) == 0, f"Found unexpected emojis in {f}: {emoji_matches}"

def test_screenshots_exist_and_valid():
    shots_dir = BASE / "shots"
    expected = [
        "style1_desktop_1366.png",
        "style1_mobile_390.png",
        "style2_desktop_1366.png",
        "style2_mobile_390.png",
        "style3_desktop_1366.png",
        "style3_mobile_390.png",
    ]
    for shot in expected:
        shot_path = shots_dir / shot
        assert shot_path.exists(), f"Missing screenshot {shot}"
        assert shot_path.stat().st_size > 10000, f"Screenshot {shot} too small (<10KB)"
