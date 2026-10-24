import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from research.listed_register import lookup, load

reg = load()
print(f"Total companies in register: {len(reg.get('companies', []))}")
res1 = lookup("Hexaware")
print("lookup('Hexaware'):", res1)
res2 = lookup("Hexaware Technologies")
print("lookup('Hexaware Technologies'):", res2)

import re
text = "<p>Investors are awaiting Hexaware Technologies' upcoming IPO next month.</p>"
pattern = re.compile(
    r"(?:upcoming(?:\s+₹[\d,]+(?:\s*(?:Cr|crore))?)?\s+([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})\s+IPO|"
    r"([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})(?:'s|')?\s+upcoming\s+IPO|"
    r"([A-Za-z0-9&.-]+(?:\s+[A-Za-z0-9&.-]+){0,3})\s+(?:prepares for|bound for)\s+(?:its\s+)?IPO)",
    re.I
)
print("finditer matches:")
for m in pattern.finditer(text):
    raw_cand = (m.group(1) or m.group(2) or m.group(3) or "").strip()
    words = raw_cand.split()
    # Try last 1, 2, 3 words to see if any match lookup()
    found_match = None
    for k in range(min(3, len(words)), 0, -1):
        test_name = " ".join(words[-k:])
        res = lookup(test_name)
        if res and res.get("symbol"):
            found_match = (test_name, res)
            break
    print("Raw cand:", raw_cand, "Found match:", found_match)



