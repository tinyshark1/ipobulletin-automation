"""
N24 §6 packaging:
- Move old zips to FINAL_UPLOAD/_old/
- Rebuild changed zips: ipob-data (1.1.5), theme (4.1.10)
- Carry forward unchanged zips: hubs (1.3.15), glossary (1.1.0),
  permalinks (2.0.0), accounts (1.0.4)
- Generate SHA256SUMS.txt
- Update 00_README_UPLOAD_STEPS.txt
"""
import hashlib
import pathlib
import shutil
import zipfile

ROOT = pathlib.Path(".").resolve()
FINAL = ROOT / "FINAL_UPLOAD"
OLD = FINAL / "_old"
OLD.mkdir(parents=True, exist_ok=True)

SKIP_DIRS = {"node_modules", ".git", ".github"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}

# Source directories and their zip output names
ZIPS_TO_BUILD = [
    ("wp-plugin/ipob-hubs",     "01_ipob-hubs-1.3.15.zip"),
    ("wp-plugin/ipob-data",     "02_ipob-data-1.1.5.zip"),
    ("wp-plugin/ipob-glossary", "03_ipob-glossary-1.1.0.zip"),
    ("wp-theme/ipobulletin-v4", "04_ipobulletin-v4.1.11.zip"),
]

# Unchanged zips to carry forward
ZIPS_CARRY = [
    "05_ipob-permalinks-2.0.0.zip",
    "06_ipob-accounts-1.0.4.zip",
]

# Proposed YAML files to carry forward
YML_CARRY = ["08_hub-fill.yml.proposed", "09_ipoguru-sync.yml.proposed"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def build_zip(src_dir, out_name):
    src = ROOT / src_dir
    out = FINAL / out_name
    top_folder = src.name
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                if any(skip in p.parts for skip in SKIP_DIRS):
                    continue
                if p.name in SKIP_FILES:
                    continue
                arc = p.relative_to(src.parent).as_posix()
                z.write(p, arc)
                n += 1
    sha = sha256(out)
    size = out.stat().st_size
    print(f"  {out_name}: {size} bytes, {n} files, sha256 {sha[:16]}...")
    return out_name, sha, size, n


print("=== N24 §6: Packaging ===\n")

# Step 1: Move current zips to _old/
print("Moving current zips to _old/ ...")
moved = []
for f in sorted(FINAL.glob("[0-9]*_*.zip")):
    dest = OLD / f.name
    if dest.exists():
        dest.unlink()
    shutil.move(str(f), str(dest))
    moved.append(f.name)
    print(f"  {f.name} -> _old/")

# Step 2: Build new zips (including unchanged ones for consistency)
print("\nBuilding new zips ...")
hashes = {}
zip_sizes = {}
for src_dir, out_name in ZIPS_TO_BUILD:
    name, sha, size, files = build_zip(src_dir, out_name)
    hashes[name] = sha
    zip_sizes[name] = (size, files)

# Step 3: Carry forward unchanged plugin zips
print("\nCarrying forward unchanged zips ...")
for name in ZIPS_CARRY:
    old_path = OLD / name
    dst = FINAL / name
    if not dst.exists():
        if old_path.exists():
            shutil.copy2(str(old_path), str(dst))
            hashes[name] = sha256(dst)
            print(f"  {name}: carried from _old/ ({hashes[name][:16]}...)")
        else:
            print(f"  WARNING: {name} not found in _old/")
    else:
        hashes[name] = sha256(dst)
        print(f"  {name}: already present ({hashes[name][:16]}...)")

# Step 4: Carry forward proposed YAMLs
for yml in YML_CARRY:
    src = OLD / yml
    if src.exists():
        shutil.copy2(str(src), str(FINAL / yml))
        print(f"  {yml}: copied from _old/")

# Step 5: Generate SHA256SUMS.txt
print("\nGenerating SHA256SUMS.txt ...")
lines = ["# SHA256 checksums - N24 final package (theme 4.1.11, ipob-data 1.1.5)\n"]
for fname in sorted(hashes.keys()):
    lines.append(f"{hashes[fname]}  {fname}")
lines.append("")
sums_path = FINAL / "SHA256SUMS.txt"
sums_path.write_text("\n".join(lines), encoding="utf-8")
print(f"  Written {sums_path.name}")

# Step 6: Print summary
print("\n=== Summary ===")
for fname in sorted(hashes.keys()):
    info = zip_sizes.get(fname, ("(carried)", 0))
    print(f"  {fname}: sha256={hashes[fname][:16]}... size={info[0]}B files={info[1]}")
