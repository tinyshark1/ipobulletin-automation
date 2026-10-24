from pathlib import Path

p = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\media\scene_image_engine.py")
c = p.read_text(encoding="utf-8")

old_str = 'def story_tag(company: str, title: str, story: str, sentiment: str) -> str:\n    """Composited label text: \'BLUE ORIGIN · IPO\', \'TCS · Q2 RESULTS\', \'NIFTY · MARKET OUTLOOK\'."""\n'
if old_str not in c:
    old_str = 'def story_tag(company: str, title: str, story: str, sentiment: str) -> str:\r\n    """Composited label text: \'BLUE ORIGIN · IPO\', \'TCS · Q2 RESULTS\', \'NIFTY · MARKET OUTLOOK\'."""\r\n'

new_str = 'def story_tag(company: str, title: str, story: str, sentiment: str) -> str:\n    """Composited label text: \'BLUE ORIGIN · IPO\', \'TCS · Q2 RESULTS\', \'NIFTY · MARKET OUTLOOK\'."""\n    if story == "guide":\n        return "INVESTOR EDUCATION · GUIDE"\n'
if "\r\n" in c:
    new_str = new_str.replace("\n", "\r\n")

assert old_str in c, "Target not found in scene_image_engine.py"
c = c.replace(old_str, new_str, 1)
p.write_text(c, encoding="utf-8")
print("Added guide handling to story_tag in scene_image_engine.py")
