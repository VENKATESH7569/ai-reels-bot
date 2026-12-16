"""Verify delivery after a timed release. No platform write or retry path."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import time

import requests

from checks import alert
from morning import IST, target


def verify(rows, tag, channel, key):
    matching = [r for r in rows if r.get("slot_tag") == tag]
    if len(matching) != 1:
        return ["Expected a single publication record"]
    row = matching[0]
    problems = []
    if not row.get("instagram_media_id") or "instagram" not in row["platforms"]:
        problems.append("Instagram receipt missing")
    video = row.get("youtube_video_id")
    if not video or "youtube" not in row["platforms"]:
        return problems + ["YouTube receipt missing"]
    try:
        response = requests.get("https://www.googleapis.com/youtube/v3/videos",
            params={"part":"status,snippet","id":video,"key":key,
                    "fields":"items(id,status/privacyStatus,snippet/channelId)"},timeout=15)
        response.raise_for_status()
        items = response.json()["items"]
        if not any(v["id"] == video and v["snippet"]["channelId"] == channel
                   and v["status"]["privacyStatus"] == "public" for v in items):
            problems.append("YouTube public visibility unconfirmed")
    except (requests.RequestException,ValueError,KeyError,TypeError):
        problems.append("YouTube status lookup unavailable")
    return problems


def run():
    env=os.environ
    manual=env["GITHUB_EVENT_NAME"]=="workflow_dispatch"
    if manual:
        slot=env["SLOT"]
    else:
        event=json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["workflow_run"]
        match=re.fullmatch(r"Reel (\d{4}-\d{2}-\d{2}) (morning|evening) .+ publish",event["display_title"])
        if not match:
            return
        slot="-".join(match.groups())
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-(morning|evening)",slot):
        raise SystemExit("Use YYYY-MM-DD-morning or YYYY-MM-DD-evening")
    tag="reels-slots/"+slot
    if datetime.now(IST)<target(tag):
        print("Release is still scheduled. No action.")
        return
    rows=json.loads(Path("posted.json").read_text(encoding="utf8"))
    for delay in ([0] if manual else [0,30,90,120]):
        if delay:
            time.sleep(delay)
        issues=verify(rows,tag,env["YT_CHANNEL_ID"],env["YT_DATA_API_KEY"])
        if not issues:
            print("Confirmed one record, Instagram media ID and public YouTube video on intended channel")
            return
    if not manual:
        alert(env["GITHUB_REPOSITORY"],"Verify delivery | "+slot+" IST",
              ". ".join(issues)+". Check both profiles before attempting recovery. No repost attempted.")
    raise SystemExit(". ".join(issues))


if __name__=="__main__":
    run()
