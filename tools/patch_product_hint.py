from pathlib import Path

p = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\media\product_hint.py")
c = p.read_text(encoding="utf-8")

old_str = '"indian indices", "indian markets", "top stocks",\n}'
if old_str not in c:
    old_str = '"indian indices", "indian markets", "top stocks",\r\n}'

new_str = '"indian indices", "indian markets", "top stocks",\n    "shareholder quota", "offer for sale", "anchor investors", "employee quota", "retail quota",\n}'
if "\r\n" in c:
    new_str = new_str.replace("\n", "\r\n")

assert old_str in c, "Target not found"
c = c.replace(old_str, new_str)
p.write_text(c, encoding="utf-8")
print("Updated MARKET_ENTITIES in product_hint.py")
