from research import ipo_calendar_updater as C


NSE = [{"symbol": "HDFIRE", "companyName": "HD Fire Protect Limited", "series": "SME", "issueStartDate": "13-Oct-2026",
        "issueEndDate": "15-Oct-2026", "issuePrice": "Rs.95 to Rs.100"},
       {"symbol": "SMCGLOBAL", "companyName": "SMC Global Securities Ltd", "series": "EQ",
        "issueStartDate": "07-Oct-2026", "issueEndDate": "09-Oct-2026", "issuePrice": "Rs.140 to Rs.148"},
       {"symbol": "", "companyName": ""}]


def test_nse_upcoming_rows_parse_into_the_calendar_shape():
    rows = C.parse_nse_upcoming(NSE)
    assert [r["companyName"] for r in rows] == ["HD Fire Protect Limited", "SMC Global Securities Ltd"]
    hd = rows[0]
    assert hd["series"] == "SME" and hd["priceBand"] == {"min": 95.0, "max": 100.0} and hd["status"] == "upcoming"
    assert C.format_price(hd["priceBand"], None) == "₹95 - ₹100"
    assert C.parse_nse_upcoming({"data": NSE[:1]})[0]["symbol"] == "HDFIRE"
    assert C.parse_nse_upcoming(None) == [] and C.parse_nse_upcoming({"error": "x"}) == []


def test_nse_adds_only_issues_the_exchange_feed_does_not_have():
    feed = [{"companyName": "SMC Global Securities Limited", "status": "open"}]
    merged = C.merge_upcoming([], C.parse_nse_upcoming(NSE), feed)
    assert [r["companyName"] for r in merged] == ["HD Fire Protect Limited"]
    html = C.build_calendar_html([], merged, [], [], {})
    assert "HD Fire Protect Limited" in html and "Late September" not in html
