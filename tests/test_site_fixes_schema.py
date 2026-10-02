"""Runs the PHP test of ipob-site-fixes' render-time JSON-LD clean-up (skipped where PHP isn't installed)."""
import shutil
import subprocess
from pathlib import Path

import pytest

TEST = Path(__file__).resolve().parent / "php" / "site_fixes_schema_test.php"


@pytest.mark.skipif(shutil.which("php") is None, reason="php not installed")
def test_schema_clean_php():
    r = subprocess.run(["php", str(TEST)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
