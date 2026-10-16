"""Tests for S13 ipo-data-steward and S16 evergreen-guide-writer skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEWARD_DIR = ROOT / ".agent" / "skills" / "ipo-data-steward"
GUIDE_DIR = ROOT / ".agent" / "skills" / "evergreen-guide-writer"


def test_ipo_data_steward_skill_structure():
    skill_md = STEWARD_DIR / "SKILL.md"
    checklist_md = STEWARD_DIR / "data_verification_checklist.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: ipo-data-steward" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[data_verification_checklist.md](data_verification_checklist.md)" in content

    # Verify fictional examples and primary source hierarchy
    assert "Acme Tools" in content
    assert "Swiggy" not in content
    assert "statutory" not in content.lower()


def test_evergreen_guide_writer_skill_structure():
    skill_md = GUIDE_DIR / "SKILL.md"
    template_md = GUIDE_DIR / "guide_structure_template.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert template_md.exists(), f"Missing {template_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: evergreen-guide-writer" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[guide_structure_template.md](guide_structure_template.md)" in content

    # Verify fictional examples and 7 pillars
    assert "Acme Tools" in content
    assert "statutory" not in content.lower()
    assert "How to Apply for an IPO via UPI" in content


def test_single_copy_enforcement_for_steward_and_guide_skills():
    """Ensure S13 and S16 do not have duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "ipo-data-steward").exists(), "Redundant copy in skills/ should not exist"
    assert not (ROOT / "skills" / "evergreen-guide-writer").exists(), "Redundant copy in skills/ should not exist"
