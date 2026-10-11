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


def test_parse_api_upcoming_and_pipeline_cleans_and_filters_listed_and_artefacts():
    now = dt.datetime(2026, 10, 11, 12, 0, tzinfo=LT.IST)
    payload = {
        "items": [
            {
                "ipo_name": "HD Fire Protect Limited",
                "issue_type": "mainboard",
                "exchange": "NSE",
                "price_band_low": 258.0,
                "price_band_high": 271.0,
                "open_date": "2026-10-13",
                "close_date": "2026-10-15",
                "status": "upcoming",
            },
            {
                "ipo_name": "SMC Global Securities Limited",
                "issue_type": "mainboard",
                "exchange": "NSE",
                "open_date": "2026-10-05",
                "close_date": "2026-10-09",
                "status": "upcoming",
            },
            {"ipo_name": "Tonbo Imaging Upcoming", "issue_type": "mainboard", "status": "upcoming"},
            {"ipo_name": "Tonbo Imaging India", "issue_type": "mainboard", "status": "upcoming"},
            {"ipo_name": "Zetwerk Manufacturing Upcoming", "issue_type": "mainboard", "status": "upcoming"},
            {"ipo_name": "Nityas Gems Closed", "issue_type": "mainboard", "status": "upcoming"},
            {"ipo_name": "R.K.Fashion Open", "issue_type": "sme", "status": "upcoming"},
            {"ipo_name": "₹0", "issue_type": "sme", "status": "upcoming"},
            {"ipo_name": "Swiggy Limited", "issue_type": "mainboard", "status": "upcoming"},
        ]
    }
    dated, pipeline = C.parse_api_upcoming_and_pipeline(payload, known_issues=[], now=now)
    assert [x["companyName"] for x in dated] == ["HD Fire Protect Limited"]
    assert dated[0]["priceBand"] == {"min": 258.0, "max": 271.0}
    pipe_names = [x["companyName"] for x in pipeline]
    assert "Tonbo Imaging India" in pipe_names
    assert "Zetwerk Manufacturing" in pipe_names
    assert "Tonbo Imaging" not in pipe_names
    for bad in ("SMC Global Securities Limited", "Nityas Gems Closed", "R.K.Fashion Open", "₹0", "Swiggy Limited"):
        assert bad not in pipe_names


def test_build_open_ipos_html_shows_upcoming_and_pipeline_when_none_open_and_rolls_months():
    oct_now = dt.datetime(2026, 10, 11, 16, 0, tzinfo=LT.IST)
    nov_now = dt.datetime(2026, 11, 15, 10, 0, tzinfo=LT.IST)

    upcoming = [
        {
            "companyName": "HD Fire Protect Limited",
            "symbol": "HDFIRE",
            "series": "EQ",
            "priceBand": {"min": 258.0, "max": 271.0},
            "issueStartDate": "2026-10-13",
            "issueEndDate": "2026-10-15",
        }
    ]
    pipeline = [
        {"companyName": "Tonbo Imaging India", "series": "EQ", "exchange": "NSE"},
        {"companyName": "EverestIMS Technologies", "series": "SME", "exchange": "NSE"},
    ]

    html_empty_open = C.build_open_ipos_html([], upcoming, pipeline, now=oct_now)
    assert "No IPOs have an active bidding window today (11 Oct 2026)" in html_empty_open
    assert "HD Fire Protect Limited" in html_empty_open
    assert "Tonbo Imaging India" in html_empty_open
    assert "October – December 2026" in html_empty_open

    html_with_open = C.build_open_ipos_html(upcoming, [], pipeline, now=nov_now)
    assert "November 2026 – January 2027" in html_with_open
    assert "HD Fire Protect Limited" in html_with_open
    assert "OPEN" in html_with_open

    seo_php = (Path(__file__).resolve().parent.parent / "wp-plugin" / "ipob-hubs" / "includes" / "seo.php").read_text(encoding="utf-8")
    assert "is_page( 'open-ipos' )" in seo_php
    assert "ipob-open-ipos-auto" in seo_php


def test_responsive_layout_and_check_allotment_deduplication():
    assert C.format_date_short("2026-10-13") == "13 Oct 2026"
    assert C.format_date_window("2026-10-05", "2026-10-07") == "05 – 07 Oct 2026"

    oct_now = dt.datetime(2026, 10, 11, 16, 0, tzinfo=LT.IST)
    upcoming = [
        {
            "companyName": "HD Fire Protect Limited",
            "symbol": "HDFIRE",
            "series": "EQ",
            "priceBand": {"min": 258.0, "max": 271.0},
            "issueStartDate": "2026-10-13",
            "issueEndDate": "2026-10-15",
        }
    ]
    cal_html = C.build_calendar_html([], upcoming, [], [], {}, now=oct_now)
    assert "ipob-tracker-responsive-css" in cal_html
    assert "display:table !important" in cal_html
    assert "13 Oct 2026" in cal_html and "15 Oct 2026" in cal_html
    assert '<h2 class="ipob-sec-heading"><span class="ipob-sec-dot"' in cal_html

    root = Path(__file__).resolve().parent.parent
    seo_php = (root / "wp-plugin" / "ipob-hubs" / "includes" / "seo.php").read_text(encoding="utf-8")
    ticker_css = (root / "wp-plugin" / "ipob-hubs" / "assets" / "ticker.css").read_text(encoding="utf-8")
    assert "is_page( 'check-allotment' )" in seo_php
    assert "#allotment-status > .section-head" in ticker_css


def test_contact_us_and_sidebar_52w_movers_fixes():
    contact_html = C.build_contact_us_html()
    assert "mailto:contact@ipobulletin.com" in contact_html
    assert "mailto:editor@ipobulletin.com" in contact_html
    assert "mailto:compliance@ipobulletin.com" in contact_html
    assert "mailto:grievance@ipobulletin.com" in contact_html
    assert "Grievance &amp; Investor Redressal" in contact_html
    assert contact_html.count("mailto:compliance@ipobulletin.com") == 1
    assert "[ipob_contact_form]" in contact_html

    assert ':root:not([data-theme="dark"]) .ipob-contact-card' in C._TRACKER_RESPONSIVE_CSS
    assert ".ipob-contact-directory{display:grid !important;grid-template-columns:repeat(2,minmax(0,1fr))" in C._TRACKER_RESPONSIVE_CSS
    assert ".ipob-contact-card-item a{white-space:nowrap !important" in C._TRACKER_RESPONSIVE_CSS

    root = Path(__file__).resolve().parent.parent
    seo_php = (root / "wp-plugin" / "ipob-hubs" / "includes" / "seo.php").read_text(encoding="utf-8")
    ticker_css = (root / "wp-plugin" / "ipob-hubs" / "assets" / "ticker.css").read_text(encoding="utf-8")
    assert "transient_ipob_52week_movers" in seo_php
    assert "perChange" in seo_php
    assert "ipob-crumb-current" in seo_php
    assert ':root:not([data-theme="dark"]) .ipob-contact-card' in ticker_css



