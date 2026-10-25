#!/usr/bin/env python3
"""Build N29 packages for FINAL_UPLOAD, update README and SHA256SUMS."""
import hashlib
import os
import pathlib
import shutil
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FINAL_UPLOAD = ROOT / "FINAL_UPLOAD"
OLD_DIR = FINAL_UPLOAD / "_old"

SKIP = {".git", "node_modules", ".github", ".DS_Store", "Thumbs.db", "__pycache__"}


def lint_php():
    print("Linting PHP files...")
    fails = []
    for base in ["wp-theme", "wp-plugin", "tests"]:
        for p in sorted((ROOT / base).rglob("*.php")):
            r = subprocess.run(["php", "-l", str(p)], capture_output=True, text=True)
            if r.returncode != 0:
                fails.append(f"{p.relative_to(ROOT)}: {r.stderr or r.stdout}")
    if fails:
        raise SystemExit("LINT FAILED:\n" + "\n".join(fails))
    print("Lint passed: all PHP files are valid syntax.")


def make_zip(source_dir: pathlib.Path, archive_name: str, prefix_dir: str):
    target_zip = FINAL_UPLOAD / archive_name
    tmp = pathlib.Path(tempfile.mkdtemp())
    dest_dir = tmp / prefix_dir
    shutil.copytree(source_dir, dest_dir, ignore=shutil.ignore_patterns(*SKIP))

    with zipfile.ZipFile(target_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dest_dir.rglob("*")):
            if p.is_file():
                arcname = p.relative_to(tmp).as_posix()
                z.write(p, arcname)

    shutil.rmtree(tmp)
    sha = hashlib.sha256(target_zip.read_bytes()).hexdigest()
    size = target_zip.stat().st_size
    print(f"Created {archive_name}: {size:,} bytes | SHA256: {sha}")
    return sha


def main():
    lint_php()
    OLD_DIR.mkdir(parents=True, exist_ok=True)

    # Archive previous zips if present
    for old_file in [
        "02_ipob-data-1.2.2.zip",
        "04_ipobulletin-v4.1.15.zip",
        "06_ipob-accounts-1.0.5.zip",
    ]:
        src = FINAL_UPLOAD / old_file
        if src.exists():
            dest = OLD_DIR / old_file
            shutil.move(src, dest)
            print(f"Moved {old_file} -> _old/")

    # Build new packages
    hubs_sha = make_zip(ROOT / "wp-plugin" / "ipob-hubs", "01_ipob-hubs-1.3.17.zip", "ipob-hubs")
    data_sha = make_zip(ROOT / "wp-plugin" / "ipob-data", "02_ipob-data-1.2.3.zip", "ipob-data")
    theme_sha = make_zip(ROOT / "wp-theme" / "ipobulletin-v4", "04_ipobulletin-v4.1.16.zip", "ipobulletin-v4")
    accounts_sha = make_zip(ROOT / "wp-plugin" / "ipob-accounts", "06_ipob-accounts-1.0.6.zip", "ipob-accounts")

    # Read existing 03 and 05 hashes
    glossary_sha = hashlib.sha256((FINAL_UPLOAD / "03_ipob-glossary-1.1.1.zip").read_bytes()).hexdigest()
    permalinks_sha = hashlib.sha256((FINAL_UPLOAD / "05_ipob-permalinks-2.0.0.zip").read_bytes()).hexdigest()

    # Write SHA256SUMS.txt
    sha_content = f"""# SHA256 checksums - N29 package (theme 4.1.16, hubs 1.3.17, data 1.2.3, glossary 1.1.1, accounts 1.0.6, permalinks 2.0.0)

{hubs_sha}  01_ipob-hubs-1.3.17.zip
{data_sha}  02_ipob-data-1.2.3.zip
{glossary_sha}  03_ipob-glossary-1.1.1.zip
{theme_sha}  04_ipobulletin-v4.1.16.zip
{permalinks_sha}  05_ipob-permalinks-2.0.0.zip
{accounts_sha}  06_ipob-accounts-1.0.6.zip
"""
    (FINAL_UPLOAD / "SHA256SUMS.txt").write_text(sha_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/SHA256SUMS.txt")

    # Write 00_README_UPLOAD_STEPS.txt
    readme_content = """UPLOAD STEPS - checked by Hermes on 26 Oct 2026 (N29: theme 4.1.16, hubs 1.3.17, data 1.2.3, accounts 1.0.6, glossary 1.1.1, permalinks 2.0.0)
==================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 02_ipob-data-1.2.3.zip       (rejects silent truncation, verifies database option commit, passes stored row counts in response)
2. 06_ipob-accounts-1.0.6.zip   (reader sign-in modal displays brand lockup: logo icon + "IPO Bulletin" wordmark in light and dark mode)
3. 04_ipobulletin-v4.1.16.zip   (WP Admin > Appearance > Themes > Upload Theme > Replace active with uploaded:
                               - Strips 49KB stale editor HTML at render time on /upcoming-ipos/
                               - Displays live open issues banner: "N issues open for bidding today (DD Mon YYYY, IST)"
                               - /recently-closed-ipos/ shows feed timestamp in IST and marks stale when > 24h
                               - Category and archive cards fix: eliminates nested <a> tags and research-card clipping, guarantees >= 4.5:1 AA contrast)

POST-UPLOAD VERIFICATION
1. Verify /wp-json/ipob/v1/ipo-data returns full 54+ rows without silent drops.
2. Check /upcoming-ipos/ in private tab:
   - Header shows live open bidding count and IST date
   - Zero occurrences of "25 Oct 2026" or legacy KPI grid
3. Check /recently-closed-ipos/:
   - Shows "data as of <feed timestamp> IST"
   - Issues closed within 30 days and not listed appear
4. Check /category/ipo-news-analysis/ and /category/ipo-guides/:
   - Archive cards display readable titles and thumbnails with high contrast
   - No blank cards at 70% desktop zoom
5. Click "Reader Sign In":
   - Modal header displays both logo icon AND wordmark ("IPO" in white/main + "Bulletin" in teal)
6. Purge LiteSpeed Cache (LiteSpeed Cache > Purge All).
"""
    (FINAL_UPLOAD / "00_README_UPLOAD_STEPS.txt").write_text(readme_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt")


if __name__ == "__main__":
    main()
