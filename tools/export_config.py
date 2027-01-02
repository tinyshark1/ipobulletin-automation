import sqlite3
import json
import os
from pathlib import Path

DB_PATH = Path(r"C:\Users\Raj K Verma\AppData\Roaming\open-webui\data\webui.db")
EXPORT_DIR = Path(r"C:\Users\Raj K Verma\ai-workspace\owui-config")
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

(EXPORT_DIR / "tools").mkdir(exist_ok=True)
(EXPORT_DIR / "skills").mkdir(exist_ok=True)
(EXPORT_DIR / "prompts").mkdir(exist_ok=True)
(EXPORT_DIR / "models").mkdir(exist_ok=True)

con = sqlite3.connect(DB_PATH)
con.row_factory = sqlite3.Row
cur = con.cursor()

# 1. Export Tools
tools = cur.execute("SELECT * FROM tool").fetchall()
for t in tools:
    td = dict(t)
    slug = "".join(c if c.isalnum() else "_" for c in td["name"]).lower()
    with open(EXPORT_DIR / "tools" / f"{slug}.json", "w", encoding="utf-8") as f:
        json.dump(td, f, indent=2, ensure_ascii=False)
print(f"Exported {len(tools)} tools.")

# 2. Export Skills
skills = cur.execute("SELECT * FROM skill").fetchall()
for s in skills:
    sd = dict(s)
    slug = "".join(c if c.isalnum() else "_" for c in sd["name"]).lower()
    with open(EXPORT_DIR / "skills" / f"{slug}.json", "w", encoding="utf-8") as f:
        json.dump(sd, f, indent=2, ensure_ascii=False)
print(f"Exported {len(skills)} skills.")

# 3. Export Prompts
prompts = cur.execute("SELECT * FROM prompt").fetchall()
for p in prompts:
    pd = dict(p)
    slug = "".join(c if c.isalnum() else "_" for c in pd["command"]).lower()
    with open(EXPORT_DIR / "prompts" / f"{slug}.json", "w", encoding="utf-8") as f:
        json.dump(pd, f, indent=2, ensure_ascii=False)
print(f"Exported {len(prompts)} prompts.")

# 4. Export Models
models = cur.execute("SELECT * FROM model").fetchall()
for m in models:
    md = dict(m)
    slug = "".join(c if c.isalnum() else "_" for c in md["name"]).lower()
    with open(EXPORT_DIR / "models" / f"{slug}.json", "w", encoding="utf-8") as f:
        json.dump(md, f, indent=2, ensure_ascii=False)
print(f"Exported {len(models)} models.")

# 5. Export Config
configs = cur.execute("SELECT key, value FROM config").fetchall()
cfg_dict = {c["key"]: c["value"] for c in configs}
with open(EXPORT_DIR / "config.json", "w", encoding="utf-8") as f:
    json.dump(cfg_dict, f, indent=2, ensure_ascii=False)
print(f"Exported {len(configs)} config keys.")
