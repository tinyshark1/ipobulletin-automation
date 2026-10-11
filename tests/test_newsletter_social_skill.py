"""Tests for the S9 newsletter-and-social-writer skill files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "newsletter-and-social-writer"
REPO_SKILL_DIR = ROOT / "skills" / "newsletter-and-social-writer"


def test_newsletter_social_skill_files_exist_and_match():
    expected = ["SKILL.md", "social_copy_templates.md"]
    for fname in expected:
        agent_file = AGENT_SKILL_DIR / fname
        repo_file = REPO_SKILL_DIR / fname
        assert agent_file.exists(), f"Missing {agent_file}"
        assert repo_file.exists(), f"Missing {repo_file}"
        assert agent_file.read_text(encoding="utf-8") == repo_file.read_text(encoding="utf-8")


def test_newsletter_social_skill_covers_all_channels_and_guardrails():
    skill_text = (AGENT_SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "name: newsletter-and-social-writer" in skill_text
    assert "Morning Brief" in skill_text
    assert "X (Twitter)" in skill_text
    assert "LinkedIn" in skill_text
    assert "Telegram" in skill_text
    assert "Zero Investment Advice" in skill_text
