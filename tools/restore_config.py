"""
Restore Open WebUI tools, skills, prompts, models, and config from versioned JSON files
into webui.db.
Usage:
    python restore_config.py [--dry-run] [--db-path PATH]
"""
import sqlite3
import json
import sys
import argparse
from pathlib import Path

DEFAULT_DB = Path(r"C:\Users\Raj K Verma\AppData\Roaming\open-webui\data\webui.db")
DEFAULT_EXPORT_DIR = Path(r"C:\Users\Raj K Verma\ai-workspace\owui-config")

def restore(db_path=DEFAULT_DB, export_dir=DEFAULT_EXPORT_DIR, dry_run=False):
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}")

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    restored = {"tools": 0, "skills": 0, "prompts": 0, "models": 0, "config": 0}

    # 1. Restore Tools
    tools_dir = export_dir / "tools"
    if tools_dir.exists():
        for p in tools_dir.glob("*.json"):
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            cols = list(d.keys())
            placeholders = ", ".join("?" for _ in cols)
            col_names = ", ".join(cols)
            sql = f"INSERT OR REPLACE INTO tool ({col_names}) VALUES ({placeholders})"
            if not dry_run:
                cur.execute(sql, [d[c] for c in cols])
            restored["tools"] += 1

    # 2. Restore Skills
    skills_dir = export_dir / "skills"
    if skills_dir.exists():
        for p in skills_dir.glob("*.json"):
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            cols = list(d.keys())
            placeholders = ", ".join("?" for _ in cols)
            col_names = ", ".join(cols)
            sql = f"INSERT OR REPLACE INTO skill ({col_names}) VALUES ({placeholders})"
            if not dry_run:
                cur.execute(sql, [d[c] for c in cols])
            restored["skills"] += 1

    # 3. Restore Prompts
    prompts_dir = export_dir / "prompts"
    if prompts_dir.exists():
        for p in prompts_dir.glob("*.json"):
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            cols = list(d.keys())
            placeholders = ", ".join("?" for _ in cols)
            col_names = ", ".join(cols)
            sql = f"INSERT OR REPLACE INTO prompt ({col_names}) VALUES ({placeholders})"
            if not dry_run:
                cur.execute(sql, [d[c] for c in cols])
            restored["prompts"] += 1

    # 4. Restore Models
    models_dir = export_dir / "models"
    if models_dir.exists():
        for p in models_dir.glob("*.json"):
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            cols = list(d.keys())
            placeholders = ", ".join("?" for _ in cols)
            col_names = ", ".join(cols)
            sql = f"INSERT OR REPLACE INTO model ({col_names}) VALUES ({placeholders})"
            if not dry_run:
                cur.execute(sql, [d[c] for c in cols])
            restored["models"] += 1

    # 5. Restore Config
    cfg_file = export_dir / "config.json"
    if cfg_file.exists():
        with open(cfg_file, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for k, v in cfg.items():
            sql = "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)"
            if not dry_run:
                cur.execute(sql, (k, v))
            restored["config"] += 1

    if not dry_run:
        con.commit()
    con.close()

    status = "DRY-RUN: Would restore" if dry_run else "Successfully restored"
    print(f"{status}: {restored['tools']} tools, {restored['skills']} skills, {restored['prompts']} prompts, {restored['models']} models, {restored['config']} config keys into {db_path}")
    return restored

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--db-path", default=str(DEFAULT_DB))
    args = parser.parse_args()
    restore(Path(args.db_path), dry_run=args.dry_run)
