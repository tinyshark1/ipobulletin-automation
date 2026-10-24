import os
from pathlib import Path

for p in sorted(Path("content").rglob("*.py")):
    print(p)
