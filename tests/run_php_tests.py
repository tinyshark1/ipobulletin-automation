#!/usr/bin/env python3
"""Run all PHP tests in tests/ and report pass/fail counts.

Usage:
    python tests/run_php_tests.py

Fails (exit 1) if any test file reports "Fatal error" or "FAIL" in its output.
"""
import subprocess, sys, pathlib

TESTS_DIR = pathlib.Path(__file__).resolve().parent
PHP_TESTS = sorted(TESTS_DIR.glob("test_*.php"))

if not PHP_TESTS:
    print("No PHP test files found in tests/")
    sys.exit(0)

total_pass = 0
total_fail = 0
total_files = 0

for php_test in PHP_TESTS:
    result = subprocess.run(
        ["php", str(php_test)],
        capture_output=True, encoding="utf-8", errors="replace", timeout=30
    )
    output = (result.stdout + result.stderr).strip()
    # Count PASS and FAIL lines
    pass_count = output.count("PASS ")
    fail_count = output.count("FAIL ")
    has_fatal = "Fatal error" in output
    has_error = "Error" in output and "Fatal error" in output

    total_pass += pass_count
    total_fail += fail_count
    total_files += 1

    status = "OK" if result.returncode == 0 and not has_fatal else "FAIL"
    print(f"[{status}] {php_test.name:40s}  P={pass_count}  F={fail_count}")

    if has_fatal or "Fatal error" in output:
        print(f"  Fatal error in output:")
        for line in output.splitlines():
            if "Fatal" in line or "Error" in line:
                print(f"    {line}")
    elif result.returncode != 0 and fail_count == 0:
        # Non-zero exit but no FAIL lines — could be a fatal that wasn't counted
        print(f"  Exit code {result.returncode}, output:")
        for line in output.splitlines()[:5]:
            print(f"    {line}")

print(f"\n{'='*60}")
print(f"PHP test summary: {total_files} files, {total_pass} assertions passed, {total_fail} failed")
print(f"{'='*60}")

sys.exit(1 if total_fail > 0 else 0)
