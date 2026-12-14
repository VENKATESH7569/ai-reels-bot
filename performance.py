"""Read-only comparison of published videos. Missing metrics stay blank."""
import os
from datetime import datetime, timezone

import requests


def get(url, headers, **params):
    response = requests.get(url, headers=headers, params=params, timeout=25)
    if not response.ok:
        raise RuntimeError(f"HTTP {response.status_code}, provider code {response.json().get('error', {}).get('code')}")
    return response.json()


def youtube():
    api = "https://www.googleapis.com/youtube/v3/"
    if os.environ.get("YOUTUBE_API_KEY"):
        headers = {"X-Goog-Api-Key": os.environ["YOUTUBE_API_KEY"]}
    else:
        response = requests.post("https://oauth2.googleapis.com/token", data={
            "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
            "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"
        }, timeout=20)
        response.raise_for_status()
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    channel = os.environ["YOUTUBE_CHANNEL"]
    result = get(api + "channels", headers, part="contentDetails", id=channel)
    playlist = result["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    videos = get(api + "playlistItems", headers, playlistId=playlist, part="contentDetails", maxResults=12)
    ids = [item["contentDetails"]["videoId"] for item in videos["items"]]
    if not ids:
        return
    result = get(api + "videos", headers, part="statistics,snippet", id=",".join(ids))
    for item in result["items"]:
        stats = item["statistics"]
        yield (item["id"], item["snippet"]["publishedAt"], stats.get("viewCount"),
               stats.get("likeCount"), stats.get("commentCount"), None, None)


def instagram():
    api = "https://graph.facebook.com/v24.0/"
    headers = {"Authorization": "Bearer " + os.environ["IG_ACCESS_TOKEN"]}
    node = os.environ["IG_USER_ID"]
    fields = "id,shortcode,timestamp,like_count,comments_count,media_product_type"
    result = get(api + node + "/media", headers, fields=fields, limit=12)
    insights = True
    for item in result["data"]:
        if item["media_product_type"] != "REELS":
            continue
        metrics = {}
        if insights:
            try:
                data = get(api + item["id"] + "/insights", headers, metric="views,reach,shares")
                metrics = {entry["name"]: entry["values"][0]["value"] for entry in data["data"]}
            except RuntimeError as error:
                print("Instagram insights unavailable:", error)
                print("::warning::Instagram Insights unavailable. Check instagram_manage_insights access.")
                insights = False
        yield (item["shortcode"], item["timestamp"], metrics.get("views"), item.get("like_count"),
               item.get("comments_count"), metrics.get("reach"), metrics.get("shares"))


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    lines = ["| Platform | Video | Age (h) | Views | Likes | Comments | Reach | Shares |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for name, source in [("YouTube", youtube), ("Instagram", instagram)]:
        try:
            for code, stamp, *counts in source():
                hours = (now - datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds() / 3600
                values = " | ".join(str(n) if n is not None else "—" for n in counts)
                lines.append(f"| {name} | {code} | {hours:.1f} | {values} |")
        except (RuntimeError, requests.RequestException, KeyError, IndexError) as error:
            print(f"::warning::{name} statistics unavailable. Check read access.")
            print(name, str(error) if isinstance(error, RuntimeError) else type(error).__name__)
    report = "\n".join(lines)
    print(report)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
        print(report, file=summary)
