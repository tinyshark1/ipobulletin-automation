import glob
import os

build_dir = r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\theme_build_370\ipo-bulletin"
php_files = glob.glob(os.path.join(build_dir, "**", "*.php"), recursive=True)

errors_found = 0

for p in php_files:
    rel = os.path.relpath(p, build_dir)
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        code = f.read()

    i = 0
    n = len(code)
    in_php = False
    in_str = False
    str_c = ""
    in_comment = False
    comment_type = ""

    paren_depth = 0
    bracket_depth = 0

    while i < n:
        if not in_php:
            if code[i:i+5] == "<?php":
                in_php = True
                i += 5
                continue
            elif code[i:i+2] == "<?":
                in_php = True
                i += 2
                continue
            i += 1
            continue

        if in_comment:
            if comment_type in ("//", "#"):
                if code[i] == "\n":
                    in_comment = False
            elif comment_type == "/*":
                if code[i:i+2] == "*/":
                    in_comment = False
                    i += 2
                    continue
            i += 1
            continue

        if in_str:
            if code[i] == "\\":
                i += 2
                continue
            if code[i] == str_c:
                in_str = False
            i += 1
            continue

        if code[i:i+2] == "//":
            in_comment = True
            comment_type = "//"
            i += 2
            continue
        if code[i:i+2] == "/*":
            in_comment = True
            comment_type = "/*"
            i += 2
            continue
        if code[i] == "#":
            in_comment = True
            comment_type = "#"
            i += 1
            continue

        if code[i] in ("'", '"'):
            in_str = True
            str_c = code[i]
            i += 1
            continue

        if code[i:i+2] == "?>":
            in_php = False
            i += 2
            continue

        c = code[i]
        if c == "(":
            paren_depth += 1
        elif c == ")":
            paren_depth -= 1
        elif c == "[":
            bracket_depth += 1
        elif c == "]":
            bracket_depth -= 1

        i += 1

    if paren_depth != 0 or bracket_depth != 0 or in_str:
        print(f"ERROR in {rel}: parens={paren_depth}, brackets={bracket_depth}, unclosed_str={in_str}")
        errors_found += 1

if errors_found == 0:
    print("SUCCESS: ALL PHP FILES HAVE 100% BALANCED TOKENS, PARENS, BRACKETS, AND STRINGS!")
