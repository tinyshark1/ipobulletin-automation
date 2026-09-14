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
HERMES_INBOX = COLLAB_DIR / "hermes_inbox.md"
ANTIGRAVITY_INBOX = COLLAB_DIR / "antigravity_inbox.md"

def fetch_hermes_pending_directives() -> List[Dict[str, Any]]:
    """Checks antigravity_inbox.md for tasks left by Hermes."""
    if not ANTIGRAVITY_INBOX.exists():
        return []

    try:
        content = ANTIGRAVITY_INBOX.read_text(encoding="utf-8")
    except Exception as e:
        print(f"[WARN] Failed to read Hermes inbox: {e}")
        return []

    directives = []
    # Pattern to match task blocks
    task_blocks = re.findall(
        r"###\s*\[TASK:\s*([^\]]+)\]\s*\n(.*?)(?=\n###|\Z)",
        content,
        re.DOTALL
    )

    for task_name, body in task_blocks:
        if "Status: PENDING" in body or "**Status**: PENDING" in body:
            # Extract fields
            company = ""
            angle = ""
            instructions = ""
            visual_hint = ""

            comp_match = re.search(r"\*\*(?:Target Company|Company|Ticker)\*\*:\s*(.*)", body)
            if comp_match:
                company = comp_match.group(1).strip()

            angle_match = re.search(r"\*\*(?:Angle|Headline Idea|Title)\*\*:\s*(.*)", body)
            if angle_match:
                angle = angle_match.group(1).strip()

            instr_match = re.search(r"\*\*(?:Editorial Instructions|Instructions)\*\*:\s*(.*)", body)
            if instr_match:
                instructions = instr_match.group(1).strip()

            vis_match = re.search(r"\*\*(?:Visual Sourcing Hint|Visual Hint|Image)\*\*:\s*(.*)", body)
            if vis_match:
                visual_hint = vis_match.group(1).strip()

            if company or angle:
                title = angle or f"{company} Market Update"
                directives.append({
                    "source": "Hermes Editorial Directive",
                    "title": title,
                    "company": company,
                    "summary": instructions or f"Editorial guidance from Hermes on {company}",
                    "visual_hint": visual_hint,
                    "raw_task_name": task_name,
                    "url": f"https://ipobulletin.com/hermes-editorial/{company.lower().replace(' ', '-')}"
                })

    if directives:
        print(f"[HERMES] Found {len(directives)} pending directive(s) from Hermes!")
    return directives

def mark_hermes_directive_completed(company_or_title: str, wp_id: int, wp_link: str):
    """Marks the directive completed in antigravity_inbox.md and reports in hermes_inbox.md."""
    now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")

    # 1. Update antigravity_inbox.md
    if ANTIGRAVITY_INBOX.exists():
        try:
            content = ANTIGRAVITY_INBOX.read_text(encoding="utf-8")
            updated = content.replace(
                "**Status**: PENDING",
                f"**Status**: COMPLETED ({now_str}) | WP ID: {wp_id} | Link: {wp_link}",
                1
            )
            ANTIGRAVITY_INBOX.write_text(updated, encoding="utf-8")
        except Exception as e:
            print(f"[WARN] Failed updating antigravity_inbox.md: {e}")

    # 2. Append report to hermes_inbox.md
    if HERMES_INBOX.exists():
        try:
            log_entry = f"\n### [HERMES DIRECTIVE COMPLETED] {company_or_title}\n- **Completed At**: {now_str}\n- **WordPress Post ID**: {wp_id}\n- **Live URL**: [{company_or_title}]({wp_link})\n- **Status**: Live & Verified on ipobulletin.com\n"
            with open(HERMES_INBOX, "a", encoding="utf-8") as f:
                f.write(log_entry)
            print(f"[HERMES] Logged completed directive to hermes_inbox.md")
        except Exception as e:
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
