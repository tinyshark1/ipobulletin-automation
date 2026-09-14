"""
Continuous 10-Minute Publishing Daemon for IPO Bulletin.
Runs 1 verified post per cycle, rests for 5 minutes, then resumes thorough multi-source research.
Produces 6 verified posts per hour.
"""

import sys
import time
from datetime import datetime
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from run_pipeline import run

REST_MINUTES = 5
REST_SECONDS = REST_MINUTES * 60

def start_daemon():
    print("=" * 70)
    print("  IPO BULLETIN AUTONOMOUS 10-MIN DAEMON (6 POSTS / HOUR)")
    print("  - Mode: 1 Verified Post -> 5 Min Rest -> Thorough Re-research")
    print("=" * 70)

    cycle = 1
    while True:
        now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
        print(f"\n[{now_str}] >>> STARTING CYCLE #{cycle} <<<")
        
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
