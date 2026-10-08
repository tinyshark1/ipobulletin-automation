"""
Tri-Agent Collaboration Bus for IPOBulletin.com.
Connects Hermes (Research), Claude (Creative/Visual), and Antigravity (Systems).
Manages inboxes, message passing, handoffs, and status monitoring.
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

BASE_DIR = Path(__file__).resolve().parent
COLLAB_DIR = BASE_DIR / "collaboration"
EXCHANGE_DIR = BASE_DIR / "h-a-exchange"
HANDOFF_FILE = EXCHANGE_DIR / "handoff.json"
TRACKER_FILE = EXCHANGE_DIR / "tracker.json"   # automatic state; handoff.json holds open_items only

AGENTS = ["hermes", "claude", "antigravity"]

INBOXES = {
    "hermes": COLLAB_DIR / "inbox_hermes.md",
    "claude": COLLAB_DIR / "inbox_claude.md",
    "antigravity": COLLAB_DIR / "inbox_antigravity.md",
}

LEGACY_INBOXES = {
    "hermes": COLLAB_DIR / "hermes_inbox.md",
    "antigravity": COLLAB_DIR / "antigravity_inbox.md",
}

def get_now_ist() -> str:
    """Returns formatted IST timestamp."""
    return datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")

def init_inboxes():
    """Ensures all inboxes exist."""
    COLLAB_DIR.mkdir(parents=True, exist_ok=True)
    EXCHANGE_DIR.mkdir(parents=True, exist_ok=True)
    
    headers = {
        "hermes": "# Hermes Inbox\n*Research & Editorial Directives*\n\n---\n",
        "claude": "# Claude Inbox\n*Visual Production, Theme Styling & Creative Systems*\n\n---\n",
        "antigravity": "# Antigravity Inbox\n*Systems Engineering, Automation & Deployment*\n\n---\n"
    }
    
    for agent, path in INBOXES.items():
        if not path.exists():
            path.write_text(headers[agent], encoding="utf-8")

def send_message(sender: str, recipient: str, subject: str, body: str, priority: str = "NORMAL") -> bool:
    """Sends a structured message from one agent to another."""
    sender = sender.lower()
    recipient = recipient.lower()
    
    if sender not in AGENTS:
        print(f"[ERROR] Unknown sender '{sender}'. Must be one of: {AGENTS}")
        return False
    if recipient not in AGENTS:
        print(f"[ERROR] Unknown recipient '{recipient}'. Must be one of: {AGENTS}")
        return False

    init_inboxes()
    inbox_path = INBOXES[recipient]
    
    now_str = get_now_ist()
    p_badge = f" [{priority.upper()}]" if priority.upper() != "NORMAL" else ""
    
    entry = f"""
### [MSG from {sender.upper()}]{p_badge} {subject}
- **Sent At:** {now_str}
- **From:** {sender.capitalize()}
- **To:** {recipient.capitalize()}
- **Content:**
{body.strip()}

---
"""
    try:
        with open(inbox_path, "a", encoding="utf-8") as f:
            f.write(entry)
        
        if recipient in LEGACY_INBOXES and LEGACY_INBOXES[recipient].exists():
            with open(LEGACY_INBOXES[recipient], "a", encoding="utf-8") as f:
                f.write(entry)
                
        print(f"[OK] Message posted from {sender} to {recipient} ({inbox_path.name})")
        update_bus_state(sender, f"Sent message to {recipient}: '{subject[:40]}'")
        return True
    except Exception as e:
        print(f"[ERROR] Failed posting message: {e}")
        return False

def read_inbox(agent: str):
    """Reads latest messages from an agent's inbox."""
    agent = agent.lower()
    if agent not in AGENTS:
        print(f"[ERROR] Unknown agent '{agent}'. Must be one of: {AGENTS}")
        return
    
    inbox_path = INBOXES.get(agent)
    if not inbox_path or not inbox_path.exists():
        inbox_path = LEGACY_INBOXES.get(agent)
        
    if not inbox_path or not inbox_path.exists():
        print(f"[INFO] No inbox found for {agent}.")
        return

    content = inbox_path.read_text(encoding="utf-8")
    print("=" * 60)
    print(f"  INBOX FOR {agent.upper()} ({inbox_path.name})")
    print("=" * 60)
    print(content[-2500:] if len(content) > 2500 else content)

def update_bus_state(agent: str, action: str):
    """Updates the automatic tracker (tracker.json); never rewrites handoff.json."""
    try:
        data = json.loads(TRACKER_FILE.read_text(encoding="utf-8")) if TRACKER_FILE.exists() else {}
        data["last_updated_by"] = agent
        data["last_updated_at"] = get_now_ist()
        data["last_action"] = action
        TRACKER_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass

def show_status():
    """Displays the Tri-Agent Triumvirate status board."""
    print("=" * 70)
    print("  IPOBULLETIN.COM — TRI-AGENT COLLABORATION BUS")
    print("=" * 70)
    print(f"Current Time: {get_now_ist()}\n")
    print("ROLES & STATUS:")
    print("  • HERMES      : Senior Financial Analyst & Research Lead")
    print("  • CLAUDE      : Visual Production & Creative Systems Architect")
    print("  • ANTIGRAVITY : Lead Systems Engineer & Live Pipeline Operator\n")
    
    init_inboxes()
    for agent, path in INBOXES.items():
        size = path.stat().st_size if path.exists() else 0
        print(f"  Inbox [{agent.upper():12}]: {path.name:22} ({size:,} bytes)")

    if HANDOFF_FILE.exists():
        try:
            data = json.loads(HANDOFF_FILE.read_text(encoding="utf-8"))
            last_pub = data.get("recent_publishes", [{}])[0]
            if last_pub:
                print(f"\nLAST PUBLISHED ARTICLE:")
                print(f"  Title: {last_pub.get('title')}")
                print(f"  Link : {last_pub.get('link')}")
                print(f"  Time : {last_pub.get('time')}")
        except Exception:
            pass
    print("=" * 70)

def main():
    parser = argparse.ArgumentParser(description="Tri-Agent Collaboration Bus CLI")
    subparsers = parser.add_subparsers(dest="command")
    
    send_parser = subparsers.add_parser("send", help="Send a message to an agent inbox")
    send_parser.add_argument("--from", dest="sender", required=True, choices=AGENTS)
    send_parser.add_argument("--to", dest="recipient", required=True, choices=AGENTS)
    send_parser.add_argument("--subject", required=True, help="Subject line")
    send_parser.add_argument("--body", required=True, help="Message body")
    send_parser.add_argument("--priority", default="NORMAL", choices=["NORMAL", "HIGH", "URGENT"])
    
    read_parser = subparsers.add_parser("read", help="Read messages in an agent inbox")
    read_parser.add_argument("--agent", required=True, choices=AGENTS)
    
    subparsers.add_parser("status", help="Show Tri-Agent Collaboration status")
    
    args = parser.parse_args()
    
    if args.command == "send":
        send_message(args.sender, args.recipient, args.subject, args.body, args.priority)
    elif args.command == "read":
        read_inbox(args.agent)
    elif args.command == "status" or not args.command:
        show_status()

if __name__ == "__main__":
    main()
