from content.empty_rows import drop_empty_rows, is_empty_value
from tools import clean_empty_rows as cer

TD = '<td style="padding: 9px">{}</td>'


def row(label, *vals):
    return "<tr>" + TD.format(label) + "".join(TD.format(v) for v in vals) + "</tr>"


def table(*rows):
    return '<table><thead><tr><th>Parameter</th><th>Value</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def test_placeholders_are_empty():
    for v in ("N/A (Specific data not provided)", "N/A", "n/a", "NA", "Not provided", "Data not available",
              "—", "-", "", "Not available (N/A)", "Specific data not provided"):
        assert is_empty_value(v), v
    for v in ("Pending official confirmation", "₹1,250 crore", "October 24, 2026", "Nagpur", "NSE, BSE"):
        assert not is_empty_value(v), v


def test_vedanta_style_rows_are_dropped_real_rows_kept():
    html = table(row("Revenue", "₹1,50,000 crore"), row("EBITDA margin", "N/A (Specific data not provided)"),
                 row("Net debt", "N/A (Specific data not provided)"), row("Listing", "Pending official confirmation"))
    out, n = drop_empty_rows(html)
    assert n == 2 and "N/A" not in out and "Revenue" in out and "Pending official confirmation" in out
    assert "<th>Parameter</th>" in out


def test_table_with_no_data_left_is_removed_with_wrapper():
    html = ('<p>a</p><div class="table-responsive-wrapper" style="x">'
            + table(row("P/E", "N/A"), row("ROE", "Not available")) + "</div><p>b</p>")
    out, n = drop_empty_rows(html)
    assert n == 2 and "<table" not in out and "table-responsive-wrapper" not in out and out == "<p>a</p><p>b</p>"


def test_multi_column_row_dropped_only_if_all_values_empty():
    html = table(row("Peer A", "N/A", "N/A"), row("Peer B", "24.1x", "N/A"))
    out, n = drop_empty_rows(html)
    assert n == 1 and "Peer B" in out and "Peer A" not in out


def test_no_tables_unchanged():
    assert drop_empty_rows("<p>N/A</p>") == ("<p>N/A</p>", 0)


def test_tool_dry_run_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(cer, "LOG_FILE", tmp_path / "log.jsonl")
    body = table(row("Revenue", "₹10 crore"), row("EBITDA", "N/A (Specific data not provided)"))
    get = lambda u: {"id": 4667, "title": {"raw": "Vedanta"}, "content": {"raw": body}, "link": "l"}
    posts = []
    cer.main(["--post-ids", "4667"], get=get, post=lambda u, b: posts.append((u, b)))
    assert posts == [] and '"action": "planned"' in (tmp_path / "log.jsonl").read_text(encoding="utf-8")
    cer.main(["--post-ids", "4667", "--execute"], get=get, post=lambda u, b: posts.append((u, b)))
    assert len(posts) == 1 and posts[0][0].endswith("/posts/4667") and "N/A" not in posts[0][1]["content"]
