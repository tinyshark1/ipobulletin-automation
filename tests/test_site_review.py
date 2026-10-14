"""tools/site_review.py: unverified-story review and menu redirects (read-only unless --execute)."""
from tools import site_review as S


def post(i, title, body):
    return {"id": i, "date": "2026-10-05T10:00:00", "link": f"https://ipobulletin.com/p{i}/", "title": {"rendered": title},
            "content": {"rendered": body}}


POSTS = {
    1: post(1, "Anthropic IPO: $2T Valuation and Nasdaq Listing Plans",
            '<p>x</p><a href="https://www.reuters.com/a">Reuters</a><a href="https://ipobulletin.com/y">us</a>'),
    2: post(2, "Airtel Money London IPO: what we know", '<a href="https://airtel.africa/press/123">press release</a>'),
    3: post(3, "Nifty ends higher", "<p>Anthropic is mentioned once</p>"),
}


def get(path):
    if path.startswith("wp/v2/posts?"):
        q = path.lower()
        return [p for p in POSTS.values()
                if any(w in q for w in ("anthropic", "airtel"))
                and (("anthropic" in q and "nthropic" in p["title"]["rendered"] + p["content"]["rendered"])
                     or ("airtel" in q and "Airtel" in p["title"]["rendered"]))]
    if path.startswith("wp/v2/menu-items"):
        return [{"id": 10, "title": {"rendered": "Indian Indices"}, "url": "https://ipobulletin.com/indices/", "type": "custom"},
                {"id": 11, "title": {"rendered": "Home"}, "url": "https://ipobulletin.com/", "type": "custom"},
                {"id": 12, "title": {"rendered": "Listing Performance"}, "url": "https://ipobulletin.com/listing/",
                 "type": "post_type"}]
    raise AssertionError(path)


def test_topics_lists_sources_and_drafts_only_unsourced_on_execute(monkeypatch, tmp_path):
    monkeypatch.setattr("config.WP_URL", "https://ipobulletin.com", raising=False)
    rows = S.find_topic_posts(get, "ipobulletin.com")
    by = {r["id"]: r for r in rows}
    assert set(by) == {1, 2}                                         # 3 only mentions the name: not an IPO story
    assert by[1]["sources"] == ["https://www.reuters.com/a"] and by[1]["primary"] == []
    assert by[2]["primary"] == ["https://airtel.africa/press/123"]
    posts = []
    S.main(["topics", "--report", str(tmp_path / "r.md")], get=get, post=lambda p, b: posts.append((p, b)) or {"status": "draft"})
    assert posts == [] and "NO primary source" in (tmp_path / "r.md").read_text(encoding="utf-8")
    S.main(["topics", "--execute"], get=get, post=lambda p, b: posts.append((p, b)) or {"status": "draft"})
    assert posts == [("wp/v2/posts/1", {"status": "draft"})]


def test_menu_points_redirecting_links_at_final_url():
    finals = {"https://ipobulletin.com/indices/": (301, "https://ipobulletin.com/indian-indices/"),
              "https://ipobulletin.com/": (200, "https://ipobulletin.com/"),
              "https://ipobulletin.com/listing/": (301, "https://ipobulletin.com/listing-performance/")}
    items = S.menu_review(get, lambda u: finals[u])
    assert [(i["id"], i["final"]) for i in items] == [(10, "https://ipobulletin.com/indian-indices/"),
                                                      (12, "https://ipobulletin.com/listing-performance/")]
    posts = []
    S.main(["menu"], get=get, post=lambda p, b: posts.append((p, b)), resolve=lambda u: finals[u])
    assert posts == []
    S.main(["menu", "--execute"], get=get, post=lambda p, b: posts.append((p, b)), resolve=lambda u: finals[u])
    assert posts == [("wp/v2/menu-items/10", {"url": "https://ipobulletin.com/indian-indices/"}),
                     ("wp/v2/menu-items/12", {"type": "custom", "url": "https://ipobulletin.com/listing-performance/"})]


def test_find_in_sources_reports_which_feed_lists_a_company():
    pages = {S.FREE_IPO_SOURCES[0][2]: (200, '{"data":[{"companyName":"HD FIRE PROTECT LIMITED"}]}'),
             S.FREE_IPO_SOURCES[3][2]: (200, '{"ipos":[{"companyName":"Ever-Brands Ltd"}]}')}
    rows = S.find_in_sources(["HD Fire Protect", "EverBrands"], fetch=lambda u, w="": pages.get(u, (403, "")))
    by = {r["source"]: r for r in rows}
    assert by["NSE current issues"]["found"] == ["HD Fire Protect"]
    assert by["exchange feed (krupashree)"]["found"] == ["EverBrands"]
    assert by["IPOFetch"]["status"] == 403 and by["IPOFetch"]["found"] == []


def test_url_check_reports_first_response_and_target_logged_out():
    hops = {"https://ipobulletin.com/old-post/": (301, "https://ipobulletin.com/stock/krn/"),
            "https://ipobulletin.com/stock/krn/": (200, "https://ipobulletin.com/stock/krn/")}
    seen = []
    resolve = lambda url, hops_=None, **k: seen.append(url) or hops.get(url, (404, url))   # noqa: E731
    text = S.check_urls(["/old-post/", "https://evil.example/x", "gone/"], "https://ipobulletin.com", resolve)
    assert "| /old-post/ | 301 | /stock/krn/ | 200 |" in text
    assert "evil.example/x | skipped" in text and "| /gone/ | 404 | - |  |" in text
    assert not any("evil" in u for u in seen)
