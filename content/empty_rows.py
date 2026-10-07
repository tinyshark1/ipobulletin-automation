"""Drop table rows that carry no data ("N/A (Specific data not provided)", "Not available", "—", empty).

A row is dropped when every cell after the label cell is empty or a no-data placeholder. Header rows (<th> only)
are kept. A table left with no data rows is removed entirely (with its responsive wrapper, if any).
Rows like "Pending official confirmation" are real information and are kept.
"""
import re

_EMPTY = re.compile(
    r"^\s*(?:"
    r"n\s*/?\s*a\.?|n\.a\.|na|nil data|"
    r"(?:specific\s+)?(?:data\s+)?not\s+(?:provided|available)|"
    r"(?:data\s+)?unavailable|no\s+data(?:\s+available)?|"
    r"[-–—]+|\?"
    r")?\s*(?:\((?:[^)]*not\s+(?:provided|available)[^)]*|n/?a)\))?\s*\.?\s*$",
    re.I,
)
_ROW = re.compile(r"<tr\b[^>]*>[\s\S]*?</tr>", re.I)
_CELL = re.compile(r"<t([dh])\b[^>]*>([\s\S]*?)</t\1>", re.I)
_TABLE = re.compile(r"<table\b[\s\S]*?</table>", re.I)
_WRAPPED = re.compile(r'<div class="table-responsive-wrapper"[^>]*>\s*(<table\b[\s\S]*?</table>)\s*</div>', re.I)


def _text(cell_html: str) -> str:
    t = re.sub(r"<[^>]+>", " ", cell_html)
    t = t.replace("&nbsp;", " ").replace("&#8212;", "—").replace("&mdash;", "—").replace("&ndash;", "–")
    return re.sub(r"\s+", " ", t).strip()


def is_empty_value(text: str) -> bool:
    return bool(_EMPTY.match(text or ""))


def _row_is_empty(row_html: str) -> bool:
    cells = _CELL.findall(row_html)
    if len(cells) < 2 or all(kind.lower() == "h" for kind, _ in cells):
        return False
    return all(is_empty_value(_text(c)) for _, c in cells[1:])


def _has_data_rows(table_html: str) -> bool:
    return any(any(k.lower() == "d" for k, _ in _CELL.findall(r)) for r in _ROW.findall(table_html))


def drop_empty_rows(html: str):
    """Return (html, number_of_rows_dropped)."""
    if not html or "<tr" not in html.lower():
        return html, 0
    dropped = 0

    def clean_table(m):
        nonlocal dropped
        tbl = m.group(0)

        def row(r):
            nonlocal dropped
            if _row_is_empty(r.group(0)):
                dropped += 1
                return ""
            return r.group(0)

        tbl = _ROW.sub(row, tbl)
        return tbl if _has_data_rows(tbl) else ""

    out = _TABLE.sub(clean_table, html)
    out = re.sub(r'<div class="table-responsive-wrapper"[^>]*>\s*</div>', "", out)
    return out, dropped
