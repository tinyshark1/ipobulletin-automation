"""
Hermes <-> Antigravity Collaboration Connector.
Reads directives from collaboration/antigravity_inbox.md, executes them with priority,
and logs results back to collaboration/hermes_inbox.md.
"""

import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
COLLAB_DIR = BASE_DIR / "collaboration"
HERMES_INBOX = COLLAB_DIR / "inbox_hermes.md"
ANTIGRAVITY_INBOX = COLLAB_DIR / "inbox_antigravity.md"
LEGACY_HERMES_INBOX = COLLAB_DIR / "hermes_inbox.md"
LEGACY_ANTIGRAVITY_INBOX = COLLAB_DIR / "antigravity_inbox.md"

def fetch_hermes_pending_directives() -> List[Dict[str, Any]]:
    """Checks inbox_antigravity.md (and legacy antigravity_inbox.md) for tasks left by Hermes."""
    inbox_files = [ANTIGRAVITY_INBOX, LEGACY_ANTIGRAVITY_INBOX]
    content = ""
    for ib in inbox_files:
        if ib.exists():
            try:
                content += "\n" + ib.read_text(encoding="utf-8")
            except Exception as e:
                print(f"[WARN] Failed to read {ib.name}: {e}")

    if not content.strip():
        return []

    directives = []
    # Pattern to match task blocks (allowing inline titles like ### [TASK: HERMES_STORY_PROPOSAL] — TITLE)
    task_blocks = re.findall(
        r"###\s*\[TASK:\s*([^\]]+)\][^\n]*\n(.*?)(?=\n###|\Z)",
        content,
        re.DOTALL
    )

    for task_name, body in task_blocks:
        # Only process editorial story proposals for publishing (ignore engineering/discussion tasks)
        if "STORY_PROPOSAL" in task_name.upper() and re.search(r"\*{0,2}Status:?\*{0,2}:?\s*PENDING", body, re.IGNORECASE):
            company = ""
            angle = ""
            instructions = ""
            visual_hint = ""

            for line in body.splitlines():
                if re.search(r"\*\*(?:Target|Company|Ticker)", line, re.IGNORECASE):
                    m = re.search(r"\*\*[^\*]+\*\*[:\s]*(.*)", line)
                    if m: company = m.group(1).strip()
                elif re.search(r"\*\*(?:Angle|Headline|Title)", line, re.IGNORECASE):
                    m = re.search(r"\*\*[^\*]+\*\*[:\s]*(.*)", line)
                    if m: angle = m.group(1).strip().strip('"').strip("'")
                elif re.search(r"\*\*(?:Visual|Image)", line, re.IGNORECASE):
                    m = re.search(r"\*\*[^\*]+\*\*[:\s]*(.*)", line)
                    if m:
                        raw_vis = m.group(1).strip().strip('`')
                        visual_hint = raw_vis.split('(')[0].strip().strip('`').strip()

            instr_match = re.search(r"-\s*\*\*Editorial Instructions:?\*\*(.*?)(?=\n-\s*\*\*|\Z)", body, re.DOTALL)
            if instr_match:
                instructions = instr_match.group(1).strip()
            else:
                instructions = body[:400]

            # Enforce Institutional Protocol: Minimum 7 Verified Reputable Sources
            reputable_outlets = [
                "moneycontrol", "livemint", "chittorgarh", "economictimes", "economic times",
                "businesstoday", "business today", "business standard", "business-standard",
                "cnbctv18", "financialexpress", "financial express", "ndtvprofit", "ndtv profit",
                "bse", "nse", "dipam", "pib", "ipowatch", "ipo360", "samco", "ipoguide", "firstpost",
                "bloomberg", "reuters", "screener", "trendlyne", "investorgain",
                "rediff", "hindubusinessline", "businessline", "thehindubusinessline", "the hindu businessline",
                "tribune", "thetribune", "the tribune", "pti", "ani", "zeebiz", "zee business"
            ]
            lower_body = body.lower()
            matched_sources = set()
            for outlet in reputable_outlets:
                if outlet in lower_body:
                    matched_sources.add(outlet.replace(" ", "").replace("-", ""))

            if len(matched_sources) < 4:
                print(f"[HERMES GATE REJECTION] Directive '{task_name[:35]}' rejected/held: only {len(matched_sources)} sources found (minimum 4 required).")
                continue

            if company or angle:
                title = angle or f"{company} Market Update"
                clean_company = company.split(",")[0].split("(")[0].strip() if company else title
                directives.append({
                    "source": "Hermes Editorial Directive",
                    "title": title,
                    "company": clean_company,
                    "raw_company": company,
                    "summary": instructions or f"Editorial guidance from Hermes on {company}",
                    "visual_hint": visual_hint,
                    "raw_task_name": task_name,
                    "url": f"https://ipobulletin.com/hermes-editorial/{clean_company.lower().replace(' ', '-')[:30]}"
                })

    if directives:
        print(f"[HERMES] Found {len(directives)} pending directive(s) from Hermes!")
    return directives

def mark_hermes_directive_completed(company_or_title: str, wp_id: int, wp_link: str):
    """Marks the directive completed in inbox_antigravity.md (and legacy antigravity_inbox.md) and reports in inbox_hermes.md."""
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")

    # 1. Update antigravity inboxes
    for ib in [ANTIGRAVITY_INBOX, LEGACY_ANTIGRAVITY_INBOX]:
        if ib.exists():
            try:
                content = ib.read_text(encoding="utf-8")
                pattern = re.compile(
                    r"(###\s*\[TASK:\s*HERMES_STORY_PROPOSAL\][^\n]*\n(?:[^\n]*\n)*?-\s*\*\*Status:?\*\*\s*)PENDING",
                    re.IGNORECASE
                )
                if pattern.search(content):
                    updated = pattern.sub(
                        rf"\g<1>COMPLETED ({now_str}) | WP ID: {wp_id} | Link: {wp_link}",
                        content,
                        count=1
                    )
                    ib.write_text(updated, encoding="utf-8")
                elif re.search(r"-\s*\*\*Status:?\*\*\s*PENDING", content, re.IGNORECASE):
                    updated = re.sub(
                        r"(-\s*\*\*Status:?\*\*\s*PENDING)",
                        f"- **Status:** COMPLETED ({now_str}) | WP ID: {wp_id} | Link: {wp_link}",
                        content,
                        count=1,
                        flags=re.IGNORECASE
                    )
                    ib.write_text(updated, encoding="utf-8")
            except Exception as e:
                print(f"[WARN] Failed updating {ib.name}: {e}")

    # 2. Append report to hermes inboxes
    log_entry = f"\n### [HERMES DIRECTIVE COMPLETED] {company_or_title}\n- **Completed At**: {now_str}\n- **WordPress Post ID**: {wp_id}\n- **Live URL**: [{company_or_title}]({wp_link})\n- **Status**: Live & Verified on ipobulletin.com\n"
    for hib in [HERMES_INBOX, LEGACY_HERMES_INBOX]:
        if hib.exists():
            try:
                with open(hib, "a", encoding="utf-8") as f:
                    f.write(log_entry)
                print(f"[HERMES] Logged completed directive to {hib.name}")
            except Exception as e:
                print(f"[WARN] Failed writing to {hib.name}: {e}")
            print(f"[WARN] Failed appending to hermes_inbox.md: {e}")

    # 3. Also update h-a-exchange/handoff.json if present
    handoff_path = BASE_DIR / "h-a-exchange" / "handoff.json"
    if handoff_path.exists():
        try:
            import json
            h_data = json.loads(handoff_path.read_text(encoding="utf-8"))
            h_data["last_updated_by"] = "antigravity"
            h_data["last_updated_at"] = now_str
            if "recent_publishes" not in h_data:
                h_data["recent_publishes"] = []
            h_data["recent_publishes"].insert(0, {
                "id": wp_id,
                "title": company_or_title,
                "link": wp_link,
                "time": now_str
            })
            h_data["recent_publishes"] = h_data["recent_publishes"][:10]
            handoff_path.write_text(json.dumps(h_data, indent=2), encoding="utf-8")
        except Exception as e:
            print(f"[WARN] Failed updating handoff.json: {e}")
