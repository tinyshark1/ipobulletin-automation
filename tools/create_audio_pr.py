import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def main():
    token = get_token()
    headers = {
        "User-Agent": "IPOBulletin-Bot",
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}"
    }
    
    pr_body = """## Summary of Changes
Delivers **Lane 2: H7–H8 Audio Pilot** per `MASTER_PLAN_17OCT.md`.

### 1. Audio Engine Architecture (`audio/tts_engine.py`)
- **Primary Engine**: Google Cloud Text-to-Speech **Chirp 3 HD** (`en-IN-Chirp3-HD-Aoede` / `hi-IN-Chirp3-HD-Aoede`).
- **Secondary Fallback**: Google Cloud WaveNet (`en-IN-Wavenet-A` / `Wavenet-B`).
- **Tertiary Fallback**: Browser Web Speech API (`window.speechSynthesis`).
- **Zero External SDK**: Standard REST API requests over HTTPS, keeping CI lightweight.
- **Strict Budget Guard**: Hard cap at 1,000,000 characters/month (free tier ceiling) tracked in `data/tts_usage.json`. Halts synthesis when reaching the limit to prevent unexpected billing.

### 2. Audio Player UI Component (`audio/player_component.py`)
- Responsive, accessible HTML5 audio player:
  - Play / Pause toggle
  - Progress bar with interactive seek scrubbing
  - Skip controls: Rewind 15s (`-15s`) / Fast Forward 15s (`+15s`)
  - Speed selector: `0.75x`, `1.0x`, `1.25x`, `1.5x`, `2.0x`
  - Voice selection: Female / Male
  - State persistence in `localStorage` for playback rate and voice preference
  - Clean light design matching IPO Bulletin theme

### 3. Structured Data SEO (`audio/schema.py`)
- Automatically outputs Google-compliant `schema.org/AudioObject` JSON-LD with:
  - `@type`: `AudioObject`
  - `name`: Post title audio narration
  - `contentUrl`: MP3 media link
  - `duration`: ISO 8601 duration format (e.g., `PT3M30S`)
  - `inLanguage`: `en-IN` / `hi-IN`
  - `publisher`: IPO Bulletin organization

### 4. Voice Review Workbench & Samples (`h-a-exchange/antigravity-notes/audio/index.html`)
- Interactive workbench showcasing 3 voice models side-by-side on the benchmark IPO market paragraph:
  1. Google Cloud Chirp 3 HD (Female)
  2. Google Cloud WaveNet (Female)
  3. Google Cloud WaveNet (Male / Gemini TTS)
  4. Chirp 3 HD Hindi
- Includes catalog for 10 English + 3 Hindi pilot articles.
- **STOP for Raj to listen and choose preferred voice model.**

### 5. Lane 2 Invariant Compliance
- **Zero edits to `run_pipeline.py` or `content/article_generator.py`** from Lane 2.
- Pipeline integration hooks will be delivered in a final integration PR after Lane 1 merges.

## Test Verification
- `pytest tests/test_audio_engine.py`: 5 passed in 0.11s.
"""

    payload = {
        "title": "feat(audio): Lane 2 Audio Pilot with Chirp 3 HD engine, budget guard, player UI, and voice review workbench",
        "head": "ag/audio",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] Created PR #{data.get('number')}: {data.get('html_url')}")
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8")
        print(f"[ERROR] HTTP {e.code}: {err_msg}")
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    main()
