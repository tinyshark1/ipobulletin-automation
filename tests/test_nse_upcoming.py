import datetime as dt
from pathlib import Path
from research import ipo_calendar_updater as C
from research import live_tracker_data as LT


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


def test_calendar_html_rolls_month_and_year_automatically():
    oct_now = dt.datetime(2026, 10, 11, 15, 30, tzinfo=LT.IST)
    nov_now = dt.datetime(2026, 11, 5, 10, 0, tzinfo=LT.IST)
    jan_now = dt.datetime(2027, 1, 12, 10, 0, tzinfo=LT.IST)

    oct_html = C.build_calendar_html([], [], [], [], {}, now=oct_now)
    nov_html = C.build_calendar_html([], [], [], [], {}, now=nov_now)
    jan_html = C.build_calendar_html([], [], [], [], {}, now=jan_now)

    assert "October 2026" in oct_html and "Oct 2026" in oct_html
    assert "November 2026" in nov_html and "Nov 2026" in nov_html
    assert "January 2027" in jan_html and "Jan 2027" in jan_html

    src = Path(C.__file__).read_text(encoding="utf-8")
    for stale in ("September 2026", "Opening late Sep 2026", "Sep 23-25, 2026", "Tata Capital", "Ather Energy", "NTPC Green Energy"):
        assert stale not in src


def test_classify_calendar_issues_transitions_over_time():
    sample_ipos = [
        {
            "companyName": "Ravita Engineering Services Limited",
            "symbol": "RAVITA",
            "series": "SME",
            "status": "upcoming",
            "issueStartDate": "2026-10-13",
            "issueEndDate": "2026-10-15",
            "listingDate": None,
        },
        {
            "companyName": "R.K. Fashion Accessories Limited",
            "symbol": "RKFASHION",
            "series": "SME",
            "status": "closed",
            "issueStartDate": "2026-10-05",
            "issueEndDate": "2026-10-07",
            "listingDate": None,
        },
        {
            "companyName": "Stale September Issue Limited",
            "symbol": "STALESEP",
            "series": "EQ",
            "status": "closed",
            "issueStartDate": "2026-09-17",
            "issueEndDate": "2026-09-21",
            "listingDate": None,
        },
    ]

    # On Oct 11: Ravita is upcoming, RK Fashion is awaiting listing (closed 4 days ago), Stale Sep is aged out (>7d)
    d_oct11 = dt.datetime(2026, 10, 11, 12, 0, tzinfo=LT.IST)
    open_l, up_l, await_l, listed_l = C.classify_calendar_issues(sample_ipos, [], now=d_oct11)
    assert [x["symbol"] for x in open_l] == []
    assert [x["symbol"] for x in up_l] == ["RAVITA"]
    assert [x["symbol"] for x in await_l] == ["RKFASHION"]

    # On Oct 14: Ravita automatically moves to OPEN!
    d_oct14 = dt.datetime(2026, 10, 14, 12, 0, tzinfo=LT.IST)
    open_l, up_l, await_l, listed_l = C.classify_calendar_issues(sample_ipos, [], now=d_oct14)
    assert [x["symbol"] for x in open_l] == ["RAVITA"]
    assert [x["symbol"] for x in up_l] == []

    # On Oct 17: Ravita automatically moves to AWAITING LISTING, and RK Fashion (closed 10 days ago) ages out!
    d_oct17 = dt.datetime(2026, 10, 17, 12, 0, tzinfo=LT.IST)
    open_l, up_l, await_l, listed_l = C.classify_calendar_issues(sample_ipos, [], now=d_oct17)
    assert [x["symbol"] for x in open_l] == []
    assert [x["symbol"] for x in await_l] == ["RAVITA"]
