"""
Synchronizes autonomous bot runtime state (data/, collaboration/, tracker.json)
with the dedicated 'bot-state' branch.

This isolates all automated machine-generated state commits from the 'main' branch,
enabling GitHub branch protection rules ('Require PR before merge') on 'main'
without interfering with hourly automated publishing, daily maintenance, and caching.

Usage:
    python tools/sync_bot_state.py --pull
    python tools/sync_bot_state.py --push --message "chore: update publication tracker [skip ci]"
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent

# Paths tracked as part of bot runtime state
STATE_PATHS = [
    "data",
    "collaboration",
    "h-a-exchange/tracker.json",
]

DEFAULT_BRANCH = os.getenv("BOT_STATE_BRANCH", "bot-state")
BOT_NAME = "IPO Bulletin Bot"
BOT_EMAIL = "bot@ipobulletin.com"


def _run(cmd: List[str], cwd: Optional[Path] = None, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        check=check,
    )


def remote_branch_exists(branch: str) -> bool:
    """Checks whether the specified branch exists on the remote 'origin'."""
    res = _run(["git", "ls-remote", "--heads", "origin", branch])
    return bool(res.stdout and branch in res.stdout)


def pull_state(branch: str = DEFAULT_BRANCH) -> bool:
    """Restores the latest bot state from the bot-state branch into the working tree."""
    print(f"[BOT-STATE] Checking remote branch '{branch}'...")
    if not remote_branch_exists(branch):
        print(f"[BOT-STATE] Remote branch '{branch}' does not exist yet. Using local state.")
        return True

    # Fetch branch to local tracking branch
    print(f"[BOT-STATE] Fetching origin/{branch}...")
    fetch_res = _run(["git", "fetch", "origin", f"{branch}:{branch}", "--depth=1"])
    if fetch_res.returncode != 0:
        # Fall back to fetching with standard refspec if already exists
        _run(["git", "fetch", "origin", branch, "--depth=1"])

    # Restore state files/directories from bot-state
    restored = 0
    for p_str in STATE_PATHS:
        # Check if path exists in the target branch
        check_res = _run(["git", "cat-file", "-e", f"{branch}:{p_str}"])
        if check_res.returncode == 0:
            res = _run(["git", "checkout", branch, "--", p_str])
            if res.returncode == 0:
                restored += 1
                print(f"[BOT-STATE] Restored {p_str} from {branch}")
            else:
                print(f"[BOT-STATE] Notice: checkout {p_str} returned code {res.returncode}")

    print(f"[BOT-STATE] Restore complete ({restored} path(s) synced from '{branch}').")
    return True


def has_state_changes() -> bool:
    """Checks if any files within STATE_PATHS have uncommitted changes or untracked modifications."""
    res = _run(["git", "status", "--porcelain", "--"] + STATE_PATHS)
    return bool(res.stdout.strip())


def push_state(message: str, branch: str = DEFAULT_BRANCH, retries: int = 3) -> bool:
    """Commits and pushes state changes to the bot-state branch using a clean worktree."""
    if not has_state_changes():
        print("[BOT-STATE] No state changes detected. Skipping push.")
        return True

    print(f"[BOT-STATE] State changes detected. Preparing commit to '{branch}'...")

    # Configure bot git identity if not configured
    _run(["git", "config", "user.name", BOT_NAME])
    _run(["git", "config", "user.email", BOT_EMAIL])

    # Check if branch exists on remote or locally
    remote_exists = remote_branch_exists(branch)
    if remote_exists:
        _run(["git", "fetch", "origin", f"{branch}:{branch}"])
    else:
        # Ensure local branch exists
        local_branch_check = _run(["git", "rev-parse", "--verify", branch])
        if local_branch_check.returncode != 0:
            print(f"[BOT-STATE] Initializing new branch '{branch}' from current HEAD...")
            _run(["git", "branch", branch])

    # Create temporary worktree
    temp_dir = Path(tempfile.mkdtemp(prefix="bot_state_wt_"))
    try:
        wt_add = _run(["git", "worktree", "add", str(temp_dir), branch])
        if wt_add.returncode != 0:
            print(f"[BOT-STATE] Failed to create worktree: {wt_add.stderr}")
            return False

        # Copy state files from workspace into worktree
        for p_str in STATE_PATHS:
            src = ROOT / p_str
            dst = temp_dir / p_str
            if not src.exists():
                continue
            if src.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

        # Set user in worktree
        _run(["git", "config", "user.name", BOT_NAME], cwd=temp_dir)
        _run(["git", "config", "user.email", BOT_EMAIL], cwd=temp_dir)

        # Stage and commit in worktree
        for p_str in STATE_PATHS:
            if (temp_dir / p_str).exists():
                _run(["git", "add", "-A", p_str], cwd=temp_dir)

        # Explicitly force-add bot state files that are gitignored on main (e.g. data/living_update_log.jsonl, data/living_article_facts.json)
        for bot_f in ("data/living_update_log.jsonl", "data/living_article_facts.json"):
            if (temp_dir / bot_f).exists():
                _run(["git", "add", "-f", bot_f], cwd=temp_dir)

        status = _run(["git", "status", "--porcelain"], cwd=temp_dir)
        if not status.stdout.strip():
            print("[BOT-STATE] No diff in worktree. State already clean.")
            return True

        commit_res = _run(["git", "commit", "-m", message], cwd=temp_dir)
        if commit_res.returncode != 0:
            print(f"[BOT-STATE] Commit failed: {commit_res.stderr}")
            return False
        print(f"[BOT-STATE] Committed state to '{branch}': {message}")

        # Push with retry logic for concurrent runs
        for attempt in range(1, retries + 1):
            if remote_exists:
                _run(["git", "pull", "--rebase", "origin", branch], cwd=temp_dir)
            push_res = _run(["git", "push", "origin", branch], cwd=temp_dir)
            if push_res.returncode == 0:
                print(f"[BOT-STATE] Successfully pushed state to 'origin/{branch}'.")
                return True
            print(f"[BOT-STATE] Push attempt {attempt}/{retries} failed: {push_res.stderr.strip()}")

        print(f"[BOT-STATE] Warning: Could not push to origin/{branch} after {retries} attempts.")
        return False

    finally:
        # Cleanup worktree
        _run(["git", "worktree", "remove", "--force", str(temp_dir)])
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Synchronize bot state with bot-state branch.")
    parser.add_argument("--pull", action="store_true", help="Pull latest state from bot-state branch into workspace.")
    parser.add_argument("--push", action="store_true", help="Push current state from workspace to bot-state branch.")
    parser.add_argument("--message", default="chore: update bot runtime state [skip ci]", help="Commit message for push.")
    parser.add_argument("--branch", default=DEFAULT_BRANCH, help="Target bot state branch name.")

    args = parser.parse_args()

    if args.pull:
        success = pull_state(args.branch)
        sys.exit(0 if success else 1)
    elif args.push:
        success = push_state(args.message, args.branch)
        sys.exit(0 if success else 1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
