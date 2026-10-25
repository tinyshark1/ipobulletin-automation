import csv, json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import research.entity_terms as ET
import publisher.hub_terms as HT
import tools.backfill_entity_terms as BF
import tools.build_entity_map as BM

NSE_CSV = """SYMBOL,NAME OF COMPANY, SERIES, DATE OF LISTING, PAID UP VALUE, MARKET LOT, ISIN NUMBER, FACE VALUE
LT,Larsen & Toubro Limited,EQ,23-JUN-2004,2,1,INE018A01030,2
ADANIPOWER,Adani Power Limited,EQ,20-AUG-2009,10,1,INE814H01011,10
HEROMOTORS,Hero Motors Limited,EQ,01-OCT-2026,10,1,INE012G01022,10
TINYSME,Tiny Widgets Limited,SM,01-SEP-2026,10,1,INE0ABC01015,10
"""
BSE_CSV = """Security Code,Security Id,Security Name,Status,Group,Face Value,ISIN No
500510,LT,LARSEN & TOUBRO LTD.,Active,A,2,INE018A01030
"""
IPO_FEED = {"ipos": [
    {"companyName": "Hero Motors Limited", "symbol": "HEROMOTORS", "series": "EQ", "bseScripCode": None,
     "raw": {"nse": {"detail": {"x": "ISIN INE012G01022"}}}},
    {"companyName": "Delta Foods Limited", "symbol": "DELTAFOODS", "series": "SME", "bseScripCode": None, "raw": {}},
]}


@pytest.fixture
def emap(tmp_path):
    (tmp_path / "nse.csv").write_text(NSE_CSV)
    (tmp_path / "bse.csv").write_text(BSE_CSV)
    (tmp_path / "feed.json").write_text(json.dumps(IPO_FEED))
    data = BM.build(str(tmp_path / "nse.csv"), str(tmp_path / "bse.csv"), str(tmp_path / "feed.json"))
    path = tmp_path / "entity_map.json"
    path.write_text(json.dumps(data))
    ET.load_map.cache_clear()
    yield ET.load_map(str(path))
    ET.load_map.cache_clear()


# ------------------------------------------------------------------ entity map
def test_map_keyed_by_isin_and_merged(tmp_path, emap):
    data = json.loads((tmp_path / "entity_map.json").read_text(encoding="utf-8"))
    lt = data["stocks"]["INE018A01030"]
    assert lt["nse_symbol"] == "LT" and lt["bse_code"] == "500510" and lt["board"] == "mainboard"
    assert data["stocks"]["INE0ABC01015"]["board"] == "sme"                      # SM series
    assert data["stocks"]["INE012G01022"].get("ipo") is True                     # merged with IPO feed
    assert "SYM:DELTAFOODS" in data["stocks"]                                     # no ISIN yet
    assert {i["slug"] for i in data["indices"]} >= {"nifty-50", "sensex", "bank-nifty"}


def test_map_cli_keeps_existing_map_when_nothing_loads(tmp_path):
    out = tmp_path / "m.json"
    out.write_text("{}")
    assert BM.main(["--ipo-feed", str(tmp_path / "missing.json"), "--out", str(out)]) == 1
    assert out.read_text(encoding="utf-8") == "{}"


# ------------------------------------------------------------------ resolver
def test_ipo_headline_with_known_company(emap):
    r = ET.resolve_terms("Hero Motors IPO: Price Band, GMP and Key Dates", company="Hero Motors", emap=emap)
    assert r["ipo"]["slug"] == "hero-motors-ipo" and r["ipo"]["isin"] == "INE012G01022"
    assert r["ipo"]["board"] == "mainboard" and r["ipo"]["confidence"] >= 0.9
    assert r["stock"] is None                     # not listed yet in an IPO-only headline


def test_listing_headline_links_ipo_and_stock(emap):
    r = ET.resolve_terms("Hero Motors shares list at 10% premium on NSE", company="Hero Motors", emap=emap)
    assert r["ipo"]["slug"] == "hero-motors-ipo" and r["stock"]["slug"] == "heromotors"
    assert r["ipo"]["linked_stock_term"] == "heromotors"


def test_listed_stock_only(emap):
    r = ET.resolve_terms("Why Larsen & Toubro Shares Are Surging", company="Larsen & Toubro", emap=emap)
    assert r["ipo"] is None and r["stock"]["slug"] == "lt" and r["stock"]["isin"] == "INE018A01030"


def test_unknown_company_ipo_headline_creates_ipo_term_only(emap):
    r = ET.resolve_terms("Oura IPO: $2.2B Listing Plans and Valuation", company="Oura", emap=emap)
    assert r["ipo"]["slug"] == "oura-ipo" and r["stock"] is None and r["review"] is None


def test_unknown_company_non_ipo_goes_to_review(emap):
    r = ET.resolve_terms("Acme Widgets wins large export order", company="Acme Widgets", emap=emap)
    assert r["ipo"] is None and r["stock"] is None and "not in entity map" in r["review"]


@pytest.mark.parametrize("title,company", [
    ("OpenAI Funding Round: $1T Valuation Target and IPO Talk", "OpenAI Funding Round"),
    ("China Robot IPOs Face Strict Scrutiny", "China Robot IPOs"),
    ("Anand Seamless, Himalaya Nutravedics IPOs open today", "Anand Seamless, Himalaya Nutravedics"),
    ("September IPO rush: 12 issues", "September"),
])
def test_phrases_never_become_ipo_hubs(emap, title, company):
    r = ET.resolve_terms(title, company=company, emap=emap)
    assert r["ipo"] is None and r["review"]


def test_question_prefix_and_symbol_matching(emap):
    assert ET.resolve_terms("Can Hero Motors IPO deliver listing gains?", company="Can Hero Motors", emap=emap)["ipo"]["slug"] == "hero-motors-ipo"
    assert ET.resolve_terms("IPO HEROMOTORS: allotment status", company="IPO HEROMOTORS", emap=emap)["ipo"]["isin"] == "INE012G01022"


def test_indices_bank_nifty_is_not_nifty_50(emap):
    r = ET.resolve_terms("Bank Nifty slips while Sensex holds", company="", emap=emap)
    assert [i["slug"] for i in r["indices"]] == ["bank-nifty", "sensex"]
    r = ET.resolve_terms("Nifty 50 and Bank Nifty end higher", company="", emap=emap)
    assert sorted(i["slug"] for i in r["indices"]) == ["bank-nifty", "nifty-50"]


@pytest.mark.parametrize("name,slug", [
    ("German Green Steel and Power", "german-green-steel-power"), ("German Green Steel & Power", "german-green-steel-power"),
    ("S.K. Offset", "sk-offset"), ("S K Offset", "sk-offset"), ("Liqvd Digital India", "liqvd-digital"),
    ("National Stock Exchange of India", "national-stock-exchange-of-india"), ("A-One Steels India", "a-one-steels"),
])
def test_hub_slug_variants_share_one_hub(name, slug):
    assert ET.hub_slug(name) == slug


# ------------------------------------------------------------------ WordPress assignment (mocked)
class FakeWP:
    def __init__(self, existing=None, plugin=True):
        self.calls, self.terms, self.next_id = [], dict(existing or {}), 100
        self.plugin = plugin
        self.post_terms = {"ipos": [7], "stocks": [], "indices": []}

    def __call__(self, method, url, body=None, auth=True):
        self.calls.append((method, url, body))
        if "/ipob/v1/lookup" in url:
            if not self.plugin:
                return {"status": 404, "data": {"code": "rest_no_route"}}
            for key, tid in self.terms.items():
                if key in url:
                    return {"status": 200, "data": {"found": True, "id": tid}}
            return {"status": 200, "data": {"found": False}}
        if method == "POST" and "/wp/v2/posts/" not in url:
            self.next_id += 1
            self.terms[body["slug"]] = self.next_id
            return {"status": 201, "data": {"id": self.next_id}}
        if method == "GET" and "/wp/v2/posts/" in url:
            return {"status": 200, "data": self.post_terms}
        if method == "POST" and "/wp/v2/posts/" in url:
            return {"status": 200, "data": {}}
        return {"status": 500, "data": None}


@pytest.fixture(autouse=True)
def reset_plugin_flag():
    HT._plugin_missing = False
    yield
    HT._plugin_missing = False


def test_assign_reuses_existing_by_isin_and_creates_missing(emap):
    resolved = ET.resolve_terms("Hero Motors shares list at 10% premium", company="Hero Motors", emap=emap)
    wp = FakeWP(existing={"isin=INE012G01022": 55})           # an IPO term already exists for this ISIN
    out = HT.assign_terms(3726, resolved, http=wp, base="https://example.test")
    creates = [c for c in wp.calls if c[0] == "POST" and "/wp/v2/" in c[1] and "/posts/" not in c[1]]
    assert out["ipos"] == [55]                                  # found by ISIN, not duplicated
    assert len(creates) == 0 or all(c[2]["slug"] != "hero-motors-ipo" for c in creates)
    final = [c for c in wp.calls if c[0] == "POST" and "/wp/v2/posts/3726" in c[1]][0][2]
    assert final["ipos"] == [7, 55]                             # merged with the post's existing term


def test_new_term_carries_meta(emap):
    resolved = ET.resolve_terms("Hero Motors IPO: GMP today", company="Hero Motors", emap=emap)
    wp = FakeWP()
    HT.assign_terms(1, resolved, http=wp, base="https://example.test")
    create = [c for c in wp.calls if c[0] == "POST" and c[1].endswith("/wp/v2/ipos")][0][2]
    assert create == {"name": "Hero Motors IPO", "slug": "hero-motors-ipo",
                      "meta": {"isin": "INE012G01022", "nse_symbol": "HEROMOTORS", "board": "mainboard"}}


def test_plugin_missing_is_skipped_quietly(emap):
    resolved = ET.resolve_terms("Hero Motors IPO: GMP today", company="Hero Motors", emap=emap)
    wp = FakeWP(plugin=False)
    assert HT.assign_terms(1, resolved, http=wp, base="https://example.test") == {}
    assert not any(c[0] == "POST" for c in wp.calls)


def test_review_log(tmp_path):
    HT.log_review(9, "Acme wins order", "company 'Acme' not in entity map", path=tmp_path / "r.jsonl")
    e = json.loads((tmp_path / "r.jsonl").read_text(encoding="utf-8"))
    assert e["post_id"] == 9 and "not in entity map" in e["reason"]


# ------------------------------------------------------------------ backfill
POSTS = [
    {"id": 1, "title": "Hero Motors IPO: Price Band ₹100-105, Issue Size & Valuation Analysis", "date": "2026-09-20T09:00:00"},
    {"id": 2, "title": "Hero Motors IPO: Price Band ₹100–105, Issue Size and Valuation Analysis", "date": "2026-09-21T09:00:00"},
    {"id": 3, "title": "Hero Motors IPO GMP today", "date": "2026-09-22T09:00:00"},
    {"id": 4, "title": "Hero Motors IPO GMP rises", "date": "2026-09-23T09:00:00"},
    {"id": 5, "title": "Acme Widgets wins large export order", "date": "2026-09-23T10:00:00"},
    {"id": 6, "title": "Sensex ends higher", "date": "2026-09-23T16:00:00"},
]


def _resolver(emap):
    from research.verifier import extract_entity_name
    return lambda t: ET.resolve_terms(t, emap=emap, company=extract_entity_name(t))


def test_backfill_plan_report_and_clusters(tmp_path, emap):
    rows = BF.plan(POSTS, resolve=_resolver(emap))
    clusters = BF.duplicate_clusters(rows)
    BF.write_reports(rows, clusters, tmp_path / "r.csv", tmp_path / "c.csv")
    rep = list(csv.DictReader((tmp_path / "r.csv").open()))
    assert [r["ipo"] for r in rep[:4]] == ["hero-motors-ipo"] * 4
    assert rep[4]["review"] and rep[5]["indices"] == "sensex"
    assert len(clusters) == 1 and clusters[0]["post_ids"] == "1;2"     # GMP posts on different days are not dups
    s = BF.summary(rows, clusters)
    assert s["posts_tagged"] == 5 and s["ipo_hubs"] == 1 and s["duplicate_clusters"] == 1 and s["posts_for_review"] == 1


def test_backfill_execute_throttles_and_resumes(tmp_path, emap):
    rows = BF.plan(POSTS, resolve=_resolver(emap))
    log, calls, sleeps = tmp_path / "log.jsonl", [], []
    BF.execute(rows, assign=lambda pid, r: calls.append(pid) or {"ipos": [1]}, sleep=sleeps.append, log=log)
    assert calls == [1, 2, 3, 4, 6] and sleeps == [1.0] * 4
    calls.clear()
    BF.execute(rows, assign=lambda pid, r: calls.append(pid) or {"ipos": [1]}, sleep=sleeps.append, log=log)
    assert calls == []                                                  # resume: everything already done


def test_backfill_execute_only_selected_posts(tmp_path, emap):
    rows = BF.plan(POSTS, resolve=_resolver(emap))
    calls = []
    BF.execute(rows, assign=lambda pid, r: calls.append(pid) or {"ipos": [1]}, sleep=lambda s: None,
               log=tmp_path / "log.jsonl", only={3, 99})
    assert calls == [3]                                                  # retry one post, ignore unknown ids


def test_backfill_db_source_and_cli_defaults(tmp_path, monkeypatch):
    db = tmp_path / "p.db"
    con = sqlite3.connect(str(db))
    con.execute("create table published_articles (wp_post_id int, title text, published_at text)")
    con.execute("insert into published_articles values (3726, 'Shiva Cement IPO opens', '2026-09-30 10:00:00')")
    con.commit()
    assert BF.posts_from_db(db) == [{"id": 3726, "title": "Shiva Cement IPO opens", "date": "2026-09-30 10:00:00"}]
    assert BF.main(["--source", "db", "--execute"]) == 2                 # execute only against WordPress


# ------------------------------------------------------------------ Item 21: Guide & Quota Hub Suppression
def test_guide_and_quota_headlines_never_create_ipo_hubs(emap):
    # Educational guides, rules, and quotas must never create an ipob_ipo hub term
    r1 = ET.resolve_terms("Employee Reservation Quota in IPOs: Rules, Eligibility & Benefits",
                          company="Employee Reservation Quota", emap=emap)
    assert r1["ipo"] is None

    r2 = ET.resolve_terms("IPO Allotment Process Explained: Step-by-Step Guide",
                          company="IPO Allotment Process", emap=emap)
    assert r2["ipo"] is None

    # Category guard explicitly suppresses ipob_ipo hub generation
    r3 = ET.resolve_terms("Hero Motors IPO Guide: Everything You Need to Know",
                          company="Hero Motors", emap=emap, category="ipo-guides")
    assert r3["ipo"] is None


def test_guide_titles_never_extract_companies_and_get_clean_story_tag():
    from research.verifier import extract_entity_name
    from media.product_hint import is_company
    from media.scene_image_engine import classify_story, story_tag

    # 1. Guide titles must not extract fake company names
    assert extract_entity_name("Shareholder Quota in IPOs: How Parent-Company Investors Get a Separate Pool") == ""
    assert extract_entity_name("Offer for Sale vs Fresh Issue: Where Your IPO Money Actually Goes") == ""
    assert extract_entity_name("Employee Quota in IPOs: Discounts, Limits and Eligibility") == ""

    # 2. Guide topics must not be considered companies
    assert is_company("Shareholder Quota") is False
    assert is_company("Offer for Sale") is False
    assert is_company("Anchor Investors") is False

    # 3. Guide stories classify as 'guide' and produce neutral topic branding, never company names
    story = classify_story("Shareholder Quota in IPOs: How Parent-Company Investors Get a Separate Pool", "IPO Guides")
    assert story == "guide"
    tag = story_tag("", "Shareholder Quota in IPOs: How Parent-Company Investors Get a Separate Pool", "guide", "NEUTRAL")
    assert tag == "INVESTOR EDUCATION · GUIDE"
    # Even if an entity was passed, guide story type forces neutral educational topic branding
    tag_with_company = story_tag("Zetwerk", "Shareholder Quota in IPOs", "guide", "NEUTRAL")
    assert tag_with_company == "INVESTOR EDUCATION · GUIDE"


