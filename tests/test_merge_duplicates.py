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
    row = json.loads((tmp_log / "log.jsonl").read_text().splitlines()[0])
    assert row["mode"] == "dry-run"


def test_execute_only_with_the_flag_and_errors_fail_the_run(capsys):
    def post(body):
        return {"dry_run": body["dry_run"], "groups": [{"keep": 1, "error": "kept post missing or not published",
                                                         "merged": [], "skipped": []}]}
    assert M.main(["--execute"], post=post) == 1
    assert "executed" in capsys.readouterr().out
