"""Work order A: listed-company register, IPO / listing-day gate, date grounding, fallback, daily audit."""
import datetime as _dt
import json

import pytest

from content import date_grounding as DG
from quality import publish_rules as R
from research import fallback_topics as F
from research import listed_register as L
from tools import audit_listed_posts as A

TODAY = _dt.date(2026, 10, 8)


def co(name, symbol, exchange, listed, board="main", first_seen=None):
    return {"name": name, "symbol": symbol, "exchange": exchange, "board": board, "listed": listed,
            "source": f"{exchange.lower()}_{board}", "first_seen": first_seen}


REG = {"updated": "2026-10-08", "sources": {}, "companies": [
    co("Ather Energy Limited", "ATHERENERG", "NSE", "2025-05-06"),
    co("Swiggy Limited", "SWIGGY", "NSE", "2024-11-13"),
    co("NTPC Green Energy Limited", "NTPCGREEN", "NSE", "2024-11-27"),
    co("HDB Financial Services Limited", "HDBFS", "NSE", "2025-07-02"),
    co("Hexaware Technologies Limited", "HEXT", "NSE", "2025-02-19"),
    co("National Securities Depository Limited", "NSDL", "BSE", None),          # BSE only, no date in BSE list
    co("Bajaj Housing Finance Limited", "BAJAJHFL", "NSE", "2024-09-16"),
    co("Premier Energies Limited", "PREMIERENE", "NSE", "2024-09-03"),
    co("Fresh Listing Industries Limited", "FRESHLIST", "NSE", "2026-10-06"),
    co("Tata Steel Limited", "TATASTEEL", "NSE", "1998-08-17"),
    co("Tata Motors Limited", "TATAMOTORS", "NSE", "1998-07-22"),
    # 8 Oct audit false positives: a short or generic register name must not cover a different company
    co("Acme Solar Holdings Limited", "ACMESOLAR", "NSE", "2024-11-13"),
    co("INOX India Limited", "INOXINDIA", "NSE", "2023-12-21"),
    co("Anmol India Limited", "ANMOL", "NSE", "2021-06-04"),
    co("Bank of India", "BANKINDIA", "NSE", "1997-04-30"),
    co("SRIT India Limited", "SRIT", "NSE", "2026-10-06"),
    co("Green Asia Impex Limited", "GREENASIA", "NSE", None, board="sme"),     # SME list: no listing date
    co("Akums Drugs and Pharmaceuticals Limited", "AKUMS", "NSE", "2024-08-06"),
    co("R K Swamy Limited", "RKSWAMY", "NSE", "2024-03-12"),
]}


def gate(title, entity="", category="", today=TODAY):
    return R.check_not_already_listed(title, "", entity, category, today=today, reg=REG)


@pytest.mark.parametrize("title,entity,category", [
    ("Ather Energy IPO: Decoding Valuation & Price Band", "Ather Energy", "IPO News & Analysis"),
    ("Swiggy IPO Opens: Price Band, GMP & Key Dates", "Swiggy", "IPO News & Analysis"),
    ("NTPC Green Energy files DRHP with SEBI", "NTPC Green Energy", "Market Analysis"),
    ("HDB Financial Services IPO: ₹12,500 Cr Mega Issue", "HDB Financial Services", "IPO News & Analysis"),
    ("Hexaware Technologies IPO: Carlyle Re-Listing", "Hexaware", "IPO News & Analysis"),
    ("NSDL IPO: 3.5 Crore Demat Accounts & Valuation", "NSDL", "IPO News & Analysis"),
    ("Premier Energies IPO: Upcoming Solar Issue", "Premier Energies", "IPO News & Analysis"),
])
def test_listed_companies_never_published_as_upcoming_ipo(title, entity, category):
    ok, why = gate(title, entity, category)
    assert not ok and "already listed" in why


def test_listing_day_story_only_in_the_7_days_after_listing():
    ok, why = gate("Bajaj Housing Finance Debuts at 114% Listing Gain", "Bajaj Housing Finance", "Listing Day Reviews")
    assert not ok and "listing-day stories only run in the 7 days" in why and "16 Sep 2024" in why
    assert gate("Fresh Listing Industries Debuts at 12% Premium", "Fresh Listing Industries", "Listing Day Reviews")[0]
    assert gate("Fresh Listing Industries IPO allotment and listing", "Fresh Listing Industries", "IPO News & Analysis")[0]
    later = TODAY + _dt.timedelta(days=10)
    assert not gate("Fresh Listing Industries Debuts at 12% Premium", "Fresh Listing Industries", today=later)[0]


def test_new_ipos_and_non_ipo_stories_pass():
    assert gate("Sarva Foam Industries IPO Opens: Price Band ₹110", "Sarva Foam Industries", "IPO News & Analysis") == (True, "")
    assert gate("Ather Energy Q2 results: EV volumes rise", "Ather Energy", "Market Analysis") == (True, "")
    assert gate("Ather Energy Post-Listing Audit: EV Market Share", "Ather Energy", "Listing Day Reviews") == (True, "")


def test_matching_names_symbols_and_no_false_hits():
    assert L.lookup("Ather", REG)["symbol"] == "ATHERENERG"                  # single word naming one company
    assert L.lookup("HDB Financial", REG)["symbol"] == "HDBFS"                # prefix with 2+ words
    assert L.lookup("NSDL", REG)["exchange"] == "BSE"                         # symbol
    assert L.lookup("Tata", REG) is None                                      # ambiguous: several Tata companies
    assert L.lookup("Hexaware Technologies Ltd.", REG)["symbol"] == "HEXT"
    assert L.lookup("HDB Financials Service", REG)["symbol"] == "HDBFS"       # fuzzy (rapidfuzz)
    assert L.lookup("Sarva Foam Industries", REG) is None


def test_hand_typed_list_is_only_an_extra_net():
    assert not R.check_not_already_listed("Zomato IPO: price band", "", "Zomato", "IPO News & Analysis",
                                          today=TODAY, reg={"companies": []})[0]


# ---- register download / cache ------------------------------------------------------------------------------
NSE_CSV = (b"SYMBOL,NAME OF COMPANY, SERIES, DATE OF LISTING, PAID UP VALUE\n"
           + b"".join(f"SYM{i},Company {i} Limited,EQ,0{1 + i % 9}-MAY-2025,10\n".encode() for i in range(12))
           + b"ATHERENERG,Ather Energy Limited,EQ,06-MAY-2025,1\n")
SME_CSV = (b"SYMBOL,NAME_OF_COMPANY,SERIES,DATE_OF_LISTING\n"
           + b"".join(f"SME{i},Small Co {i} Limited,SM,10-01-2025\n".encode() for i in range(11)))
BSE_JSON = json.dumps([{"SCRIP_CD": str(500000 + i), "Issuer_Name": f"Bse Co {i} Ltd", "scrip_id": f"BSE{i}",
                        "Status": "Active"} for i in range(11)]).encode()


def fake_get(fail=()):
    def get(url):
        for f in fail:
            if f in url:
                raise OSError("down")
        if "SME_EQUITY_L" in url:
            return SME_CSV
        if "EQUITY_L" in url:
            return NSE_CSV
        return BSE_JSON
    return get


def test_refresh_parses_sources_and_keeps_last_good_copy(tmp_path):
    path = tmp_path / "reg.json"
    reg = L.refresh(path, fake_get(), _dt.date(2026, 10, 7))
    assert all(s["ok"] for s in reg["sources"].values())
    ather = L.lookup("Ather Energy", L.load(path))
    assert ather["date"] == "2025-05-06" and ather["exact_date"]
    reg2 = L.refresh(path, fake_get(fail=("nsearchives",)), _dt.date(2026, 10, 11))
    assert not reg2["sources"]["nse_main"]["ok"] and L.lookup("Ather Energy", reg2)       # kept
    assert L.stale_days(reg2, _dt.date(2026, 10, 11)) == 4                                # alert after 3 days
    assert json.loads(path.read_text(encoding="utf-8"))["companies"]                                      # valid JSON on disk


def test_new_bse_scrip_gets_first_seen_as_listing_date(tmp_path):
    path = tmp_path / "reg.json"
    L.refresh(path, fake_get(), _dt.date(2026, 10, 7))
    more = json.dumps(json.loads(BSE_JSON) + [{"SCRIP_CD": "544999", "Issuer_Name": "Brand New Ltd",
                                               "scrip_id": "BRANDNEW", "Status": "Active"}]).encode()
    get = lambda url: more if "bseindia" in url else fake_get()(url)                      # noqa: E731
    reg = L.refresh(path, get, _dt.date(2026, 10, 8))
    assert L.lookup("Brand New", reg)["date"] == "2026-10-08"
    assert L.lookup("Bse Co 3", reg)["date"] is None                                      # existed before


# ---- date grounding ---------------------------------------------------------------------------------------------
ARTICLE = ("<p>Mumbai, October 7, 2026. The issue opens on October 8 and closes on 10 Oct.</p>"
           "<table><tr><td>Listing date</td><td>2026-10-15</td></tr><tr><td>Refund</td><td>14-Oct-2026</td></tr></table>")


def test_every_ipo_date_must_be_in_the_dossier_or_feed():
    assert DG.ungrounded(ARTICLE, ["Issue opens Oct 8, closes October 10"], ["2026-10-15"]) == ["14 Oct"]
    assert DG.ungrounded(ARTICLE, ["opens 8 October, closes 10/10/2026, refunds on 14 October"], ["2026-10-15"]) == []
    ok, why = R.check_dates_grounded("Acme IPO opens", ARTICLE, "IPO News & Analysis",
                                     {"title": "Acme IPO", "summary": "opens Oct 8"}, {}, "Acme", links={})
    assert not ok and "10 Oct" in why and "held as draft" in why
    assert R.check_dates_grounded("Nifty ends higher", ARTICLE, "Market Analysis", {}, {}, "", links={}) == (True, "")


# ---- fallback --------------------------------------------------------------------------------------------------
def test_fallback_never_returns_ipo_or_drhp_items(monkeypatch):
    monkeypatch.setattr(F, "is_duplicate", lambda *a, **k: False)
    monkeypatch.setattr(F, "covered_recently", lambda *a, **k: False)   # no live-site lookup in tests
    got = F.get_fallback_topics(10)
    assert got and all("ipo news" not in t["category"].lower() for t in got)
    assert not any(w in t["title"].lower() for t in got for w in ("hdb financial", "hexaware", "nsdl", "ather"))
    assert F.fallback_allowed({"category": "Market Analysis", "title": "Banks", "source_date": "2026-10-08T06:00:00"},
                              _dt.datetime(2026, 10, 8, 12))
    assert not F.fallback_allowed({"category": "Market Analysis", "title": "Banks"}, _dt.datetime(2026, 10, 8))


# ---- daily audit ---------------------------------------------------------------------------------------------------
def post(i, title, date, cat="IPO News & Analysis"):
    return {"id": i, "title": {"rendered": title}, "date": date + "T10:00:00", "link": f"https://x/p{i}/",
            "category_names": [cat]}


def test_audit_drafts_only_mismatches_judged_at_their_own_publish_date():
    posts = [
        post(1, "Ather Energy IPO opens: price band", "2026-10-05"),                         # listed 2025: wrong
        post(2, "Bajaj Housing Finance Debuts at 114% Premium", "2026-10-06", "Listing Day Reviews"),
        post(3, "Fresh Listing Industries IPO allotment status", "2026-10-02"),               # before listing: fine
        post(4, "Sarva Foam Industries IPO opens", "2026-10-03"),                             # not listed
        post(5, "Nifty ends higher", "2026-10-03", "Market Analysis"),
    ]
    assert [m["id"] for m in A.mismatches(posts, REG)] == [1, 2]


def test_audit_run_moves_to_draft_and_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "LOG", tmp_path / "audit.jsonl")
    monkeypatch.setattr(A.L, "load", lambda path=None: REG)
    monkeypatch.setattr(A, "notify", lambda *a, **k: None)
    pages = {"wp/v2/categories?per_page=100&_fields=id,name": [{"id": 7, "name": "IPO News & Analysis"}]}

    def get(path):
        if path in pages:
            return pages[path]
        return [{"id": 1, "title": {"rendered": "Ather Energy IPO opens"}, "date": "2026-10-05T10:00:00",
                 "link": "u", "categories": [7]}] if "page=1" in path else []
    drafted = []
    retire = lambda items: [i["id"] for i in items if drafted.append(i["id"]) is None]   # noqa: E731
    assert A.main(["--skip-refresh", "--max-age-days", "100000"], get=get, draft=retire) == 0
    assert drafted == [1]
    row = json.loads((tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["drafted"] == [1] and not row["dry_run"]
    drafted.clear()
    A.main(["--skip-refresh", "--dry-run"], get=get, draft=retire)
    assert drafted == []
    A.main(["--skip-refresh", "--max-age-days", "0"], get=get, draft=retire)     # older than the window: report only
    assert drafted == []


def test_market_news_with_opens_is_not_an_ipo_claim():
    assert gate("Tata Steel opens 2% higher on metal rally", "Tata Steel", "Market Analysis") == (True, "")
    assert not gate("Tata Steel opens for subscription: rights issue price band", "Tata Steel", "Market Analysis")[0]


@pytest.mark.parametrize("title,day", [
    ("Acme India IPO Allotment: How to Check Status & Listing Day Outlook", "2026-10-07"),   # not Acme Solar
    ("Inox Air Products IPO: 7.71 Cr Share OFS & Key Business Drivers", "2026-10-02"),       # not INOX India
    ("Inox Clean Energy IPO: ₹10,000 Cr Filing, Valuation Analysis", "2026-09-30"),
    ("Anmol Industries IPO: Valuation Analysis & $188M Draft Filing Details", "2026-09-30"),  # not Anmol India
    ("Bank of Baroda Report: Large IPO Pipeline to Boost Corporate Capex", "2026-09-18"),    # not Bank of India
    ("SRIT India IPO Allotment: 36% Listing Gain Expected, What's Next?", "2026-10-01"),     # before its listing
    ("Green Asia Impex IPO: Price Band ₹85–₹90, Issue Size", "2026-09-24"),                  # SME, listing date unknown
    ("R.K.Fashion IPO: Price Band, GMP Trends & Allotment Outlook", "2026-10-01"),          # not R K Swamy
])
def test_audit_false_positives_from_8_oct_stay_live(title, day):
    assert A.mismatches([post(1, title, day)], REG) == []


def test_lookup_needs_more_than_a_shared_first_word():
    assert L.lookup("Acme India", REG) is None and L.lookup("Inox Air Products", REG) is None
    assert L.lookup("Anmol Industries", REG) is None and L.lookup("Bank of Baroda", REG) is None
    assert L.lookup("INOX India", REG)["symbol"] == "INOXINDIA" and L.lookup("Bank of India", REG)["symbol"] == "BANKINDIA"


def test_audit_still_flags_confirmed_listed_posts_from_8_oct():
    posts = [post(892, "HDB Financial Services IPO: Valuation Analysis, Sector Peer Benchmarks", "2026-09-18"),
             post(896, "Hexaware Technologies IPO: Valuation Analysis, Sector Peer Benchmarks", "2026-09-18"),
             post(1011, "National Securities Depository Limited IPO: Valuation, Peer Benchmarks", "2026-09-19"),
             post(4810, "Bajaj Housing Finance Debuts at 114% Premium: Listing Day Lessons", "2026-10-06"),
             post(833, "Premier Energies Debuts at 120% Premium: Listing Analysis & Growth Outlook", "2026-09-18")]
    assert [m["id"] for m in A.mismatches(posts, REG)] == [892, 896, 1011, 4810, 833]


def test_publish_gate_still_blocks_unknown_date_listed_company_today():
    assert not gate("Green Asia Impex IPO opens: price band", "Green Asia Impex", "IPO News & Analysis")[0]


def test_retire_tool_dry_run_lists_targets_and_execute_sends_symbols(tmp_path, monkeypatch):
    from tools import retire_posts as RP
    monkeypatch.setattr(RP, "LOG", tmp_path / "retire.jsonl")
    monkeypatch.setattr(RP.L, "load", lambda path=None: REG)
    calls = []

    def wp(path, body=None):
        if path.startswith("wp/v2/categories"):
            return [{"id": 7, "name": "IPO News & Analysis"}]
        if path.startswith("wp/v2/posts/892"):
            return {"id": 892, "status": "publish", "date": "2026-09-18T10:00:00", "categories": [7],
                    "title": {"raw": "HDB Financial Services IPO: Valuation Analysis"}}
        if path.startswith("wp/v2/posts/750"):
            return {"id": 750, "status": "draft", "date": "2026-09-18T10:00:00", "categories": [7],
                    "title": {"raw": "Some Draft Already IPO"}}
        if path == "ipob/v1/post-retirements":
            calls.append(body)
            return {"items": [{"id": i["id"], "path": f"/p{i['id']}/", "to": "/stock/hdbfs/" if i["symbol"] else "/ipo/"}
                              for i in body["items"]]}
        raise AssertionError(path)
    assert RP.main(["--ids", "892, 750", "--report", str(tmp_path / "r.md")], wp=wp) == 0
    assert calls[0] == {"items": [{"id": 892, "symbol": "HDBFS"}, {"id": 750, "symbol": ""}], "dry_run": True}
    rep = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert "flags it" in rep and "/stock/hdbfs/" in rep and "/ipo/" in rep
    RP.main(["--ids", "892", "--execute"], wp=wp)
    assert calls[-1]["dry_run"] is False


def test_headline_subject_with_extra_words_still_matches():
    assert L.lookup("Akums Drugs CDMO Scale", REG)["symbol"] == "AKUMS"
    assert L.lookup("Bank Baroda Report", REG) is None          # no register company starts with "bank baroda"


def _src(ok, fetched, rows=100):
    return {"ok": ok, "fetched": fetched, "rows": rows}


def test_staleness_is_per_source_and_bse_alone_is_reported_not_alerted():
    today = _dt.date(2026, 10, 8)
    only_bse = {"sources": {"nse_main": _src(True, "2026-10-08"), "nse_sme": _src(True, "2026-10-08"),
                            "bse_equity": _src(False, None, 0), "bse_sme": _src(False, "2026-10-01")}}
    st = L.staleness(only_bse, today)
    assert not st["alert"] and "Only the BSE lists" in st["message"]
    assert "bse_equity never downloaded" in st["message"] and "bse_sme 7 day(s) old" in st["message"]
    nse_old = {"sources": {**only_bse["sources"], "nse_sme": _src(False, "2026-10-01")}}
    st = L.staleness(nse_old, today)
    assert st["alert"] and "nse_sme 7 day(s) old" in st["message"]
    fresh = {"sources": {k: _src(True, "2026-10-08") for k in ("nse_main", "nse_sme", "bse_equity", "bse_sme")}}
    assert L.staleness(fresh, today) == {"alert": False, "ages": {k: 0 for k in fresh["sources"]}, "message": "All sources current."}


def test_bse_retries_then_csv_route_then_keeps_last_good_copy(tmp_path):
    path = tmp_path / "reg.json"
    nse = ("Symbol,NAME OF COMPANY,DATE OF LISTING\n" + "".join(f"S{i},Nse Co {i} Limited,01-JAN-2020\n" for i in range(12))).encode()
    bse_csv = ("Security Code,Issuer Name,Security Id,Status\n"
               + "".join(f"5{i:05d},Bse Only Co {i} Limited,BSEO{i},Active\n" for i in range(12))
               + "543000,National Securities Depository Limited,NSDL,Active\n").encode()

    def get_csv_route(url):
        if "nseindia" in url:
            return nse
        if "LitsOfScripCSVDownload" in url:
            return bse_csv
        raise OSError("403")
    reg = L.refresh(path, get_csv_route, _dt.date(2026, 10, 7))
    assert reg["sources"]["bse_equity"]["ok"] and L.lookup("NSDL", reg)["exchange"] == "BSE"

    def get_blocked(url):
        if "nseindia" in url:
            return nse
        raise OSError("403")
    reg2 = L.refresh(path, get_blocked, _dt.date(2026, 10, 8))
    assert not reg2["sources"]["bse_equity"]["ok"] and reg2["sources"]["bse_equity"]["fetched"] == "2026-10-07"
    assert L.lookup("NSDL", reg2)["exchange"] == "BSE"                    # BSE-only listing still covered
    assert not R.check_not_already_listed("NSDL IPO: price band", "", "NSDL", "IPO News & Analysis",
                                          today=_dt.date(2026, 10, 8), reg=reg2)[0]


def test_bse_never_downloaded_uses_hand_saved_csv(tmp_path):
    (tmp_path / "bse_scrips_equity.csv").write_text(
        "Security Code,Issuer Name,Security Id,Status\n" + "".join(f"5{i:05d},Saved Co {i} Ltd,SAV{i},Active\n" for i in range(12)))

    def get(url):
        if "nseindia" in url:
            return ("Symbol,NAME OF COMPANY,DATE OF LISTING\n" + "".join(f"S{i},Nse Co {i} Limited,01-JAN-2020\n" for i in range(12))).encode()
        raise OSError("403")
    reg = L.refresh(tmp_path / "reg.json", get, _dt.date(2026, 10, 8))
    assert reg["sources"]["bse_equity"]["rows"] == 12 and reg["sources"]["bse_equity"]["fetched"] is None
    assert L.lookup("Saved Co 3", reg)["exchange"] == "BSE"


def test_get_retries_with_backoff(monkeypatch):
    calls, waits = [], []

    def boom(req, timeout=0):
        calls.append(req.full_url)
        raise OSError("403")
    monkeypatch.setattr(L.urllib.request, "urlopen", boom)
    with pytest.raises(OSError):
        L._get("https://api.bseindia.com/x", sleep=waits.append)
    assert len(calls) == 3 and waits == [2, 4]
    h = L._headers("https://api.bseindia.com/x")
    assert h["Referer"] == "https://www.bseindia.com/" and h["Origin"] == "https://www.bseindia.com" and "Mozilla" in h["User-Agent"]


def test_keep_list_posts_are_never_flagged_or_retired(tmp_path, monkeypatch):
    """447, 754 and 2471 stay live (owner decision, 9 Oct): the audit skips them and the retire tool leaves them out."""
    posts = [{"id": pid, "title": {"rendered": "HDB Financial Services IPO: Valuation Analysis"},
              "date": "2026-09-18T10:00:00", "category_names": ["IPO News & Analysis"]} for pid in (754, 892)]
    assert [f["id"] for f in A.mismatches(posts, REG)] == [892]
    from tools import retire_posts as RP
    monkeypatch.setattr(RP, "LOG", tmp_path / "retire.jsonl")
    monkeypatch.setattr(RP.L, "load", lambda path=None: REG)
    asked = []

    def wp(path, body=None):
        asked.append(path)
        if path.startswith("wp/v2/categories"):
            return []
        if path == "ipob/v1/post-retirements":
            return {"items": [{"id": i["id"], "path": "/p/", "to": "/ipo/"} for i in body["items"]]}
        return {"id": int(path.split("/")[3].split("?")[0]), "status": "publish", "date": "2026-09-18T10:00:00",
                "categories": [], "title": {"raw": "HDB Financial Services IPO"}}
    RP.main(["--ids", "447,892,754,2471"], wp=wp)
    assert not any(f"posts/{i}" in p for p in asked for i in (447, 754, 2471)) and any("posts/892" in p for p in asked)


def test_report_says_when_posts_were_drafted_without_a_redirect():
    found = [{"id": 1, "title": "t", "date": "2026-10-07", "reason": "r"}]
    assert "with a 301" in A.report(found, [1], False)
    plain = A.report(found, [1], False, redirects=False)
    assert "WITHOUT a redirect" in plain and "with a 301" not in plain


def test_retire_tool_fix_retired_targets_upgrades_generic_ipo_redirects(tmp_path, monkeypatch):
    from tools import retire_posts as RP
    log_file = tmp_path / "retire.jsonl"
    log_file.write_text(json.dumps({
        "at": "2026-10-09T09:28:23+05:30",
        "execute": True,
        "items": [
            {"id": 892, "path": "/ipo-news-analysis/hdb-financial-services-ipo/", "to": "/ipo/", "was": "publish"},
            {"id": 510, "path": "/ipo-news-analysis/openai-1-2t-valuation/", "to": "/ipo/", "was": "publish"},
            {"id": 4810, "path": "/listing-day-reviews/bajaj/", "to": "/stock/bajajhfl/", "was": "draft"},
        ]
    }) + "\n", encoding="utf-8")
    monkeypatch.setattr(RP, "LOG", log_file)
    monkeypatch.setattr(RP.L, "load", lambda path=None: REG)
    calls = []

    def wp(path, body=None):
        if path.startswith("wp/v2/categories"):
            return [{"id": 7, "name": "IPO News & Analysis"}]
        if path.startswith("wp/v2/stocks"):
            return [{"slug": "hdbfs", "count": 0}]
        if path.startswith("wp/v2/ipos"):
            return [{"slug": "openai-ipo", "count": 1}]
        if path.startswith("wp/v2/posts/892"):
            return {"id": 892, "status": "draft", "date": "2026-09-18T10:00:00", "categories": [7],
                    "title": {"raw": "HDB Financial Services IPO: Valuation Analysis"}}
        if path.startswith("wp/v2/posts/510"):
            return {"id": 510, "status": "draft", "date": "2026-09-18T10:00:00", "categories": [7],
                    "title": {"raw": "OpenAI IPO: Valuation Analysis"}}
        if path == "ipob/v1/post-retirements":
            calls.append(body)
            return {"items": [{"id": i["id"], "path": f"/p{i['id']}/", "to": i.get("to") or "/ipo/"} for i in body["items"]]}
        raise AssertionError(path)

    assert RP.main(["--fix-retired-targets"], wp=wp) == 0
    assert calls[0]["dry_run"] is True
    assert calls[0]["items"] == [
        {"id": 892, "symbol": "HDBFS", "to": "/listed-ipos/"},
        {"id": 510, "symbol": "", "to": "/ipo/openai-ipo/"},
    ]
