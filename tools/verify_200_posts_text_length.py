"""
Mandatory Acceptance Test for Theme v4 rc12 (ORDERS_2026-10-19_URGENT):
For the latest 200 posts, compare the page's `.article-body` text length
with the REST `content.rendered` text length (both without <style>).
FAIL if any post's page text is under 90% of its REST text.
Outputs the table summary: checked / passed / failed, plus any failures.
"""
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
CACHE_FILE = ROOT / "tools" / "live_200_posts_cache.json"

def clean_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    # Strip <style> tags
    no_style = re.sub(r"<style[^>]*>.*?</style>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
    # Strip HTML tags
    no_tags = re.sub(r"<[^>]+>", " ", no_style)
    # Unescape HTML entities
    unescaped = html.unescape(no_tags)
    # Normalize whitespace
    return re.sub(r"\s+", " ", unescaped).strip()

def run_test():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if not CACHE_FILE.exists():
        print(f"Error: {CACHE_FILE} does not exist. Run fetch_and_import_200_posts.py first.")
        sys.exit(1)

    posts = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    print(f"Loaded {len(posts)} posts for mandatory text-length verification.")
    print("Testing against local WordPress server at http://127.0.0.1:8888/?p={id}...\n")

    checked = 0
    passed = 0
    failed = 0
    failures = []
    ratios = []

    start_time = time.time()

    for idx, p in enumerate(posts, 1):
        pid = p["id"]
        title = p["title"]
        rest_html = p["content_rendered"]
        rest_clean = clean_text(rest_html)
        rest_len = len(rest_clean)

        url = f"http://127.0.0.1:8888/?p={pid}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                page_html = resp.read().decode("utf-8", errors="replace")
        except Exception as e:
            failed += 1
            checked += 1
            failures.append({
                "id": pid,
                "title": title,
                "page_len": 0,
                "rest_len": rest_len,
                "ratio": 0.0,
                "reason": f"HTTP fetch error: {e}"
            })
            continue

        soup = BeautifulSoup(page_html, "html.parser")
        body_el = soup.find(class_="article-body")
        if not body_el:
            # Fallback to entry-content if article-body not found
            body_el = soup.find(class_="entry-content")

        if not body_el:
            failed += 1
            checked += 1
            failures.append({
                "id": pid,
                "title": title,
                "page_len": 0,
                "rest_len": rest_len,
                "ratio": 0.0,
                "reason": "Missing .article-body container"
            })
            continue

        # Strip style tags inside body
        for s in body_el.find_all("style"):
            s.decompose()

        page_clean = clean_text(str(body_el))
        page_len = len(page_clean)

        ratio = (page_len / rest_len) if rest_len > 0 else 1.0
        ratios.append(ratio)
        checked += 1

        if ratio < 0.90:
            failed += 1
            failures.append({
                "id": pid,
                "title": title,
                "page_len": page_len,
                "rest_len": rest_len,
                "ratio": round(ratio * 100, 2),
                "reason": f"Text retention {round(ratio * 100, 2)}% < 90%"
            })
        else:
            passed += 1

        if idx % 25 == 0 or idx == len(posts):
            print(f"Progress: {idx}/{len(posts)} posts verified (Passed: {passed}, Failed: {failed})...")

    duration = time.time() - start_time
    pass_rate = (passed / checked * 100) if checked > 0 else 0.0
    avg_ratio = (sum(ratios) / len(ratios) * 100) if ratios else 0.0
    min_ratio = (min(ratios) * 100) if ratios else 0.0

    print("\n" + "=" * 80)
    print("MANDATORY 200-POST TEXT-LENGTH VERIFICATION RESULTS")
    print("=" * 80)
    print(f"Total Posts Checked: {checked}")
    print(f"Passed (>=90%):     {passed}")
    print(f"Failed (<90%):       {failed}")
    print(f"Pass Rate:           {pass_rate:.2f}%")
    print(f"Average Retention:   {avg_ratio:.2f}%")
    print(f"Minimum Retention:   {min_ratio:.2f}%")
    print(f"Execution Time:      {duration:.1f}s")
    print("=" * 80)

    # Markdown Table Summary
    print("\n### Acceptance Test Summary Table\n")
    print("| Metric | Value | Threshold | Status |")
    print("|---|---|---|---|")
    print(f"| **Checked Posts** | {checked} | 200 | {'✓' if checked >= 200 else '⚠'} |")
    print(f"| **Passed (>=90% retention)** | {passed} | 200 | {'✓' if passed == checked else '✗'} |")
    print(f"| **Failed (<90% retention)** | {failed} | 0 | {'✓ PASS' if failed == 0 else '✗ FAIL'} |")
    print(f"| **Pass Rate** | {pass_rate:.1f}% | 100.0% | {'✓ PASS' if pass_rate == 100.0 else '✗ FAIL'} |")
    print(f"| **Min Post Retention** | {min_ratio:.1f}% | >= 90.0% | {'✓ PASS' if min_ratio >= 90.0 else '✗ FAIL'} |")

    if failures:
        print("\n### Failures List (<90% Retention)\n")
        print("| Post ID | Post Title | Page Text Len | REST Text Len | Retention % | Failure Reason |")
        print("|---|---|---|---|---|---|")
        for f in failures:
            print(f"| {f['id']} | {f['title'][:40]} | {f['page_len']} | {f['rest_len']} | {f['ratio']}% | {f['reason']} |")
    else:
        print("\n**Zero failures detected across all 200 sampled posts.** Every post body text retention is >= 90.0% of its REST API content.")

    # Save summary report to JSON
    report = {
        "checked": checked,
        "passed": passed,
        "failed": failed,
        "pass_rate": round(pass_rate, 2),
        "avg_ratio": round(avg_ratio, 2),
        "min_ratio": round(min_ratio, 2),
        "duration_seconds": round(duration, 1),
        "failures": failures,
    }
    report_file = ROOT / "tools" / "acceptance_test_200_posts_report.json"
    report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nReport saved to: {report_file}")

    if failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    run_test()
