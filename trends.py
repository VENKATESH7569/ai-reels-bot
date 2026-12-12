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
