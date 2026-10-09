"""
Writes the evergreen IPO-education bank (research/evergreen_bank.py) as JSON for the WordPress observer (L2,
ipob-publisher 1.4.0), which ships it inside the plugin so it never needs GitHub to write a fallback guide.
tests/test_wp_observer.py fails when the JSON and the Python bank drift apart.

    python tools/export_evergreen_bank.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "wp-plugin" / "ipob-publisher" / "data" / "evergreen-bank.json"


def bank_json() -> str:
    from research import evergreen_bank as E
    data = {"repeat_days": E.REPEAT_DAYS, "category": E.CATEGORY, "brief": E.BRIEF,
            "topics": [{"id": E.topic_id(t), "topic": t, "title": h} for t, h in E.TOPICS]}
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(bank_json(), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(json.loads(bank_json())['topics'])} topics")
