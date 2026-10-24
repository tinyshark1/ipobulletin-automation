import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"

# Patterns to find:
# 1. Hardcoded percentage like +0.76%, +3.92%, 24%, 1.2x, 1.20x
# 2. Hardcoded prices / numbers like 25,699, 84,120, 31,924, 25,745, 84.05
# 3. Hardcoded dates like 2026, 18 Oct
# 4. Words like 'Estimating', 'Verified Reader'

PATTERNS = [
    (r'\b\d{1,3}(,\d{3})+(\.\d+)?\b', "Formatted number with commas (e.g. 25,699.20)"),
    (r'[+-]\d+(\.\d+)?%', "Hardcoded percentage change (e.g. +0.76%)"),
    (r'\b\d+(\.\d+)?x\b', "Hardcoded multiple (e.g. 1.2x)"),
    (r'84\.05', "Hardcoded USD/INR 84.05"),
    (r'25,699', "Hardcoded Nifty fixture"),
    (r'84,120', "Hardcoded Sensex fixture"),
    (r'31,924', "Hardcoded Nifty IT fixture"),
    (r'25,745', "Hardcoded GIFT Nifty fixture"),
    (r'Verified Reader', "Verified Reader label"),
    (r'Checked against official exchange filings', "Blanket trust line"),
    (r'voiced by Raj Verma', "Voiced by line"),
]

def scan():
    results = []
    for file_path in THEME_DIR.rglob("*.php"):
        content = file_path.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()
        for idx, line in enumerate(lines, 1):
            # Skip comments or metadata definitions if any
            for pattern, desc in PATTERNS:
                matches = re.findall(pattern, line)
                if matches:
                    results.append({
                        "file": str(file_path.relative_to(ROOT)).replace('\\', '/'),
                        "line": idx,
                        "desc": desc,
                        "text": line.strip(),
                    })
    return results

if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    found = scan()
    print(f"Total findings: {len(found)}")
    for f in found:
        print(f"{f['file']}:{f['line']} [{f['desc']}] -> {f['text']}")
