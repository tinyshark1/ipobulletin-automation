import os, glob

for root, dirs, files in os.walk("."):
    if ".git" in root:
        continue
    for f in files:
        path = os.path.join(root, f)
        try:
            with open(path, "rb") as fp:
                data = fp.read()
                if b"49e59f" in data:
                    print("Matched:", path)
        except Exception:
            pass
