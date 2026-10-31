import subprocess
import sys
from pathlib import Path

def test_ipob_hubs_widgets():
    root = Path(__file__).resolve().parent.parent
    test_php = root / "tests" / "test_widgets.php"
    assert test_php.exists(), f"{test_php} does not exist"

    res = subprocess.run(["php", str(test_php)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr:
        print(res.stderr, file=sys.stderr)
    assert res.returncode == 0, f"Widget unit tests failed: {res.stdout}"
    assert "ALL WIDGET TESTS PASSED!" in res.stdout
