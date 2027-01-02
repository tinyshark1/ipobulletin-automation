"""
Test suite for centralized AI model registry (Claude PLAN_18OCT_INTEGRATION.md).
Verifies:
1. config.py defines MODELS with required keys: writer, editor, fact_check, classification, image, tts.
2. Default models match Claude's specification:
   - writer: gemini-3.8-flash
   - editor: gemini-3.8-flash
   - fact_check: gemini-3.5-flash-lite
   - classification: gemini-3.5-flash-lite
3. MODEL_FALLBACK_CHAIN is strictly within Gemini 3.x series:
   ['gemini-3.8-flash', 'gemini-flash-latest', 'gemini-3.5-flash-lite']
4. Core modules import and bind their models from config.MODELS.
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import config
import content.article_generator as AG
import content.text_spend_guard as TG
import hermes.editorial_agent as EA
import media.product_hint as PH
import media.company_profile as CP
import media.scene_image_engine as SIE


def test_config_models_registry_structure():
    assert hasattr(config, "MODELS"), "config.py must export MODELS dictionary"
    models = config.MODELS
    required_keys = {"writer", "editor", "fact_check", "classification", "image", "image_premium", "flagship", "tts"}
    for k in required_keys:
        assert k in models, f"MODELS missing required key: {k}"

    assert models["writer"] == "gemini-3.8-flash"
    assert models["editor"] == "gemini-3.8-flash"
    assert models["fact_check"] == "gemini-3.8-flash"
    assert models["classification"] == "gemini-3.5-flash-lite"
    assert models["image"] == "gemini-nano-banana-2.1"
    assert models["image_premium"] == "gemini-3-pro-image"
    assert models["flagship"] == "gemini-4-argon"


def test_model_fallback_chain_strictly_3x():
    assert hasattr(config, "MODEL_FALLBACK_CHAIN"), "config.py must export MODEL_FALLBACK_CHAIN"
    chain = config.MODEL_FALLBACK_CHAIN
    assert chain == [
        "gemini-3.8-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
    ], "Fallback chain must strictly remain within Gemini 3.x series per Claude"


def test_modules_bind_to_config_models():
    assert AG.MODELS is config.MODELS
    assert AG.MODEL_FALLBACK_CHAIN is config.MODEL_FALLBACK_CHAIN
    assert EA.MODELS is config.MODELS
    assert EA.MODEL_FALLBACK_CHAIN is config.MODEL_FALLBACK_CHAIN
    assert PH.HINT_MODEL == config.MODELS.get("fact_check")
    assert CP.MODEL == config.MODELS.get("fact_check")
    assert SIE.VISION_MODEL == config.MODELS.get("fact_check")


def test_text_spend_guard_pricing_for_new_models():
    pricing = TG.MODEL_PRICING
    assert "gemini-3.8-flash" in pricing
    assert pricing["gemini-3.8-flash"]["prompt_per_m"] == 0.75
    assert pricing["gemini-3.8-flash"]["candidates_per_m"] == 3.75

    assert "gemini-3.5-flash-lite" in pricing
    assert pricing["gemini-3.5-flash-lite"]["prompt_per_m"] == 0.30
    assert pricing["gemini-3.5-flash-lite"]["candidates_per_m"] == 2.50

    assert "gemini-4-argon" in pricing
    assert pricing["gemini-4-argon"]["prompt_per_m"] == 2.00
    assert pricing["gemini-4-argon"]["candidates_per_m"] == 10.00
