"""Work order C: brief/alerts only carry live posts; tracker skips API paths that need parameters (422)."""
from mailer import brief as mb
from research import live_tracker_data as LT


def test_brief_drops_stories_no_longer_published():
    stories = [{"id": 1, "title": "Live"}, {"id": 2, "title": "Moved to draft"}, {"id": None, "title": "No id"}]
    urls = []

    def fetch(url, headers):
        urls.append(url)
        return [{"id": 1}]
    out = mb.live_only(stories, fetch)
    assert [s["title"] for s in out] == ["Live", "No id"]
    assert "include=1%2C2" in urls[0] and "status=publish" in urls[0]


def test_brief_live_check_failure_keeps_stories(capsys):
    def boom(url, headers):
        raise OSError("down")
    stories = [{"id": 1, "title": "A"}]
    assert mb.live_only(stories, boom) == stories and "live check unavailable" in capsys.readouterr().out


def test_tracker_skips_endpoints_with_required_params():
    spec = {"paths": {"/api/v1/ipos/subscription": {"get": {"parameters": [{"name": "ipo_name", "in": "query",
                                                                              "required": True}]}},
                      "/api/v1/ipos/gmp": {"get": {}}}}
    paths = LT.discover_api_paths(lambda url, headers: spec)
    assert paths["subscription"] == [] and paths["gmp"] == ["/api/v1/ipos/gmp"]
    fallback = LT.discover_api_paths(lambda url, headers: None)
    assert "/api/v1/ipos/subscription" not in fallback["subscription"]


def test_morning_brief_rechecks_live_posts_before_sending():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "tools/morning_brief.py").read_text(encoding="utf-8")
    assert src.index("mb.live_only(") < src.index("send_all(")
