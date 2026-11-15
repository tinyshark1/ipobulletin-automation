"""
Text Generation Spend Guard for IPO Bulletin
Tracks monthly spending on Vertex AI / Gemini text generation models against a hard budget cap.
Stores usage in data/text_spend.json for multi-environment synchronization.
"""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TEXT_SPEND_FILE = DATA_DIR / "text_spend.json"

# Per 1,000,000 tokens pricing in USD (Vertex AI / Gemini API list price per Claude PLAN_18OCT_INTEGRATION.md)
MODEL_PRICING = {
    "gemini-3.8-flash": {"prompt_per_m": 0.75, "candidates_per_m": 3.75},
    "gemini-3.5-flash-lite": {"prompt_per_m": 0.30, "candidates_per_m": 2.50},
    "gemini-4-argon": {"prompt_per_m": 2.00, "candidates_per_m": 10.00},
    "gemini-flash-latest": {"prompt_per_m": 0.75, "candidates_per_m": 3.75},
    "gemini-flash-lite-latest": {"prompt_per_m": 0.30, "candidates_per_m": 2.50},
    "gemini-2.5-flash": {"prompt_per_m": 0.30, "candidates_per_m": 2.50},
    "gemini-2.5-pro": {"prompt_per_m": 1.25, "candidates_per_m": 5.00},
    "gemini-3-flash-preview": {"prompt_per_m": 0.75, "candidates_per_m": 3.75},
}
DEFAULT_PRICING = {"prompt_per_m": 0.10, "candidates_per_m": 0.40}

def _month_key() -> str:
    return datetime.now().strftime("%Y-%m")

def load_text_spend() -> Dict[str, Any]:
    try:
        if TEXT_SPEND_FILE.exists():
            return json.loads(TEXT_SPEND_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"spend_usd": {}, "calls": {}, "tokens": {}}

def save_text_spend(data: Dict[str, Any]) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        TEXT_SPEND_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"[TEXT GUARD] Could not save text spend: {e}")

def get_monthly_text_budget() -> float:
    # Default 30 (owner, 15 Nov 2026; raised from 20 the same day): $10.19 was spent by the 15th, so a
    # $20 cap projected to ~$21 for the month and would have tripped near month end. 30 clears it.
    # At the observed ~$0.023/call this funds roughly 870 generations a month. A $10 default silently
    # stopped the publisher on 14 Nov 2026: the guard returned False, Gemini text returned None, and
    # with no working fallback every topic ended as "AI generation returned empty result".
    return float(os.getenv("GEMINI_TEXT_MONTHLY_BUDGET_USD", "30.0"))

def get_current_text_spend(data: Dict[str, Any] = None) -> float:
    if data is None:
        data = load_text_spend()
    k = _month_key()
    return float(data.get("spend_usd", {}).get(k, 0.0))

def is_text_budget_available(estimated_cost: float = 0.005) -> bool:
    budget = get_monthly_text_budget()
    spent = get_current_text_spend()
    return (spent + estimated_cost) < budget

def calculate_call_cost(model: str, prompt_tokens: int, candidates_tokens: int) -> float:
    pricing = MODEL_PRICING.get(model, DEFAULT_PRICING)
    p_cost = (prompt_tokens / 1_000_000.0) * pricing["prompt_per_m"]
    c_cost = (candidates_tokens / 1_000_000.0) * pricing["candidates_per_m"]
    return round(p_cost + c_cost, 6)

RUN_TOKENS = {"total": 0}        # tokens used by this process (the Cloud Run layer caps tokens per day with it)


def record_text_generation_spend(model: str, prompt_tokens: int, candidates_tokens: int) -> float:
    """Records token usage and calculated USD cost to data/text_spend.json."""
    RUN_TOKENS["total"] += int(prompt_tokens or 0) + int(candidates_tokens or 0)
    data = load_text_spend()
    k = _month_key()
    cost = calculate_call_cost(model, prompt_tokens, candidates_tokens)

    # Update spend
    sp = data.setdefault("spend_usd", {})
    sp[k] = round(float(sp.get(k, 0.0)) + cost, 5)

    # Update call count
    calls = data.setdefault("calls", {})
    calls[k] = int(calls.get(k, 0)) + 1

    # Update token counts
    toks = data.setdefault("tokens", {}).setdefault(k, {"prompt": 0, "candidates": 0, "total": 0})
    toks["prompt"] = int(toks.get("prompt", 0)) + prompt_tokens
    toks["candidates"] = int(toks.get("candidates", 0)) + candidates_tokens
    toks["total"] = toks["prompt"] + toks["candidates"]

    save_text_spend(data)
    budget = get_monthly_text_budget()
    print(f"[TEXT GUARD] {model}: {prompt_tokens}+{candidates_tokens} tokens (~${cost:.5f}). Month spend: ${sp[k]:.4f} / ${budget:.2f}")
    return cost

def get_average_cost_per_article() -> float:
    data = load_text_spend()
    k = _month_key()
    total_spend = float(data.get("spend_usd", {}).get(k, 0.0))
    total_calls = int(data.get("calls", {}).get(k, 0))
    if total_calls == 0:
        return 0.0
    return round(total_spend / total_calls, 5)
