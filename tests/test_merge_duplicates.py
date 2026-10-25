"""tools/merge_duplicates.py: approved keep -> redirect-from list, dry run by default, never deletes."""
import json

import pytest

from tools import merge_duplicates as M


@pytest.fixture(autouse=True)
def tmp_log(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "LOG", tmp_path / "log.jsonl")
    return tmp_path


def test_plan_file_is_valid_and_has_no_post_twice():
    groups = M.load_plan()
    ids = [g["keep"] for g in groups] + [i for g in groups for i in g["from"]]
    assert len(ids) == len(set(ids)) and len(groups) == 26
    runwal = next(g for g in groups if g["keep"] == 2634)                   # Google's preferred Runwal URL
    assert set(runwal["from"]) == {2705, 2590, 1769, 1971, 2399, 2741, 2884, 1880}
    keeps = {g["keep"] for g in groups}
    assert {2634, 1621, 2151, 1292, 2289, 310, 2112, 1248} <= keeps and not keeps & {2705, 815, 2478, 758, 1954, 283, 793, 581}


def test_plan_with_a_post_twice_is_refused(tmp_path):
    bad = tmp_path / "plan.json"
    bad.write_text(json.dumps({"groups": [{"keep": 1, "from": [2]}, {"keep": 3, "from": [2]}]}))
    with pytest.raises(ValueError):
        M.load_plan(bad)


def test_default_is_a_dry_run_and_is_logged(tmp_log, capsys):
    sent = []

    def post(body):
        sent.append(body)
        return {"dry_run": body["dry_run"], "groups": [{"keep": g["keep"], "merged": [{"id": i} for i in g["from"]],
                                                         "skipped": []} for g in body["merges"]]}
    assert M.main([], post=post) == 0
    assert sent[0]["dry_run"] is True and len(sent) == 1
    out = capsys.readouterr().out
    assert "dry run, nothing changed" in out and "43 post(s) would be merged" in out
    row = json.loads((tmp_log / "log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["mode"] == "dry-run"


def test_execute_only_with_the_flag_and_errors_fail_the_run(capsys):
    def post(body):
        return {"dry_run": body["dry_run"], "groups": [{"keep": 1, "error": "kept post missing or not published",
                                                         "merged": [], "skipped": []}]}
    assert M.main(["--execute"], post=post) == 1
    assert "executed" in capsys.readouterr().out


def test_proposed_plan_cannot_execute(tmp_path):
    import json as _json
    from tools import merge_duplicates as md
    plan = tmp_path / "duplicate_merges_proposed.json"
    plan.write_text(_json.dumps({"status": "proposed", "groups": [{"keep": 3080, "from": [3225]}]}))
    calls = []
    assert md.main(["--plan", str(plan), "--execute"], post=lambda b: calls.append(b)) == 1 and calls == []


def test_october_proposal_is_valid_and_keeps_older_posts():
    import json as _json
    import pathlib
    from tools import merge_duplicates as md
    path = pathlib.Path(__file__).resolve().parents[1] / "data" / "duplicate_merges_proposed_2026-10-08.json"
    assert _json.loads(path.read_text(encoding="utf-8"))["status"] == "proposed"
    groups = md.load_plan(path)
    assert len(groups) == 12 and all(g["keep"] < g["from"][0] for g in groups)
    assert {"keep": 3440, "from": [3494]} in groups          # Tata Group near-duplicate pair (Cowork, 9 Oct)
