import os
import sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import GEMINI_API_KEY

print(f"Has GEMINI_API_KEY: {bool(GEMINI_API_KEY)}")

if GEMINI_API_KEY:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
    try:
        r = requests.get(url, timeout=10)
        print(f"List Models HTTP: {r.status_code}")
        if r.status_code == 200:
            models = r.json().get("models", [])
            print(f"Total Models returned: {len(models)}")
            for m in models:
                name = m.get("name", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods and "gemini" in name:
                    print(f" - {name} ({m.get('displayName')})")
        else:
            print(f"Error: {r.text[:300]}")
    except Exception as e:
        print(f"Exception: {e}")
