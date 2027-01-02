"""
Automated, consistent backup of Open WebUI SQLite database.
Uses SQLite backup API to ensure zero corruption even while the database is actively being written.
Maintains a rotating window of the 7 most recent backups.
"""
import os
import sqlite3
import datetime
from pathlib import Path

DB_PATH = Path(r"C:\Users\Raj K Verma\AppData\Roaming\open-webui\data\webui.db")
BACKUP_DIR = Path(r"C:\Users\Raj K Verma\ai-workspace\backups")
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

def perform_backup(max_keep: int = 7) -> Path:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")

    now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_path = BACKUP_DIR / f"webui_{now_str}.db"

    # Use SQLite's online backup API for safe, transaction-consistent copy
    src_con = sqlite3.connect(DB_PATH)
    dest_con = sqlite3.connect(dest_path)
    with dest_con:
        src_con.backup(dest_con, pages=250)
    dest_con.close()
    src_con.close()

    print(f"[OK] Database backed up to: {dest_path} ({dest_path.stat().st_size} bytes)")

    # Clean up old backups, keeping only the newest `max_keep` files
    backups = sorted(BACKUP_DIR.glob("webui_*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    if len(backups) > max_keep:
        for old in backups[max_keep:]:
            try:
                old.unlink()
                print(f"[REMOVED] Pruned old backup: {old.name}")
            except Exception as e:
                print(f"[WARN] Failed to delete {old.name}: {e}")

    return dest_path

if __name__ == "__main__":
    perform_backup()
