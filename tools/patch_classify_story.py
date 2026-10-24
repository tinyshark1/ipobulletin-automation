from pathlib import Path

p = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\media\scene_image_engine.py")
c = p.read_text(encoding="utf-8")

old_str = '    rules = [\n'
if old_str not in c:
    old_str = '    rules = [\r\n'

new_str = '    rules = [\n        ("guide", ["guide", "guides", "tutorial", "how to", "explained", "what is"]),\n'
if "\r\n" in c:
    new_str = new_str.replace("\n", "\r\n")

assert old_str in c, "Target not found in scene_image_engine.py"
c = c.replace(old_str, new_str, 1)
p.write_text(c, encoding="utf-8")
print("Added guide rule to classify_story in scene_image_engine.py")
