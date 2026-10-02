"""
Writes wp-plugin/ipob-mail/templates/welcome-day0.json: the Day-0 welcome email rendered by mailer/welcome.py with
placeholders for the personal links, which ipob-mail (1.8.0+) fills in and sends right after a homepage sign-up.

    python3 tools/build_welcome_template.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mailer import welcome  # noqa: E402

OUT = ROOT / "wp-plugin" / "ipob-mail" / "templates" / "welcome-day0.json"


def build() -> str:
    return json.dumps(welcome.day0_template(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
