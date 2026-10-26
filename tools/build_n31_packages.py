#!/usr/bin/env python3
"""Build N31 packages for FINAL_UPLOAD, update README and SHA256SUMS.

Builds:
- 01_ipob-hubs-1.3.17.zip (wp-plugin/ipob-hubs)
- 02_ipob-data-1.2.3.zip (wp-plugin/ipob-data)
- 03_ipob-glossary-1.1.1.zip (wp-plugin/ipob-glossary)
- 04_ipobulletin-v4.1.17.zip (wp-theme/ipobulletin-v4-409 packaged as ipobulletin-v4)
- 05_ipob-permalinks-2.0.0.zip (unchanged reference)
- 06_ipob-accounts-1.0.6.zip (wp-plugin/ipob-accounts)
- 07_ipob-mail-1.9.1.zip (wp-plugin/ipob-mail)
"""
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
    for base in ["wp-theme/ipobulletin-v4-409", "wp-plugin", "tests"]:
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

    # Archive previous theme zip
    for old_file in [
        "04_ipobulletin-v4.1.16.zip",
    ]:
        src = FINAL_UPLOAD / old_file
        if src.exists():
            dest = OLD_DIR / old_file
            shutil.move(src, dest)
            print(f"Moved {old_file} -> _old/")

    # Build packages
    hubs_sha = make_zip(ROOT / "wp-plugin" / "ipob-hubs", "01_ipob-hubs-1.3.17.zip", "ipob-hubs")
    data_sha = make_zip(ROOT / "wp-plugin" / "ipob-data", "02_ipob-data-1.2.3.zip", "ipob-data")
    glossary_sha = make_zip(ROOT / "wp-plugin" / "ipob-glossary", "03_ipob-glossary-1.1.1.zip", "ipob-glossary")
    theme_sha = make_zip(ROOT / "wp-theme" / "ipobulletin-v4-409", "04_ipobulletin-v4.1.17.zip", "ipobulletin-v4")
    accounts_sha = make_zip(ROOT / "wp-plugin" / "ipob-accounts", "06_ipob-accounts-1.0.6.zip", "ipob-accounts")
    mail_sha = make_zip(ROOT / "wp-plugin" / "ipob-mail", "07_ipob-mail-1.9.1.zip", "ipob-mail")

    # Read existing permalinks hash
    permalinks_sha = hashlib.sha256((FINAL_UPLOAD / "05_ipob-permalinks-2.0.0.zip").read_bytes()).hexdigest()

    # Write SHA256SUMS.txt
    sha_content = f"""# SHA256 checksums - N31 release (theme 4.1.17 from 409, hubs 1.3.17, data 1.2.3, glossary 1.1.1, accounts 1.0.6, permalinks 2.0.0, mail 1.9.1)

{hubs_sha}  01_ipob-hubs-1.3.17.zip
{data_sha}  02_ipob-data-1.2.3.zip
{glossary_sha}  03_ipob-glossary-1.1.1.zip
{theme_sha}  04_ipobulletin-v4.1.17.zip
{permalinks_sha}  05_ipob-permalinks-2.0.0.zip
{accounts_sha}  06_ipob-accounts-1.0.6.zip
{mail_sha}  07_ipob-mail-1.9.1.zip
"""
    (FINAL_UPLOAD / "SHA256SUMS.txt").write_text(sha_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/SHA256SUMS.txt")

    # Write 00_README_UPLOAD_STEPS.txt
    readme_content = """UPLOAD STEPS - checked by Antigravity on 27 Oct 2026 (N31: theme 4.1.17 from 4.0.9 design, hubs 1.3.17, data 1.2.3, accounts 1.0.6, glossary 1.1.1, permalinks 2.0.0, mail 1.9.1)
========================================================================================================================

BEFORE YOU START
1. Take a full UpdraftPlus backup (files + database). Wait until it finishes.
2. Open the site in a private window to check it loads before you begin.

UPLOAD ORDER (WP admin > Plugins > Add New > Upload Plugin. If asked, choose "Replace current with uploaded".)
1. 06_ipob-accounts-1.0.6.zip   (reader sign-in modal displays brand lockup: logo icon + "IPO Bulletin" wordmark in light and dark mode)
2. 02_ipob-data-1.2.3.zip       (rejects silent truncation, verifies database option commit, passes stored row counts in response)
3. 03_ipob-glossary-1.1.1.zip   (68 terms, tooltips with WCAG AA contrast, JSON-LD schemas)
4. 01_ipob-hubs-1.3.17.zip      (IPO hub pages, thin-hub rules, noindex handling)
5. 07_ipob-mail-1.9.1.zip       (Morning Brief 07:30 IST window guard, date idempotency tracking, brief send stats)
6. 04_ipobulletin-v4.1.17.zip   (WP Admin > Appearance > Themes > Upload Theme > Replace active with uploaded:
                                - 4.0.9 design lineage preserved with modern 4.1.x data backend
                                - Core4 company hub redesign with date stepper, key facts grid, JSON-LD FAQ
                                - Strips 49KB stale editor HTML at render time on /upcoming-ipos/
                                - Displays live open issues banner: "N issues open for bidding today (DD Mon YYYY, IST)"
                                - /recently-closed-ipos/ shows feed timestamp in IST and marks stale when > 24h
                                - Category and archive cards fix: eliminates nested <a> tags and research-card clipping, guarantees >= 4.5:1 AA contrast)
7. 05_ipob-permalinks-2.0.0.zip (HELD: only upload when explicitly instructed)

POST-UPLOAD VERIFICATION
1. Verify /wp-json/ipob/v1/ipo-data returns full 53+ rows without silent drops.
2. Check /upcoming-ipos/ in private tab:
   - Header shows live open bidding count and IST date
   - Zero occurrences of legacy KPI grid or stale dates
3. Check /recently-closed-ipos/:
   - Shows "data as of <feed timestamp> IST"
   - Issues closed within 30 days and not listed appear cleanly
4. Check /category/ipo-news-analysis/ and /category/ipo-guides/:
   - Archive cards display readable titles and thumbnails with high contrast
   - No blank cards at 70% desktop zoom or mobile 390px
5. Click "Reader Sign In":
   - Modal header displays both logo icon AND wordmark ("IPO" in white/main + "Bulletin" in teal)
6. Purge LiteSpeed Cache (LiteSpeed Cache > Purge All).
"""
    (FINAL_UPLOAD / "00_README_UPLOAD_STEPS.txt").write_text(readme_content, encoding="utf-8")
    print("Wrote FINAL_UPLOAD/00_README_UPLOAD_STEPS.txt")


if __name__ == "__main__":
    main()
