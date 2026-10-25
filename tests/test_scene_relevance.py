"""Regression: the 1-2 Oct 2026 "car factory on every post" bug, the relevance gate, scene-type de-dup and logos."""
import io
import json
import random

import pytest
from PIL import Image

import content.text_spend_guard as TG
import media.ai_image_generator as AI
import media.logo_policy as LP
import media.product_hint as P
import media.scene_image_engine as S

# The inline CSS every generated article carries (content/article_generator.py): it once made "auto" match.
ARTICLE_CSS = ("<style>.ipob-post-article > img, .ipob-post-article .wp-post-image { max-width: 100% !important; "
               "height: auto !important; } .table-responsive-wrapper { overflow-x: auto !important; } "
               ".container { margin: 0 auto; } .ipob-post-main { margin: 0 auto !important; }</style>")

CASES = [
    ("Airtel Money IPO: £5.3 Billion Valuation, £1.96 Share Price & LSE Listing Dynamics", "Airtel Money",
     "<p>Airtel Money, the mobile money arm, plans a London listing. The IPO values the business at £5.3 billion.</p>",
     "fintech_payments", ("phone", "upi")),
    ("Inox Air Products IPO: 7.71 Cr Share OFS & Key Business Drivers", "Inox Air Products",
     "<p>The offer for sale comprises 7.71 crore shares. The company plans capacity additions.</p>",
     "industrial_gases", ("gas cylinders", "air separation")),
    ("IPO Preview: Shah Investor's Home IPO: 1-in-17 Retail Outlook & 7.5% Grey Market Signal",
     "IPO Preview: Shah Investor's Home",
     "<p>Retail investors have a 1-in-17 chance of allotment. The grey market premium is 7.5%.</p>",
     "real_estate", ("house keys", "apartment")),
]


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(TG, "TEXT_SPEND_FILE", tmp_path / "text_spend.json")
    monkeypatch.setattr(S, "HISTORY_FILE", tmp_path / "scene_history.json")
    monkeypatch.setattr(LP, "SOURCES_FILE", tmp_path / "logo_sources.json")
    monkeypatch.setattr(LP, "BLOCKLIST_FILE", tmp_path / "logo_blocklist.json")
    monkeypatch.setattr(P, "_gemini_text", lambda prompt: pytest.fail("unmocked Gemini call"))
    import media.company_profile as CP
    monkeypatch.setattr(CP, "CACHE", tmp_path / "company_profiles.json")
    monkeypatch.setenv("COMPANY_PROFILE_LLM", "off")      # profile behaviour: tests/test_thumbnail_relevance.py
    return tmp_path


def no_llm(prompt):
    return None, 0, 0


def fake_image(prompt):
    r = random.Random(prompt)
    im = Image.new("RGB", (1344, 768), tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(40):
        x, y = r.randint(0, 1300), r.randint(0, 700)
        im.paste(tuple(r.randint(0, 255) for _ in range(3)), (x, y, x + r.randint(20, 300), y + r.randint(20, 300)))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue(), "fake-model"


def png(w=400, h=160, colour=(200, 30, 30)):
    b = io.BytesIO()
    Image.new("RGBA", (w, h), colour + (255,)).save(b, "PNG")
    return b.getvalue()


# ---- the three live headlines --------------------------------------------------------------------------------
@pytest.mark.parametrize("headline,company,body,sector,words", CASES)
def test_live_headlines_get_their_own_industry_never_cars(headline, company, body, sector, words):
    h = P.get_product_hint(headline, ARTICLE_CSS + body * 3, company, llm_caller=no_llm)
    assert h["sector"] == sector and h["confidence"] == "high"
    assert all(w in h["phrase"].lower() for w in words), h["phrase"]
    assert not any(w in h["phrase"].lower() for w in ("car", "assembly line", "vehicle", "automobile"))


@pytest.mark.parametrize("headline,company,body,sector,words", CASES)
def test_live_headlines_scene_prompts_have_no_cars(headline, company, body, sector, words, tmp_path):
    prompts = []

    def gen(p):
        prompts.append(p)
        return fake_image(p)
    r = S.generate_scene_image(headline, slug=sector, out_dir=tmp_path, generator=gen, company_name=company,
                               article_text=ARTICLE_CSS + body, hint_llm_caller=no_llm, logo_lookup=False)
    assert r and r["combo"]["scene_id"] == f"product:{sector}"
    assert not any(w in prompts[-1].lower() for w in (" car", "cars ", "assembly line", "automobile"))
    assert company.split()[0].lower() not in prompts[-1].lower()          # the name never reaches the model


def test_css_and_scripts_are_not_article_text():
    css_only = ARTICLE_CSS * 5 + "<script>var auto = 'auto'; var cars = [];</script><!-- auto auto -->"
    assert P.keyword_hint("Acme Ltd IPO: Price Band and Key Dates", css_only) is None
    assert "auto" not in P._plain(css_only)
    # the old failure: "auto" from CSS was read as the automobile sector
    assert P.get_product_hint("Acme Ltd IPO: Price Band and Key Dates", css_only + "<p>Allotment on Friday.</p>",
                              "Acme Ltd", llm_caller=no_llm)["phrase"] is None


def test_weak_body_evidence_gives_the_story_scene_never_the_neutral_ipo_scene(tmp_path):
    body = ARTICLE_CSS + "<p>The firm also sells a few cars through a dealer partner.</p><p>Shares list on NSE.</p>"
    prompts = []

    def gen(p):
        prompts.append(p)
        return fake_image(p)
    r = S.generate_scene_image("Acme Ltd IPO: Price Band and Key Dates", slug="acme", out_dir=tmp_path, generator=gen,
                               company_name="Acme Ltd", article_text=body, hint_llm_caller=no_llm, logo_lookup=False)
    # owner rule (9 Oct): the neutral IPO scene is only for market-wide stories; a company story gets its story
    # scene plus the composited company label
    assert r["product_hint"]["phrase"] is None and r["combo"]["scene_id"].startswith("story:ipo_open:")
    assert "car" not in prompts[-1].split() and r["story_tag"] == "ACME · IPO"
    item = json.loads(S.HISTORY_FILE.read_text(encoding="utf-8"))["items"][-1]
    assert item["hint_confidence"] == "none"


def test_strong_body_evidence_is_still_used():
    body = ("<p>The company makes tractors. Its tractors sell across states, and tractor demand rose. "
            "Farm machinery exports doubled.</p>")
    h = P.get_product_hint("Acme Ltd IPO: Price Band and Key Dates", body, "Acme Ltd", llm_caller=no_llm)
    assert h["sector"] == "tractors" and h["confidence"] == "medium"


def test_same_scene_type_not_reused_for_consecutive_unrelated_posts(tmp_path):
    S._save_history({"items": [{"slug": "previous", "hint_sector": "tractors", "scene_id": "product:tractors",
                                "hint_confidence": "high"}]})
    body = ("<p>Its tractors sell across states, and tractor demand rose. Farm machinery exports doubled.</p>")
    r = S.generate_scene_image("Beta Ltd IPO: Price Band and Key Dates", slug="beta", out_dir=tmp_path,
                               generator=fake_image, company_name="Beta Ltd", article_text=body,
                               hint_llm_caller=no_llm, logo_lookup=False)
    assert r["combo"]["scene_id"].startswith("story:ipo_open:")         # body-only match, same type as last post
    r2 = S.generate_scene_image("Gamma Tractors IPO: Farm Equipment Maker Opens Issue", slug="gamma", out_dir=tmp_path,
                                generator=fake_image, company_name="Gamma Tractors", hint_llm_caller=no_llm,
                                logo_lookup=False)
    assert r2["combo"]["scene_id"] == "product:tractors"                # clearly a tractor company: allowed


def test_story_scenes_vary_between_posts(tmp_path):
    ids = []
    for i in range(4):
        r = S.generate_scene_image(f"Company{i} Ltd IPO: Price Band and Key Dates", slug=f"co-{i}", out_dir=tmp_path,
                                   generator=fake_image, company_name=f"Company{i} Ltd", hint_llm_caller=no_llm,
                                   logo_lookup=False)
        ids.append(r["combo"]["scene_id"])
    assert all(i.startswith("story:ipo_open:") for i in ids) and len(set(ids)) == 4


# ---- logo insets -------------------------------------------------------------------------------------------
def test_logo_inset_from_a_licensed_official_source(tmp_path):
    def lookup(name):
        assert name == "Shah Investor's Home"                           # "IPO Preview:" prefix removed
        LP.record_logo_source(name, "wikimedia_commons", "https://commons.wikimedia.org/wiki/File:Shah_logo.png",
                              "https://upload.wikimedia.org/shah_logo.png", "CC BY-SA 4.0")
        return png(), "https://upload.wikimedia.org/shah_logo.png"
    head, company, body = CASES[2][:3]
    r = S.generate_scene_image(head, slug="shah", out_dir=tmp_path, generator=fake_image, company_name=company,
                               article_text=body, hint_llm_caller=no_llm, logo_lookup=lookup)
    assert r["logo"] == {"company": "Shah Investor's Home", "source_url": "https://commons.wikimedia.org/wiki/File:Shah_logo.png",
                         "license": "CC BY-SA 4.0"}
    assert "Logo: Shah Investor's Home (CC BY-SA 4.0)" in r["caption"] and r["caption"].startswith("AI-generated illustration")
    assert json.loads(S.HISTORY_FILE.read_text(encoding="utf-8"))["items"][-1]["logo"] is True


def test_no_logo_without_a_recorded_licence(tmp_path):
    r = S.generate_scene_image(CASES[0][0], slug="airtel", out_dir=tmp_path, generator=fake_image, company_name="Airtel Money",
                               hint_llm_caller=no_llm, logo_lookup=lambda n: (png(), "https://x/logo.png"))
    assert r["logo"] is None                                           # lookup returned bytes but recorded no licence


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def commons(titles):
    pages = {str(i): {"title": f"File:{t}", "imageinfo": [{"url": f"https://upload.wikimedia.org/{i}.png",
             "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{t}", "mime": "image/png",
             "width": 800, "height": 300, "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}
             for i, t in enumerate(titles)}
    return FakeResp(json.dumps({"query": {"pages": pages}}).encode())


def test_commons_lookup_needs_every_distinctive_name_word(monkeypatch):
    monkeypatch.setattr(LP, "download", lambda url: png())
    monkeypatch.setattr(AI.urllib.request, "urlopen", lambda *a, **k: commons(["Airtel logo.png", "Bharti Airtel logo 2010.png"]))
    assert AI.fetch_company_logo("Airtel Money") is None               # the parent's logo is not this company's
    monkeypatch.setattr(AI.urllib.request, "urlopen", lambda *a, **k: commons(["Airtel logo.png", "Airtel Money logo.png"]))
    got = AI.fetch_company_logo("Airtel Money")
    entry = LP.get_recorded_logo("Airtel Money")
    assert got and "Airtel Money logo" in entry["source_url"] and entry["license"] == "CC BY-SA 4.0"


# ---- 2 Oct follow-up: "Market Terminal" read as a container port; "Smart Electronics" not recognised ----------
def test_market_terminal_is_not_a_port():
    h = P.get_product_hint("Indian Indices: Market Terminal Signals & Key Triggers for Investors", "", "Acme Ltd",
                           llm_caller=no_llm)
    assert h["sector"] is None
    assert not P.is_company("Indian Indices")
    assert P.get_product_hint("Eastern Cargo Terminals IPO: Volumes Rise", "", "Eastern Cargo Terminals",
                              llm_caller=no_llm)["sector"] == "ports_shipping"


def test_electronics_company_name_gets_circuit_boards():
    h = P.get_product_hint("Sollfege Smart Electronics IPO: Grey Market Signals & ₹21.7 Cr Issue Outlook", "",
                           "Sollfege Smart Electronics", llm_caller=no_llm)
    assert h["sector"] == "electronics_mfg" and h["confidence"] == "high"
