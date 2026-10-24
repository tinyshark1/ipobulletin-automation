import os
import re
from pathlib import Path

def main():
    root = Path(".")
    matches = []
    patterns = [r"gemini", r"GOOGLE_API_KEY", r"GEMINI_API_KEY", r"generate_content", r"generativeai", r"genai"]
    regex = re.compile("|".join(patterns), re.IGNORECASE)
    
    for py_file in root.rglob("*.py"):
        if "venv" in str(py_file) or ".git" in str(py_file):
            continue
        try:
            with open(py_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for idx, line in enumerate(lines, 1):
                if regex.search(line):
                    matches.append((str(py_file), idx, line.strip()))
        except Exception:
            pass
            
    print(f"Total matching lines: {len(matches)}")
    # group by file
    files = {}
    for fpath, idx, line in matches:
        files.setdefault(fpath, []).append((idx, line))
        
    for fpath, lines in sorted(files.items()):
        print(f"\n--- {fpath} ({len(lines)} matches) ---")
        for idx, line in lines[:5]:
            print(f"  L{idx}: {line[:100]}")
        if len(lines) > 5:
            print(f"  ... and {len(lines) - 5} more")

if __name__ == "__main__":
    main()
