"""Collect trending topics. Videos are used ONLY as topic inspiration, never downloaded."""
import time
import xml.etree.ElementTree as ET
import requests
from config import *

UA = {"User-Agent": "Mozilla/5.0 (ai-reels-bot)"}

def _get(url, **kw):
    r = requests.get(url, headers=UA, timeout=25, **kw)
    r.raise_for_status()
    return r

def hacker_news_ai():
    since = int(time.time()) - 36 * 3600
    r = _get("https://hn.algolia.com/api/v1/search", params={
        "query": "AI", "tags": "story", "hitsPerPage": 25,
        "numericFilters": f"created_at_i>{since},points>30"})
    return [{"title": h["title"], "source": "hackernews",
             "context": f"Hacker News story, {h.get('points')} points. URL: {h.get('url') or 'n/a'}"}
            for h in r.json().get("hits", []) if h.get("title")]

def google_trends(geo):
    root = ET.fromstring(_get(f"https://trends.google.com/trending/rss?geo={geo}").content)
    out = []
    for item in root.iter("item"):
        news = [n.text for n in item.findall("{*}news_item_title") if n.text][:2]
        out.append({"title": item.findtext("title"), "source": f"google_trends_{geo}",
                    "context": "Google search spike. Related headlines: " + " | ".join(news)})
    return out

def youtube_ai_videos():
    """Titles of currently popular AI-generated videos (inspiration only)."""
    if not YOUTUBE_API_KEY:
        return []
    pub = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 7 * 86400))
    r = _get("https://www.googleapis.com/youtube/v3/search", params={
        "part": "snippet", "q": "AI generated video", "type": "video", "order": "viewCount",
        "publishedAfter": pub, "maxResults": 10, "videoDuration": "short", "key": YOUTUBE_API_KEY})
    return [{"title": i["snippet"]["title"], "source": "youtube_ai",
             "context": "Popular AI-generated video on YouTube this week (inspiration for a topic only): "
                        + i["snippet"]["title"]} for i in r.json().get("items", [])]

# ---------------------------------------------------------------- stories
STORY_SEEDS = {
    "horror": ["haunted village well", "last bus at night", "abandoned hostel room 13", "a voice calling from the "
               "old house", "the mirror that shows tomorrow", "night shift watchman", "a doll that moves",
               "the empty classroom", "phone call from a dead number", "the banyan tree at midnight"],
    "mystery_twist": ["a letter that arrived 30 years late", "a stranger who knows everything", "the locked room",
                      "missing key", "the wrong train"],
    "emotional_moral": ["a poor boy and a lost wallet", "grandmother's last gift", "the teacher who never gave up",
                        "a street dog's loyalty"],
    "village_folk_tale": ["the clever farmer", "the king and the riddle", "the magic mango tree"],
    "funny_surprise": ["a thief who picked the wrong house", "the exam paper mix-up"],
    "thriller_suspense": ["someone is following me home", "the stranger in the elevator"],
}

def viral_shorts(query, days=7, n=10):
    """Trending Shorts for a search query. Titles/descriptions are INSPIRATION ONLY."""
    if not YOUTUBE_API_KEY:
        return []
    pub = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))
    r = _get("https://www.googleapis.com/youtube/v3/search", params={
        "part": "snippet", "q": query, "type": "video", "order": "viewCount", "publishedAfter": pub,
        "maxResults": n, "videoDuration": "short", "regionCode": L["region"],
        "relevanceLanguage": L["code"], "key": YOUTUBE_API_KEY})
    return [{"title": i["snippet"]["title"], "source": "youtube_viral",
             "context": (i["snippet"].get("description") or "")[:200]} for i in r.json().get("items", [])]

def story_inspiration(genre):
    import random
    out = []
    names = {"te": "Telugu", "hi": "Hindi", "en": "English"}
    try:
        q = f"{names.get(LANGUAGE, 'Telugu')} {genre.replace('_', ' ')} story shorts"
        out += viral_shorts(q)
    except Exception as e:
        print("[trends] story search failed:", e)
    for seed in random.sample(STORY_SEEDS.get(genre, STORY_SEEDS["mystery_twist"]),
                              k=min(3, len(STORY_SEEDS.get(genre, [])) or 1)):
        out.append({"title": seed, "source": "seed", "context": "classic story seed, make it fresh"})
    try:
        out += google_trends(GEOS[0])[:5]
    except Exception:
        pass
    return out

def remix_inspiration():
    out = []
    names = {"te": "Telugu", "hi": "Hindi", "en": "English"}
    for q in (f"{names.get(LANGUAGE, 'Telugu')} viral shorts story", f"{names.get(LANGUAGE, 'Telugu')} trending shorts"):
        try:
            out += viral_shorts(q, days=5, n=8)
        except Exception as e:
            print("[trends] remix search failed:", e)
    return out

def collect(posted_titles):
    cands = []
    for fn, args in [(hacker_news_ai, ()), (youtube_ai_videos, ())] + [(google_trends, (g,)) for g in GEOS]:
        try:
            cands += fn(*args)
        except Exception as e:
            print(f"[trends] {fn.__name__} failed: {e}")
    seen, out = set(), []
    for c in cands:
        k = (c["title"] or "").lower().strip()
        if k and k not in seen and k not in posted_titles:
            seen.add(k); out.append(c)
    print(f"[trends] {len(out)} fresh candidates")
    return out[:40]
