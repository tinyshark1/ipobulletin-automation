"""Tests for S21 visual-qa-tester and S22 api-cost-guard skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / ".agent" / "skills" / "visual-qa-tester"
COST_DIR = ROOT / ".agent" / "skills" / "api-cost-guard"


def test_visual_qa_tester_skill_structure():
    skill_md = QA_DIR / "SKILL.md"
    checklist_md = QA_DIR / "visual_qa_checklist.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: visual-qa-tester" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[visual_qa_checklist.md](visual_qa_checklist.md)" in content

    # Verify viewports and non-statutory
    assert "1920" in content
    assert "375" in content
    assert "statutory" not in content.lower()


def test_api_cost_guard_skill_structure():
    skill_md = COST_DIR / "SKILL.md"
    guide_md = COST_DIR / "cost_tracking_guide.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert guide_md.exists(), f"Missing {guide_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: api-cost-guard" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[cost_tracking_guide.md](cost_tracking_guide.md)" in content

    # Verify budget tiers and quota
    assert "gemini-2.5-flash" in content
    assert "RESOURCE_EXHAUSTED" in content
    assert "statutory" not in content.lower()


def test_single_copy_enforcement_for_qa_and_cost_skills():
    """Ensure S21 and S22 do not have duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "visual-qa-tester").exists(), "Redundant copy in skills/ should not exist"
    assert not (ROOT / "skills" / "api-cost-guard").exists(), "Redundant copy in skills/ should not exist"
