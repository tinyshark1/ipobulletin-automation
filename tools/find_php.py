import os

search_paths = [
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Users\Raj K Verma\AppData",
    r"C:\xampp",
    r"C:\laragon",
    r"C:\Local",
    r"C:\tools",
    r"C:\php"
]

found = []
for sp in search_paths:
    if os.path.exists(sp):
        for root, dirs, files in os.walk(sp):
            if "php.exe" in files:
                found.append(os.path.join(root, "php.exe"))
            # Don't recurse too deep in AppData
            if sp.endswith("AppData") and root.count(os.sep) - sp.count(os.sep) > 3:
                dirs.clear()

print("Found PHP:", found)
