import os, re

theme_dir = r"wp-theme\ipobulletin-v4"
for root, dirs, files in os.walk(theme_dir):
    for f in files:
        if f.endswith(".php"):
            path = os.path.join(root, f)
            with open(path, "r", encoding="utf-8", errors="ignore") as fp:
                for idx, line in enumerate(fp, 1):
                    if "IPOB_Data::" in line:
                        print(f"{path}:{idx} -> {line.strip()}")
