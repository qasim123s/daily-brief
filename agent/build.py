"""Step 4: turn the stories into the newspaper website, keep an archive, and save the data."""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "templates")),
                  autoescape=select_autoescape(["html", "j2"]))


def _time(dt):
    return dt.astimezone(ZoneInfo(config.TIMEZONE)).strftime("%I:%M %p").lstrip("0") if dt else ""


def _past_editions(out, day, today_lead, today_count):
    """List of earlier editions for the left-side panel: date, top headline, story count."""
    days = sorted({f[:-5] for f in os.listdir(os.path.join(out, "archive")) if f.endswith(".html")} | {day},
                  reverse=True)[:60]
    items = []
    for d in days:
        headline, count = "", 0
        if d == day:
            headline, count = today_lead, today_count
        else:
            try:
                with open(os.path.join(out, "data", f"{d}.json"), encoding="utf-8") as f:
                    data = json.load(f)
                stories = data.get("stories", [])
                lead = next((x for x in stories if x.get("section") == "pakistan"), stories[0] if stories else None)
                headline = (lead or {}).get("headline", "")
                count = len(stories)
            except Exception:
                pass
        dt = datetime.strptime(d, "%Y-%m-%d")
        items.append({"date": d, "today": d == day, "weekday": dt.strftime("%a"),
                      "label": dt.strftime("%d %b").lstrip("0"), "month": dt.strftime("%B %Y"),
                      "headline": headline, "count": count})
    return items


def build(stories, hadith, engine, stats, issb=None, know=None):
    out = config.OUTPUT_DIR if os.path.isabs(config.OUTPUT_DIR) else os.path.join(ROOT, config.OUTPUT_DIR)
    for d in ("archive", "data"):
        os.makedirs(os.path.join(out, d), exist_ok=True)

    now = datetime.now(ZoneInfo(config.TIMEZONE))
    day = now.strftime("%Y-%m-%d")
    for s in stories:
        s["time"] = _time(s["published"]) if isinstance(s["published"], datetime) else ""
        if isinstance(s["published"], datetime):
            s["published"] = s["published"].isoformat()

    pak = [s for s in stories if s["section"] == "pakistan"]
    world = [s for s in stories if s["section"] == "world"]
    opinion = [s for s in stories if s["section"] == "opinion"]
    for n, s in enumerate(pak + world + opinion, 1):
        s["n"] = n
    cats = []
    for s in pak:
        if s["category"] not in cats:
            cats.append(s["category"])
    words = sum(len(s["summary"].split()) + sum(len(p.split()) for p in s["points"]) for s in stories)
    stats = {**stats, "chosen": len(stories), "read_min": max(1, round(words / 200))}

    with open(os.path.join(out, "data", f"{day}.json"), "w", encoding="utf-8") as f:
        json.dump({"date": day, "engine": engine, "stats": stats, "hadith": hadith, "issb": issb, "know": know,
                   "stories": stories}, f, ensure_ascii=False, indent=2)

    archive = _past_editions(out, day, pak[0]["headline"] if pak else "", len(stories))
    ctx = dict(paper=config.PAPER_NAME, tagline=config.PAPER_TAGLINE, day=day,
               date_long=now.strftime("%A, %d %B %Y"), updated=now.strftime("%I:%M %p").lstrip("0"),
               lead=pak[0] if pak else None, pak=pak[1:], world=world, opinion=opinion,
               cats=cats, hadith=hadith, issb=issb, know=know, engine=engine, stats=stats, archive=archive)
    tpl = env.get_template("paper.html.j2")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(tpl.render(**ctx, base=""))
    with open(os.path.join(out, "archive", f"{day}.html"), "w", encoding="utf-8") as f:
        f.write(tpl.render(**ctx, base="../"))
    open(os.path.join(out, ".nojekyll"), "w").close()
    print(f"   Saved {os.path.join(out, 'index.html')}")
