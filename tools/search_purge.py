import os

for root, dirs, files in os.walk('.'):
    if any(k in root for k in ['.git', 'node_modules', '__pycache__']):
        continue
    for f in files:
        if f.endswith('.py') or f.endswith('.php'):
            path = os.path.join(root, f)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
                    content = fp.read()
                    if 'litespeed' in content.lower() or 'purge' in content.lower():
                        print(path)
            except Exception:
                pass
