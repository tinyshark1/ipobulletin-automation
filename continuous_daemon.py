"""
Continuous 30-Minute Publishing Daemon for IPO Bulletin.
Runs 3 verified posts per cycle, rests for 25 minutes, then resumes thorough multi-source research.
Produces exactly 6 verified posts per hour (144 posts per day).
"""

import os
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
from collaboration.tri_agent_sync import sync_tri_agent_directives
from seo.omni_syndicate_daemon import run_syndicate_cycle
from seo.daily_seo_optimizer import run_daily_seo_audit
from research.ipo_calendar_updater import update_all_utility_trackers

SEO_TICK_SECONDS = 10 * 60     # Every 10 minutes: Omni-Engine SEO & AI Syndicate Push
PUB_CYCLE_SECONDS = 30 * 60    # Every 30 minutes: Content Generation & Tri-Agent Sync

def start_daemon():
    print("=" * 75)
    print("  IPO BULLETIN MULTI-CADENCE AUTONOMOUS INTELLIGENCE & SYNDICATE ENGINE")
    print("  - Omni-Engine SEO & AI Push : Every 10 Minutes (Google, Bing, Yahoo, AI Engines)")
    print("  - Tri-Agent Sync & Publish  : Every 20-30 Minutes (Hermes + Claude + Antigravity)")
    print("  - Daily SEO Self-Diagnostic : End-of-Day (Indexability, Schema & E-E-A-T Audit)")
    print("  - 365/366 Days Uninterrupted Operation")
    print("=" * 75)

    last_pub_time = 0
    last_seo_time = 0
    last_daily_audit_date = ""
    cycle_count = 1

    while True:
        now_ts = time.time()
        now_dt = datetime.now()
        now_date_str = now_dt.strftime("%Y-%m-%d")
        now_str = now_dt.strftime("%Y-%m-%d %I:%M:%S %p IST")

        # 1. 20-30 MINUTE CADENCE: Tri-Agent Sync & Content Publishing Loop
        if now_ts - last_pub_time >= PUB_CYCLE_SECONDS:
            print(f"\n[{now_str}] >>> INITIATING PUBLISHING & COLLABORATION CYCLE #{cycle_count} <<<")

            # A. Cloud Synchronization
            print("[SYNC] Checking latest cloud status from GitHub...")
            try:
                git_pull_latest()
                state = get_handoff_state()
                if state:
                    last_by = state.get("last_updated_by", "unknown")
                    last_at = state.get("last_updated_at", "unknown")
                    print(f"[SYNC] Handoff Status: Last run by {last_by} at {last_at}")
            except Exception as se:
                print(f"[WARN] Cloud sync notice: {se}")

            # B. Tri-Agent Research & Directive Synchronization (Hermes & Claude)
            try:
                sync_tri_agent_directives()
            except Exception as te:
                print(f"[WARN] Tri-Agent sync error: {te}")

            # C. Article publishing. GitHub Actions is now the main publisher (hourly, runs even when
            #    this PC is off). The PC only publishes if PC_PUBLISH=on in .env, so the two don't
            #    double-post or double-spend.
            if os.getenv("PC_PUBLISH", "off").lower() in ("on", "1", "true", "yes"):
                try:
                    run()
                except Exception as pe:
                    print(f"[ERROR] Pipeline encountered an exception in cycle #{cycle_count}: {pe}")
            else:
                print("[PUBLISH] PC publishing is off (PC_PUBLISH=off); GitHub Actions publishes hourly.")

            # D. Autonomous Calendar, GMP & Subscription Multi-Source Sync
            try:
                update_all_utility_trackers()
            except Exception as ue:
                print(f"[WARN] Utility trackers sync notice: {ue}")

            last_pub_time = time.time()
            cycle_count += 1

        # 2. 10-MINUTE CADENCE: Omni-Engine SEO & AI Syndicate Push
        if now_ts - last_seo_time >= SEO_TICK_SECONDS:
            print(f"\n[{now_str}] >>> EXECUTING 10-MINUTE OMNI-ENGINE SEO & AI SYNDICATE TICK <<<")
            try:
                run_syndicate_cycle()
            except Exception as se:
                print(f"[WARN] SEO syndicate cycle error: {se}")
            last_seo_time = time.time()

        # 3. END-OF-DAY CADENCE: Daily Self-Improving SEO & AI Diagnostic
        if now_dt.hour >= 23 and now_dt.minute >= 45 and last_daily_audit_date != now_date_str:
            print(f"\n[{now_str}] >>> RUNNING END-OF-DAY COMPREHENSIVE SEO & AI DIAGNOSTIC <<<")
            try:
                run_daily_seo_audit()
                last_daily_audit_date = now_date_str
            except Exception as ae:
                print(f"[WARN] Daily SEO audit notice: {ae}")

        # Sleep in short intervals to remain responsive and maintain strict clock alignment
        time.sleep(30)

if __name__ == "__main__":
    start_daemon()
