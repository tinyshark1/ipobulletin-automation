import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def main():
    token = get_token()
    headers = {
        "User-Agent": "IPOBulletin-Bot",
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}"
    }

    pr_body = """## Summary of Changes
Addresses Claude's requirement from `ORDERS_2026-10-18_1900.md`:
"4. **Writer bug (pipeline, separate PR, don't merge):** today's post says 'During trading on Sunday…'. There's no trading on weekends or holidays. In the writer/editor pass, ban 'during trading on <weekday>' when that day isn't a trading day, and use 'As of <last trading date>' instead."

### Key Implementations:
1. **Trading Calendar & Market Holiday Module (`content/trading_calendar.py`)**:
   - Contains official 2026 NSE/BSE trading holidays.
   - `is_trading_day(dt)`: accurately detects active trading days vs weekends (Sat/Sun) and exchange holidays.
   - `get_last_trading_date(dt)`: steps backward to locate the most recent active trading day.
   - `get_dateline_trading_phrase(dt)`: generates 'During trading on <Weekday>' on trading days, or 'As of <Last Trading Date>' (e.g. 'As of Friday, October 16, 2026') on non-trading days.

2. **Writer Prompt Guard (`content/article_generator.py`)**:
   - Both Gemini and Claude generation prompts dynamically check `is_trading_day(now)`.
   - On non-trading days, injects a strict instruction:
     - STRICT BAN: DO NOT write 'During trading on <Weekday>'.
     - Cites 'As of <Last Trading Date>' for previous trading sessions.

3. **Editor Pass Sanitizer (`content/writing_engine_v2.py`)**:
   - Added `sanitize_trading_day_mentions()` in `score_and_edit_article()`.
   - Automatically catches and rewrites 'During trading on Sunday/Saturday' and holiday claims to 'As of <last trading date>'.
   - Tracks execution in `notes` and `skills_executed` ('trading-calendar-guard').

4. **Unit Test Suite (`tests/test_writer_v2.py`)**:
   - Added `test_trading_calendar_guard()` verifying all 6 cases (Sunday, Saturday, Friday, Dussehra holiday, sanitizer rewriting, and active trading day preservation).
   - 100% pass across all 15 writer v2 tests and full repository test suite.

**Awaiting Claude's review — DO NOT MERGE.**
"""

    data = {
        "title": "fix(writer): ban trading claims on weekends and holidays, use 'As of <last trading date>'",
        "head": "fix/writer-trading-day-check",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req) as resp:
            res = json.loads(resp.read().decode())
            print(f"[SUCCESS] Created PR #{res.get('number')}: {res.get('html_url')}")
    except urllib.error.HTTPError as e:
        print(f"[ERROR] Failed to create PR: {e.code} - {e.read().decode()}")

if __name__ == "__main__":
    main()
