# The Daily Brief: free, automated AI newspaper for Pakistan

Every morning at **6:17 AM (Pakistan time)** this agent makes a new edition of your newspaper website by itself:

1. **Reads the news** from free RSS feeds: Dawn (main), Express Tribune, The News, Geo News, Business Recorder,
   plus Dawn's world news and **Dawn's opinion pieces**.
2. **Cleans it**: removes HTML, ads, links, and leftovers like "Continued on page 5", "Also read:",
   "Published in Dawn…", "The post … appeared first on…".
3. **Skips unimportant items**: recipes, kids' pages (Young World), quotes, horoscopes, puzzles, showbiz,
   celebrity gossip, viral posts, and minor local news.
4. **Combines related reports** (follow-ups, reactions, different papers) into **one complete story**.
5. **Chooses what matters**: up to 10 Pakistan stories rated 6/10 or more, **2–3 important world stories**, and up to 4 opinion pieces.
6. **Writes each story in 80–120 words** of clear English, keeping every important point (who, what, when,
   where, why, numbers, decisions). Opinion pieces show the writer's name and main arguments.
7. Adds a **photo** to every story (from the newspaper) and a link to the full article.
8. Adds **one authentic hadith every day** (Sahih al-Bukhari / Sahih Muslim) with its reference and a link to sunnah.com.
   The hadith text is never changed by AI.
9. **Publishes the website** and keeps an archive of past editions.

**Cost: 0.** GitHub Actions runs it, GitHub Pages hosts it, Groq (fast) and Gemini (backup) have free tiers.
It uses about 6–8 AI requests a day. If the AI is down, the paper is still published without AI.

```
agent/
  config.py   ← all settings: sources, how many stories, skip words, AI models
  fetch.py    ← reads the RSS feeds, photos, writers, article pages
  clean.py    ← cleaning, skipping, grouping duplicates
  ai.py       ← Groq / Gemini: choose stories + write summaries
  hadith.py   ← hadith of the day
  build.py    ← makes the website and archive
  main.py     ← runs everything
data/hadith_pool.json     ← 473 authentic hadiths (about 16 months without repeats)
templates/paper.html.j2   ← the newspaper design
docs/                     ← the published website (made automatically)
```

## 1. Run it on your laptop: just double-click

Double-click **`Run Daily Brief.bat`** in this folder. That's all.
- The first time, it sets itself up (1–3 minutes, only once).
- It fetches today's news, makes the paper, and opens it in your browser.
- To use AI, open **`api_keys.txt`**, paste your free Groq key after `GROQ_API_KEY=`, and save.
  Without a key, the paper is made with simple rules instead of AI.
- Tip: right-click the .bat file → *Send to → Desktop (create shortcut)* to run it from your desktop.

### Or run it by hand (Windows)

```powershell
cd "path\to\this\folder"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python -m agent.main --demo     # sample stories, to see the design
python -m agent.main            # real news (without a key it uses simple rules, not AI)
```
Then open `docs\index.html` in your browser.

With AI (PowerShell):
```powershell
$env:GROQ_API_KEY="your-groq-key"
python -m agent.main
```

## 2. Put it online, updated every day (free)

1. **Get free keys**
   - Groq (main): https://console.groq.com/keys
   - Gemini (backup): https://aistudio.google.com/apikey
2. **Create a public GitHub repository** and upload everything in this folder.
   Then add the automation file. On GitHub, click *Add file → Create new file* and name it exactly
   `.github/workflows/daily.yml`. Paste in everything from `workflow/daily.yml` in this folder, then commit.
   (Windows hides or protects folders that start with a dot, so the file is stored in `workflow/` here.)
3. **Add the keys**: repository → Settings → Secrets and variables → Actions → *New repository secret*
   - `GROQ_API_KEY` = your Groq key
   - `GEMINI_API_KEY` = your Gemini key
4. **Turn on the website**: Settings → Pages → Source: *Deploy from a branch* → Branch `main`, folder `/docs` → Save.
5. **First run**: Actions tab → "Daily newspaper" → *Run workflow*. It takes about 2–5 minutes.
   Your paper will be at `https://YOUR-USERNAME.github.io/REPOSITORY-NAME/`.

After that it runs every morning by itself. To change the time, edit the `cron` line in
`.github/workflows/daily.yml` (it is in UTC = Pakistan time minus 5 hours).

## World Knowledge

Below the ISSB Corner there is one world-knowledge topic each day: wars, world organisations, history and the economy (Russia-Ukraine, the G10, NATO, the Indus Waters Treaty, Kashmir, Iraq 2003 and more). Each topic has a map, key numbers, the story, a timeline, a common myth with the real facts, what each side says (for disputes), the Pakistan connection and a quick quiz question.

The topics are written by hand from checked sources in `data/world_topics.json`, not by the AI, so the facts can be trusted. There are 29 topics; after the last one the list starts again. The map loads from the internet (cdn.jsdelivr.net).

## ISSB Corner
Every day the paper shows one **lecturette** (3-minute talk) and one **group discussion** topic, each with an opening line,
three main points, one checked fact, and a closing line (group discussions also show how to answer someone who disagrees).
- Topics live in `data/issb_topics.json` (26 group discussions, 20 lecturettes). Your own topics come first, then the most repeated ISSB topics.
- The topics are written by hand, not by AI, so the facts stay correct. After the last topic it starts again from the first.
- To add a topic, copy one block in that file, change the text, and save. To change the order, move the blocks.

## Past days
The left side of the page lists earlier editions with their top headline. On a phone, tap **Past days** at the top.

## Change things (agent/config.py)

| Want to… | Change |
|---|---|
| Add or remove a source | `FEEDS` (any RSS address; `kind` = news / world / opinion) |
| More or fewer stories | `TOP_STORIES`, `WORLD_STORIES`, `OPINION_PIECES` |
| Stricter or looser about importance | `MIN_IMPORTANCE` (1–10) |
| Longer or shorter summaries | `SUMMARY_WORDS` |
| Skip more topics | add words to `SKIP_WORDS` or address parts to `SKIP_URL_PARTS` |
| Use another Groq model | `GROQ_MODELS` |

## If something goes wrong
- Open the Actions tab → the latest run → "Run the news agent". Lines starting with `!` show what failed.
- `! Dawn (world): 404` means that feed address changed. Fix or remove it in `FEEDS`.
- `rate limit, waiting…` is normal. The agent waits and continues by itself.
- GitHub pauses scheduled runs in repositories with no activity for 60 days. The daily commit counts as activity,
  but if it ever stops, press *Run workflow* once.

## Good practice
The paper shows AI-written summaries and links to the original articles. Photos are shown from the newspapers' own
websites. The reporting and photos belong to those newspapers, so keep the links and don't copy full articles.
AI can make mistakes, so open the full story before sharing anything important.
