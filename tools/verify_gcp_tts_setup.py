import os
import sys
import json
import urllib.request
import urllib.error
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def check_gcp_tts():
    api_key = os.getenv("GCP_TTS_KEY") or os.getenv("GOOGLE_TTS_API_KEY") or os.getenv("GCP_API_KEY")
    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    print("=== Google Cloud Text-to-Speech (TTS) Verification ===")
    
    if not api_key and not creds_path:
        print("[STATUS] NO CREDENTIALS FOUND")
        print("Please configure GCP_TTS_KEY in your .env file.")
        print("Refer to docs/GCP_TTS_SETUP.md for step-by-step instructions.")
        return False

    if api_key:
        print(f"[INFO] Found GCP_TTS_KEY (length={len(api_key)}, prefix={api_key[:6]}...)")
        url = f"https://texttospeech.googleapis.com/v1/voices?languageCode=en-IN&key={api_key}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "IPOBulletin-TTS-Check/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                voices = data.get("voices", [])
                print(f"[SUCCESS] Connected to GCP TTS API! Found {len(voices)} Indian English voices:")
                for v in voices[:5]:
                    print(f"  - {v.get('name')} ({v.get('ssmlGender')})")
                return True
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            print(f"[ERROR] GCP TTS API request failed: HTTP {e.code} - {e.reason}")
            print(f"Details: {err_body}")
            return False
        except Exception as ex:
            print(f"[ERROR] Failed to connect: {ex}")
            return False

    if creds_path:
        p = Path(creds_path)
        if not p.exists():
            print(f"[ERROR] GOOGLE_APPLICATION_CREDENTIALS path does not exist: {p}")
            return False
        print(f"[INFO] Found service account credentials file at: {p}")
        return True

if __name__ == "__main__":
    success = check_gcp_tts()
    sys.exit(0 if success else 1)
