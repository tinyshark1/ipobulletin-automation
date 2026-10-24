import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import GEMINI_API_KEY
from google import genai

client = genai.Client(api_key=GEMINI_API_KEY)

lite_models = [
    "gemini-flash-lite-latest",
    "gemini-2.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview",
    "gemini-3.5-flash-lite"
]

prompt = "Hello"

for m in lite_models:
    try:
        resp = client.models.generate_content(model=m, contents=prompt)
        print(f"PASS: {m} -> {resp.text.strip()[:60]}")
    except Exception as e:
        print(f"FAIL: {m} -> {e}")
