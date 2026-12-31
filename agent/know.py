"""World Knowledge: one hand-written topic each day (data/world_topics.json).
Topics are written and fact-checked by hand, not by AI, so the facts stay correct.
After the list ends it starts again from the top."""
import json
import os
from datetime import date

POOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "world_topics.json")
START = date(2026, 12, 31)          # day 1 = first topic


def topic_for(day):
    try:
        with open(POOL, encoding="utf-8") as f:
            items = json.load(f).get("topics") or []
    except Exception as e:
        print(f"  ! World Knowledge topics not found: {e}")
        return None
    if not items:
        return None
    i = (day - START).days % len(items)
    return {**items[i], "number": i + 1, "total": len(items)}
