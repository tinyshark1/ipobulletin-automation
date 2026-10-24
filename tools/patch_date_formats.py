"""Patch date formatting to be cross-platform (Windows & Linux)."""
from pathlib import Path

brief_path = Path("mailer/brief.py")
content = brief_path.read_text(encoding="utf-8")
content = content.replace("brief['date'].strftime('%-d %b')", "f\"{brief['date'].day} {brief['date'].strftime('%b')}\"")
content = content.replace("week_start.strftime('%-d %b')", "f\"{week_start.day} {week_start.strftime('%b')}\"")
content = content.replace("brief['date'].strftime('%-d %B %Y')", "f\"{brief['date'].day} {brief['date'].strftime('%B %Y')}\"")
content = content.replace('brief["date"].strftime("%A, %-d %B %Y")', 'f"{brief[\'date\'].strftime(\'%A\')}, {brief[\'date\'].day} {brief[\'date\'].strftime(\'%B %Y\')}"')
brief_path.write_text(content, encoding="utf-8")
print("Patched mailer/brief.py")

alerts_path = Path("mailer/event_alerts.py")
content = alerts_path.read_text(encoding="utf-8")
content = content.replace('alert["date"].strftime("%A, %-d %B %Y")', 'f"{alert[\'date\'].strftime(\'%A\')}, {alert[\'date\'].day} {alert[\'date\'].strftime(\'%B %Y\')}"')
alerts_path.write_text(content, encoding="utf-8")
print("Patched mailer/event_alerts.py")
