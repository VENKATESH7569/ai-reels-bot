import glob, os

def env(name, default=""):
    return os.environ.get(name, default).strip()

MODE = env("MODE", "auto")                # auto (series planner) | standalone
LANGUAGE = env("LANGUAGE", "te")          # te | hi | en
GEOS = env("TRENDS_GEOS", "IN").split(",")
FPS = 30

def _font(*patterns):
    for p in patterns:
        hits = sorted(glob.glob(p))
        if hits:
            return hits[0]
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

LANGS = {
    "te": dict(name="Telugu", code="te", region="IN",
               voices={"male": "te-IN-MohanNeural", "female": "te-IN-ShrutiNeural"},
               font=_font("/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf",
                          "/usr/share/fonts/**/NotoSansTelugu*Bold*.ttf")),
    "hi": dict(name="Hindi", code="hi", region="IN",
               voices={"male": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural"},
               font=_font("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
                          "/usr/share/fonts/**/NotoSansDevanagari*Bold*.ttf")),
    "en": dict(name="English", code="en", region="US",
               voices={"male": "en-US-AndrewNeural", "female": "en-US-AvaNeural"},
               font=_font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
}
L = LANGS.get(LANGUAGE, LANGS["te"])
FONT = L["font"]
VOICE_OVERRIDE = env("VOICE")             # optional: force one voice name
VOICE_RATE = env("VOICE_RATE", "+0%")

GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL")        # empty = auto-detect
YOUTUBE_API_KEY = env("YOUTUBE_API_KEY")  # recommended: finds trending Shorts for inspiration
PEXELS_API_KEY = env("PEXELS_API_KEY")
CF_ACCOUNT_ID = env("CF_ACCOUNT_ID")      # optional: Cloudflare Workers AI (better images, free tier)
CF_API_TOKEN = env("CF_API_TOKEN")

YT_CLIENT_ID = env("YT_CLIENT_ID")
YT_CLIENT_SECRET = env("YT_CLIENT_SECRET")
YT_REFRESH_TOKEN = env("YT_REFRESH_TOKEN")
IG_USER_ID = env("IG_USER_ID")
IG_ACCESS_TOKEN = env("IG_ACCESS_TOKEN")
IG_DIRECT_TOKEN = env("IG_DIRECT_TOKEN")
IG_EXPECTED_USERNAME = env("IG_EXPECTED_USERNAME")
DRY_RUN = env("DRY_RUN") == "1"

# ---- series planner ----
PARTS_MIN, PARTS_MAX = 6, 12
COOLDOWN_VIDEOS = (4, 6)                  # standalone videos after a series ends (2-3 days at 2 posts/day)
FIRST_CATEGORY = "mythology"              # the very first series is a god story
CATEGORY_WEIGHTS = {"mythology": 40, "horror": 35, "thriller_mystery": 10, "moral_folk": 10, "funny_emotional": 5}
GEMINI_TTS_MODEL = env("GEMINI_TTS_MODEL")  # empty = try the newest free Gemini voice models in order
PART_WORD = {"te": "భాగం", "hi": "भाग", "en": "Part"}.get(LANGUAGE, "Part")

SERIES_ENABLED = env("SERIES_ENABLED") == "1"   # default off: every video is one complete story
