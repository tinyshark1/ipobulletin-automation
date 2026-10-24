#!/usr/bin/env python3
"""Build the theme zip, lint-gated: if any repo PHP fails `php -l`, no zip is written.

Produces ipobulletin-v4.1.7.zip (final) and the preview variant, into FINAL_UPLOAD/.
"""
import hashlib
import pathlib
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path("C:/Users/Raj K Verma/ipob-worktree-master")
SRC = ROOT / "wp-theme" / "ipobulletin-v4"
OUT = ROOT / "h-a-exchange" / "hermes-notes" / "FINAL_UPLOAD"
VERSION = "4.1.7"
SKIP = {".git", "node_modules", ".github", ".DS_Store", "Thumbs.db"}


def lint_all() -> None:
    fails = []
    for p in sorted((ROOT / "wp-theme").rglob("*.php")):
        r = subprocess.run(["php", "-l", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            fails.append(str(p.relative_to(ROOT)))
    if fails:
        raise SystemExit("LINT FAILED, no zip written:\n" + "\n".join(fails))


def build(theme_name: str, out_name: str) -> None:
    tmp = pathlib.Path(tempfile.mkdtemp())
    folder = tmp / ("ipobulletin-v4" if "final" in out_name else "ipobulletin-v4-preview")
    shutil.copytree(SRC, folder, ignore=shutil.ignore_patterns(*SKIP))
    css = folder / "style.css"
    t = css.open(encoding="utf-8").read()
    t = re.sub(r"Theme Name:[^\r\n]*", "Theme Name: " + theme_name, t, count=1)
    css.write_text(t, encoding="utf-8")
    out = OUT / out_name
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(tmp).as_posix())
                n += 1
    shutil.rmtree(tmp)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out_name}: {out.stat().st_size} B, {n} files, sha256 {sha}")


if __name__ == "__main__":
    lint_all()
    print("lint: clean")
    v = VERSION.replace(".", "")
    build(f"IPO Bulletin v4 PREVIEW {VERSION}", f"ipobulletin-v{v}-preview.zip")
    build("IPO Bulletin v4", f"ipobulletin-v{v}.zip")
    print("done")
