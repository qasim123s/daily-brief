"""ISSB Corner: one lecturette and one group discussion topic each day.
Topics are written by hand in data/issb_topics.json (not by AI), so the facts stay correct.
Ayaan's own topics come first; after the list ends it starts again from the top."""
import json
import os
from datetime import date

POOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "issb_topics.json")
START = date(2026, 12, 28)          # day 1 = first topic of each list


def topics_for(day):
    try:
        with open(POOL, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"  ! ISSB topics not found: {e}")
        return None
    n = (day - START).days
    out = {}
    for kind in ("lecturette", "gd"):
        items = data.get(kind) or []
        if items:
            i = n % len(items)
            out[kind] = {**items[i], "number": i + 1, "total": len(items)}
    return out or None
