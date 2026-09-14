"""
Continuous 30-Minute Publishing Daemon for IPO Bulletin.
Runs 3 verified posts per cycle, rests for 25 minutes, then resumes thorough multi-source research.
Produces exactly 6 verified posts per hour (144 posts per day).
"""

import sys
import time
from datetime import datetime
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from run_pipeline import run
from content.cloud_local_sync import git_pull_latest, get_handoff_state

REST_MINUTES = 25
REST_SECONDS = REST_MINUTES * 60

def start_daemon():
    print("=" * 70)
    print("  IPO BULLETIN AUTONOMOUS 30-MIN DAEMON (3 POSTS / 30 MIN = 6 POSTS / HOUR)")
    print("  - Bidirectional Cloud <-> Localhost Synchronization Active")
    print("  - Mode: 3 Verified Posts -> 25 Min Rest -> Thorough Re-research")
    print("=" * 70)

    cycle = 1
    while True:
        now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
        print(f"\n[{now_str}] >>> STARTING CYCLE #{cycle} <<<")

        # 1. Pull latest cloud state & display status
        print("[SYNC] Checking latest cloud status from GitHub...")
        git_pull_latest()
        state = get_handoff_state()
        if state:
            last_by = state.get("last_updated_by", "unknown")
            last_at = state.get("last_updated_at", "unknown")
            last_env = state.get("last_environment", "unknown")
            print(f"[SYNC] Handoff Status: Last run by {last_by} at {last_at} on {last_env}")
        
        try:
            run()
        except Exception as e:
            print(f"[ERROR] Pipeline encountered an exception in cycle #{cycle}: {e}")

        print(f"\n[REST] Cycle #{cycle} completed at {datetime.now().strftime('%I:%M:%S %p IST')}.")
        print(f"[REST] Resting setup for {REST_MINUTES} minutes before next multi-source research cycle...")
        
        try:
            for remaining in range(REST_SECONDS, 0, -30):
                mins = remaining // 60
                secs = remaining % 60
                print(f"[RESTING] Resuming research in {mins}m {secs}s...", end="\r", flush=True)
                time.sleep(min(30, remaining))
            print("\n[WAKEUP] Rest period concluded. Initiating primary market intelligence sweep...")
        except KeyboardInterrupt:
            print("\n[EXIT] Daemon stopped by user.")
            break

        cycle += 1

if __name__ == "__main__":
    start_daemon()
