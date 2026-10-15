"""Tool to create GitHub issues for Master Brief sections 1-8 if GITHUB_TOKEN is provided."""
import os
import requests

ISSUES = [
    {
        "title": "Section 1: Discard GA4 Theme v3.7.4 (Single Tag via Site Kit)",
        "body": "Confirm theme v3.7.4 is discarded and single GA4 tag GT-T5JNTPMZ remains via Site Kit.\n\nStatus: Done."
    },
    {
        "title": "Section 2: Cut GitHub Actions minutes (<1,800 min/month)",
        "body": "Optimize workflows, shallow checkouts, pip cache, early-exit pace check, merge daily maintenance.\n\nStatus: Review (PR open)."
    },
    {
        "title": "Section 3: Review Fixes (Schema Duplicates, 14-day Dedupe, Recovery Gates, L1 Outcome)",
        "body": "Fix schema duplicates (defer to AIOSEO), set 14-day dedupe for evergreen bank, enforce 48h same-company gate in recovery, report L1 outcome.\n\nStatus: Doing."
    },
    {
        "title": "Section 4: Remove Pollinations from Codebase",
        "body": "Remove pollinations provider, config, env vars, fork reference. Gemini/Vertex sole image provider.\n\nStatus: To do."
    },
    {
        "title": "Section 5: Thumbnail Concrete-Scene Patch",
        "body": "Add is_concrete() filter in media/company_profile.py to reject abstract product scenes. Re-generate Jio #5143 & Black Opal #4781.\n\nStatus: To do."
    },
    {
        "title": "Section 6: SEO (P0-A) and Views Drop (P0-B)",
        "body": "Audit 64 noindex pages, sitemaps cleanup, internal linking hubs, duplicate pairs 301 retirement.\n\nStatus: To do."
    },
    {
        "title": "Section 7: Reliability (P1) and Data (P2)",
        "body": "Gemini free-tier quota analysis, error budgets, feed health checks.\n\nStatus: To do."
    },
    {
        "title": "Section 8: Auditing & Operational Playbook",
        "body": "Daily audit reports, watchdog monitoring, incident checklists.\n\nStatus: To do."
    }
]

def main():
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    repo = os.getenv("GITHUB_REPOSITORY", "tinyshark1/ipobulletin-automation")
    if not token:
        print("[INFO] GITHUB_TOKEN not set. List of 8 issues prepared for manual creation or when token provided:")
        for idx, iss in enumerate(ISSUES, 1):
            print(f"\nIssue #{idx}: {iss['title']}\n{iss['body']}")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }
    url = f"https://api.github.com/repos/{repo}/issues"
    for iss in ISSUES:
        resp = requests.post(url, json=iss, headers=headers)
        if resp.status_code == 201:
            print(f"[CREATED] {iss['title']} -> {resp.json().get('html_url')}")
        else:
            print(f"[FAILED] {iss['title']}: {resp.status_code} - {resp.text}")

if __name__ == "__main__":
    main()
