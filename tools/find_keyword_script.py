import os, glob

for pattern in ["research/*.py", "scratch/*.py", "tools/*.py", "*.py"]:
    for f in glob.glob(pattern):
        try:
            with open(f, "r", encoding="utf-8", errors="ignore") as fp:
                content = fp.read()
                if "22" in content and ("posts" in content or "keyword" in content or "title" in content):
                    print(f"Matched: {f}")
        except Exception as e:
            pass
