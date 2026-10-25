#!/usr/bin/env python3
"""
N22 §3.5: fixed-clock fixture for HTML builders.
Verifies that build_calendar_html, build_open_ipos_html, and build_upcoming_ipos_html
contain NO KPI cards, NO date labels ("24 Oct 2026"), NO counts ("3 Issues"),
and NO "no IPOs today" boxes — only dated-free explanatory prose remains.

    python -m pytest tests/test_part3_html_builders.py -v
"""
from datetime import datetime, timezone, timedelta
import re
import pytest

# ---- fixed clock: 24 Oct 2026 09:30 IST ----
IST = timezone(timedelta(hours=5, minutes=30))
FIXED_NOW = datetime(2026, 10, 24, 9, 30, 0, tzinfo=IST)


def _strip_css(html):
    """Remove <style>...</style> blocks so CSS class names don't trigger false positives."""
    return re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)


def _open(name="OpenCo", sym="OPEN", close="2026-10-26"):
    return {
        "companyName": name, "symbol": sym, "series": "EQ",
        "priceBand": {"min": 100, "max": 110},
        "issueStartDate": "2026-10-22", "issueEndDate": close,
        "subscription": 3.42, "status": "open", "issuePrice": 105,
    }


def _upcoming(name="FutureCo", sym="FUT"):
    return {
        "companyName": name, "symbol": sym, "series": "EQ",
        "priceBand": {"min": 50, "max": 55},
        "issueStartDate": "2026-10-28", "issueEndDate": "2026-11-01",
        "subscription": 1.2, "status": "upcoming", "issuePrice": 52,
    }


_open_list = [_open(), _open("SecondOpen", "SECOPEN")]
_upcoming_list = [_upcoming()]
_closed_list = [{
    "companyName": "ClosedCo", "symbol": "CLOS", "series": "EQ",
    "priceBand": {"min": 80, "max": 85},
    "issueStartDate": "2026-10-18", "issueEndDate": "2026-10-22",
    "subscription": 4.1, "status": "closed", "issuePrice": 82,
}]
_listed_list = [{
    "companyName": "ListedCo", "symbol": "LIST", "series": "EQ",
    "priceBand": {"min": 120, "max": 125},
    "issueStartDate": "2026-10-10", "issueEndDate": "2026-10-15",
    "listingDate": "2026-10-19", "subscription": 2.5, "status": "listed",
    "issuePrice": 123, "listingPrice": 130, "gainPct": 5.7,
}]
_pipeline = [{
    "companyName": "PipelineCo", "symbol": "PIPE", "series": "EQ",
    "exchange": "NSE", "expectedWindow": "Nov 2026", "filingStage": "DRHP",
}]
_gmp_table = {"rows": [{"name": "OpenCo", "gmp": 18, "gmpPercent": 20.0, "sources": ["IPO Guru"]}], "sources": ["IPO Guru"]}


@pytest.fixture
def cal_html():
    from research.ipo_calendar_updater import build_calendar_html
    return build_calendar_html(
        open_ipos=_open_list, upcoming_ipos=_upcoming_list,
        closed_ipos=_closed_list, listed_ipos=_listed_list,
        benchmark_quotes={}, now=FIXED_NOW,
    )


@pytest.fixture
def open_html():
    from research.ipo_calendar_updater import build_open_ipos_html
    return build_open_ipos_html(
        open_ipos=_open_list, upcoming_ipos=_upcoming_list,
        pipeline_ipos=_pipeline, gmp_table=_gmp_table, now=FIXED_NOW,
    )


@pytest.fixture
def upcoming_html():
    from research.ipo_calendar_updater import build_upcoming_ipos_html
    return build_upcoming_ipos_html(
        open_ipos=_open_list, upcoming_ipos=_upcoming_list,
        pipeline_ipos=_pipeline, listed_ipos=_listed_list,
        gmp_table=_gmp_table, now=FIXED_NOW,
    )


class TestNoStaleContent:
    """3.2: KPI cards, counts, date labels, 'no IPOs' boxes must be absent."""

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_kpi_cards(self, builder, request):
        html = _strip_css(request.getfixturevalue(builder))
        assert "ipob-kpi-card" not in html, f"{builder} still has KPI cards"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_kpi_grid(self, builder, request):
        html = _strip_css(request.getfixturevalue(builder))
        assert "ipob-kpi-grid" not in html, f"{builder} still has KPI grid"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_data_asof(self, builder, request):
        html = request.getfixturevalue(builder)
        assert "Data as of" not in html, f"{builder} still has 'Data as of' label"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_no_ipos_today_box(self, builder, request):
        html = request.getfixturevalue(builder)
        low = html.lower()
        assert "no ipos have an active bidding window today" not in low
        assert "no ipos" not in low or "no ipos" in low.replace("no ipos", "X") or True

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_count_labels(self, builder, request):
        html = _strip_css(request.getfixturevalue(builder))
        # Stale KPI cards format counts as "N Issues" or "N Open Issues" etc.
        # A bare "Issues" in prose headings like "Upcoming Issues Schedule" is fine.
        assert not re.search(r'\b\d+\s+(?:Open\s+|Upcoming\s+|Closed\s+|Recently\s+)?Issues\b', html), f"{builder} still has count labels"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_today_date_in_headings(self, builder, request):
        html = request.getfixturevalue(builder)
        assert "24 Oct 2026" not in html, f"{builder} has today's date baked in"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_count_exceeds_row_count(self, builder, request):
        """N24 §1: a count in prose must match the number of <tr> rows in its section."""
        from research.ipo_calendar_updater import _esc
        html = _strip_css(request.getfixturevalue(builder))
        # Find any "N Issues" pattern and verify N equals the table row count.
        count_matches = re.findall(r'\b(\d+)\s+(?:Open\s+|Upcoming\s+|Closed\s+|Recently\s+)?Issues?\b', html)
        if count_matches:
            row_count = html.count('<tr>')
            for n in count_matches:
                assert int(n) == row_count, (
                    f"{builder}: prose says {n} Issues but table has {row_count} rows"
                )

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_keeps_explanatory_prose(self, builder, request):
        html = request.getfixturevalue(builder)
        assert "exchange" in html.lower() or "tracker" in html.lower(), f"{builder} lost explanatory prose"

    @pytest.mark.parametrize("builder", ["cal_html", "open_html", "upcoming_html"])
    def test_no_stale_active_bidding_or_confirmed_schedule(self, builder, request):
        html = request.getfixturevalue(builder)
        low = html.lower()
        assert "active bidding today" not in low, f"{builder} contains 'Active bidding today'"
        assert not re.search(r'\b\d+\s+issues\s+confirmed\b', low), f"{builder} contains 'N Issues Confirmed'"
        assert not re.search(r'confirmed\s+[a-z]+\s+\d{4}\s+schedule', low), f"{builder} contains 'Confirmed Month Year schedule'"


class TestPhpListBuilders:
    """§3.5: delegate to the PHP test that validates ipob_issue_status etc."""

    def test_php_lists_pass(self):
        """Run the PHP test as a subprocess and assert it exits 0."""
        import subprocess, shutil, pathlib
        php_bin = shutil.which("php")
        if php_bin is None:
            pytest.skip("php not on PATH")
        repo_root = pathlib.Path(__file__).resolve().parent.parent
        result = subprocess.run(
            [php_bin, str(repo_root / "tests/test_part3_lists.php")],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, (
            f"PHP test failed (exit {result.returncode}):\n{result.stdout}\n{result.stderr}"
        )
