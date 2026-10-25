"""Owner rule (9 Oct 2026): the thumbnail shows what the company does (hero) and tells the story (cue), with an
accurate composited label ('BLUE ORIGIN · IPO'). #4991 Blue Origin got a neutral smartphone IPO screen."""
import io
import json
import random

import pytest
from PIL import Image

import content.text_spend_guard as TG
import media.company_profile as CP
import media.logo_policy as LP
import media.product_hint as P
import media.scene_image_engine as S


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(TG, "TEXT_SPEND_FILE", tmp_path / "text_spend.json")
    monkeypatch.setattr(S, "HISTORY_FILE", tmp_path / "scene_history.json")
    monkeypatch.setattr(LP, "SOURCES_FILE", tmp_path / "logo_sources.json")
    monkeypatch.setattr(LP, "BLOCKLIST_FILE", tmp_path / "logo_blocklist.json")
    monkeypatch.setattr(CP, "CACHE", tmp_path / "company_profiles.json")
    monkeypatch.setattr(P, "_gemini_text_client", lambda *a, **k: pytest.fail("unmocked Gemini call"))
    monkeypatch.delenv("COMPANY_PROFILE_LLM", raising=False)
    monkeypatch.delenv("SCENE_VISION_CHECK", raising=False)


def fake_image(prompt):
    r = random.Random(prompt)
    im = Image.new("RGB", (1344, 768), tuple(r.randint(0, 255) for _ in range(3)))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue(), "gemini-2.5-flash-image"


def recorder():
    prompts = []

    def gen(p):
        prompts.append(p)
        return fake_image(p)
    gen.prompts = prompts
    return gen


def no_llm(prompt):
    return None, 0, 0


def profile(phrase, sector, conf="high"):
    reply = json.dumps({"what_it_does": phrase, "sector": sector, "story_type": "other", "sentiment": "neutral",
                        "confidence": conf})
    calls = []

    def caller(prompt):
        calls.append(prompt)
        return reply, 300, 60
    caller.calls = calls
    return caller


def passing(prompt, jpeg):
    return '{"subject": 8, "cue": 7}'


def run(title, company, tmp_path, gen=None, prof=None, vision=passing, body=""):
    gen = gen or recorder()
    r = S.generate_scene_image(title, slug=title[:30].lower().replace(" ", "-"), out_dir=tmp_path, generator=gen,
                               company_name=company, article_text=body, hint_llm_caller=no_llm, logo_lookup=False,
                               profile_caller=prof or profile(None, None, "low"), vision_caller=vision)
    return r, gen


def test_blue_origin_gets_a_rocket_with_an_ipo_cue_and_label(tmp_path):
    r, gen = run("Blue Origin IPO: What Bezos's Signal Means for Space Sector Investors", "Blue Origin", tmp_path)
    p = gen.prompts[-1]
    assert "rocket" in p and "launch pad" in p and "stock-exchange board" in p          # hero + IPO cue
    assert "Blue Origin" not in p and "Bezos" not in p                                   # no names to the model
    assert r["story_tag"] == "BLUE ORIGIN · IPO" and r["product_hint"]["sector"] == "space_aerospace"
    assert not r["combo"]["scene_id"].startswith("story:neutral")
    from media import branding as B
    img = Image.open(r["path"]).convert("RGB")
    box = B.story_tag_box(img.size, r["story_tag"], B.label_box(img.size, "AI-generated illustration"))
    x0, y0, x1, y1 = box
    edge = [img.getpixel((x, y0 + 3)) for x in range(x0 + 12, x1 - 12, 4)]   # top padding row: no text
    navy = sum(1 for c in edge if c[0] < 45 and c[1] < 50 and c[2] < 90 and c[2] > c[0] + 15)   # navy, ~90% opaque
    assert navy >= 0.8 * len(edge)                                                       # composited label drawn


def test_tcs_results_get_an_it_office_and_a_chart_cue(tmp_path):
    prof = profile("a bright open-plan software services office with engineers at screens", "it services")
    r, gen = run("TCS: Q2 Profit Hits ₹13,884 Cr, Declares ₹12/Share Dividend", "TCS", tmp_path, prof=prof,
                 body="<p>TCS, India's largest IT services exporter, reported Q2 results.</p>")
    p = gen.prompts[-1]
    assert "software services office" in p and "rising bar chart" in p and "TCS" not in p
    assert r["story_tag"] == "TCS · Q2 RESULTS" and r["product_hint"]["source"] == "profile"
    assert len(prof.calls) == 1
    run("TCS: Q2 Profit Hits ₹13,884 Cr, Declares ₹12/Share Dividend", "TCS", tmp_path, prof=prof)
    assert len(prof.calls) == 1                                                          # cached per company


def test_kalyan_jewellers_gets_a_jewellery_showroom(tmp_path):
    r, gen = run("Kalyan Jewellers: Q2 Revenue in Focus 26%, India Business Fuels Growth", "Kalyan Jewellers",
                 tmp_path)
    assert "showroom" in gen.prompts[-1] and ("necklaces" in gen.prompts[-1] or "rings" in gen.prompts[-1])
    assert r["story_tag"] == "KALYAN JEWELLERS · Q2 RESULTS"


def test_nifty_outlook_is_a_market_scene_with_a_topic_label(tmp_path):
    prof = profile("should not be used", "x")
    r, gen = run("Nifty 50: Global Cues, Key Levels & October 8 Market Outlook", "Nifty 50", tmp_path, prof=prof)
    assert r["combo"]["story"] == "market_wrap" and r["combo"]["scene_id"].startswith("story:market_wrap:")
    assert r["story_tag"] == "NIFTY · MARKET OUTLOOK" and prof.calls == []               # no company, no profile


def test_failed_vision_check_regenerates_then_uses_the_curated_sector_scene(tmp_path):
    scores = iter(['{"subject": 3, "cue": 2}', '{"subject": 9, "cue": 8}'])
    r, gen = run("Blue Origin IPO: What Bezos's Signal Means for Space Sector Investors", "Blue Origin", tmp_path,
                 vision=lambda prompt, jpeg: next(scores))
    assert len(gen.prompts) == 2 and gen.prompts[0] != gen.prompts[1] and r is not None  # one regeneration
    always_bad = lambda prompt, jpeg: '{"subject": 2, "cue": 1}'                         # noqa: E731
    r, gen = run("Blue Origin IPO: Launch Business Valuation and Key Dates", "Blue Origin", tmp_path, vision=always_bad)
    assert len(gen.prompts) == 1 + S.MAX_VISION_REGENS + 1                               # 2 regens, then curated
    assert any(sc in gen.prompts[-1] for sc in S.SECTOR_SCENES["space_aerospace"])
    h = json.loads(S.HISTORY_FILE.read_text(encoding="utf-8"))
    assert h["extra_calls"][S._month_key()]["vision"] >= 4                               # vision calls logged
    assert S.month_spend(h) > 0


def test_unscored_image_is_accepted_without_regeneration(tmp_path):
    r, gen = run("Blue Origin IPO: Launch Business Valuation and Key Dates", "Blue Origin", tmp_path,
                 vision=lambda prompt, jpeg: None)
    assert r and len(gen.prompts) == 1


def test_profile_phrase_is_name_free_and_trusted_from_medium(tmp_path):
    out = CP.parse(json.dumps({"what_it_does": "Blue Origin's reusable New Shepard rocket on a pad",
                               "sector": "space", "confidence": "medium"}), "Blue Origin")
    assert out["what_it_does"] is None or "origin" not in out["what_it_does"].lower()
    ok = CP.parse(json.dumps({"what_it_does": "a reusable rocket lifting off from a launch pad at dawn",
                              "sector": "space aerospace", "confidence": "medium"}), "Blue Origin")
    assert ok["confidence"] == "medium" and S.scene_sector(ok["sector"], ok["what_it_does"]) == "space_aerospace"


def test_new_sectors_have_curated_scenes():
    for sector in ("space_aerospace", "semiconductor", "data_centre", "quick_commerce", "fintech_payments",
                   "crypto_prediction", "gaming", "battery", "drones", "ports_shipping"):
        assert S.SECTOR_SCENES[sector], sector
    assert P.keyword_hint("Zepto IPO: Quick Commerce Valuation", "", "Zepto")[0] == "quick_commerce"
    assert P.keyword_hint("Kalshi: Perpetual Futures Launch Signals Product Suite Expansion", "", "Kalshi")[0] == "crypto_prediction"
    assert P.keyword_hint("Smartworks: office space demand", "", "Smartworks Coworking") is None   # 'space' alone isn't


def test_concrete_scene_strips_prompt_echo_and_rejects_abstract_phrases(tmp_path):
    echoed = CP.parse(json.dumps({
        "what_it_does": "a generic, realistic visual of engineers inspecting red industrial fire sprinkler valves in a workshop",
        "sector": "fire safety", "confidence": "high",
    }), "HD Fire Protect")
    assert echoed["what_it_does"] == "engineers inspecting red industrial fire sprinkler valves in a workshop"
    assert echoed["confidence"] == "high"

    for bad, comp in [
        ("provides expert advice and solutions to businesses and organizations", "Black Opal Consultants"),
        ("digital communication services and various internet-based applications", "Reliance Jio Platforms"),
        ("a generic, realistic visual of industrial -safety equipment and systems", "HD Fire Protect"),
        ("facilitates the buying and selling of newly issued company shares to the public", "Indian"),
    ]:
        out = CP.parse(json.dumps({"what_it_does": bad, "sector": "consulting", "confidence": "high"}), comp)
        assert out["what_it_does"] is None and out["confidence"] == "low", bad


def test_committed_company_profiles_are_concrete():
    real_cache = json.loads((CP.ROOT / "data" / "company_profiles.json").read_text(encoding="utf-8"))
    for comp, entry in real_cache.items():
        phrase = entry.get("what_it_does")
        assert CP.is_concrete_scene(phrase), f"{comp}: {phrase}"
        assert P.sanitize(phrase, comp) == phrase, f"{comp}: {phrase}"

