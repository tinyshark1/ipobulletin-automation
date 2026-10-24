"""N9 packaging: two zips (preview + final), identical except the Theme Name header."""
import hashlib
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(".").resolve()
SRC = ROOT / "wp-theme" / "ipobulletin-v4"
OUT = ROOT / "h-a-exchange" / "hermes-notes" / "master"
OUT.mkdir(parents=True, exist_ok=True)

SKIP_DIRS = {"node_modules", ".git", ".github"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}


def copy_tree(dest):
    dest.mkdir(parents=True)
    for p in sorted(SRC.iterdir()):
        if p.name in SKIP_DIRS or p.name in SKIP_FILES:
            continue
        target = dest / p.name
        if p.is_dir():
            shutil.copytree(p, target, ignore=shutil.ignore_patterns(*SKIP_DIRS, *SKIP_FILES))
        else:
            shutil.copy2(p, target)


def set_theme_name(style_path, name):
    """Rewrite only the Theme Name line, keeping every other byte (and its line ending)."""
    raw = style_path.open(encoding="utf-8", newline="").read()
    lines = raw.splitlines(keepends=True)
    hits = 0
    for i, line in enumerate(lines):
        if line.lstrip().startswith("Theme Name:"):
            ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            lines[i] = "Theme Name: " + name + ending
            hits += 1
            break
    assert hits == 1, "no Theme Name header in style.css"
    style_path.write_text("".join(lines), encoding="utf-8", newline="")


def build(folder_name, theme_name, out_name):
    out = OUT / out_name
    tmp = OUT / (out_name + ".build")
    if tmp.exists():
        shutil.rmtree(tmp)
    copy_tree(tmp / folder_name)
    set_theme_name(tmp / folder_name / "style.css", theme_name)

    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((tmp / folder_name).rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(tmp).as_posix())
                n += 1
    shutil.rmtree(tmp)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out_name}: {out.stat().st_size} bytes, {n} files, sha256 {sha}")
    return out, sha, n


preview = build("ipobulletin-v4-412-preview", "IPO Bulletin v4 PREVIEW 4.1.2", "ipobulletin-v4-412-preview.zip")
final = build("ipobulletin-v4", "IPO Bulletin v4", "ipobulletin-v4-412.zip")
print("preview sha:", preview[1])
print("final   sha:", final[1])
