"""Tests for S11 sebi-compliance-guard and S12 gmp-data-curator skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEBI_DIR = ROOT / ".agent" / "skills" / "sebi-compliance-guard"
GMP_DIR = ROOT / ".agent" / "skills" / "gmp-data-curator"


def test_sebi_compliance_guard_skill_structure():
    skill_md = SEBI_DIR / "SKILL.md"
    checklist_md = SEBI_DIR / "sebi_compliance_checklist.md"
    
    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"
    
    content = skill_md.read_text(encoding="utf-8")
    assert "name: sebi-compliance-guard" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[sebi_compliance_checklist.md](sebi_compliance_checklist.md)" in content
    
    # Verify non-advisory and fictional examples
    assert "Acme Tools" in content
    assert "Swiggy" not in content
    assert "Waaree" not in content
    assert "IT Amendment Rules 2026" not in content


def test_gmp_data_curator_skill_structure():
    skill_md = GMP_DIR / "SKILL.md"
    guide_md = GMP_DIR / "gmp_curation_guide.md"
    
    assert skill_md.exists(), f"Missing {skill_md}"
    assert guide_md.exists(), f"Missing {guide_md}"
    
    content = skill_md.read_text(encoding="utf-8")
    assert "name: gmp-data-curator" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[gmp_curation_guide.md](gmp_curation_guide.md)" in content
    
    # Verify fictional examples and no invented outlier middle value
    assert "Acme Tools" in content
    assert "Waaree" not in content
    
    guide_content = guide_md.read_text(encoding="utf-8")
    assert "₹60–₹75" not in guide_content, "Invented middle value ₹75 should not exist"
    assert "₹60–₹95 (sources differ" in guide_content


def test_skills_single_copy_enforcement():
    """Ensure S11 and S12 do not have redundant duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "sebi-compliance-guard").exists(), "Redundant copy in skills/ should be removed"
    assert not (ROOT / "skills" / "gmp-data-curator").exists(), "Redundant copy in skills/ should be removed"
