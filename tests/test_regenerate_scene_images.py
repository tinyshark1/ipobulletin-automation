"""tools/regenerate_scene_images.py: finds posts whose scene shows the wrong industry, replaces only the featured image."""
import json

from tools import regenerate_scene_images as R

BASE = "https://ipobulletin.com"
CSS = "<style>.x{height:auto !important;overflow-x:auto}.container{margin:0 auto}</style>"


def history():
    return {"items": [
        {"slug": "airtel-money-ipo-53-billion-valuation-196-share-price-lse-listing-dynamics",
         "product_hint": "new cars rolling off a bright assembly line",
         "hint_source": "keyword", "hint_sector": "automobile", "scene_id": "product"},
        {"slug": "oura-smart-ring-ipo", "product_hint": "a sleek titanium smart ring", "hint_source": "keyword",
         "hint_sector": "smart_ring", "scene_id": "product"},
        {"slug": "nifty-wrap", "scene_id": "story:market_wrap:1", "hint_source": "none"},
    ]}


POSTS = [
    {"id": 4574, "title": {"rendered": "Airtel Money IPO: £5.3 Billion Valuation, £1.96 Share Price &#038; LSE Listing Dynamics"},
     "content": {"rendered": CSS + "<p>Mobile money arm lists in London.</p>"}, "featured_media": 4573, "link": "u1"},
    {"id": 4560, "title": {"rendered": "Oura IPO: Smart Ring Maker Files for US Listing"},
     "content": {"rendered": "<p>Smart rings.</p>"}, "featured_media": 4559, "link": "u2"},
    {"id": 4550, "title": {"rendered": "Nifty ends higher"}, "content": {"rendered": ""}, "featured_media": 4549, "link": "u3"},
]
# the real file name: the scene engine keeps only slug[:70] ("...lse-listing-dyna-scene.jpg")
MEDIA = {4573: "airtel-money-ipo-53-billion-valuation-196-share-price-lse-listing-dyna-scene.jpg", 4559: "oura-smart-ring-ipo-scene-1024x576.jpg",
         4549: "nifty-wrap-scene.jpg"}


def fake_get(url):
    if "/media/" in url:
        mid = int(url.split("/media/")[1].split("?")[0])
        return {"id": mid, "source_url": f"{BASE}/wp-content/uploads/2026/10/{MEDIA[mid]}"}
    if "include=" in url:
        return [p for p in POSTS if str(p["id"]) in url]
    return POSTS


def test_plan_picks_only_wrong_industry_scenes():
    rows = R.plan(48, [], fake_get, BASE, history())
    assert [r["post_id"] for r in rows] == [4574]
    r = rows[0]
    assert r["old_sector"] == "automobile" and r["new_sector"] == "fintech_payments" and "UPI" in r["new_scene"]
    assert r["title"].startswith("Airtel Money IPO: £5.3 Billion") and "&#038;" not in r["title"]


def test_requested_posts_are_always_redone():
    rows = R.plan(48, [4560], fake_get, BASE, history())
    assert {r["post_id"] for r in rows} == {4574, 4560} and next(r for r in rows if r["post_id"] == 4560)["reason"] == "requested"


def test_regenerate_replaces_only_the_featured_image(tmp_path):
    img = tmp_path / "x.jpg"
    img.write_bytes(b"jpg")
    calls = {}

    def gen(title, category, slug, company_name="", article_text=""):
        calls["gen"] = (title, slug, company_name, article_text)
        return {"path": str(img), "alt": "AI-generated illustration: a phone", "caption": "AI-generated illustration · IPO Bulletin",
                "combo": {"scene_id": "product:fintech_payments", "product_hint": "a phone making a UPI payment"}, "logo": None}

    def upload(path, alt_text="", caption=""):
        calls["upload"] = (path.name, alt_text, caption)
        return {"id": 9001, "url": f"{BASE}/x.jpg"}

    def set_fm(pid, mid):
        calls["set"] = (pid, mid)
        return True
    row = R.plan(48, [], fake_get, BASE, history())[0]
    res = R.regenerate(row, lambda pid: "<p>body</p>", generate=gen, upload=upload, set_fm=set_fm)
    assert res == {"media_id": 9001, "url": f"{BASE}/x.jpg", "scene_id": "product:fintech_payments",
                   "new_scene": "a phone making a UPI payment", "logo": False}
    assert calls["set"] == (4574, 9001) and calls["gen"][1].endswith("-v2") and calls["gen"][2] == "Airtel Money"
    assert calls["upload"][1].startswith("AI-generated illustration")


def test_dry_run_logs_and_reports_without_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "LOG_FILE", tmp_path / "log.jsonl")
    monkeypatch.setattr(R, "plan", lambda hours, ids: R.__dict__["_plan_orig"](hours, ids, fake_get, BASE, history()))
    monkeypatch.setattr(R, "regenerate", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no writes in a dry run")))
    out = tmp_path / "report.md"
    assert R.main(["--report", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "dry run" in text and "| 4574 |" in text and "new cars rolling off" in text and "UPI payment" in text
    log = [json.loads(line) for line in (tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert log[0]["mode"] == "dry-run" and log[0]["post_id"] == 4574


def test_bad_post_ids_rejected():
    assert R.main(["--post-ids", "12;rm"]) == 2


R._plan_orig = R.plan


def test_workflow_is_manual_dry_run_by_default_and_gemini_only():
    wf = (R.ROOT / ".github" / "workflows" / "image-regen.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in wf and "schedule" not in wf and "default: dry-run" in wf
    assert "ubuntu-24.04" in wf and "group: publish" in wf and "POLLINATIONS" not in wf


def test_unconfident_posts_keep_a_non_car_scene():
    hist = history()
    hist["items"].append({"slug": "srit-india-ipo-allotment", "product_hint": "computer servers", "hint_source": "llm",
                          "hint_sector": "data_centre", "scene_id": "product"})
    POSTS.append({"id": 4595, "title": {"rendered": "SRIT India IPO Allotment: 37% GMP Signals Robust Listing Prospects"},
                  "content": {"rendered": "<p>Allotment out.</p>"}, "featured_media": 4594, "link": "u4"})
    MEDIA[4594] = "srit-india-ipo-allotment-scene.jpg"
    try:
        assert 4595 not in [r["post_id"] for r in R.plan(48, [], fake_get, BASE, hist)]
        assert 4595 in [r["post_id"] for r in R.plan(48, [4595], fake_get, BASE, hist)]   # unless requested
    finally:
        POSTS.pop()


def test_requested_posts_are_fetched_with_drafts():
    seen = []

    def get(url):
        seen.append(url)
        return []
    R.recent_posts(48, get, BASE, [4507])
    assert "status=publish%2Cdraft" in seen[0] and "include=4507" in seen[0]
    assert "status=publish&_fields" in seen[1]                           # the 48 h scan stays published-only


def test_generic_scene_backfill_lists_company_stories_only():
    """Owner rule (9 Oct): #4991 Blue Origin got a neutral smartphone IPO screen; it is listed for regeneration."""
    hist = history()
    hist["items"].append({"slug": "blue-origin-ipo-what-bezos-s-signal-means-for-space-sector-investors",
                          "scene_id": "story:neutral:5", "hint_source": "none", "product_hint": None})
    posts = POSTS + [{"id": 4991, "title": {"rendered": "Blue Origin IPO: What Bezos&#8217;s Signal Means for Space Sector Investors"},
                      "content": {"rendered": "<p>Rockets.</p>"}, "featured_media": 4990, "link": "u4"}]
    media = {**MEDIA, 4990: "blue-origin-ipo-what-bezos-s-signal-means-for-space-sector-investors-scene.jpg"}

    def get(url):
        if "/media/" in url:
            mid = int(url.split("/media/")[1].split("?")[0])
            return {"id": mid, "source_url": f"{BASE}/wp-content/uploads/2026/10/{media[mid]}"}
        return posts
    rows = R.plan(336, [], get, BASE, hist, generic=True)
    assert [r["post_id"] for r in rows] == [4991]                       # not the Nifty wrap, not product scenes
    assert rows[0]["old_scene"] == "story:neutral:5" and rows[0]["reason"] == "generic scene for a company story"
    wf = (R.ROOT / ".github" / "workflows" / "image-regen.yml").read_text(encoding="utf-8")
    assert "generic-scenes" in wf and "--generic-scenes" in wf
