import glob
import subprocess
import sys
import time

files = sorted(glob.glob("tests/test_*.py"))
for f in files:
    t0 = time.time()
    res = subprocess.run(["python", "-m", "pytest", f, "-q"], capture_output=True, text=True, timeout=20)
    dt = time.time() - t0
    status = "PASS" if res.returncode == 0 else "FAIL"
    print(f"{f}: {status} ({dt:.1f}s)")
    if res.returncode != 0:
        print(res.stdout[-400:])
        print(res.stderr[-400:])
