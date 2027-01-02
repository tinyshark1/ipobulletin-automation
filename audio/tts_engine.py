"""
Google Cloud Text-to-Speech (TTS) Engine for IPO Bulletin.
Features:
- Primary Engine: Google Cloud TTS Chirp 3 HD (en-IN, hi-IN).
- Fallback 1: WaveNet (en-IN, hi-IN).
- Fallback 2: Browser Web Speech API synthesizer.
- Strict Budget Guard: Caps usage at 1,000,000 chars/month (free tier ceiling) to avoid accidental billing.
- REST API implementation (zero external SDK dependency).
"""
from __future__ import annotations

import base64
import datetime as _dt
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
USAGE_FILE = ROOT / "data" / "tts_usage.json"
MONTHLY_FREE_CHAR_CAP = 1_000_000  # 1M characters/month free tier

# Voice Configuration
VOICES = {
    "en": {
        "chirp_female": "en-IN-Chirp3-HD-Aoede",
        "chirp_male": "en-IN-Chirp3-HD-Puck",
        "wavenet_female": "en-IN-Wavenet-A",
        "wavenet_male": "en-IN-Wavenet-B",
    },
    "hi": {
        "chirp_female": "hi-IN-Chirp3-HD-Aoede",
        "chirp_male": "hi-IN-Chirp3-HD-Puck",
        "wavenet_female": "hi-IN-Wavenet-A",
        "wavenet_male": "hi-IN-Wavenet-B",
    }
}


def get_current_month_key() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m")


def load_monthly_usage() -> Dict[str, Any]:
    if USAGE_FILE.exists():
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def record_usage(char_count: int) -> int:
    month = get_current_month_key()
    usage_data = load_monthly_usage()
    current = usage_data.get(month, 0)
    new_total = current + char_count
    usage_data[month] = new_total
    try:
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(USAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(usage_data, f, indent=2)
    except Exception as e:
        print(f"[TTS] Warning: Could not save usage file: {e}")
    return new_total


def check_budget_allowance(char_count: int, allow_overage: bool = False) -> Tuple[bool, str]:
    """Ensures character count does not exceed monthly free tier limit."""
    if allow_overage or os.getenv("TTS_ALLOW_OVERAGE") == "1":
        return True, "Overage allowed by override"
    
    month = get_current_month_key()
    usage_data = load_monthly_usage()
    used = usage_data.get(month, 0)
    
    if used + char_count > MONTHLY_FREE_CHAR_CAP:
        remaining = max(0, MONTHLY_FREE_CHAR_CAP - used)
        return False, (
            f"Monthly free limit reached: {used:,}/{MONTHLY_FREE_CHAR_CAP:,} chars used. "
            f"This request ({char_count:,} chars) exceeds remaining {remaining:,} chars. "
            f"Halting to prevent unwanted billing."
        )
    return True, f"Within budget: {used + char_count:,}/{MONTHLY_FREE_CHAR_CAP:,} chars"


def clean_text_for_speech(html_or_text: str) -> str:
    """Strips HTML tags, URLs, and table markup for clear voice narration."""
    text = re.sub(r"<style[\s\S]*?</style>", " ", html_or_text, flags=re.I)
    text = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    # Expand rupee symbol for natural voice
    text = text.replace("₹", "Rupees ")
    text = re.sub(r"\bcr\b\.?", " crore", text, flags=re.I)
    text = re.sub(r"\blakh\b\.?", " lakh", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def synthesize_speech_gcloud(
    text: str,
    voice_name: str,
    lang_code: str = "en-IN",
    speaking_rate: float = 1.0,
    api_key: Optional[str] = None,
    allow_overage: bool = False,
) -> Tuple[Optional[bytes], str]:
    """
    Synthesizes speech using Google Cloud Text-to-Speech REST API.
    Returns (mp3_bytes, status_message).
    """
    key = api_key or os.getenv("GCLOUD_TTS_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        return None, "Missing Google Cloud TTS API Key"

    clean = clean_text_for_speech(text)
    char_len = len(clean)

    # Enforce budget guard
    allowed, reason = check_budget_allowance(char_len, allow_overage=allow_overage)
    if not allowed:
        return None, f"Budget Guard Block: {reason}"

    endpoint = f"https://texttospeech.googleapis.com/v1/text:synthesize?key={key}"
    payload = {
        "input": {"text": clean},
        "voice": {
            "languageCode": lang_code,
            "name": voice_name,
        },
        "audioConfig": {
            "audioEncoding": "MP3",
            "speakingRate": speaking_rate,
        }
    }

    try:
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "IPOBulletin-TTS/1.0"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            b64_audio = data.get("audioContent", "")
            if b64_audio:
                audio_bytes = base64.b64decode(b64_audio)
                record_usage(char_len)
                return audio_bytes, f"Success ({len(audio_bytes)} bytes generated via {voice_name})"
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return None, f"TTS API Error HTTP {e.code}: {err_body[:200]}"
    except Exception as e:
        return None, f"TTS Request Exception: {e}"

    return None, "No audio content returned"


def generate_post_audio(
    post_text: str,
    lang: str = "en",
    gender: str = "female",
    out_path: Optional[Path] = None,
    allow_overage: bool = False
) -> Dict[str, Any]:
    """
    High-level generator that implements fallback hierarchy:
    Chirp 3 HD -> WaveNet -> Browser Speech guidance.
    """
    lang_code = "hi-IN" if lang == "hi" else "en-IN"
    lang_voices = VOICES.get(lang, VOICES["en"])
    
    chirp_voice = lang_voices.get(f"chirp_{gender}", lang_voices["chirp_female"])
    wavenet_voice = lang_voices.get(f"wavenet_{gender}", lang_voices["wavenet_female"])

    # 1. Try Chirp 3 HD
    audio_bytes, msg = synthesize_speech_gcloud(
        post_text, voice_name=chirp_voice, lang_code=lang_code, allow_overage=allow_overage
    )
    engine_used = "Chirp 3 HD"

    # 2. Fallback to WaveNet
    if not audio_bytes and "Budget Guard" not in msg:
        audio_bytes, msg = synthesize_speech_gcloud(
            post_text, voice_name=wavenet_voice, lang_code=lang_code, allow_overage=allow_overage
        )
        engine_used = "WaveNet"

    if audio_bytes and out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(audio_bytes)

    duration_sec = (len(clean_text_for_speech(post_text).split()) / 140) * 60  # ~140 wpm estimate

    return {
        "success": bool(audio_bytes),
        "engine": engine_used if audio_bytes else "browser_speech_fallback",
        "voice": chirp_voice if engine_used == "Chirp 3 HD" else wavenet_voice,
        "message": msg,
        "char_count": len(clean_text_for_speech(post_text)),
        "duration_sec": round(duration_sec),
        "out_path": str(out_path) if out_path else "",
    }
