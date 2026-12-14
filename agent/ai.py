"""Step 3: the AI part (Groq = main and fast, Gemini = backup).
Call 1:  choose the important Pakistan stories (joining related reports), 2-3 world stories, and opinion pieces.
Calls 2+: write each chosen story as one complete summary of about 80-120 words (3 stories per call).
About 6-8 requests a day in total. If every AI fails, a rule-based fallback still makes the paper."""
import json
import re
import time

import requests

from . import config
from .clean import first_words

CATEGORIES = ["Politics", "Economy", "Security", "Law & Courts", "Diplomacy", "Society",
              "Education", "Health", "Climate & Weather", "Sports", "Science & Tech", "World"]


# ------------------------------------------------------------------ providers --
def _post(url, key, payload, label):
    for attempt in range(4):
        r = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                          json=payload, timeout=120)
        if r.status_code == 429:                       # "slow down" -> wait and try again
            wait = min(float(r.headers.get("retry-after", 20) or 20), 70)
            print(f"  ... {label} rate limit, waiting {wait:.0f}s")
            time.sleep(wait + 1)
            continue
        if r.status_code >= 500:
            time.sleep(10)
            continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"] or ""
    raise RuntimeError(f"{label}: still rate-limited after retries")


def _groq(model):
    def call(prompt, max_tokens):
        payload = {"model": model, "temperature": 0.2, "max_completion_tokens": max_tokens,
                   "response_format": {"type": "json_object"},
                   "messages": [{"role": "system", "content": "You are a careful, accurate news editor. Reply with JSON only."},
                                {"role": "user", "content": prompt}]}
        if "gpt-oss" in model:
            payload["reasoning_effort"] = "low"        # faster, fewer tokens
        return _post("https://api.groq.com/openai/v1/chat/completions", config.GROQ_API_KEY, payload, f"Groq {model}")
    return call


def _gemini(prompt, max_tokens):
    payload = {"model": config.GEMINI_MODEL, "temperature": 0.2, "max_tokens": max_tokens + 2000,
               "reasoning_effort": "low", "response_format": {"type": "json_object"},
               "messages": [{"role": "system", "content": "You are a careful, accurate news editor. Reply with JSON only."},
                            {"role": "user", "content": prompt}]}
    return _post("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                 config.GEMINI_API_KEY, payload, "Gemini")


def providers():
    p = []
    if config.GROQ_API_KEY:
        p += [(f"Groq ({m})", _groq(m)) for m in config.GROQ_MODELS]
    if config.GEMINI_API_KEY:
        p.append((f"Gemini ({config.GEMINI_MODEL})", _gemini))
    return p


def _parse(text):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    text = re.sub(r"^```(?:json)?|```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.S)
        try:
            return json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            return None


def ask(prompt, max_tokens=2500):
    for name, fn in providers():
        try:
            data = _parse(fn(prompt, max_tokens))
            if isinstance(data, dict):
                return data, name
            print(f"  ! {name}: reply was not valid JSON")
        except Exception as e:
            print(f"  ! {name} failed: {str(e)[:200]}")
    return None, None


# --------------------------------------------------------------- call 1: select --
def select(news, world, opinions):
    news_c, world_c, op_c = news[:70], world[:30], opinions[:20]
    nl = "\n".join(f'{c["id"]} | papers:{c["coverage"]} | {c["title"]}' for c in news_c)
    wl = "\n".join(f'{c["id"]} | {c["title"]}' for c in world_c)
    ol = "\n".join(f'{c["id"]} | {c["author"] or "Dawn"} | {c["title"]} | {c["body"][:140]}' for c in op_c)
    prompt = f"""You are the editor of a daily digest for an ordinary Pakistani reader who wants to stay
well informed (he is also preparing for an officer selection interview, so national and world affairs matter).

TASK A - PAKISTAN NEWS (list P):
- GROUP headlines about the SAME event or topic (follow-ups, reactions, different angles) so that each
  group becomes ONE complete story. A group may have 1 or more ids.
- Rate each group 1-10 for importance to the country: 9-10 national decisions, economy and prices,
  security, disasters, major court rulings; 6-8 notable government, diplomacy, business, education, health,
  big sports results; 1-5 minor local events, small crimes, gossip, routine statements, quotes.
- Return at most {config.TOP_STORIES} groups rated {config.MIN_IMPORTANCE} or more, most important first.
  Give each a category from {CATEGORIES[:-1]}.

TASK B - WORLD NEWS (list W): choose the {config.WORLD_STORIES} most important international stories
(major wars and peace talks, big elections, global economy, events affecting Pakistan). Group duplicates.

TASK C - OPINION (list O): choose up to {config.OPINION_PIECES} of the most insightful opinion pieces/editorials
on important national or international issues. Skip light, personal or lifestyle columns.

Return JSON:
{{"pakistan": [{{"ids": ["P1","P5"], "importance": 9, "category": "Economy"}}],
  "world":    [{{"ids": ["W2"], "importance": 8}}],
  "opinion":  [{{"id": "O3"}}]}}

LIST P:
{nl or "(none)"}

LIST W:
{wl or "(none)"}

LIST O (id | writer | title | first words):
{ol or "(none)"}"""
    data, used = ask(prompt, max_tokens=2500)
    if not data:
        return None, None
    by_id = {c["id"]: c for c in news_c + world_c + op_c}

    def groups(rows, prefix, limit, min_imp=0):
        taken, out = set(), []
        for g in rows or []:
            if not isinstance(g, dict):
                continue
            ids = g.get("ids") or ([g["id"]] if g.get("id") else [])
            ids = [i for i in ids if isinstance(i, str) and i.startswith(prefix) and i in by_id and i not in taken]
            try:
                imp = int(g.get("importance", 7))
            except (TypeError, ValueError):
                imp = 7
            if ids and imp >= min_imp:
                taken.update(ids)
                out.append({"clusters": [by_id[i] for i in ids], "importance": imp, "category": g.get("category")})
        return out[:limit]

    sel = {"pakistan": groups(data.get("pakistan"), "P", config.TOP_STORIES, config.MIN_IMPORTANCE),
           "world": groups(data.get("world"), "W", config.WORLD_STORIES),
           "opinion": groups(data.get("opinion"), "O", config.OPINION_PIECES)}
    if not sel["pakistan"]:
        return None, None
    return sel, used


# ---------------------------------------------------------------- call 2+: write --
def _merged_text(clusters, limit):
    seen, out = set(), []
    for c in clusters:
        for item in sorted(c["items"], key=lambda x: -len(x["body"])):
            for s in re.split(r"(?<=[.!?])\s+", item["body"]):
                k = re.sub(r"\W+", "", s.lower())[:70]
                if s and k not in seen:
                    seen.add(k)
                    out.append(s)
    return " ".join(out)[:limit]


def write(entries):
    """entries: list of dicts with key, type ('news'|'opinion'), headlines, text, writer."""
    results, used = {}, None
    n = config.STORIES_PER_AI_CALL
    for start in range(0, len(entries), n):
        batch = entries[start:start + n]
        blocks = []
        for e in batch:
            head = f'ID: {e["key"]}\nTYPE: {e["type"]}'
            if e["type"] == "opinion":
                head += f'\nWRITER: {e["writer"] or "Dawn editorial"}'
            blocks.append(f'{head}\nHEADLINE(S): {e["headlines"]}\nTEXT: {e["text"]}')
        prompt = f"""Write each item below for a reader who wants clear, complete news in simple English.

FOR TYPE "news":
- "summary": {config.SUMMARY_WORDS} words in plain, clear English (short sentences, common words).
  It must be ONE complete story: include EVERY important point - who, what, when, where, why,
  key numbers, decisions and what happens next. If the item joins several reports, combine them
  smoothly without repeating anything. Remove only repetition, long quotes and minor background.
- "points": 2-4 key facts (numbers, dates, names), each under 14 words.
- "why": one sentence starting "Why it matters:" (or "" if not clear from the text).
FOR TYPE "opinion":
- "summary": {config.SUMMARY_WORDS} words explaining the writer's main argument and reasoning,
  clearly attributed (e.g. "The writer argues..."). Do not present opinions as facts.
- "points": the 2-3 main arguments, each under 16 words. "why": "".
FOR ALL:
- "headline": clear headline, max 12 words.
- Use ONLY facts from the TEXT. Never invent numbers, names, dates or quotes. Use your own words.
- If the TEXT is short, write a shorter summary instead of adding anything.
- Never mention page numbers, "continued", "read more" or the newspaper's layout.

Return JSON: {{"items": [{{"id": "", "headline": "", "summary": "", "points": [], "why": ""}}]}}

ITEMS:
""" + "\n\n".join(blocks)
        data, name = ask(prompt, max_tokens=2600)
        if data and isinstance(data.get("items"), list):
            used = used or name
            keys = {e["key"] for e in batch}
            for it in data["items"]:
                if isinstance(it, dict) and it.get("id") in keys and it.get("summary"):
                    results[it["id"]] = it
        time.sleep(2)
    return results, used


# -------------------------------------------------------------------- fallback --
KEYWORDS = {
    "Economy": ["imf", "budget", "inflation", "rupee", "petrol", "price", "tax", "sbp", "psx", "gdp", "loan", "electricity", "gas"],
    "Security": ["attack", "terror", "militant", "blast", "killed", "army", "ispr", "operation", "border"],
    "Politics": ["pti", "pml-n", "ppp", "assembly", "senate", "minister", "election", "cabinet", "parliament", "pm "],
    "Law & Courts": ["supreme court", "high court", "court", "verdict", "judge", "case", "petition"],
    "Diplomacy": ["china", "india", "afghanistan", "iran", "us ", "saudi", "foreign office", "fo "],
    "Climate & Weather": ["rain", "flood", "heat", "smog", "pmd", "earthquake", "climate"],
    "Sports": ["cricket", "pcb", "match", "odi", "t20", "hockey", "squad"],
}


def _guess_category(text):
    t = text.lower()
    best = max(KEYWORDS, key=lambda k: sum(w in t for w in KEYWORDS[k]))
    return best if any(w in t for w in KEYWORDS[best]) else "Society"


def fallback_select(news, world, opinions):
    def score(c):
        t = c["title"].lower()
        return c["coverage"] * 3 + sum(w in t for ws in KEYWORDS.values() for w in ws)
    ranked = [c for c in sorted(news, key=score, reverse=True) if score(c) >= 2][: config.TOP_STORIES]
    return {
        "pakistan": [{"clusters": [c], "importance": min(10, 4 + 2 * c["coverage"]),
                      "category": _guess_category(c["title"] + " " + c["body"][:300])} for c in ranked],
        "world": [{"clusters": [c], "importance": 7, "category": "World"} for c in world[: config.WORLD_STORIES]],
        "opinion": [{"clusters": [c], "importance": 6, "category": "Opinion"}
                    for c in sorted(opinions, key=lambda c: bool(c["author"]), reverse=True)[: config.OPINION_PIECES]],
    }
