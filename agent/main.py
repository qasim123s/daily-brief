"""Run the whole agent:
    python -m agent.main          real news
    python -m agent.main --demo   sample data (no internet needed) to preview the design"""
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import ai, build, clean, config, fetch, hadith, issb, know

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_demo():
    with open(os.path.join(ROOT, "sample", "demo_items.json"), encoding="utf-8") as f:
        items = json.load(f)
    now = datetime.now(timezone.utc)
    out = config.OUTPUT_DIR if os.path.isabs(config.OUTPUT_DIR) else os.path.join(ROOT, config.OUTPUT_DIR)
    shutil.copytree(os.path.join(ROOT, "sample", "img"), os.path.join(out, "demo_img"), dirs_exist_ok=True)
    for it in items:
        it["published"] = now
        if it.get("image"):
            it["image"] = "demo_img/" + os.path.basename(it["image"])
    return items


def to_story(section, group, written):
    clusters = group["clusters"]
    items = [i for c in clusters for i in c["items"]]
    main = max(items, key=lambda i: len(i["body"]))
    w = written or {}
    links, seen = [], set()
    for i in items:
        if i["link"] and i["link"] not in seen:
            seen.add(i["link"])
            links.append({"source": i["source"], "url": i["link"]})
    image = main.get("image") or next((i["image"] for i in items if i.get("image")), None)
    summary = (w.get("summary") or "").strip() or clean.first_words(ai._merged_text(clusters, 4000), 110)
    category = group.get("category")
    if section == "world":
        category = "World"
    elif section == "opinion":
        category = "Opinion"
    elif category not in ai.CATEGORIES:
        category = ai._guess_category(main["title"] + " " + main["body"][:300])
    return {
        "section": section, "category": category, "importance": group.get("importance", 6),
        "headline": (w.get("headline") or "").strip() or main["title"],
        "summary": summary,
        "points": [p.strip() for p in (w.get("points") or []) if isinstance(p, str) and p.strip()][:4],
        "why": (w.get("why") or "").strip() if section != "opinion" else "",
        "image": image, "links": links[:6],
        "sources": sorted({i["source"] for i in items}),
        "parts": len(items), "writer": next((i["author"] for i in items if i.get("author")), ""),
        "published": max((i["published"] for i in items if i.get("published")), default=None),
    }


def main():
    demo = "--demo" in sys.argv
    print("1) Fetching news..." + (" (demo data)" if demo else ""))
    items = load_demo() if demo else fetch.fetch_all()
    print(f"   {len(items)} items")
    if not items:
        sys.exit("No news fetched. Check your internet connection or the feed addresses in agent/config.py")

    print("2) Cleaning, skipping unimportant items, removing duplicates...")
    news, world, opinions = clean.prepare(items)
    print(f"   {len(news)} Pakistan stories, {len(world)} world stories, {len(opinions)} opinion pieces")

    print("3) Choosing the important stories...")
    sel, engine1 = ai.select(news, world, opinions) if ai.providers() else (None, None)
    if not sel:
        print("   Using rule-based choice (no AI available).")
        sel = ai.fallback_select(news, world, opinions)
    print(f"   chosen: {len(sel['pakistan'])} Pakistan, {len(sel['world'])} world, {len(sel['opinion'])} opinion")

    if not demo:
        print("4) Opening article pages for full text and photos...")
        for section in sel.values():
            for g in section:
                for c in g["clusters"]:
                    main_item = max(c["items"], key=lambda i: len(i["body"]))
                    fetch.enrich(main_item)

    print("5) Writing clear summaries...")
    entries, keys = [], []
    for name in ("pakistan", "world", "opinion"):
        for n, g in enumerate(sel[name]):
            key = f"{name[0].upper()}{n}"
            heads = " / ".join(c["title"] for c in g["clusters"])
            limit = 2400 if len(g["clusters"]) == 1 else 3200
            entries.append({"key": key, "type": "opinion" if name == "opinion" else "news",
                            "headlines": heads, "text": ai._merged_text(g["clusters"], limit),
                            "writer": next((c["author"] for c in g["clusters"] if c["author"]), "")})
            keys.append((name, g, key))
    written, engine2 = ai.write(entries) if ai.providers() else ({}, None)
    print(f"   AI wrote {len(written)} of {len(entries)} summaries")

    stories = [to_story(name, g, written.get(key)) for name, g, key in keys]
    today = datetime.now(ZoneInfo(config.TIMEZONE)).date()
    h = hadith.hadith_for(today)
    talk = issb.topics_for(today)
    learn = know.topic_for(today)

    print("6) Building the newspaper...")
    stats = {"raw": len(items), "unique": len(news) + len(world) + len(opinions),
             "sources": sorted({i["source"] for i in items})}
    engine = engine2 or engine1 or "rule-based (no AI)"
    build.build(stories, h, engine, stats, talk, learn)
    print("Done.")


if __name__ == "__main__":
    main()
