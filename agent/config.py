"""All settings in one place. Edit this file to change sources or behaviour."""
import os

# ---- News sources (free RSS feeds) -------------------------------------------
# kind: "news" = Pakistan news, "world" = international news, "opinion" = opinion pieces
# If one feed is down, the agent just skips it.
FEEDS = [
    {"source": "Dawn",              "kind": "news",    "url": "https://www.dawn.com/feeds/home/"},
    {"source": "Dawn",              "kind": "news",    "url": "https://www.dawn.com/feeds/pakistan/"},
    {"source": "Dawn",              "kind": "news",    "url": "https://www.dawn.com/feeds/business/"},
    {"source": "Express Tribune",   "kind": "news",    "url": "https://tribune.com.pk/feed/pakistan/"},
    {"source": "Express Tribune",   "kind": "news",    "url": "https://tribune.com.pk/feed/latest"},
    {"source": "The News",          "kind": "news",    "url": "https://www.thenews.com.pk/rss/1/1"},
    {"source": "Geo News",          "kind": "news",    "url": "https://www.geo.tv/rss/1/1"},
    {"source": "Business Recorder", "kind": "news",    "url": "https://www.brecorder.com/feeds/latest-news"},

    {"source": "Dawn",              "kind": "world",   "url": "https://www.dawn.com/feeds/world/"},
    {"source": "Express Tribune",   "kind": "world",   "url": "https://tribune.com.pk/feed/world"},

    {"source": "Dawn",              "kind": "opinion", "url": "https://www.dawn.com/feeds/opinion/"},
]

MAX_AGE_HOURS = 30          # only stories from the last 30 hours
OPINION_MAX_AGE_HOURS = 48  # opinion pieces are published less often

# ---- How much goes in the paper ------------------------------------------------
TOP_STORIES = 10            # Pakistan stories (maximum)
WORLD_STORIES = 3           # international stories (2-3)
OPINION_PIECES = 4          # opinion pieces
MIN_IMPORTANCE = 6          # stories rated below this (1-10) are dropped
SUMMARY_WORDS = "80-120"    # length of each summary

# ---- What to skip --------------------------------------------------------------
# Lower-case words/phrases matched against the TITLE
SKIP_WORDS = [
    "recipe", "recipes", "cooking", "kids", "children's corner", "young world", "story time",
    "quote", "quotes", "quotation", "horoscope", "puzzle", "crossword", "sudoku", "quiz",
    "word search", "brain teaser", "riddle", "cartoon", "showbiz", "celebrity", "actor",
    "actress", "drama serial", "film review", "movie review", "fashion", "red carpet",
    "wedding", "birthday", "viral", "tiktoker", "influencer", "in pictures", "photos:",
    "watch:", "video:", "sponsored", "advertorial", "prize bond", "gold price today",
    "gold rate", "currency rates", "this day fifty years ago", "letters to the editor",
]
# Matched against the article ADDRESS (skips whole magazine/kids/lifestyle sections)
SKIP_URL_PARTS = [
    "/magazines", "young-world", "/images/", "/prism", "/eos/", "/icon/", "/lifestyle",
    "/life-style", "/entertainment", "/showbiz", "/trends", "/recipe", "/food/", "/cartoon",
    "/letters", "/multimedia", "/videos", "/video/", "/horoscope", "/kids", "/tv-shows",
]

# ---- AI (fast cloud models; no Ollama) --------------------------------------------
# Groq is the main AI (very fast). Gemini is the backup. Keys come from GitHub Secrets.
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODELS = [m.strip() for m in os.getenv("GROQ_MODELS", "openai/gpt-oss-120b,openai/gpt-oss-20b").split(",") if m.strip()]
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
STORIES_PER_AI_CALL = 3     # small batches stay inside Groq's free per-minute token limit

# ---- Output ------------------------------------------------------------------------
PAPER_NAME = os.getenv("PAPER_NAME", "The Daily Brief")
PAPER_TAGLINE = "Pakistan's important news, clear and complete"
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "docs")   # GitHub Pages serves this folder
TIMEZONE = "Asia/Karachi"
