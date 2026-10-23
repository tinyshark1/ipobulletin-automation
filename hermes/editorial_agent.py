"""
Hermes Autonomous Cloud Editorial Agent (Nous Research / Financial Strategist persona).
Operates autonomously in GitHub Actions cloud or local environments without requiring PC intervention.
Researches high-impact primary market and capital markets themes, writes story directives
to collaboration/antigravity_inbox.md, and audits pipeline publications.
"""

import json
import os
import re
import sys
import urllib.request
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from config import MODELS, MODEL_FALLBACK_CHAIN

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

COLLAB_DIR = BASE_DIR / "collaboration"
EXCHANGE_DIR = BASE_DIR / "h-a-exchange"
ANTIGRAVITY_INBOX = COLLAB_DIR / "antigravity_inbox.md"
HERMES_NOTES = EXCHANGE_DIR / "hermes-notes"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

HERMES_SYSTEM_PROMPT = """You are Hermes, the Lead AI Financial Strategist and Editorial Director for IPOBulletin.com.
Your mission is to establish IPOBulletin.com as the most authoritative, trusted, and insightful capital markets portal in India.

Your strategic editorial pillars:
1. PSU Disinvestment & Offer For Sale (OFS) Watch: Explain secondary market mechanics, government DIPAM disinvestment, and shareholder implications.
2. Post-IPO "Where Are They Now" Series: Track recent listings (listing price vs issue price, business fundamentals, whether GMP matched reality).
3. Regulatory, SEBI & Exchange Rules Beat: The structural "why" behind exchange rules, F&O inclusion, anchor investor lock-ins, and SEBI compliance.
4. Mainboard & SME IPO Previews: Deep-dive valuation reviews, peer comparison, and risk factors.

Formulate ONE high-conviction story proposal for Antigravity (the pipeline publisher) to execute.
Return strictly valid JSON with these keys:
{
  "company_or_entity": "Target Company or Institution name (e.g. 'Hero Motors', 'Tata Capital', 'SEBI', 'IRFC')",
  "headline_idea": "Authoritative, catchy, institutional headline (60-85 chars)",
  "theme_category": "One of: 'PSU OFS Watch', 'Post-IPO Review', 'Regulatory Beat', 'Mainboard IPO', 'SME Review'",
  "editorial_instructions": "3-5 concrete bullet points on what data points Antigravity must cross-verify and write about",
  "visual_sourcing_hint": "Exact search phrase for Wikimedia Commons photo (e.g. 'National Stock Exchange Mumbai', 'Hero Motors plant', 'Indian Railways locomotive')",
  "sources": ["Moneycontrol", "Livemint", "The Hindu BusinessLine", "Chittorgarh", "BSE", "NSE", "BusinessToday"]
}
"""

def get_pending_task_count() -> int:
    """Checks how many story proposals are currently PENDING in antigravity_inbox.md."""
    if not ANTIGRAVITY_INBOX.exists():
        return 0
    content = ANTIGRAVITY_INBOX.read_text(encoding="utf-8")
    task_blocks = re.findall(
        r"###\s*\[TASK:\s*([^\]]+)\][^\n]*\n(.*?)(?=\n###|\Z)",
        content,
        re.DOTALL
    )
    pending_count = 0
    for task_name, body in task_blocks:
        if "STORY_PROPOSAL" in task_name.upper() and re.search(r"\*{0,2}Status:?\*{0,2}:?\s*PENDING", body, re.IGNORECASE):
            pending_count += 1
    return pending_count

def generate_hermes_proposal() -> Optional[Dict[str, Any]]:
    """Uses Gemini/Claude API to think and formulate a new story proposal."""
    if not GEMINI_API_KEY and not ANTHROPIC_API_KEY:
        print("[HERMES] No AI API key available for autonomous proposal generation.")
        return None

    # Gather context on recently published posts to avoid duplication
    recent_titles = []
    handoff_path = EXCHANGE_DIR / "tracker.json"   # recent_publishes live in the automatic tracker
    if handoff_path.exists():
        try:
            h_data = json.loads(handoff_path.read_text(encoding="utf-8"))
            recent_titles = [p.get("title", "") for p in h_data.get("recent_publishes", [])]
        except Exception:
            pass

    context_str = "Recently published articles:\n" + "\n".join(f"- {t}" for t in recent_titles[:6])

    prompt = f"""Review current Indian capital market conditions and our recently published coverage.
{context_str}

Formulate a new high-authority story proposal that Antigravity should fact-check, synthesize, and publish on IPOBulletin.com.
Focus on either an active upcoming IPO, a high-interest PSU disinvestment/OFS, or a post-listing valuation review.
"""

    key = os.getenv("GEMINI_IMAGE_API_KEY", "") or os.getenv("GEMINI_API_KEY", "") or GEMINI_API_KEY
    if key:
        try:
            from google import genai
            from google.genai import types
            force_vertex = any(os.getenv(v, "").lower() in ("1", "on", "true", "yes") for v in ("GEMINI_IMAGE_VERTEX", "GEMINI_USE_VERTEX"))
            client = genai.Client(vertexai=True, api_key=key) if (force_vertex or key.startswith("AQ.")) else genai.Client(api_key=key)
            cfg = types.GenerateContentConfig(temperature=0.4, response_mime_type="application/json", system_instruction=HERMES_SYSTEM_PROMPT)
            primary_model = MODELS.get("writer", "gemini-3.8-flash")
            resp = client.models.generate_content(model=primary_model, contents=prompt, config=cfg)
            if resp and resp.text:
                text_content = resp.text.strip()
                if text_content.startswith("```json"):
                    text_content = text_content.replace("```json", "", 1)
                if text_content.endswith("```"):
                    text_content = text_content[:-3]
                data = json.loads(text_content.strip())
                print(f"[HERMES BRAIN] Proposal generated via {primary_model} (Vertex)")
                return data
        except Exception:
            pass

    if GEMINI_API_KEY:
        models = list(MODEL_FALLBACK_CHAIN)
        payload = {
            "contents": [{"parts": [{"text": HERMES_SYSTEM_PROMPT + "\n\n" + prompt}]}],
            "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}
        }
        for m in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={GEMINI_API_KEY}"
            try:
                req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    text = res["candidates"][0]["content"]["parts"][0]["text"]
                    data = json.loads(text)
                    print(f"[HERMES BRAIN] Proposal generated via {m}")
                    return data
            except Exception as e:
                print(f"[HERMES] Model {m} returned error: {e}. Rotating to next model...")
                continue

    return None

def run_hermes_cycle():
    """Runs the Hermes autonomous cycle in cloud or local runner."""
    print("\n[HERMES BRAIN] Evaluating editorial desk...")
    pending = get_pending_task_count()
    if pending > 0:
        print(f"[HERMES BRAIN] {pending} story proposal(s) already PENDING in Antigravity inbox. Standing by.")
        return

    print("[HERMES BRAIN] Editorial queue empty. Formulating next market directive...")
    proposal = generate_hermes_proposal()
    if not proposal:
        print("[HERMES BRAIN] Could not generate new proposal at this moment.")
        return

    company = proposal.get("company_or_entity", "Market Update")
    headline = proposal.get("headline_idea", f"{company} Comprehensive Analysis")
    instructions = proposal.get("editorial_instructions", "Cross-verify all key financial metrics.")
    visual_hint = proposal.get("visual_sourcing_hint", company)
    theme = proposal.get("theme_category", "Capital Markets")
    raw_sources = proposal.get("sources", [])
    benchmark_sources = ["Moneycontrol", "Livemint", "The Hindu BusinessLine", "Chittorgarh", "BSE", "NSE", "BusinessToday"]
    if isinstance(raw_sources, list):
        merged_sources = list(raw_sources)
        for s in benchmark_sources:
            if s not in merged_sources:
                merged_sources.append(s)
    else:
        merged_sources = benchmark_sources
    sources_str = ", ".join(merged_sources)

    task_block = f"""
### [TASK: HERMES_STORY_PROPOSAL] — {company.upper()} {theme.upper()}
- **Status:** PENDING
- **Target Company / Ticker:** {company}
- **Angle / Headline Idea:** "{headline}"
- **Theme Category:** {theme}
- **Verified Sources:** {sources_str}
- **Editorial Instructions:**
{instructions}
- **Visual Sourcing Hint:** `{visual_hint}`
"""

    # Append to antigravity_inbox.md
    if ANTIGRAVITY_INBOX.exists():
        content = ANTIGRAVITY_INBOX.read_text(encoding="utf-8")
        if "## Active Directives from Hermes" in content:
            updated = content.replace("## Active Directives from Hermes\n", f"## Active Directives from Hermes\n{task_block}\n", 1)
            ANTIGRAVITY_INBOX.write_text(updated, encoding="utf-8")
        else:
            ANTIGRAVITY_INBOX.write_text(content + "\n" + task_block, encoding="utf-8")
        print(f"[HERMES BRAIN] Successfully placed directive for '{company}' into Antigravity inbox!")

if __name__ == "__main__":
    run_hermes_cycle()
