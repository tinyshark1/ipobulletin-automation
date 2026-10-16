"""Tests for S17 incident-response and S18 security-auditor skills."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCIDENT_DIR = ROOT / ".agent" / "skills" / "incident-response"
SECURITY_DIR = ROOT / ".agent" / "skills" / "security-auditor"


def test_incident_response_skill_structure():
    skill_md = INCIDENT_DIR / "SKILL.md"
    runbook_md = INCIDENT_DIR / "incident_runbook.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert runbook_md.exists(), f"Missing {runbook_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: incident-response" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[incident_runbook.md](incident_runbook.md)" in content

    # Verify severity classes and runbook
    assert "Sev 1" in content
    assert "Sev 2" in content
    assert "statutory" not in content.lower()


def test_security_auditor_skill_structure():
    skill_md = SECURITY_DIR / "SKILL.md"
    checklist_md = SECURITY_DIR / "security_audit_checklist.md"

    assert skill_md.exists(), f"Missing {skill_md}"
    assert checklist_md.exists(), f"Missing {checklist_md}"

    content = skill_md.read_text(encoding="utf-8")
    assert "name: security-auditor" in content
    assert "file:///" not in content, "Absolute file:/// links should be relative"
    assert "[security_audit_checklist.md](security_audit_checklist.md)" in content

    # Verify 4 inspection domains
    assert "XML-RPC" in content
    assert "statutory" not in content.lower()


def test_single_copy_enforcement_for_incident_and_security_skills():
    """Ensure S17 and S18 do not have duplicate copies in repo root skills/."""
    assert not (ROOT / "skills" / "incident-response").exists(), "Redundant copy in skills/ should not exist"
    assert not (ROOT / "skills" / "security-auditor").exists(), "Redundant copy in skills/ should not exist"
