import os

def env(name, default=""):
    return os.environ.get(name, default).strip()

LANGUAGE = env("LANGUAGE", "en")          # en | hi | te
NICHE = env("NICHE", "AI news, AI tools and viral AI-generated content. "
                     "Only use a general trending topic if it is clearly huge.")
GEOS = env("TRENDS_GEOS", "US,IN").split(",")
FPS = 30

LANGS = {
    "en": dict(name="English", voice="en-US-AndrewNeural",
               font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    "hi": dict(name="Hindi", voice="hi-IN-MadhurNeural",
               font="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
    "te": dict(name="Telugu", voice="te-IN-MohanNeural",
               font="/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf"),
}
L = LANGS.get(LANGUAGE, LANGS["en"])
VOICE = env("VOICE", L["voice"])
VOICE_RATE = env("VOICE_RATE", "+8%")
FONT = L["font"] if os.path.exists(L["font"]) else LANGS["en"]["font"]

GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-2.5-flash")
YOUTUBE_API_KEY = env("YOUTUBE_API_KEY")      # optional (trend inspiration)
PEXELS_API_KEY = env("PEXELS_API_KEY")        # optional (image fallback)

YT_CLIENT_ID = env("YT_CLIENT_ID")
YT_CLIENT_SECRET = env("YT_CLIENT_SECRET")
YT_REFRESH_TOKEN = env("YT_REFRESH_TOKEN")
IG_USER_ID = env("IG_USER_ID")
IG_ACCESS_TOKEN = env("IG_ACCESS_TOKEN")
DRY_RUN = env("DRY_RUN") == "1"
