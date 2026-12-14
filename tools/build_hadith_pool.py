"""Builds data/hadith_pool.json: short, complete hadiths from Sahih al-Bukhari and Sahih Muslim
(the two most authentic collections), taken from chapters on faith, knowledge, good manners
and softening the heart. Source: the open hadith-api dataset on GitHub.

You only need to run this again if you want to change the chapters:
    python tools/build_hadith_pool.py
"""
import json
import os
import re
import urllib.request

BASE = "https://raw.githubusercontent.com/fawazahmed0/hadith-api/1/editions"
CHAPTERS = {
    "eng-bukhari": [2, 3, 78, 81],   # Belief, Knowledge, Good Manners, To make the Heart Tender
    "eng-muslim": [1, 45, 49],      # Faith, Virtue & Good Manners, Heart-Melting Traditions
}
NAMES = {"eng-bukhari": "Sahih al-Bukhari", "eng-muslim": "Sahih Muslim"}

# Skip entries that only describe chains of narrators or refer to another hadith
SKIP = re.compile(r"chain|transmitter|isnad|same hadith|similar hadith|this hadith has been|"
                  r"with the same|through another|like the one|slight variation|"
                  r"narrated (the )?same|on the authority of the same|similarly|\babove\b|the hadith (like|as)|followed the hadith|more complete|similar words|(remaining|rest)( part)? of the hadith|in the hadith narrated by|\(i\.e\)\.?$|sub-narrator", re.I)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hadith_pool.json")


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def tidy(text):
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r":(?=\S)", ": ", text)          # "Abu Huraira:Allah's" -> "Abu Huraira: Allah's"
    if text.count('"') % 2 == 1:                    # close an open quotation
        text += '"'
    if not re.search(r'[.!?]"?$', text):
        text = text[:-1] + '."' if text.endswith('"') else text + "."
    return text


def sunnah_link(edition, number):
    coll = "bukhari" if "bukhari" in edition else "muslim"
    whole, _, frac = f"{number}".partition(".")
    suffix = ""
    if frac and int(frac or 0):
        suffix = "abcdefghijklmnopqrstuvwxyz"[int(frac) - 1]
    return f"https://sunnah.com/{coll}:{whole}{suffix}", f"{whole}{suffix}"


def main():
    pool = []
    for ed, chapters in CHAPTERS.items():
        for ch in chapters:
            d = get(f"{BASE}/{ed}/sections/{ch}.json")
            chapter = list(d["metadata"]["section"].values())[0]
            for h in d["hadiths"]:
                t = h.get("text", "")
                if not (120 <= len(t) <= 600) or "(ﷺ)" not in t or SKIP.search(t):
                    continue
                if not re.search(r"\b(said|say|says)\b", t):
                    continue
                num = h.get("arabicnumber") or h["hadithnumber"]
                url, label = sunnah_link(ed, num)
                pool.append({
                    "collection": NAMES[ed],
                    "number": label,
                    "book": h["reference"]["book"],
                    "in_book": h["reference"]["hadith"],
                    "chapter": chapter,
                    "text": tidy(t),
                    "url": url,
                })
            print(f"{NAMES[ed]} - {chapter}: total so far {len(pool)}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(pool, f, ensure_ascii=False, indent=1)
    print(f"Saved {len(pool)} hadiths to {OUT}")


if __name__ == "__main__":
    main()
