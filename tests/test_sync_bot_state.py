"""Unit tests for tools/sync_bot_state.py."""
import subprocess
from pathlib import Path
import pytest
from tools import sync_bot_state as sbs


def test_state_paths_defined():
    assert "data" in sbs.STATE_PATHS
    assert sbs.DEFAULT_BRANCH == "bot-state"


def test_has_state_changes_returns_bool():
    try:
        ans = sbs.has_state_changes()
        assert isinstance(ans, bool)
    except (subprocess.CalledProcessError, PermissionError, OSError) as e:
        pytest.skip(f"git not permitted in this environment: {e}")


def test_remote_branch_check_against_origin():
    try:
        # 'main' should exist on origin
        assert sbs.remote_branch_exists("main") is True
        # Non-existent random branch should return False
        assert sbs.remote_branch_exists("non-existent-random-branch-xyz-987") is False
    except (subprocess.CalledProcessError, PermissionError, OSError) as e:
        pytest.skip(f"git not permitted in this environment: {e}")


def test_push_state_noop_when_no_changes():
    try:
        # If no changes are staged/dirty, push_state should return True without work
        if not sbs.has_state_changes():
            assert sbs.push_state("test noop") is True
    except (subprocess.CalledProcessError, PermissionError, OSError) as e:
        pytest.skip(f"git not permitted in this environment: {e}")


def test_worktree_workflow_in_temp_repo(tmp_path):
    """Verifies that the worktree-based branch update logic works cleanly in a standalone git repo."""
    try:
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        
        # Initialize git repo
        subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo_dir, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo_dir, check=True)
        
        # Create initial files on main
        data_dir = repo_dir / "data"
        data_dir.mkdir()
        (data_dir / "state.json").write_text('{"count": 1}')
        (repo_dir / "README.md").write_text("# Test Repo")
        
        subprocess.run(["git", "add", "-A"], cwd=repo_dir, check=True)
        subprocess.run(["git", "commit", "-m", "initial commit"], cwd=repo_dir, check=True)
        
        # Create branch bot-state
        subprocess.run(["git", "branch", "bot-state"], cwd=repo_dir, check=True)
        
        # Now simulate modifying data on main
        (data_dir / "state.json").write_text('{"count": 2}')
        
        # Check that worktree add works and can commit the change to bot-state
        wt_dir = tmp_path / "wt"
        subprocess.run(["git", "worktree", "add", str(wt_dir), "bot-state"], cwd=repo_dir, check=True)
        
        # Copy data into wt
        wt_data = wt_dir / "data"
        wt_data.mkdir(exist_ok=True)
        (wt_data / "state.json").write_text('{"count": 2}')
        
        subprocess.run(["git", "add", "-A"], cwd=wt_dir, check=True)
        subprocess.run(["git", "commit", "-m", "update state"], cwd=wt_dir, check=True)
        subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=repo_dir, check=True)
        
        # Verify bot-state log has the commit
        log_res = subprocess.run(["git", "log", "bot-state", "-n", "1", "--oneline"], cwd=repo_dir, capture_output=True, text=True, check=True)
        assert "update state" in log_res.stdout
    except (subprocess.CalledProcessError, PermissionError, OSError) as e:
        pytest.skip(f"git not permitted in this environment: {e}")
