import os

for root, dirs, files in os.walk('.'):
    if any(k in root for k in ['.git', 'node_modules', '__pycache__']):
        continue
    for f in files:
        if f.endswith('.php'):
            p = os.path.join(root, f)
            try:
                with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                    content = fp.read()
                    if 'get_open_ipos' in content:
                        print(f"FOUND in {p}")
            except Exception:
                pass
