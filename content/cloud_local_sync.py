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
HANDOFF_FILE = EXCHANGE_DIR / "handoff.json"   # hand-edited: open_items (id, owner, status, ack)
TRACKER_FILE = EXCHANGE_DIR / "tracker.json"   # automatic: last run, environment, recent publishes

def get_git_cmd() -> str:
    """Finds git executable on Windows or Linux."""
    if shutil.which("git"):
        return "git"
    win_path = r"C:\Users\Raj K Verma\AppData\Local\Programs\Git\cmd\git.exe"
    if Path(win_path).exists():
        return win_path
    return "git"

def _clear_stuck_rebase() -> None:
    """
    Defensive guard added 2026-09-25 (Claude).

    Root cause found live on tinyshark: a `git pull --rebase --autostash`
    call failed mid-rebase (see logs/scheduled_runs.log, 2026-09-24
    ~15:55 UTC), leaving `.git/rebase-merge` behind. Every subsequent
    `git pull --rebase` in this process refuses to run ("It seems that
    there is already a rebase-merge directory...") until that directory
    is cleared -- and nothing in this file ever cleared it automatically.
    The stuck state was cleared manually once (git internals show a clean
    pull ~1.5h after the failure), but the daemon itself never recovered
    on its own, and a future occurrence would silently block every local
    push/pull cycle again the same way.

    Called defensively at the top of git_pull_latest() so a stuck rebase
    from a prior failed run can never again block sync indefinitely.
    """
    git = get_git_cmd()
    for stuck_dir in (".git/rebase-merge", ".git/rebase-apply"):
        if (BASE_DIR / stuck_dir).exists():
            print(f"[SYNC] Detected stuck {stuck_dir} from a prior failed rebase -- running 'git rebase --abort' to recover.")
            try:
                res = subprocess.run(
                    [git, "rebase", "--abort"],
                    cwd=str(BASE_DIR),
                    capture_output=True,
                    text=True,
                    timeout=20
                )
                if res.returncode == 0:
                    print("[SYNC] Stuck rebase cleared successfully.")
                else:
                    print(f"[SYNC] 'git rebase --abort' did not fully clear the stuck state: {res.stderr.strip() or res.stdout.strip()}")
            except Exception as e:
                print(f"[SYNC] Error while clearing stuck rebase: {e}")

def log_sync_alert_to_replies(error_msg: str) -> None:
    """Appends an alert to REPLIES_from_antigravity.md so Claude and Raj are immediately aware of git issues."""
    replies_path = BASE_DIR / "h-a-exchange" / "claude-notes" / "REPLIES_from_antigravity.md"
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
    entry = f"\n\n### [SYNC ALERT] Git pull/rebase failure — {now_str}\nError: {error_msg}\nStatus: BLOCKED\nNotes: Automated git pull failed. Immediate attention required to prevent divergence.\n"
    try:
        replies_path.parent.mkdir(parents=True, exist_ok=True)
        with open(replies_path, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception as e:
        print(f"[SYNC] Error writing alert to REPLIES: {e}")

def git_pull_latest() -> bool:
    """Pulls latest commits from origin main with rebase and autostash. Logs loudly and alerts on failure."""
    git = get_git_cmd()
    _clear_stuck_rebase()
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
            err_msg = res.stderr.strip() or res.stdout.strip()
            print(f"\n{'='*70}\n[SYNC ALERT] Git pull/rebase FAILED! Code: {res.returncode}\n{err_msg}\n{'='*70}\n")
            log_sync_alert_to_replies(err_msg)
            return False
    except Exception as e:
        err_msg = str(e)
        print(f"\n{'='*70}\n[SYNC ALERT] Git pull exception: {err_msg}\n{'='*70}\n")
        log_sync_alert_to_replies(err_msg)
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

def get_tracker_state() -> Dict[str, Any]:
    """Reads the automatic run tracker (h-a-exchange/tracker.json)."""
    if not TRACKER_FILE.exists():
        return {}
    try:
        return json.loads(TRACKER_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[SYNC] Error reading tracker.json: {e}")
        return {}


def update_handoff_state(env_label: str, new_publishes: Optional[List[Dict[str, Any]]] = None) -> bool:
    """Records run details, environment and recent publishes in tracker.json (never in handoff.json,
    which holds only the hand-maintained open_items)."""
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
    data = get_tracker_state() or {"recent_publishes": []}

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
        TRACKER_FILE.parent.mkdir(parents=True, exist_ok=True)
        TRACKER_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True
    except Exception as e:
        print(f"[SYNC] Error saving tracker.json: {e}")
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
