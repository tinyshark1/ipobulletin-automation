"""Tests for the S7 wp-plugin-release skill files and dist zip structure."""

from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "wp-plugin-release"
REPO_SKILL_DIR = ROOT / "skills" / "wp-plugin-release"
DIST_DIR = ROOT / "wp-plugin" / "dist"


def test_wp_plugin_release_skill_files_exist_and_match():
    expected = ["SKILL.md", "plugin_release_checklist.md"]
    for fname in expected:
        agent_file = AGENT_SKILL_DIR / fname
        repo_file = REPO_SKILL_DIR / fname
        assert agent_file.exists(), f"Missing {agent_file}"
        assert repo_file.exists(), f"Missing {repo_file}"
        assert agent_file.read_text(encoding="utf-8") == repo_file.read_text(encoding="utf-8")


def test_dist_zips_have_single_top_level_directory():
    zips = list(DIST_DIR.glob("*.zip"))
    assert len(zips) >= 3
    for zpath in zips:
        with zipfile.ZipFile(zpath) as zf:
            names = zf.namelist()
            assert names, f"Empty zip: {zpath}"
            top_dirs = {n.split("/")[0] for n in names if "/" in n}
            assert len(top_dirs) == 1, f"Expected single root dir in {zpath.name}, got {top_dirs}"
            for name in names:
                assert "\\" not in name, f"Backslash found in zip entry {name} of {zpath.name}"
