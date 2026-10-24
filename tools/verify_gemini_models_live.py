import os
import json
import urllib.request
from dotenv import load_dotenv

load_dotenv('.env')

api_key = os.getenv("GEMINI_API_KEY", "")
assert api_key, "GEMINI_API_KEY not set in .env"

print("=== 1. QUERYING GEMINI API MODELS.LIST ===")
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
req = urllib.request.Request(url, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=15) as resp:
    data = json.loads(resp.read().decode("utf-8"))
    models = data.get("models", [])

target_names = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash", "gemini-2.5-pro"]
found = []
for m in models:
    name = m.get("name", "").replace("models/", "")
    for t in target_names:
        if t in name:
            found.append({
                "name": name,
                "supportedGenerationMethods": m.get("supportedGenerationMethods", []),
                "displayName": m.get("displayName", "")
            })

print(f"Found {len(found)} matching model entries:")
for f in found:
    print(f" - {f['name']} ({f['displayName']}): {f['supportedGenerationMethods']}")

print("\n=== 2. TESTING REAL GENERATION FOR EACH INSTRUCTED MODEL ===")
models_to_test = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]

# Try via google.genai SDK
try:
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key)
    print("Using google.genai SDK client:")
    for model_id in models_to_test:
        try:
            cfg = types.GenerateContentConfig(temperature=0.2, max_output_tokens=50)
            res = client.models.generate_content(
                model=model_id,
                contents="Output strictly in one sentence: What is the face value of an equity share?",
                config=cfg
            )
            print(f"[SDK SUCCESS] {model_id} generated: {res.text.strip()}")
        except Exception as e:
            print(f"[SDK ERROR] {model_id}: {e}")
            # Try REST fallback
            try:
                rest_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
                payload = {"contents": [{"parts": [{"text": "Output strictly in one sentence: What is the face value of an equity share?"}]}]}
                req = urllib.request.Request(rest_url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    d = json.loads(r.read().decode("utf-8"))
                    txt = d["candidates"][0]["content"]["parts"][0]["text"]
                    print(f"[REST SUCCESS] {model_id} generated: {txt.strip()}")
            except Exception as e2:
                print(f"[REST ERROR] {model_id}: {e2}")
except Exception as e:
    print(f"SDK import error: {e}")
