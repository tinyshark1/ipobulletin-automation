"""Tests for S14 ipo-hub-builder and S15 content-refresh-updater skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUB_DIR = ROOT / ".agent" / "skills" / "ipo-hub-builder"
REFRESH_DIR = ROOT / ".agent" / "skills" / "content-refresh-updater"


def test_ipo_hub_builder_skill_structure():
    skill_md = HUB_DIR / "SKILL.md"
    checklist_md = HUB_DIR / "hub_quality_checklist.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: ipo-hub-builder" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[hub_quality_checklist.md](hub_quality_checklist.md)" in content

    # Verify fictional examples and no statutory claims
    assert "Acme Tools" in content
    assert "Swiggy" not in content
    assert "statutory" not in content.lower()


def test_content_refresh_updater_skill_structure():
    skill_md = REFRESH_DIR / "SKILL.md"
    matrix_md = REFRESH_DIR / "refresh_decision_matrix.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert matrix_md.exists(), f"Missing {matrix_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: content-refresh-updater" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[refresh_decision_matrix.md](refresh_decision_matrix.md)" in content

    # Verify fictional examples and key principles
    assert "Acme Tools" in content
    assert "ipo-update-callout" in content


def test_single_copy_enforcement_for_hub_and_refresh_skills():
    """Ensure S14 and S15 do not have duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "ipo-hub-builder").exists(), "Redundant copy in skills/ should not exist"
    assert not (ROOT / "skills" / "content-refresh-updater").exists(), "Redundant copy in skills/ should not exist"
