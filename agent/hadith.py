"""Hadith of the day: one authentic hadith (Sahih al-Bukhari / Sahih Muslim) with its reference.
The text is shown exactly as in the source translation. It is never rewritten by AI.
The order is mixed once, then one hadith is shown per day, with no repeats until the list is used up."""
import json
import os
import random
from datetime import date

POOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hadith_pool.json")
START = date(2026, 1, 1)


def hadith_for(day):
    try:
        with open(POOL, encoding="utf-8") as f:
            pool = json.load(f)
    except Exception as e:
        print(f"  ! Hadith list not found: {e}")
        return None
    if not pool:
        return None
    order = list(range(len(pool)))
    random.Random(1447).shuffle(order)            # fixed order, so each day is predictable
    h = pool[order[(day - START).days % len(pool)]]
    return {**h, "reference": f'{h["collection"]} {h["number"]}',
            "in_book_ref": f'Book {h["book"]}, Hadith {h["in_book"]}'}
