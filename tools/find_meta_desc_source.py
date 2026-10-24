from pathlib import Path
import re

patterns = [r'name=["\']description["\']', r'meta_description', r'add_action\([\'"]wp_head[\'"]']
regex = re.compile("|".join(patterns), re.IGNORECASE)

roots = [Path("wp-plugin"), Path("research"), Path("tools")]
for root in roots:
    if not root.exists():
        continue
    for p in root.rglob("*.php"):
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
            for idx, line in enumerate(lines, 1):
                if regex.search(line):
                    print(f"{p}:{idx}: {line.strip()[:100]}")
        except Exception:
            pass
