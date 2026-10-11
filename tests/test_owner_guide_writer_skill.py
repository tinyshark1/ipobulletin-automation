"""Tests for the S10 owner-guide-writer skill and complete S1-S10 skill suite."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "owner-guide-writer"
REPO_SKILL_DIR = ROOT / "skills" / "owner-guide-writer"

ALL_TEN_SKILLS = [
    "fintech-editorial-writer",
    "ipo-fact-checker",
    "seo-growth-auditor",
    "thumbnail-art-director",
    "publishing-ops-monitor",
    "safe-change-pr",
    "wp-plugin-release",
    "traffic-analyst",
    "newsletter-and-social-writer",
    "owner-guide-writer",
]


def test_owner_guide_writer_skill_files_exist_and_match():
    expected = ["SKILL.md", "owner_guide_template.md"]
    for fname in expected:
        agent_file = AGENT_SKILL_DIR / fname
        repo_file = REPO_SKILL_DIR / fname
        assert agent_file.exists(), f"Missing {agent_file}"
        assert repo_file.exists(), f"Missing {repo_file}"
        assert agent_file.read_text(encoding="utf-8") == repo_file.read_text(encoding="utf-8")


def test_all_ten_skills_exist_in_both_agent_and_repo_dirs():
    for skill_name in ALL_TEN_SKILLS:
        agent_md = ROOT / ".agent" / "skills" / skill_name / "SKILL.md"
        repo_md = ROOT / "skills" / skill_name / "SKILL.md"
        assert agent_md.exists(), f"Missing .agent skill {skill_name}"
        assert repo_md.exists(), f"Missing repo skill {skill_name}"
        assert f"name: {skill_name}" in agent_md.read_text(encoding="utf-8")
