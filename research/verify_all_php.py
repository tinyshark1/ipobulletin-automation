import glob
import os
import re

build_dir = r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\theme_build_370\ipo-bulletin"
php_files = glob.glob(os.path.join(build_dir, "**", "*.php"), recursive=True)

issues = []

for p in php_files:
    rel = os.path.relpath(p, build_dir)
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # Find all PHP code sections: <?php ... ?> or <?php ... EOF
    php_blocks = re.findall(r"<\?php(.*?)(?:\?>|$)", content, re.DOTALL)
    for b_idx, block in enumerate(php_blocks):
        # Scan for anomalous backslashes before quotes not part of an escaped string
        # e.g., \' outside of '...'
        # Check string literals
        pos = 0
        n = len(block)
        in_s = False
        s_char = None
        while pos < n:
            c = block[pos]
            if in_s:
                if c == "\\":
                    pos += 2
                    continue
                if c == s_char:
                    in_s = False
                    s_char = None
                pos += 1
                continue
            
            # Not in string
            if c == "'" or c == '"':
                in_s = True
                s_char = c
                pos += 1
                continue
            
            # If we see a backslash outside a string:
            if c == "\\":
                next_c = block[pos+1] if pos + 1 < n else ""
                # Backslash outside string is only allowed in PHP 8 for namespaces (e.g. \WP_Error)
                if next_c in ("'", '"'):
                    issues.append((rel, f"Stray backslash before quote: \\{next_c} at position {pos}"))
                elif next_c not in ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "_"):
                    issues.append((rel, f"Stray backslash outside string: \\{next_c} at position {pos}"))
            pos += 1

if issues:
    print(f"FOUND {len(issues)} ISSUES:")
    for rel, msg in issues:
        print(f"  {rel}: {msg}")
else:
    print("ALL PHP BLOCKS ARE CLEAN AND VALID!")
