"""Sync skills files to .agent/skills/ directory."""
import shutil
from pathlib import Path

src = Path("skills/fintech-editorial-writer/article_template.md")
dst = Path(".agent/skills/fintech-editorial-writer/article_template.md")
dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
print(f"Synced {src} -> {dst}")
