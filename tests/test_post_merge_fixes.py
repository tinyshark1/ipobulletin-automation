import io, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from PIL import Image

import content.text_spend_guard as TG
import media.product_hint as P
import media.scene_image_engine as S

SHIVA = "Shiva Cement Merger with JSW Cement: 5:41 Swap Ratio Signals Growth"
OURA = "Oura IPO: Smart Ring Maker Files for US Listing at $11 Billion Valuation"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(TG, "TEXT_SPEND_FILE", tmp_path / "text_spend.json")
    monkeypatch.setattr(S, "HISTORY_FILE", tmp_path / "scene_history.json")
    monkeypatch.setattr(P, "_gemini_text", lambda prompt: pytest.fail("unmocked Gemini call"))
    return tmp_path


def fake_image(prompt):
    r = random.Random(prompt)
    im = Image.new("RGB", (1344, 768), tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(40):
        x, y = r.randint(0, 1300), r.randint(0, 700)
        im.paste(tuple(r.randint(0, 255) for _ in range(3)), (x, y, x + r.randint(20, 300), y + r.randint(20, 300)))
    b = io.BytesIO(); im.save(b, "PNG")
    return b.getvalue(), "fake-model"


def _scene(title, tmp_path, slug):
    from research.verifier import extract_entity_name
    prompts = []

    def gen(p):
        prompts.append(p)
        return fake_image(p)
    r = S.generate_scene_image(title, slug=slug, out_dir=tmp_path, generator=gen,
                               company_name=extract_entity_name(title),
                               hint_llm_caller=lambda p: pytest.fail("no LLM call expected"))
    return r, prompts[-1]


# ------------------------------------------------------------------ FIX 1: product is the subject
def test_shiva_cement_merger_prompt_shows_cement_not_names(tmp_path):
    r, prompt = _scene(SHIVA, tmp_path, "shiva-cement-merger")
    low = prompt.lower()
    assert "cement" in low and "kiln" in low and "bagged cement" in low
    assert "shiva" not in low and "jsw" not in low
    assert "main subject" in prompt
    assert r["combo"]["story"] == "merger"
    assert "Secondary context only: a folder of signed agreement papers" in prompt   # event is secondary
    item = json.loads(S.HISTORY_FILE.read_text(encoding="utf-8"))["items"][-1]
    assert item["hint_source"] == "keyword" and item["hint_sector"] == "cement" and "cement" in item["product_hint"]


def test_ordinary_words_in_company_string_are_not_stripped():
    toks = P.forbidden_tokens("Shiva Cement Merger with JSW Cement")
    assert "shiva" in toks and "jsw" in toks
    assert "with" not in toks and "merger" not in toks and "cement" not in toks
    assert P.sanitize("a cement plant with a tall kiln tower", "Shiva Cement Merger with JSW Cement") == \
        "a cement plant with a tall kiln tower"


@pytest.mark.parametrize("title,story", [
    ("Shiva Cement Merger with JSW Cement: 5:41 Swap Ratio Signals Growth", "merger"),
    ("ABC Ltd acquires XYZ Foods in ₹500 Cr deal", "merger"),
    ("Board approves amalgamation of subsidiaries", "merger"),
])
def test_merger_story_type(title, story):
    assert S.classify_story(title) == story


@pytest.mark.parametrize("story", ["merger", "ipo_open", "results", "listing_day"])
def test_event_stories_keep_product_as_subject(story):
    title = {"merger": "Acme Cement merger approved", "ipo_open": "Acme Cement IPO opens, price band set",
             "results": "Acme Cement Q2 results", "listing_day": "Acme Cement lists at 10% premium"}[story]
    p, combo = S.build_scene_prompt(title, "", "s", product_hint="a cement plant with a tall kiln tower")
    assert combo["story"] == story and combo["scene_id"].startswith("product:")
    assert p.index("cement plant") < p.index("Secondary context only")


# ------------------------------------------------------------------ FIX 2: alt text + caption
def test_scene_alt_and_caption(tmp_path):
    r, _ = _scene(SHIVA, tmp_path, "shiva-cement-merger")
    assert r["alt"] == ("AI-generated illustration: a cement plant with a tall kiln tower and stacks of bagged "
                        "cement being loaded onto trucks, for an article on a cement company merger.")
    assert r["caption"] == "AI-generated illustration · IPO Bulletin"
    r2, _ = _scene(OURA, tmp_path, "oura-ipo")
    assert r2["alt"].startswith("AI-generated illustration: a sleek titanium smart ring")
    assert r2["alt"].endswith("for an article on a smart ring company IPO.")
    for alt in (r["alt"], r2["alt"]):
        assert not any(n in alt.lower() for n in ("shiva", "jsw", "oura"))


def test_image_alt_caption_uses_scene_meta_then_generic_fallback(tmp_path):
    import media.featured_image as F
    p = tmp_path / "x-scene.jpg"
    F.IMAGE_META[str(p)] = {"alt": "AI-generated illustration: a cement plant, for an article on a cement company merger.",
                            "caption": "AI-generated illustration · IPO Bulletin"}
    assert F.image_alt_caption(p, SHIVA)[0].startswith("AI-generated illustration: a cement plant")
    alt, cap = F.image_alt_caption(tmp_path / "other.jpg", SHIVA, "Market Analysis")
    assert alt == "AI-generated illustration for an article on a merger in the infrastructure sector." and cap.endswith("IPO Bulletin")
    assert "shiva" not in alt.lower() and "jsw" not in alt.lower()


class _Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_upload_sets_alt_text_and_caption(tmp_path, monkeypatch):
    import publisher.wp_client as W
    img = tmp_path / "a.jpg"
    Image.new("RGB", (10, 10)).save(img)
    calls = []

    def urlopen(req, timeout=0):
        calls.append((req.full_url, req.get_method(), req.data))
        if req.full_url.endswith("/wp/v2/media"):
            return _Resp(json.dumps({"id": 77, "source_url": "https://x/a.jpg", "title": {"rendered": "a"}}).encode())
        return _Resp(b"{}")
    monkeypatch.setattr(W.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(W, "get_auth_header", lambda: {"Authorization": "test"})
    mid = W.upload_featured_image(img, alt_text="AI-generated illustration: a cement plant",
                                  caption="AI-generated illustration · IPO Bulletin")
    assert mid == 77 and len(calls) == 2
    url, method, data = calls[1]
    assert url.endswith("/wp/v2/media/77") and method == "POST"
    assert json.loads(data) == {"alt_text": "AI-generated illustration: a cement plant",
                                "caption": "AI-generated illustration · IPO Bulletin"}


def test_upload_without_alt_makes_no_meta_call(tmp_path, monkeypatch):
    import publisher.wp_client as W
    img = tmp_path / "a.jpg"
    Image.new("RGB", (10, 10)).save(img)
    calls = []
    monkeypatch.setattr(W.urllib.request, "urlopen",
                        lambda req, timeout=0: calls.append(req.full_url) or _Resp(b'{"id": 5}'))
    monkeypatch.setattr(W, "get_auth_header", lambda: {})
    assert W.upload_featured_image(img) == 5 and len(calls) == 1


# ------------------------------------------------------------------ backfill tool
def _fake_wp(media):
    posts = [{"id": 3726, "title": {"rendered": "Shiva Cement Merger with JSW Cement: 5:41 Swap Ratio Signals Growth"},
              "featured_media": 901},
             {"id": 3690, "title": {"rendered": "Oura IPO &#8211; Smart Ring Maker Files"}, "featured_media": 902},
             {"id": 3600, "title": {"rendered": "Old alt post"}, "featured_media": 903},
             {"id": 3601, "title": {"rendered": "No image"}, "featured_media": 0}]

    def get(url):
        if "/wp/v2/posts?" in url:
            return posts if "page=1" in url else []
        return media[int(url.split("/media/")[1].split("?")[0])]
    return get


MEDIA = {
    901: {"id": 901, "alt_text": "", "source_url":
          "https://ipobulletin.com/wp-content/uploads/2026/10/shiva-cement-merger-with-jsw-cement-541-swap-ratio-signals-growth-scene.jpg"},
    902: {"id": 902, "alt_text": "", "source_url": "https://ipobulletin.com/wp-content/uploads/2026/10/oura-ipo-1200x675.jpg"},
    903: {"id": 903, "alt_text": "Existing alt", "source_url": "https://ipobulletin.com/x.jpg"},
}
HISTORY = {"items": [{"slug": "shiva-cement-merger-with-jsw-cement-541-swap-ratio-signals-growth", "story": "merger",
                      "sector": "infrastructure", "product_hint": "a cement plant with a tall kiln tower",
                      "hint_sector": "cement"}]}


def test_backfill_plans_only_empty_alt(tmp_path, monkeypatch):
    import tools.backfill_alt_text as BF
    items = BF.plan(30, get=_fake_wp(MEDIA), base="https://ipobulletin.com", history=HISTORY)
    assert [i["media_id"] for i in items] == [901, 902]
    assert items[0]["alt"] == ("AI-generated illustration: a cement plant with a tall kiln tower, "
                               "for an article on a cement company merger.")
    assert items[1]["alt"] == "Featured image for an article on an IPO."     # not a recorded AI scene
    assert all("shiva" not in i["alt"].lower() and "oura" not in i["alt"].lower() for i in items)


def test_backfill_dry_run_writes_nothing_and_logs(tmp_path, monkeypatch):
    import tools.backfill_alt_text as BF
    monkeypatch.setattr(BF, "LOG_FILE", tmp_path / "log.jsonl")
    items = [{"post_id": 1, "media_id": 9, "title": "t", "alt": "AI-generated illustration: x"}]
    out = BF.run(execute=False, items=items, update=lambda *a, **k: pytest.fail("dry run must not write"))
    assert out[0]["mode"] == "dry_run" and out[0]["ok"] is None
    assert json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[0])["media_id"] == 9


def test_backfill_execute_updates_alt_only_with_throttle(tmp_path, monkeypatch):
    import tools.backfill_alt_text as BF
    monkeypatch.setattr(BF, "LOG_FILE", tmp_path / "log.jsonl")
    calls, sleeps = [], []
    items = [{"post_id": i, "media_id": 100 + i, "title": "t", "alt": f"alt {i}"} for i in range(3)]
    out = BF.run(execute=True, items=items, update=lambda mid, **kw: calls.append((mid, kw)) or True,
                 sleep=sleeps.append)
    assert calls == [(100, {"alt_text": "alt 0"}), (101, {"alt_text": "alt 1"}), (102, {"alt_text": "alt 2"})]
    assert sleeps == [1.0, 1.0] and all(e["ok"] for e in out)
    assert len((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()) == 3


def test_backfill_cli_is_dry_run_by_default(monkeypatch):
    import tools.backfill_alt_text as BF
    seen = {}
    monkeypatch.setattr(BF, "run", lambda execute, days: seen.update(execute=execute, days=days) or [])
    assert BF.main([]) == 0
    assert seen == {"execute": False, "days": 30}


def test_backfill_report_and_error_exit(tmp_path, monkeypatch):
    import tools.backfill_alt_text as BF
    results = [{"post_id": 3726, "media_id": 901, "alt": "AI-generated illustration: a | b", "ok": None}]
    monkeypatch.setattr(BF, "run", lambda execute, days: results)
    rep = tmp_path / "r.md"
    assert BF.main(["--report", str(rep)]) == 0
    text = rep.read_text(encoding="utf-8")
    assert "DRY RUN" in text and "**1**" in text and "| 3726 | 901 |" in text and "would update" in text
    monkeypatch.setattr(BF, "run", lambda execute, days: (_ for _ in ()).throw(OSError("unreachable")))
    assert BF.main(["--report", str(rep)]) == 1 and "Failed: OSError" in rep.read_text(encoding="utf-8")


def test_exchanges_is_not_named_as_a_sector():
    assert S.describe_image({"story": "ipo_open", "sector": "exchanges"}) == \
        "AI-generated illustration for an article on an IPO."


@pytest.mark.parametrize("sector,expected", [
    ("it_software", "IT software"), ("it_services", "IT services"), ("fmcg", "FMCG"), ("nbfc", "NBFC"),
    ("ev", "EV"), ("sme_lending", "SME lending"), ("psu_banks", "PSU banks"), ("bfsi", "BFSI"),
    ("ai_tech", "AI technology"), ("power_steel", "power and steel"), ("pharma", "pharma"),
])
def test_sector_names_keep_acronym_casing(sector, expected):
    assert S.industry_name(sector) == expected


def test_alt_for_it_software_ipo_keeps_capitals():
    alt = S.describe_image({"story": "ipo_open", "sector": "it_software"})
    assert alt == "AI-generated illustration for an article on an IPO in the IT software sector."
