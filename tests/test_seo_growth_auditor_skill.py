"""Unit tests for S3 seo-growth-auditor skill files and internal linking / dedup helpers."""
from pathlib import Path

from content import article_generator as ag, dedup

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "seo-growth-auditor"
REPO_SKILL_DIR = ROOT / "skills" / "seo-growth-auditor"


def test_seo_growth_auditor_skill_files_exist_and_mirror():
    for fname in ("SKILL.md", "seo_audit_checklist.md"):
        a = AGENT_SKILL_DIR / fname
        r = REPO_SKILL_DIR / fname
        assert a.exists(), f"Missing {a}"
        assert r.exists(), f"Missing {r}"
        assert a.read_text(encoding="utf-8") == r.read_text(encoding="utf-8"), f"Mismatch in {fname}"


def test_seo_growth_auditor_macro_dedup_and_internal_links():
    assert dedup.extract_macro_cluster("Brent Crude Oil Rises Above $78 on Middle East Tensions") == "crude_oil"
    html = "<p>First paragraph about the public issue.</p><p>Second paragraph about subscription numbers.</p>"
    linked = ag.inject_contextual_internal_links(html, "IPO News & Analysis", "Acme Unlisted")
    assert "https://ipobulletin.com/" in linked
