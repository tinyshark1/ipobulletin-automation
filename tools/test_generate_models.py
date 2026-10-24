import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import GEMINI_API_KEY
from google import genai
from google.genai import types

client = genai.Client(api_key=GEMINI_API_KEY)

test_models = [
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-3-flash-preview",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-4-argon"
]

prompt = "Write a 1-sentence analytical summary of the Indian primary market today."

for m in test_models:
    t0 = time.time()
    try:
        resp = client.models.generate_content(model=m, contents=prompt)
        dt = time.time() - t0
        print(f"PASS: {m} in {dt:.2f}s -> {resp.text.strip()[:80]}...")
    except Exception as e:
        dt = time.time() - t0
        print(f"FAIL: {m} in {dt:.2f}s -> {e}")
