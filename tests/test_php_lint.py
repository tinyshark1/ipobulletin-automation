#!/usr/bin/env python3
"""Part 1.3: lint gate. Runs `php -l` on every .php file in the repo packages AND on every .php inside each
zip in FINAL_UPLOAD/, so a zip with a parse error can never ship again.

    python -m pytest tests/test_php_lint.py -q     (or plain: python tests/test_php_lint.py)
"""
from __future__ import annotations

import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_DIRS = ["wp-theme", "wp-plugin", "mailer"]
FINAL_UPLOAD = ROOT / "h-a-exchange" / "hermes-notes" / "FINAL_UPLOAD"


def _php_lint(path: Path) -> tuple[bool, str]:
    r = subprocess.run(["php", "-l", str(path)], capture_output=True, text=True)
    ok = r.returncode == 0
    return ok, (r.stdout or r.stderr).strip()


def repo_php_files() -> list[Path]:
    files: list[Path] = []
    for d in PHP_DIRS:
        base = ROOT / d
        if base.exists():
            files += sorted(base.rglob("*.php"))
    return files


def test_repo_php_files_lint_clean():
    files = repo_php_files()
    assert files, "no PHP files found under wp-theme/wp-plugin/mailer"
    failures = []
    for f in files:
        ok, msg = _php_lint(f)
        if not ok:
            failures.append(f"{f.relative_to(ROOT)}: {msg}")
    assert not failures, "PHP parse errors in repo:\n" + "\n".join(failures)


def test_zip_php_files_lint_clean():
    if not FINAL_UPLOAD.exists():
        return  # nothing packaged yet
    zips = sorted(FINAL_UPLOAD.glob("*.zip"))
    assert zips, "FINAL_UPLOAD exists but has no zips"
    failures = []
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            php_entries = [n for n in zf.namelist() if n.endswith(".php")]
            if not php_entries:
                continue  # e.g. a data-only zip
            with tempfile.TemporaryDirectory() as td:
                zf.extractall(td)
                for name in php_entries:
                    ok, msg = _php_lint(Path(td) / name)
                    if not ok:
                        failures.append(f"{z.name} :: {name}: {msg}")
    assert not failures, "PHP parse errors inside zips:\n" + "\n".join(failures)


if __name__ == "__main__":
    print(f"linting {len(repo_php_files())} repo .php files...")
    test_repo_php_files_lint_clean()
    print("repo PHP: clean")
    if FINAL_UPLOAD.exists():
        test_zip_php_files_lint_clean()
        print("zip PHP: clean")
    else:
        print("no FINAL_UPLOAD yet; zip lint skipped")
    print("ALL LINT GATES PASSED")
