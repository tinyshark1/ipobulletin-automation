"""
Comprehensive audit comparing v3.9.1 theme files with v4 (rc12) theme files:
- Shortcodes
- Page templates
- Actions
- Filters
- Query vars / rewrite rules
"""
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
v3_dir = ROOT / "scratch" / "theme_v391" / "ipobulletin-v3.9.1"
v4_dir = ROOT / "wp-theme" / "ipobulletin-v4"

def scan_theme(tdir):
    shortcodes = []
    actions = []
    filters = []
    templates = []
    files = list(tdir.glob("*.php"))
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        # Shortcodes
        for m in re.finditer(r"add_shortcode\s*\(\s*['\"]([^'\"]+)['\"]", text):
            shortcodes.append((m.group(1), f.name))
        # Actions
        for m in re.finditer(r"add_action\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\",\)\s]+)", text):
            actions.append((m.group(1), m.group(2), f.name))
        # Filters
        for m in re.finditer(r"add_filter\s*\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]?([^'\",\)\s]+)", text):
            filters.append((m.group(1), m.group(2), f.name))
        # Templates
        for m in re.finditer(r"Template Name:\s*([^\r\n]+)", text):
            templates.append((m.group(1).strip(), f.name))
    return set(shortcodes), set(actions), set(filters), set(templates)

v3_sc, v3_ac, v3_fl, v3_tm = scan_theme(v3_dir)
v4_sc, v4_ac, v4_fl, v4_tm = scan_theme(v4_dir)

print("=" * 80)
print("1. SHORTCODES AUDIT")
print("=" * 80)
for sc, fname in sorted(v3_sc):
    in_v4 = any(sc == x[0] for x in v4_sc)
    print(f"  [{sc}] in {fname} -> {'Present in v4' if in_v4 else 'MISSING IN V4 ❌'}")

print("\n" + "=" * 80)
print("2. PAGE TEMPLATES AUDIT")
print("=" * 80)
for tm, fname in sorted(v3_tm):
    in_v4 = any(tm == x[0] for x in v4_tm)
    matching_v4_file = [x[1] for x in v4_tm if x[0] == tm]
    v4_target = matching_v4_file[0] if matching_v4_file else "None"
    print(f"  \"{tm}\" ({fname}) -> {'Present in ' + v4_target if in_v4 else 'MISSING IN V4 ❌'}")

print("\n" + "=" * 80)
print("3. ACTIONS IN V3 BUT NOT IN V4")
print("=" * 80)
v4_action_names = {x[0] for x in v4_ac}
for hook, handler, fname in sorted(v3_ac):
    if hook not in v4_action_names:
        print(f"  Hook: {hook} | Handler: {handler} ({fname})")

print("\n" + "=" * 80)
print("4. FILTERS IN V3 BUT NOT IN V4")
print("=" * 80)
v4_filter_names = {x[0] for x in v4_fl}
for hook, handler, fname in sorted(v3_fl):
    if hook not in v4_filter_names:
        print(f"  Filter: {hook} | Handler: {handler} ({fname})")
