"""Step 2: clean the text, skip unimportant items, and group the same story from different papers."""
import html
import re

from . import config

STOP = set("""a an the of to in on for and or with by at from as is are was were be been has have had
will would it its this that after over into amid says said new not no but up out""".split())

# Newspaper "furniture" that is not part of the story
JUNK = [re.compile(p, re.I | re.S) for p in [
    r"\bx(?:/twitter)?: @\w+",
    r"\S+@\S+\.\w+",
    r"\(?\s*continued (?:on|from) (?:page|p\.?)\s*\w+\s*\)?",
    r"\(?\s*(?:see|turn to) (?:page|p\.?)\s*\w+\s*\)?",
    r"\bpage \d+\b(?:\s*col(?:umn)?\.?\s*\d+)?",
    r"published in dawn,?[^.]*?\d{4}\.?",
    r"the post .{0,200}? appeared first on .{0,80}?\.",
    r"\b(?:also read|read more|read also|related|more to follow|header image|caption)\s*:.{0,200}?(?=(?<!\w\.)[.!?](?:\s|$)|$)",
    r"follow (?:us|dawn|the express tribune|geo news) on [^.]*\.",
    r"for the latest news,? follow [^.]*\.",
    r"\bclick here[^.]*\.?",
    r"\bthis is a developing story[^.]*\.?",
    r"\b(?:the writer|the author) is [^.]{0,200}\.?\s*$",
]]
DATELINE = re.compile(r"^\s*(?:[A-Z][A-Z .\-]{2,30}|[A-Z][a-z]+)\s*(?:\([^)]*\))?\s*:\s+(?=[A-Z])")


def clean_text(raw):
    text = re.sub(r"<(script|style|figure|figcaption|table)[^>]*>.*?</\1>", " ", raw or "", flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>|</p>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = DATELINE.sub("", text.strip())
    for rx in JUNK:
        text = rx.sub(" ", text)
    text = re.sub(r"\s*\n\s*", " ", text)
    text = re.sub(r"\s+([.,;:])", r"\1", text)
    text = re.sub(r"([.!?])(\s*\.)+", r"\1", text)
    return re.sub(r"\s+", " ", text).strip(" -–—|")


def first_words(text, n=110):
    """Fallback summary when no AI: about n words, ending at a full sentence."""
    sents = re.split(r"(?<=[.!?])\s+", text)
    out, count = [], 0
    for s in sents:
        w = len(s.split())
        if count and count + w > n:
            break
        out.append(s)
        count += w
    res = " ".join(out)
    words = res.split()
    return " ".join(words[:n + 20]) + ("…" if len(words) > n + 20 else "")


SKIP_RE = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in config.SKIP_WORDS) + r")\b", re.I)


def is_junk(item):
    title = item["title"]
    if SKIP_RE.search(title):
        return True
    link = (item.get("link") or "").lower()
    return any(p in link for p in config.SKIP_URL_PARTS)


def _tokens(title):
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOP and len(w) > 2}


def _similar(a, b):
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def prepare(items):
    """Returns (news_clusters, world_clusters, opinions). Each cluster = one real story."""
    seen, kept = set(), []
    skipped = 0
    for it in items:
        it["title"] = clean_text(it["title"])
        if not it["title"] or it["link"] in seen:
            continue
        seen.add(it["link"])
        if is_junk(it):
            skipped += 1
            continue
        it["body"] = clean_text(it["raw_body"])
        it["tokens"] = _tokens(it["title"])
        kept.append(it)
    print(f"   skipped {skipped} unimportant items (recipes, kids, quotes, showbiz...)")

    def cluster(group, prefix):
        clusters = []
        for it in group:
            for c in clusters:
                if _similar(it["tokens"], c["tokens"]) >= 0.6:
                    c["items"].append(it)
                    break
            else:
                clusters.append({"tokens": it["tokens"], "items": [it]})
        for i, c in enumerate(clusters):
            main = max(c["items"], key=lambda x: len(x["body"]))
            c.update(id=f"{prefix}{i}", title=main["title"], body=main["body"],
                     sources=sorted({x["source"] for x in c["items"]}),
                     coverage=len({x["source"] for x in c["items"]}),
                     author=next((x["author"] for x in c["items"] if x["author"]), ""),
                     published=max((x["published"] for x in c["items"] if x["published"]), default=None))
        clusters.sort(key=lambda c: (c["coverage"], c["published"].timestamp() if c["published"] else 0), reverse=True)
        return clusters

    news = cluster([i for i in kept if i["kind"] == "news"], "P")
    world = cluster([i for i in kept if i["kind"] == "world"], "W")
    opinions = cluster([i for i in kept if i["kind"] == "opinion"], "O")
    return news, world, opinions
