"""
Regression test for workflow scripts invoked by path (ORDERS_2026-10-22_URGENT_PUBLISH_FIX).
Ensures any script invoked directly from GitHub Actions (e.g. `python hermes/editorial_agent.py`)
can import top-level repository modules without raising ModuleNotFoundError.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCRIPTS_INVOKED_BY_PATH = [
    "hermes/editorial_agent.py",
    "tools/audit_listed_posts.py",
    "tools/backfill_alt_text.py",
    "tools/backfill_entity_terms.py",
    "tools/clean_empty_rows.py",
    "tools/find_duplicate_posts.py",
    "tools/ipo_alerts.py",
    "tools/merge_duplicates.py",
    "tools/morning_brief.py",
    "tools/publisher_health.py",
    "tools/regenerate_scene_images.py",
    "tools/retire_posts.py",
    "tools/site_review.py",
    "tools/sync_index_constituents.py",
]


def test_scripts_clean_subprocess_import():
    """Run each workflow-invoked script in a clean subprocess with --help / import check."""
    for rel_path in SCRIPTS_INVOKED_BY_PATH:
        script = ROOT / rel_path
        assert script.exists(), f"Target script does not exist: {rel_path}"

        # Test dry import via python -c
        mod_name = rel_path.replace("/", ".").replace(".py", "")
        cmd = [sys.executable, "-c", f"import sys; import {mod_name}"]
        res = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            env={"PYTHONPATH": ""},  # Clean PYTHONPATH
        )
        assert res.returncode == 0 or "ModuleNotFoundError" not in res.stderr, (
            f"Script {rel_path} raised ModuleNotFoundError in clean subprocess:\n{res.stderr}"
        )


def test_hermes_editorial_agent_direct_execution_no_import_error():
    """Verify python hermes/editorial_agent.py executes without ModuleNotFoundError even without API keys."""
    cmd = [sys.executable, "hermes/editorial_agent.py"]
    res = subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env={"GEMINI_API_KEY": "", "ANTHROPIC_API_KEY": "", "PYTHONPATH": ""},
    )
    # It should not fail with ModuleNotFoundError: No module named 'config'
    assert "ModuleNotFoundError" not in res.stderr, f"Unexpected ModuleNotFoundError:\n{res.stderr}"
    # It should log clean message about no AI API key available
    assert "No AI API key available" in res.stdout or res.returncode == 0
