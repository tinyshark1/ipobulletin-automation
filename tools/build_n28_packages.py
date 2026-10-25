#!/usr/bin/env python3
"""Build N28 packages for FINAL_UPLOAD, update README and SHA256SUMS."""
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
        "01_ipob-hubs-1.3.16.zip",
        "02_ipob-data-1.2.1.zip",
        "04_ipobulletin-v4.1.14.zip",
        "06_ipob-accounts-1.0.4.zip",
    ]:
        src = FINAL_UPLOAD / old_file
        if src.exists():
            dest = OLD_DIR / old_file
            shutil.move(src, dest)
            print(f"Moved {old_file} -> _old/")

    # Build new packages
    hubs_sha = make_zip(ROOT / "wp-plugin" / "ipob-hubs", "01_ipob-hubs-1.3.17.zip", "ipob-hubs")
    data_sha = make_zip(ROOT / "wp-plugin" / "ipob-data", "02_ipob-data-1.2.2.zip", "ipob-data")
    theme_sha = make_zip(ROOT / "wp-theme" / "ipobulletin-v4", "04_ipobulletin-v4.1.15.zip", "ipobulletin-v4")
    accounts_sha = make_zip(ROOT / "wp-plugin" / "ipob-accounts", "06_ipob-accounts-1.0.5.zip", "ipob-accounts")

    # Read existing 03 and 05 hashes
    glossary_sha = hashlib.sha256((FINAL_UPLOAD / "03_ipob-glossary-1.1.1.zip").read_bytes()).hexdigest()
    permalinks_sha = hashlib.sha256((FINAL_UPLOAD / "05_ipob-permalinks-2.0.0.zip").read_bytes()).hexdigest()

    # Write SHA256SUMS.txt
    sha_content = f"""# SHA256 checksums - N28 package (theme 4.1.15, hubs 1.3.17, data 1.2.2, glossary 1.1.1, accounts 1.0.5)

{hubs_sha}  01_ipob-hubs-1.3.17.zip
{data_sha}  02_ipob-data-1.2.2.zip
{glossary_sha}  03_ipob-glossary-1.1.1.zip
{theme_sha}  04_ipobulletin-v4.1.15.zip
{permalinks_sha}  05_ipob-permalinks-2.0.0.zip
{accounts_sha}  06_ipob-accounts-1.0.5.zip
"""
    (FINAL_UPLOAD / "SHA256SUMS.txt").write_text(sha_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/SHA256SUMS.txt")

    # Write 00_README_UPLOAD_STEPS.txt
    readme_content = """UPLOAD STEPS - checked by Hermes on 26 Oct 2026 (N28: theme 4.1.15, hubs 1.3.17, data 1.2.2, accounts 1.0.5, glossary 1.1.1)
==================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.5.zip   (reader sign-in modal replaces 'IB' text tile with IPO Bulletin brand logo)
2. 02_ipob-data-1.2.2.zip       (page cache purge hooks on data push & short Cache-Control header)
3. 03_ipob-glossary-1.1.1.zip   (hydrates dictionary & fixes viewport tooltip preview)
4. 01_ipob-hubs-1.3.17.zip     (official documents table & JSON-LD DigitalDocument schema)
Then the theme: Appearance > Themes > Add New > Upload Theme:
5. 04_ipobulletin-v4.1.15.zip   (choose "Replace current with uploaded" - home open cards fill, archive 12-grid, documents block)

DO NOT UPLOAD OR ACTIVATE YET
- 05_ipob-permalinks-2.0.0.zip  changes every post URL. It is the LAST step and waits until Claude says so.
  (Its AIOSEO title/description fallback also comes with it, so that waits too.)

AFTER THE UPLOADS
1. Settings > Permalinks > click "Save Changes" once (refreshes the rules).
2. Glossary: any WP admin page now shows a blue box "IPO Bulletin Glossary" at the top. Click its "Import glossary terms" button once if terms need resync.
3. Clear LiteSpeed Cache (LiteSpeed Cache > Toolbox > Purge All).

5-MINUTE CHECK (tell Claude any item that fails)
- Home page: "Current Open Public Issues" renders compact card grid (4 col desktop, 2 col tablet, 1 col phone) with min 4 cards filling soonest upcoming under "Opening soon" chip: https://ipobulletin.com/
- /upcoming-ipos/ & /ipo-calendar/: strictly upcoming issues in upcoming, listed entities (SMC, Zetwerk, NSE) never appear under upcoming, counters match rows exactly
- Hub pages (e.g. /ipo/core4-engineers-ipo/): "Official Filings & Regulatory Documents" section lists verified PDF links (target="_blank" rel="nofollow noopener") and builds DigitalDocument JSON-LD schema
- Reader sign-in modal: click "Sign in" in header - modal shows IPO Bulletin logo image, no "IB" tile
- Archive & search pages (e.g. /category/market-analysis/, /category/ipo-guides/, search): 12 cards/page (4x3 desktop, 3 tablet-lg, 2 tablet, 1 phone) with numbered pagination (Previous / 1 2 3 ... / Next)
- No "critical error" message anywhere

IF ANYTHING BREAKS
Re-upload the previous theme/plugin zips from the _old folder, or restore the UpdraftPlus backup.

CHECKSUMS
SHA256SUMS.txt lists a hash for each file. Compare with: Get-FileHash <file> in PowerShell.
"""
    (FINAL_UPLOAD / "00_README_UPLOAD_STEPS.txt").write_text(readme_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt")


if __name__ == "__main__":
    main()
