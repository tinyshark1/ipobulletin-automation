"""Extract Appendix A and Appendix B from 2026-10-14_MASTER_BRIEF.md into their respective files."""
import os

brief_path = os.path.join("h-a-exchange", "claude-notes", "2026-10-14_MASTER_BRIEF.md")
with open(brief_path, "r", encoding="utf-8") as f:
    text = f.read()

app_a_marker = "# APPENDIX A: Handoff of 10 Oct (full)"
app_b_marker = "# APPENDIX B: Skills and roles (full)"

idx_a = text.find(app_a_marker)
idx_b = text.find(app_b_marker)

if idx_a != -1 and idx_b != -1:
    app_a_content = text[idx_a:idx_b].strip()
    app_b_content = text[idx_b:].strip()

    target_a = os.path.join("h-a-exchange", "claude-notes", "2026-10-10_HANDOFF_TO_ANTIGRAVITY.md")
    target_b = os.path.join("h-a-exchange", "claude-notes", "2026-10-10_SKILLS_AND_ROLES.md")

    with open(target_a, "w", encoding="utf-8") as f:
        f.write(app_a_content + "\n")
    print(f"Wrote {target_a} ({len(app_a_content)} chars)")

    with open(target_b, "w", encoding="utf-8") as f:
        f.write(app_b_content + "\n")
    print(f"Wrote {target_b} ({len(app_b_content)} chars)")
else:
    print(f"Error: markers not found (idx_a={idx_a}, idx_b={idx_b})")
