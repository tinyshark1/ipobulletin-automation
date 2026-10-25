"""tools/sync_index_constituents.py: parsing, the 50-row safety check, plan and apply against a fake WordPress."""
import datetime as _dt
import json

from tools import sync_index_constituents as sync

TODAY = _dt.date(2026, 10, 1)
BASE = "https://ipobulletin.com"


def csv_text(n=50, extra=""):
    lines = ["Company Name,Industry,Symbol,Series,ISIN Code"]
    lines.append("Reliance Industries Ltd.,Oil Gas & Consumable Fuels,RELIANCE,EQ,INE002A01018")
    lines.append("Acme Smart Rings Limited,Consumer Durables,ACMERINGS,EQ,INE000A01011")
    for i in range(n - 2):
        lines.append(f"Company {i} Ltd.,Financial Services,SYM{i},EQ,INE{i:06d}A010")
    return "\n".join(lines) + "\n" + extra


class FakeWP:
    def __init__(self):
        self.stocks = {"acmerings": {"id": 7, "slug": "acmerings", "meta": {"nse_symbol": "ACMERINGS", "isin": "INE000A01011", "sector": ""}}}
        self.index = None
        self.calls = []

    def __call__(self, method, url, body):
        self.calls.append((method, url, body))
        if "/ipob/v1/lookup" in url:
            q = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&"))
            if q["taxonomy"] == "ipob_index":
                return {"status": 200, "data": {"found": True, "id": 3, "slug": "nifty-50"} if self.index else {"found": False}}
            t = self.stocks.get(q["slug"])
            return {"status": 200, "data": {"found": True, "id": t["id"], "slug": t["slug"]} if t else {"found": False}}
        if method == "GET" and "/wp/v2/stocks/7" in url:
            return {"status": 200, "data": {"id": 7, "meta": self.stocks["acmerings"]["meta"]}}
        if method == "GET" and "/wp/v2/indices/3" in url:
            return {"status": 200, "data": {"id": 3, "meta": self.index}}
        if method == "POST":
            return {"status": 201, "data": {"id": 99}}
        return {"status": 404, "data": None}


def test_parse_list_cleans_names_and_keeps_eq():
    rows = sync.parse_list(csv_text(extra="Some Bond,Debt,XYZ,N1,INE999A01010\n"))
    assert len(rows) == 50
    assert rows[0] == {"symbol": "RELIANCE", "name": "Reliance Industries", "sector": "Oil Gas & Consumable Fuels", "isin": "INE002A01018"}


def test_wrong_size_plans_nothing():
    wp = FakeWP()
    report = sync.plan("nifty-50", sync.parse_list(csv_text(49)), "src", wp, BASE, TODAY)
    assert report["actions"] == [] and "expected 50" in report["errors"][0]
    assert not any(m == "POST" for m, _, _ in wp.calls)


def test_plan_creates_missing_updates_changed_and_sets_index_meta():
    wp = FakeWP()
    report = sync.plan("nifty-50", sync.parse_list(csv_text()), "https://www.niftyindices.com/x.csv", wp, BASE, TODAY)
    ops = [a["op"] for a in report["actions"]]
    assert ops.count("create_stock") == 49 and ops.count("update_stock") == 1 and ops[-1] == "create_index"
    upd = next(a for a in report["actions"] if a["op"] == "update_stock")
    assert upd["meta"] == {"sector": "Consumer Durables"}                        # only what changed
    rel = next(a for a in report["actions"] if a.get("slug") == "reliance")
    assert rel["name"] == "Reliance Industries" and rel["meta"]["isin"] == "INE002A01018"
    idx = report["actions"][-1]
    assert idx["meta"]["constituents"].startswith("RELIANCE,ACMERINGS,SYM0") and idx["meta"]["constituents_as_of"] == "2026-10-01"
    assert not any(m == "POST" for m, _, _ in wp.calls)                           # planning never writes


def test_existing_index_reports_changes():
    wp = FakeWP()
    wp.index = {"constituents": "RELIANCE,ACMERINGS,OLDCO", "constituents_source": "https://www.niftyindices.com/x.csv"}
    report = sync.plan("nifty-50", sync.parse_list(csv_text()), "https://www.niftyindices.com/x.csv", wp, BASE, TODAY)
    assert report["removed"] == ["OLDCO"] and "SYM0" in report["added"]
    assert report["actions"][-1]["op"] == "update_index" and report["actions"][-1]["id"] == 3


def test_dry_run_by_default_and_execute_applies(tmp_path, monkeypatch):
    src = tmp_path / "n50.csv"
    src.write_text(csv_text())
    wp = FakeWP()
    rep = tmp_path / "r.json"
    assert sync.main(["--csv", str(src), "--report", str(rep)], http=wp) == 0
    data = json.loads(rep.read_text(encoding="utf-8"))
    assert data["mode"] == "dry-run" and not any(m == "POST" for m, _, _ in wp.calls)
    monkeypatch.setattr(sync.time, "sleep", lambda s: None)
    wp2 = FakeWP()
    assert sync.main(["--csv", str(src), "--report", str(rep), "--execute"], http=wp2) == 0
    data = json.loads(rep.read_text(encoding="utf-8"))
    posts = [(u, b) for m, u, b in wp2.calls if m == "POST"]
    assert data["mode"] == "execute" and data["applied"] == 51 and len(posts) == 51
    assert any(u.endswith("/wp-json/wp/v2/stocks/7") and b == {"meta": {"sector": "Consumer Durables"}} for u, b in posts)
    assert all("slug" not in b or u.endswith(("/stocks", "/indices")) for u, b in posts)   # names/slugs never changed


def test_plugin_missing_is_reported(tmp_path):
    src = tmp_path / "n50.csv"
    src.write_text(csv_text())
    assert sync.main(["--csv", str(src), "--report", str(tmp_path / "r.json")],
                     http=lambda m, u, b: {"status": 404, "data": None}) == 1


def test_bank_nifty_accepts_its_current_size_but_not_nonsense():
    wp = FakeWP()
    ok = sync.plan("bank-nifty", sync.parse_list(csv_text(14)), "src", wp, BASE, TODAY)
    assert not ok["errors"] and len([a for a in ok["actions"] if a["op"].endswith("_stock")]) == 14
    bad = sync.plan("bank-nifty", sync.parse_list(csv_text(50)), "src", wp, BASE, TODAY)
    assert bad["actions"] == [] and "expected 12-20" in bad["errors"][0]
