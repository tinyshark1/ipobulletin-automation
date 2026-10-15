import datetime as dt, re, sys, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import research.live_tracker_data as LT
import research.ipo_calendar_updater as U

IST = LT.IST
NOW = dt.datetime(2026, 10, 1, 12, 0, tzinfo=IST)          # today = 1 Oct 2026 (IST)
API = "https://api.ipobulletin.com"
FRESH = "2026-10-01T04:00:00Z"                              # 09:30 IST today
STALE = "2026-09-27T04:00:00Z"                              # > 3 days old


def fetcher(routes, calls=None):
    def f(url, headers):
        if calls is not None:
            calls.append((url, dict(headers)))
        v = routes.get(url)
        if v is None:
            raise urllib.error.HTTPError(url, 404, "nf", {}, None)
        if isinstance(v, Exception):
            raise v
        return v
    return f


def exchange(generated=FRESH, ok=True, ipos=None):
    return {"generatedAt": generated, "sources": {"nse": {"ok": ok}, "bse": {"ok": False}},
            "ipos": ipos if ipos is not None else [
                {"companyName": "Alpha Tech Limited", "series": "EQ", "exchanges": ["NSE"], "status": "open",
                 "issueStartDate": "2026-09-29", "issueEndDate": "2026-10-03",
                 "subscription": {"timesSubscribed": 2.5, "categories": {"qib": 1.1, "nii": 3.2, "retail": 2.9}}},
                {"companyName": "Beta Foods Limited", "series": "SME", "exchanges": ["NSE"], "status": "open",
                 "issueStartDate": "2026-09-30", "issueEndDate": "2026-10-02",
                 "subscription": {"timesSubscribed": 1.3, "categories": {"qib": 0.0, "nii": 0.4}}},   # no retail
                {"companyName": "Gamma Steel Limited", "series": "EQ", "exchanges": ["NSE"], "status": "closed",
                 "issueStartDate": "2026-09-25", "issueEndDate": "2026-09-29",
                 "subscription": {"timesSubscribed": 28.9, "categories": {"qib": 20.9, "nii": 54.0, "retail": 22.8}}},
                {"companyName": "Old Closed Limited", "series": "EQ", "exchanges": ["NSE"], "status": "closed",
                 "issueStartDate": "2026-09-20", "issueEndDate": "2026-09-24",
                 "subscription": {"timesSubscribed": 9.0, "categories": {"qib": 9.0, "nii": 9.0, "retail": 9.0}}},
                {"companyName": "Bse Only Limited", "series": "SME", "exchanges": ["BSE"], "status": "open",
                 "issueStartDate": "2026-09-30", "issueEndDate": "2026-10-03",
                 "subscription": {"timesSubscribed": 5.0, "categories": {"qib": 5.0, "nii": 5.0, "retail": 5.0}}},
            ]}


def ipofetch(generated=FRESH):
    return {"generatedAt": generated, "ipos": [
        {"companyName": "Alpha Tech Limited", "priceBand": {"min": 200, "max": 220}, "closeDate": "2026-10-03",
         "gmp": {"value": 10.0, "percent": 4.55}},
        {"companyName": "Beta Foods Limited", "priceBand": {"min": 70, "max": 75}, "closeDate": "2026-10-02",
         "gmp": {"value": None, "percent": 0.0}},                                         # no GMP -> dropped
    ]}


def base_routes(**over):
    r = {LT.EXCHANGE_FEED_URL: exchange(), LT.IPOFETCH_FEED_URL: ipofetch()}
    r.update(over)
    return r


# ------------------------------------------------------------------ source order and discovery
def test_api_is_used_first_and_endpoints_are_discovered(monkeypatch):
    monkeypatch.setenv("IPOB_API_KEY", "secret-test-key")
    routes = base_routes(**{
        API + "/openapi.json": {"paths": {"/api/v1/market/gmp-live": {"get": {}},
                                          "/api/v1/market/subscription-live": {"get": {}},
                                          "/api/v1/ipos/{slug}/gmp": {"get": {}}}},
        API + "/api/v1/market/gmp-live": {"as_of": FRESH, "data": [
            {"ipo_name": "Alpha Tech Limited", "price_band_high": 220, "gmp": 14, "close_date": "2026-10-03"},
            {"ipo_name": "Delta Power Limited", "segment": "SME", "price_band_high": 50, "gmp": {"value": 6},
             "close_date": "2026-10-04", "updated_at": FRESH}]},
        API + "/api/v1/market/subscription-live": {"data": [
            {"ipo_name": "Alpha Tech Limited", "board": "Mainboard", "close_date": "2026-10-03", "status": "open",
             "open_date": "2026-09-29", "updated_at": FRESH,
             "subscription": {"qib": 1.5, "nii": 4.0, "retail": 3.0, "total": 3.1}}]},
    })
    calls = []
    live = LT.collect(fetcher(routes, calls), NOW)
    gmp = {r["name"]: r for r in live["gmp"]["rows"]}
    assert gmp["Alpha Tech Limited"]["gmp"] == 14 and gmp["Alpha Tech Limited"]["source"] == LT.API_SOURCE
    assert gmp["Delta Power Limited"]["board"] == "SME"
    alpha = [r for r in live["active"]["rows"] if r["name"] == "Alpha Tech Limited"][0]
    assert alpha["total"] == 3.1 and alpha["source"] == LT.API_SOURCE
    api_calls = [c for c in calls if c[0].startswith(API)]
    assert all(c[1].get("X-API-Key") == "secret-test-key" for c in api_calls)
    assert not any(c[0].endswith("/api/v1/gmp") for c in calls)          # discovered path used instead
    html = U.build_gmp_html(live["gmp"]) + U.build_subscription_html(live["active"], live["closed"])
    assert "secret-test-key" not in html


def test_api_down_falls_back_to_exchange_and_ipofetch_feeds():
    live = LT.collect(fetcher(base_routes(**{API + "/openapi.json": OSError("down")})), NOW)
    assert [r["name"] for r in live["gmp"]["rows"]] == ["Alpha Tech Limited"]
    assert live["gmp"]["sources"] == [LT.IPOFETCH_SOURCE]
    assert live["gmp"]["rows"][0]["board"] == "Mainboard"            # segment taken from the exchange feed
    assert [r["name"] for r in live["active"]["rows"]] == ["Alpha Tech Limited"]
    assert live["active"]["sources"] == ["NSE bid data"]


# ------------------------------------------------------------------ row rules
def test_rows_missing_a_field_are_dropped_never_filled():
    live = LT.collect(fetcher(base_routes()), NOW)
    names = {r["name"] for t in live.values() for r in t["rows"]}
    assert "Beta Foods Limited" not in names       # no retail split, no GMP value
    assert "Bse Only Limited" not in names         # BSE scrape failed -> its numbers are not used


def test_incomplete_api_row_does_not_block_a_complete_feed_row():
    routes = base_routes(**{API + "/api/v1/gmp": {"data": [
        {"ipo_name": "Alpha Tech Limited", "price_band_high": 220, "gmp": None, "updated_at": FRESH}]}})
    rows = LT.collect(fetcher(routes), NOW)["gmp"]["rows"]
    assert rows[0]["gmp"] == 10.0 and rows[0]["source"] == LT.IPOFETCH_SOURCE


def test_rows_older_than_3_days_are_hidden():
    routes = base_routes(**{LT.EXCHANGE_FEED_URL: exchange(generated=STALE), LT.IPOFETCH_FEED_URL: ipofetch(STALE)})
    live = LT.collect(fetcher(routes), NOW)
    assert all(not t["rows"] for t in live.values())


def test_closed_rows_only_within_3_days_and_only_final_figures():
    live = LT.collect(fetcher(base_routes()), NOW)
    assert [r["name"] for r in live["closed"]["rows"]] == ["Gamma Steel Limited"]     # "Old Closed" is > 3 days
    # figures captured before 5 PM IST on the close date are not "final"
    early = exchange(generated="2026-09-29T02:00:00Z")
    live2 = LT.collect(fetcher(base_routes(**{LT.EXCHANGE_FEED_URL: early})), NOW)
    assert live2["closed"]["rows"] == []


# ------------------------------------------------------------------ rendering
def test_every_table_has_as_of_and_source_and_gmp_is_marked_unofficial():
    live = LT.collect(fetcher(base_routes()), NOW)
    gmp_html = U.build_gmp_html(live["gmp"])
    sub_html = U.build_subscription_html(live["active"], live["closed"])
    for html, n_tables in ((gmp_html, 1), (sub_html, 2)):
        assert html.count("<table") == n_tables
        lines = re.findall(r"Data as of (\d{2} \w{3} \d{4}, \d{2}:\d{2} [AP]M IST) - Source: ([^<]+)</p>", html)
        assert len(lines) == n_tables, html
    assert "Data as of 01 Oct 2026, 09:30 AM IST - Source: IPOFetch grey-market aggregator" in gmp_html
    assert "GMP (grey market premium) is unofficial" in gmp_html and "not published or verified by SEBI, NSE or BSE" in gmp_html
    assert "GMP (unofficial)" in gmp_html
    assert "Gamma Steel Limited" in sub_html and "28.90x" in sub_html


def test_as_of_is_the_oldest_row_timestamp():
    rows = [{"as_of": dt.datetime(2026, 10, 1, 3, tzinfo=dt.timezone.utc), "source": "A"},
            {"as_of": dt.datetime(2026, 9, 30, 20, tzinfo=dt.timezone.utc), "source": "B"}]
    t = LT.table(rows)
    assert LT.fmt_ist(t["as_of"]) == "01 Oct 2026, 01:30 AM IST" and t["sources"] == ["A", "B"]


def test_no_live_data_renders_unavailable_block_without_numbers():
    live = LT.collect(fetcher({}), NOW)
    gmp_html = U.build_gmp_html(live["gmp"])
    sub_html = U.build_subscription_html(live["active"], live["closed"])
    for html in (gmp_html, sub_html):
        assert "Data temporarily unavailable" in html and "<table" not in html
        assert "<td" not in html and not re.search(r"\d+(\.\d+)?x\b", html)   # no data cells or multiples
    assert "GMP (grey market premium) is unofficial" in gmp_html


def test_html_is_escaped():
    t = LT.table([{"name": "<b>X</b> & Co", "board": "SME", "price": 10.0, "gmp": 1.0, "close_date": None,
                   "as_of": NOW, "source": "S"}])
    html = U.build_gmp_html(t)
    assert "&lt;b&gt;X&lt;/b&gt; &amp; Co" in html and "<b>X</b>" not in html


def test_no_hard_coded_tracker_numbers_left():
    src = Path(U.__file__).read_text(encoding="utf-8")
    for stale in ("Robokidz", "Jindal Supreme", "ESDS Software", "chittorgarh_gmp", "benchmark_subs"):
        assert stale not in src


def test_updater_pushes_live_pages(monkeypatch):
    pushed = {}
    monkeypatch.setattr(U, "get_exchange_data", lambda: [])
    monkeypatch.setattr(U, "fetch_live_quote", lambda t: None)
    real_collect = LT.collect
    monkeypatch.setattr(U.LT, "collect", lambda: real_collect(fetcher(base_routes()), NOW))
    monkeypatch.setattr(U, "push_page_update", lambda pid, title, html="", **kw: pushed.setdefault(pid, html) or True)
    monkeypatch.setattr(U, "STATE_FILE", Path(__import__("tempfile").mkdtemp()) / "state.json")
    U.update_all_utility_trackers()
    assert "Data as of" in pushed[U.GMP_PAGE_ID] and "Data as of" in pushed[U.SUBSCRIPTION_PAGE_ID]
    assert U.UPCOMING_IPOS_PAGE_ID in pushed and "1. Currently Open for Subscription" in pushed[U.UPCOMING_IPOS_PAGE_ID]
