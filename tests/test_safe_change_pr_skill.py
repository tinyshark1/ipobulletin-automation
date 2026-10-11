"""Tests for the S6 safe-change-pr skill files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "safe-change-pr"
REPO_SKILL_DIR = ROOT / "skills" / "safe-change-pr"


def test_safe_change_pr_skill_files_exist_and_match():
    expected = ["SKILL.md", "pr_checklist_template.md"]
    for fname in expected:
        agent_file = AGENT_SKILL_DIR / fname
        repo_file = REPO_SKILL_DIR / fname
        assert agent_file.exists(), f"Missing {agent_file}"
        assert repo_file.exists(), f"Missing {repo_file}"
        assert agent_file.read_text(encoding="utf-8") == repo_file.read_text(encoding="utf-8")


def test_safe_change_pr_skill_enforces_do_not_touch_invariants():
    skill_text = (AGENT_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "name: safe-change-pr" in skill_text
    assert "Antigravity" in skill_text
    assert "DAILY_POST_CAP" in skill_text
    assert "G-5SSGH8LG5W" in skill_text
    assert "--hours 0" in skill_text
