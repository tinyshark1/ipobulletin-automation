import io, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image

import content.text_spend_guard as TG
import media.product_hint as P
import media.scene_image_engine as S


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(TG, "TEXT_SPEND_FILE", tmp_path / "text_spend.json")
    monkeypatch.setattr(S, "HISTORY_FILE", tmp_path / "scene_history.json")
    monkeypatch.setenv("GEMINI_TEXT_MONTHLY_BUDGET_USD", "15")
    monkeypatch.delenv("PRODUCT_HINT_LLM", raising=False)
    # the real Gemini call must never run in tests
    monkeypatch.setattr(P, "_gemini_text", lambda prompt: pytest.fail("unmocked Gemini call"))
    return tmp_path


def no_llm(prompt):
    raise AssertionError("LLM must not be called")


def _hint(headline, company, body="", caller=no_llm):
    return P.get_product_hint(headline, body, company, llm_caller=caller)


# ------------------------------------------------------------------ keyword map (required cases)
def test_oura_ring_gets_ring_visual_without_the_name():
    h = _hint("Oura IPO: Smart Ring Maker Files for US Listing at $11 Billion Valuation", "Oura")
    assert h["source"] == "keyword" and h["sector"] == "smart_ring"
    assert "ring" in h["phrase"] and "oura" not in h["phrase"].lower()


def test_oura_brand_only_headline_still_maps_to_ring():
    h = _hint("Oura Health IPO: Valuation, Risks and Growth Outlook", "Oura Health")
    assert h["sector"] == "smart_ring" and "oura" not in h["phrase"].lower()


def test_coca_cola_gets_soft_drinks_without_the_brand():
    h = _hint("Hindustan Coca-Cola Beverages IPO: Bottler Plans ₹10,000 Cr Listing", "Hindustan Coca-Cola Beverages")
    assert h["sector"] == "soft_drinks" and "soft-drink bottles" in h["phrase"]
    assert "coca" not in h["phrase"].lower() and "cola" not in h["phrase"].lower()


def test_reliance_refinery_gets_refinery_without_the_name():
    h = _hint("Reliance Industries Q2: Refinery Margins Lift Profit as Jio Grows", "Reliance Industries")
    assert h["sector"] == "refinery" and "refinery" in h["phrase"]
    assert "reliance" not in h["phrase"].lower() and "jio" not in h["phrase"].lower()


@pytest.mark.parametrize("headline,company,sector,word", [
    ("Canara Bank Shares Rise After Strong Q2 Deposit Growth", "Canara Bank", "bank", "bank branch"),
    ("Ather Energy IPO: Electric Scooter Maker Sets Price Band", "Ather Energy", "ev", "electric car charging"),
    ("Sun Pharma Gets USFDA Nod for Generic Drug", "Sun Pharma", "pharma", "blister packs"),
    ("Waaree Energies Wins 400 MW Solar Module Order", "Waaree Energies", "solar", "solar panels"),
    ("UltraTech Cement Q2 Results: Volumes Up 8%", "UltraTech Cement", "cement", "cement plant"),
    ("Paytm Shares Jump as UPI Payments Volume Hits Record", "Paytm", "fintech_payments", "UPI payment"),
    ("Kalyan Jewellers Q2: Festive Demand Lifts Jewellery Sales", "Kalyan Jewellers", "jewellery", "gold necklaces"),
    ("Delhivery Logistics Volumes Rise on Festive Demand", "Delhivery", "logistics", "warehouse"),
])
def test_sector_cases(headline, company, sector, word):
    h = _hint(headline, company)
    assert h["sector"] == sector and word in h["phrase"]
    for tok in P.forbidden_tokens(company) & set(P._norm_tokens(company)):
        assert tok not in h["phrase"].lower()


def test_body_is_used_when_headline_has_no_product_words():
    body = ("<p>The company makes smart rings. Its smart ring tracks sleep; the ring sells in 40 countries. "
            "A new smart ring launches next year.</p>")
    h = _hint("Acme Health IPO: Price Band, GMP and Key Dates", "Acme Health", body=body)
    assert h["sector"] == "smart_ring"


def test_generic_ipo_body_words_do_not_pick_banking():
    body = ("Investors can apply through ASBA with their bank. Proceeds will repay loans from banks. "
            "Bank account details are needed. The bank will unblock funds.")
    h = _hint("Cremica IPO: Price Band and Dates", "Cremica", body=body, caller=lambda p: (None, 0, 0))
    assert h["source"] == "none"


def test_every_map_phrase_is_clean():
    for sector, _, phrase in P.PRODUCT_MAP:
        assert P.sanitize(phrase) == phrase, sector
        assert not any(P._contains(phrase.lower(), t) for t in P.DENYLIST), sector
    assert len(P.PRODUCT_MAP) >= 60


# ------------------------------------------------------------------ sanitizer (hard rules)
@pytest.mark.parametrize("raw,company,expected", [
    ("a Coca-Cola bottle on a store shelf", "Hindustan Coca-Cola Beverages", None),   # brand stripped or rejected
    ("Mukesh Ambani walking through a refinery", "", None),                          # real person
    ("an iPhone 16 on a desk", "", None),                                            # brand + model number
    ("a Tesla Model Y charging at night", "", None),                                 # brand + model name
    ("RELI tanks at an oil depot", "", None),                                        # ticker
    ("a branded logo on a factory wall", "", None),                                  # logo
    ("Scene: chilled soft-drink bottles on a store shelf.", "", "chilled soft-drink bottles on a store shelf"),
    ("an electric car charging at a modern charging bay", "Ather Energy", "an electric car charging at a modern charging bay"),
])
def test_sanitize(raw, company, expected):
    out = P.sanitize(raw, company)
    if expected is None:
        assert out is None or not any(P._contains(out.lower(), t) for t in P.forbidden_tokens(company))
    else:
        assert out == expected


def test_sanitize_strips_company_tokens_then_accepts_generic_rest():
    out = P.sanitize("Cremica biscuits moving along a packaging line", "Cremica Food Industries")
    assert out == "biscuits moving along a packaging line"


def test_forbidden_tokens_keep_generic_words():
    toks = P.forbidden_tokens("Tata Power Renewable Energy Limited")
    assert "tata" in toks and "renewable" in toks and "power" not in toks and "energy" not in toks


# ------------------------------------------------------------------ LLM path (mocked)
def test_llm_used_once_when_no_keyword_and_spend_recorded():
    calls = []

    def caller(prompt):
        calls.append(prompt)
        return "Cremica biscuits and snacks moving along a food packaging line", 120, 14
    h = _hint("Cremica IPO: ₹2,000 Cr Valuation, Expansion Plans & Key Growth Drivers", "Cremica", caller=caller)
    assert len(calls) == 1 and "Cremica IPO" in calls[0]
    assert h == {"phrase": "biscuits and snacks moving along a food packaging line", "source": "llm",
                 "sector": "packaged_food", "confidence": "medium"}
    spend = json.loads(TG.TEXT_SPEND_FILE.read_text(encoding="utf-8"))
    assert sum(spend["calls"].values()) == 1


def test_llm_output_with_brand_is_rejected():
    h = _hint("Zeta Corp IPO: Key Dates", "Zeta Corp", caller=lambda p: ("an iPhone 16 Pro on a desk", 50, 8))
    assert h["phrase"] is None and h["source"] == "none"


def test_budget_exhausted_skips_llm_without_a_call():
    TG.TEXT_SPEND_FILE.write_text(json.dumps({"spend_usd": {TG._month_key(): 15.0}, "calls": {}, "tokens": {}}))
    h = _hint("Cremica IPO: Price Band and Dates", "Cremica", caller=no_llm)
    assert h == {"phrase": None, "source": "none", "sector": None, "confidence": "none"}


def test_llm_phrase_without_a_known_sector_is_not_used():
    """Relevance gate: a guess that names no known sector becomes a neutral finance scene."""
    h = _hint("Cremica IPO: Price Band and Dates", "Cremica", caller=lambda p: ("workers in a bright modern factory hall", 50, 8))
    assert h["phrase"] is None and h["confidence"] == "none"


def test_llm_can_be_switched_off(monkeypatch):
    monkeypatch.setenv("PRODUCT_HINT_LLM", "off")
    assert _hint("Cremica IPO: Price Band and Dates", "Cremica", caller=no_llm)["source"] == "none"


# ------------------------------------------------------------------ scene engine integration
def fake_image(prompt):
    r = random.Random(prompt)
    im = Image.new("RGB", (1344, 768), tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(40):
        x, y = r.randint(0, 1300), r.randint(0, 700)
        im.paste(tuple(r.randint(0, 255) for _ in range(3)), (x, y, x + r.randint(20, 300), y + r.randint(20, 300)))
    b = io.BytesIO(); im.save(b, "PNG")
    return b.getvalue(), "fake-model"


def test_scene_prompt_features_product_and_history_logs_hint(tmp_path):
    prompts = []

    def gen(p):
        prompts.append(p)
        return fake_image(p)
    r = S.generate_scene_image("Oura IPO: Smart Ring Maker Files for US Listing", slug="oura-ipo", out_dir=tmp_path,
                               generator=gen, company_name="Oura", hint_llm_caller=no_llm)
    assert r and r["product_hint"]["sector"] == "smart_ring"
    p = prompts[-1]
    assert "smart ring" in p and "main subject" in p and "oura" not in p.lower()
    assert "no words" in p and "logos" in p                        # guardrails kept
    item = json.loads(S.HISTORY_FILE.read_text(encoding="utf-8"))["items"][-1]
    assert item["product_hint"] == r["product_hint"]["phrase"] and item["hint_source"] == "keyword"
    assert item["dhash"] and item["scene_id"].startswith("product:")
    jpeg = Path(r["path"]).read_bytes()
    assert b"trainedAlgorithmicMedia" in jpeg and b"Team IPO Bulletin" in jpeg      # XMP kept
    assert r["caption"].startswith("AI-generated illustration")


def test_market_story_gets_no_hint_and_no_llm_call(tmp_path):
    r = S.generate_scene_image("Why Nifty 50 Is Falling: September Sell-Off", slug="nifty", out_dir=tmp_path,
                               generator=fake_image, company_name="Nifty 50", hint_llm_caller=no_llm)
    assert r and r["product_hint"]["source"] == "none" and not r["combo"]["scene_id"].startswith("product")


def test_no_hint_when_image_caps_reached(tmp_path, monkeypatch):
    monkeypatch.setenv("SCENE_MAX_PER_DAY", "0")
    r = S.generate_scene_image("Cremica IPO: Price Band", slug="c", out_dir=tmp_path, generator=fake_image,
                               company_name="Cremica", hint_llm_caller=no_llm)
    assert r is None                                   # capped before any hint / text spend


def test_build_scene_prompt_without_hint_is_unchanged():
    p1, c1 = S.build_scene_prompt("Tata Motors shares jump after Q2 results", "", "slug")
    p2, c2 = S.build_scene_prompt("Tata Motors shares jump after Q2 results", "", "slug", product_hint=None)
    assert p1 == p2 and not c1["scene_id"].startswith("product") and "main subject" not in p1
