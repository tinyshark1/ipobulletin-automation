"""Layer L3 (Cloud Run): cheap check first, then the same pipeline in recovery mode as L3, within a daily token cap."""
import datetime as _dt
import os
from pathlib import Path

import pytest

from cloud import run_job as J

ROOT = Path(__file__).resolve().parents[1]
IST = J.IST


def at(h, m):
    return _dt.datetime(2026, 10, 9, h, m, tzinfo=IST)


def fake_wp(slot_posts=(), today=0, outcomes=None, down=False):
    seen = []

    def get(path, auth=False):
        seen.append(path)
        if down:
            raise OSError("unreachable")
        if path.startswith("wp/v2/posts") and "per_page=1&" in path:
            return [{"id": p} for p in slot_posts]
        if path.startswith("wp/v2/posts"):
            return [{"id": i} for i in range(today)]
        if path.startswith("ipob-publisher/v1/outcome"):
            if outcomes is None:
                raise OSError("404")
            return outcomes
        raise AssertionError(path)
    get.seen = seen
    return get


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("L3_DAILY_TOKEN_CAP", "L3_MIN_MINUTE", "L3_TOKENS_PER_ATTEMPT", "DAILY_POST_CAP", "PUBLISH_LAYER",
              "RECOVERY_MODE", "SKIP_GIT_SYNC", "MAX_GENERATION_ATTEMPTS", "SCENE_IMAGES"):
        monkeypatch.delenv(k, raising=False)
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_filled_slot_exits_without_running_the_pipeline():
    ran = []
    get = fake_wp(slot_posts=[5044])
    assert J.main([], now=at(8, 50), get=get, run=lambda: ran.append(1)) == 0
    assert ran == [] and len(get.seen) == 1                         # one cheap REST read, nothing else


def test_outside_window_too_early_and_cap_reached_skip():
    assert J.check(at(6, 50), fake_wp())[0] is False
    assert J.check(at(23, 10), fake_wp())[0] is False
    go, why, _ = J.check(at(8, 20), fake_wp())
    assert not go and "too early" in why                            # L1 / L2 still have time
    go, why, _ = J.check(at(9, 50), fake_wp(today=15))
    assert not go and "daily cap" in why
    go, why, _ = J.check(at(9, 50), fake_wp(down=True))
    assert not go and "not reachable" in why


def test_empty_slot_runs_the_pipeline_as_L3_in_recovery_mode():
    ran = []
    seen_env = {}

    def run():
        ran.append(1)
        seen_env.update({k: os.environ.get(k) for k in ("PUBLISH_LAYER", "RECOVERY_MODE", "SKIP_GIT_SYNC",
                                                        "MAX_POSTS_PER_RUN", "MAX_GENERATION_ATTEMPTS",
                                                        "ALLOW_CLAUDE_FALLBACK", "SCENE_IMAGES")})
    J.main([], now=at(8, 50), get=fake_wp(outcomes={}), run=run)
    assert ran == [1]
    assert seen_env == {"PUBLISH_LAYER": "L3", "RECOVERY_MODE": "on", "SKIP_GIT_SYNC": "1", "MAX_POSTS_PER_RUN": "1",
                        "MAX_GENERATION_ATTEMPTS": "6", "ALLOW_CLAUDE_FALLBACK": "off", "SCENE_IMAGES": "off"}


def test_daily_token_cap_limits_attempts_then_stops():
    spent = {"2026-10-09T08": {"L3": {"reason": "[tokens=120000] no_candidate"}},
             "2026-10-08T21": {"L3": {"reason": "[tokens=90000] held"}}}           # yesterday doesn't count
    assert J.tokens_used_today(spent, "2026-10-09") == 120000
    go, why, attempts = J.check(at(9, 50), fake_wp(outcomes=spent))
    assert go and attempts == 2                                      # 30,000 left / 15,000 per attempt
    spent["2026-10-09T09"] = {"L3": {"reason": "[tokens=30000] held"}}
    go, why, _ = J.check(at(10, 50), fake_wp(outcomes=spent))
    assert not go and "token budget" in why
    assert J.main(["--check-only"], now=at(8, 50), get=fake_wp(outcomes={}), run=lambda: 1 / 0) == 0


def test_outcome_report_carries_tokens_for_the_cap(monkeypatch, tmp_path):
    from content import run_outcome as O
    from content import text_spend_guard as T
    sent = []
    monkeypatch.setenv("SLOT_REPORTS", "on")
    monkeypatch.setattr("content.slot_control.report", lambda outcome, reason, **k: sent.append(reason) or True)
    monkeypatch.setitem(T.RUN_TOKENS, "total", 9100)
    O._reset()
    O.note_skip("quality gate: near-duplicate")
    O.finish(path=tmp_path / "tracker.json")
    assert sent and sent[0].startswith("[tokens=9100] ")
    O._reset()


def test_vertex_service_account_mode_needs_no_api_key(monkeypatch):
    from content import article_generator as AG
    monkeypatch.setattr(AG, "GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_IMAGE_API_KEY", raising=False)
    monkeypatch.setenv("VERTEX_PROJECT", "ipob-test")
    made = {}

    class FakeModels:
        def generate_content(self, model, contents, config):
            raise RuntimeError("400 INVALID_ARGUMENT stop here")

    class FakeClient:
        def __init__(self, **kw):
            made.update(kw)
            self.models = FakeModels()
    import google.genai
    monkeypatch.setattr(google.genai, "Client", FakeClient)
    monkeypatch.setattr("content.text_spend_guard.is_text_budget_available", lambda *a: True)
    assert AG.generate_article_gemini({"title": "x", "source": "s", "url": "u", "summary": ""}) is None
    assert made == {"vertexai": True, "project": "ipob-test", "location": "asia-south1"}


def test_container_and_build_workflow():
    df = (ROOT / "cloud" / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.12-slim" in df and "requirements.txt" in df and 'CMD ["python", "-m", "cloud.run_job"]' in df
    assert "USER ipob" in df
    wf = (ROOT / ".github" / "workflows" / "cloud-image.yml").read_text(encoding="utf-8")
    assert "id-token: write" in wf and "google-github-actions/auth@v2" in wf and "workload_identity_provider" in wf
    assert "credentials_json" not in wf and "vars.GCP_PROJECT_ID != ''" in wf and "ubuntu-24.04" in wf
    assert "pull_request:" in wf and "--check-only" in wf              # PRs build the image without pushing
    src = (ROOT / "run_pipeline.py").read_text(encoding="utf-8")
    assert src.count('os.getenv("SKIP_GIT_SYNC") != "1"') == 2
