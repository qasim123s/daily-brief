"""Step 1: download stories from every RSS feed (title, text, photo, author, time).
Also: open the article page for chosen stories when the feed has too little text or no photo."""
import calendar
import html
import re
import time
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from . import config

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; DailyBrief/1.0; personal news digest)"}
IMG_RE = re.compile(r"""(?:data-original-src|src)\s*=\s*["'](https?://[^"']+\.(?:jpe?g|png|webp)[^"']*)["']""", re.I)


def _published(entry):
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)
    return None


def _author(entry):
    a = (entry.get("author") or "").strip()
    m = re.search(r"\(([^)]+)\)", a)            # Dawn: "none@none.com (Name)"
    a = m.group(1) if m else a
    a = re.sub(r"\S+@\S+", "", a).strip()
    if a.lower() in {"", "none", "web desk", "our correspondent", "news desk", "dawn.com", "app", "reuters", "afp"}:
        return ""
    return a


def _image_from_entry(entry):
    for key in ("media_content", "media_thumbnail"):
        for m in entry.get(key) or []:
            if m.get("url"):
                return m["url"]
    for link in entry.get("links", []):
        if link.get("type", "").startswith("image") and link.get("href"):
            return link["href"]
    raw = " ".join(c.get("value", "") for c in entry.get("content", [])) + " " + entry.get("summary", "")
    m = IMG_RE.search(html.unescape(raw))
    return m.group(1) if m else None


def _images_from_raw(xml_text):
    """Express Tribune puts photos as <image><img src=...></image> which feed parsers ignore."""
    out = {}
    for item in re.findall(r"<item\b.*?</item>", xml_text, flags=re.S | re.I):
        link = re.search(r"<link>\s*(?:<!\[CDATA\[)?\s*(\S+?)\s*(?:\]\]>)?\s*</link>", item, re.S)
        img = IMG_RE.search(html.unescape(item))
        if link and img:
            out[link.group(1).strip()] = img.group(1)
    return out


def _body(entry):
    if entry.get("content"):
        return max((c.get("value", "") for c in entry["content"]), key=len)
    return entry.get("summary", "") or entry.get("description", "")


def fetch_feed(feed):
    try:
        r = requests.get(feed["url"], headers=HEADERS, timeout=25)
        r.raise_for_status()
        parsed = feedparser.parse(r.content)
        raw_images = _images_from_raw(r.text)
    except Exception as e:                      # one bad feed must never stop the run
        print(f"  ! {feed['source']} ({feed['kind']}): {e}")
        return []
    out = []
    for e in parsed.entries:
        link = (e.get("link") or "").strip()
        out.append({
            "source": feed["source"], "kind": feed["kind"],
            "title": e.get("title", ""), "link": link,
            "raw_body": _body(e),
            "image": _image_from_entry(e) or raw_images.get(link),
            "author": _author(e),
            "published": _published(e),
        })
    print(f"  - {feed['source']} [{feed['kind']}]: {len(out)} items")
    return out


def fetch_all():
    now = datetime.now(timezone.utc)
    items = []
    for feed in config.FEEDS:
        hours = config.OPINION_MAX_AGE_HOURS if feed["kind"] == "opinion" else config.MAX_AGE_HOURS
        cutoff = now - timedelta(hours=hours)
        items += [it for it in fetch_feed(feed) if it["published"] is None or it["published"] >= cutoff]
        time.sleep(1)                           # be polite to the servers
    return items


# ---- article page (only for the stories that make it into the paper) --------------
def enrich(item, min_chars=900):
    """If the feed text is short or there is no photo, read the article page itself."""
    need_text = len(item.get("body", "")) < min_chars
    need_img = not item.get("image")
    if not (need_text or need_img) or not item.get("link", "").startswith("http"):
        return item
    try:
        r = requests.get(item["link"], headers=HEADERS, timeout=20)
        r.raise_for_status()
        page = r.text
    except Exception as e:
        print(f"  ! could not open article ({item['source']}): {str(e)[:80]}")
        return item
    if need_img:
        m = re.search(r"""<meta[^>]+(?:property|name)=["'](?:og:image|twitter:image)["'][^>]+content=["']([^"']+)""", page, re.I) \
            or re.search(r"""<meta[^>]+content=["']([^"']+)["'][^>]+(?:property|name)=["']og:image""", page, re.I)
        if m:
            item["image"] = html.unescape(m.group(1))
    if need_text:
        try:
            import trafilatura
            text = trafilatura.extract(page, include_comments=False, include_tables=False, favor_precision=True)
        except Exception:
            text = None
        if text and len(text) > len(item.get("body", "")):
            from .clean import clean_text
            item["body"] = clean_text(text)
    if not item.get("author"):
        m = re.search(r"""<meta[^>]+name=["']author["'][^>]+content=["']([^"']+)""", page, re.I)
        if m and "@" not in m.group(1):
            item["author"] = html.unescape(m.group(1)).strip()
    return item
