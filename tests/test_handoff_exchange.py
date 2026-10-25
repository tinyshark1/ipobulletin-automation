"""h-a-exchange: handoff.json holds only hand-maintained open_items; automatic state goes to tracker.json."""
import json
import pathlib

from content import cloud_local_sync as cls

EX = pathlib.Path(__file__).resolve().parents[1] / "h-a-exchange"
AUTO = {"recent_publishes", "last_updated_by", "last_updated_at", "last_environment", "last_action", "last_ag_session"}


def test_handoff_has_structured_open_items_and_no_automatic_fields():
    h = json.loads((EX / "handoff.json").read_text(encoding="utf-8"))
    assert not AUTO & set(h)
    ids = [i["id"] for i in h["open_items"]]
    assert len(ids) == len(set(ids)) and {"T5.1", "R5", "SYNC-2026-09-29"} <= set(ids)
    for i in h["open_items"]:
        assert {"id", "owner", "status", "ack", "what"} <= set(i), i
        assert i["status"] in ("open", "in_progress", "blocked", "done", "closed")
        if i["status"] in ("done", "closed"):
            assert i.get("resolution")


def test_pipeline_updates_go_to_tracker_not_handoff(tmp_path, monkeypatch):
    handoff, tracker = tmp_path / "handoff.json", tmp_path / "tracker.json"
    handoff.write_text(json.dumps({"open_items": [{"id": "X"}]}))
    monkeypatch.setattr(cls, "HANDOFF_FILE", handoff)
    monkeypatch.setattr(cls, "TRACKER_FILE", tracker)
    assert cls.update_handoff_state("cloud", [{"id": 1, "title": "t", "link": "l"}])
    assert json.loads(handoff.read_text(encoding="utf-8")) == {"open_items": [{"id": "X"}]}
    t = json.loads(tracker.read_text(encoding="utf-8"))
    assert t["last_environment"] == "cloud" and t["recent_publishes"][0]["id"] == 1
