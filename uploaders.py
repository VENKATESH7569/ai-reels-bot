import os, shutil, subprocess, tempfile, time
import requests
from config import *

CHANNEL_INVITATION = {
    "te": {"instagram": "ఇలాంటి పురాణ కథలు తెలుగులో వినడానికి ఫాలో అవ్వండి.",
           "youtube": "మరిన్ని పురాణ కథలు తెలుగులో వినడానికి సబ్‌స్క్రైబ్ చేయండి."},
    "hi": {"instagram": "ऐसी और पौराणिक कथाओं के लिए फ़ॉलो करें।",
           "youtube": "और पौराणिक कथाएँ सुनने के लिए सब्सक्राइब करें।"},
    "en": {"instagram": "Follow for more illustrated stories from Hindu tradition.",
           "youtube": "Subscribe for more illustrated stories from Hindu tradition."},
}


def caption(script, platform="instagram"):
    language = LANGUAGE if LANGUAGE in CHANNEL_INVITATION else "te"
    description = (script.get("description") or "").strip()
    hook = (script.get("instagram_hook") or script["display_title"]) if platform == "instagram" else ""
    parts = [hook, script.get("series_line"), description or script["display_title"], script.get("source"),
             CHANNEL_INVITATION[language][platform]]
    tags = []
    seen = {"shorts", "reels", "viral", "trending", "fyp", "aigenerated"}
    for raw in script.get("hashtags", []):
        tag = raw.strip().lstrip("#")
        if tag and not any(c.isspace() for c in tag) and tag.casefold() not in seen:
            tags.append("#" + tag)
            seen.add(tag.casefold())
        if len(tags) == 3:
            break
    parts.append(" ".join(tags + ["#AIgenerated"]))
    return "\n\n".join(dict.fromkeys(p.strip() for p in parts if p and p.strip()))[:2000]


# ---------------- YouTube ----------------
def upload_youtube(path, script):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
    creds = Credentials(None, refresh_token=YT_REFRESH_TOKEN, client_id=YT_CLIENT_ID,
                        client_secret=YT_CLIENT_SECRET, token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    body = {"snippet": {"title": script["display_title"][:95],
                        "description": caption(script, "youtube"),
                        "tags": [h.lstrip("#") for h in script.get("hashtags", [])][:15],
                        "categoryId": "24", "defaultAudioLanguage": L["code"]},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}   # AI disclosure
    def go(b):
        req = yt.videos().insert(part="snippet,status", body=b,
                                 media_body=MediaFileUpload(path, chunksize=-1, resumable=True))
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        return resp
    try:
        resp = go(body)
    except HttpError as e:
        if e.resp.status == 400:  # older API schema without the AI-disclosure flag
            body["status"].pop("containsSyntheticMedia", None); resp = go(body)
        else:
            raise
    print("[youtube] uploaded: https://youtube.com/shorts/" + resp["id"])

# ---------------- Instagram ----------------
def host_video(path):
    """Instagram needs a public URL. Push the file to a throwaway 'media' branch (repo must be public)."""
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    name = f"reel_{int(time.time())}.mp4"
    d = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-map", "0:v:0", "-map", "0:a:0",
                    "-c", "copy", "-movflags", "+faststart", f"{d}/{name}"], check=True)
    def g(*a): subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)
    try:
        g("init", "-q"); g("checkout", "-q", "-b", "media")
        g("config", "user.email", "bot@users.noreply.github.com"); g("config", "user.name", "reels-bot")
        g("add", name); g("commit", "-q", "-m", "media")
        g("push", "-f", f"https://x-access-token:{tok}@github.com/{repo}.git", "media:media")
    except subprocess.CalledProcessError:
        raise RuntimeError("could not push video to media branch (check workflow permissions)")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=d, text=True).strip()
    return f"https://raw.githubusercontent.com/{repo}/{revision}/{name}"

def prepare_instagram(path, script, media_url=None):
    api = "https://graph.facebook.com/v24.0"
    token, user_id = IG_ACCESS_TOKEN, IG_USER_ID
    if IG_DIRECT_TOKEN:
        api = "https://graph.instagram.com/v24.0"
        token = IG_DIRECT_TOKEN
        profile = requests.get(f"{api}/me", params={"fields": "user_id,username"},
                               headers={"Authorization": f"Bearer {token}"}, timeout=30)
        profile.raise_for_status()
        account = profile.json()
        if not IG_EXPECTED_USERNAME or account["username"].casefold() != IG_EXPECTED_USERNAME.casefold():
            raise RuntimeError("Instagram token belongs to a different account or IG_EXPECTED_USERNAME is missing")
        user_id = account["user_id"]
    else:
        profile = requests.get(f"{api}/{user_id}", params={"fields": "username"},
                               headers={"Authorization": f"Bearer {token}"}, timeout=30)
        profile.raise_for_status()
        if profile.json().get("username", "").casefold() != IG_EXPECTED_USERNAME.casefold() or not IG_EXPECTED_USERNAME:
            raise RuntimeError("Facebook Page token does not identify the expected Instagram account")
    headers = {"Authorization": f"Bearer {token}"}
    data = {"media_type": "REELS", "caption": caption(script, "instagram"),
            "share_to_feed": "true"}
    if not IG_DIRECT_TOKEN:
        # Facebook Login supports transferring local video bytes directly to Meta.
        r = requests.post(f"{api}/{user_id}/media", headers=headers,
                          data=dict(data, upload_type="resumable"), timeout=60)
        if not r.ok:
            err = r.json().get("error", {})
            raise RuntimeError(f"Resumable container failed: {err.get('code')} {err.get('message')} trace={err.get('fbtrace_id')}")
        container = r.json()
        cid = container["id"]
        uri = container["uri"]
        if not uri.startswith("https://rupload.facebook.com/ig-api-upload/"):
            raise RuntimeError("Unexpected Instagram upload endpoint")
        with open(path, "rb") as file:
            r = requests.post(uri, headers={"Authorization": f"OAuth {token}", "offset": "0",
                              "file_size": str(os.path.getsize(path)), "Content-Type": "application/octet-stream"},
                              data=file, timeout=(20, 240), allow_redirects=False)
        if not r.ok or not r.json().get("success"):
            raise RuntimeError(f"Meta video transfer failed: HTTP {r.status_code} {r.text[:400]}")
    else:
        url = media_url or host_video(path)
        # Wait until the public CDN serves video bytes, including the fast-start header.
        for attempt in range(6):
            probe = requests.get(url, headers={"Range": "bytes=0-127"}, stream=True, timeout=30)
            with probe:
                if probe.ok and b"ftyp" in next(probe.iter_content(128), b""):
                    break
            time.sleep(5)
        else:
            raise RuntimeError("Public video URL is not ready")
        for delay in (0, 15, 45):
            time.sleep(delay)
            r = requests.post(f"{api}/{user_id}/media", headers=headers, data={
                "media_type": "REELS", "video_url": url, "caption": caption(script, "instagram"),
                "share_to_feed": "true"}, timeout=60)
            if r.ok or r.json().get("error", {}).get("code") not in (1, 2, 4):
                break
        if not r.ok:
            error = r.json().get("error", {})
            raise RuntimeError(f"Instagram container rejected: {error.get('code')}/{error.get('error_subcode')} {error.get('message')}")
        cid = r.json()["id"]
    for _ in range(40):                      # wait up to ~7 min for processing
        status = requests.get(f"{api}/{cid}", params={"fields": "status_code,status"},
                              headers=headers, timeout=30)
        status.raise_for_status()
        s = status.json()
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise RuntimeError(f"IG processing failed: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("IG processing timed out")
    return api, user_id, headers, cid


def upload_instagram(path, script):
    api, user_id, headers, cid = prepare_instagram(path, script)
    tag = os.environ.get("PUBLISH_TAG")
    if tag:
        # Reserve the irreversible request separately so a lost response cannot cause a repost.
        subprocess.run(["gh", "api", "-X", "POST", f"repos/{os.environ['GITHUB_REPOSITORY']}/git/refs",
                        "-f", f"ref=refs/tags/instagram-publish/{tag}", "-f",
                        f"sha={os.environ['GITHUB_SHA']}", "--silent"], check=True)
    r = requests.post(f"{api}/{user_id}/media_publish", headers=headers,
                      data={"creation_id": cid}, timeout=60)
    r.raise_for_status()
    print("[instagram] published reel id", r.json().get("id"))
    try:
        media = requests.get(f"{api}/{r.json()['id']}", params={"fields": "permalink"},
                             headers=headers, timeout=30)
        if media.ok:
            print("[instagram] permalink", media.json().get("permalink"))
    except requests.RequestException:
        print("[instagram] Published; permalink lookup unavailable.")
