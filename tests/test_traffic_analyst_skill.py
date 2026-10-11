"""Tests for the S8 traffic-analyst skill files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "traffic-analyst"
REPO_SKILL_DIR = ROOT / "skills" / "traffic-analyst"


def test_traffic_analyst_skill_files_exist_and_match():
    expected = ["SKILL.md", "traffic_drop_playbook.md"]
    for fname in expected:
        agent_file = AGENT_SKILL_DIR / fname
        repo_file = REPO_SKILL_DIR / fname
        assert agent_file.exists(), f"Missing {agent_file}"
        assert repo_file.exists(), f"Missing {repo_file}"
        assert agent_file.read_text(encoding="utf-8") == repo_file.read_text(encoding="utf-8")


def test_traffic_analyst_skill_enforces_single_gtag_rule():
    skill_text = (AGENT_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "name: traffic-analyst" in skill_text
    assert "G-5SSGH8LG5W" in skill_text
    assert "Site Kit" in skill_text
    assert "inc/analytics.php" in skill_text
