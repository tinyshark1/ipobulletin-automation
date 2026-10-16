"""Tests for S19 site-speed-optimizer and S20 google-news-discover-optimizer skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEED_DIR = ROOT / ".agent" / "skills" / "site-speed-optimizer"
DISCOVER_DIR = ROOT / ".agent" / "skills" / "google-news-discover-optimizer"


def test_site_speed_optimizer_skill_structure():
    skill_md = SPEED_DIR / "SKILL.md"
    checklist_md = SPEED_DIR / "cwv_performance_checklist.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: site-speed-optimizer" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[cwv_performance_checklist.md](cwv_performance_checklist.md)" in content

    # Verify CWV thresholds
    assert "LCP" in content
    assert "CLS" in content
    assert "statutory" not in content.lower()


def test_google_news_discover_optimizer_skill_structure():
    skill_md = DISCOVER_DIR / "SKILL.md"
    guide_md = DISCOVER_DIR / "publisher_center_guide.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert guide_md.exists(), f"Missing {guide_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: google-news-discover-optimizer" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[publisher_center_guide.md](publisher_center_guide.md)" in content

    # Verify 1200px rule and non-clickbait
    assert "1200" in content
    assert "max-image-preview:large" in content
    assert "statutory" not in content.lower()


def test_single_copy_enforcement_for_speed_and_discover_skills():
    """Ensure S19 and S20 do not have duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "site-speed-optimizer").exists(), "Redundant copy in skills/ should not exist"
    assert not (ROOT / "skills" / "google-news-discover-optimizer").exists(), "Redundant copy in skills/ should not exist"
