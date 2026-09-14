"""
Cloud <-> Localhost Bidirectional Synchronization Engine for IPOBulletin.com.
Ensures GitHub Actions (cloud) and local computer stay 100% synchronized simultaneously.
Neither side ever feels 'lost' or wonders where things were left last time.
"""

import json
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

BASE_DIR = Path(__file__).resolve().parent.parent
COLLAB_DIR = BASE_DIR / "collaboration"
EXCHANGE_DIR = BASE_DIR / "h-a-exchange"
HANDOFF_FILE = EXCHANGE_DIR / "handoff.json"

def get_git_cmd() -> str:
    """Finds git executable on Windows or Linux."""
    if shutil.which("git"):
        return "git"
    win_path = r"C:\Users\Raj K Verma\AppData\Local\Programs\Git\cmd\git.exe"
    if Path(win_path).exists():
        return win_path
    return "git"

def git_pull_latest() -> bool:
    """Pulls latest commits from origin main with rebase and autostash."""
    git = get_git_cmd()
    try:
        res = subprocess.run(
            [git, "pull", "--rebase", "--autostash", "origin", "main"],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=45
        )
        if res.returncode == 0:
            print("[SYNC] Successfully pulled latest cloud state from GitHub main.")
            return True
        else:
            print(f"[SYNC] Git pull note: {res.stderr.strip() or res.stdout.strip()}")
            return False
    except Exception as e:
        print(f"[SYNC] Git pull error: {e}")
        return False

def get_handoff_state() -> Dict[str, Any]:
    """Reads structured handoff state from h-a-exchange/handoff.json."""
    if not HANDOFF_FILE.exists():
        return {}
    try:
        return json.loads(HANDOFF_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[SYNC] Error reading handoff.json: {e}")
        return {}

def update_handoff_state(env_label: str, new_publishes: Optional[List[Dict[str, Any]]] = None) -> bool:
    """Updates handoff.json with exact run details, environment, and recent publishes."""
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
    data = get_handoff_state()
    if not data:
        data = {
            "protocol_version": 1,
            "pipeline_version": "cron */30 cloud + continuous_daemon.py local",
            "open_items": [],
            "recent_publishes": []
        }

    data["last_updated_by"] = "antigravity"
    data["last_updated_at"] = now_str
    data["last_environment"] = env_label
    data["last_ag_session"] = f"Ran pipeline on {env_label} at {now_str}"

    if new_publishes:
        if "recent_publishes" not in data:
            data["recent_publishes"] = []
        for item in new_publishes:
            data["recent_publishes"].insert(0, {
                "id": item.get("id"),
                "title": item.get("title"),
                "link": item.get("link"),
                "environment": env_label,
                "time": now_str
            })
        data["recent_publishes"] = data["recent_publishes"][:15]

    try:
        HANDOFF_FILE.parent.mkdir(parents=True, exist_ok=True)
        HANDOFF_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except Exception as e:
        print(f"[SYNC] Error saving handoff.json: {e}")
        return False

def git_commit_and_push(env_label: str, commit_msg: Optional[str] = None) -> bool:
    """Stages publication tracker and exchange files, commits, and pushes to origin main."""
    git = get_git_cmd()
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M %p")
    msg = commit_msg or f"sync({env_label}): update publication tracker and exchange state [{now_str}] [skip ci]"

    try:
        # 1. Stage tracking files
        subprocess.run(
            [git, "add", "data/published.db", "data/used_thumbnails.json", "collaboration/", "h-a-exchange/"],
            cwd=str(BASE_DIR),
            capture_output=True,
            timeout=20
        )

        # 2. Check if there are staged changes
        diff_check = subprocess.run(
            [git, "diff", "--staged", "--quiet"],
            cwd=str(BASE_DIR),
            timeout=15
        )
        if diff_check.returncode == 0:
            # No changes to commit
            return True

        # 3. Commit
        commit_res = subprocess.run(
            [git, "commit", "-m", msg],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=20
        )
        if commit_res.returncode != 0:
            print(f"[SYNC] Git commit note: {commit_res.stderr.strip()}")
            return False

        # 4. Push
        push_res = subprocess.run(
            [git, "push", "origin", "main"],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            timeout=35
        )
        if push_res.returncode == 0:
            print(f"[SYNC] Pushed {env_label} state successfully to origin main.")
            return True
        else:
            print(f"[SYNC] Push rejected, attempting rebase pull and retry...")
            git_pull_latest()
            retry_push = subprocess.run(
                [git, "push", "origin", "main"],
                cwd=str(BASE_DIR),
                capture_output=True,
                text=True,
                timeout=35
            )
            return retry_push.returncode == 0

    except Exception as e:
        print(f"[SYNC] Git commit & push error: {e}")
        return False
