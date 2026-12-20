"""Private, account-scoped engagement data. Never write provider responses to the site."""

import math
import os
import re
from datetime import timedelta, datetime
import requests

env = os.getenv


def number(v):
    try:
        x = float(v)
        return x if math.isfinite(x) and x >= 0 else None
    except (TypeError, ValueError):
        return None


def ages(pairs):
    result = {}
    for label, value in pairs:
        k = str(label).removeprefix("age").replace("65-", "65+")
        x = number(value)
        if re.fullmatch(r"\d\d(-\d\d|\+)", k) and x is not None:
            result[k] = result.get(k, 0) + x
    total = sum(result.values())
    return {k: round(v * 100 / total, 2) for k, v in sorted(result.items())} if total else {}


def read_instagram(rows, summary, now, get):
    from windsor_publish import Windsor

    w = Windsor()
    recent = {str(r["igMediaId"]): r for r in rows if r.get("igMediaId") and "instagram" in r["platforms"]}
    if not recent:
        return

    w.verify_profile()

    def query(fields):
        result = w.tool(
            "get_data",
            connector="instagram",
            accounts=[w.account],
            fields=fields,
            date_from=str((now - timedelta(days=29)).date()),
            date_to=str(now.date()),
            reasoning="Private ReelScope engagement and age breakdown",
        )
        return result.get("data", []) if result.get("status") == "done" else []

    fields = {
        "media_reel_avg_watch_time": ("avg", 1000),
        "media_reel_total_watch_time": ("seconds", 1000),
        "media_reel_skip_rate": ("skip", 1),
        "media_reach": ("reach", 1),
        "media_shares": ("shares", 1),
        "media_saved": ("saves", 1),
    }
    for item in query(["media_id", *fields]):
        r = recent.get(str(item.get("media_id")))
        if not r:
            continue
        record = r.setdefault("igStats", {})
        for k, (name, scale) in fields.items():
            val = number(item.get(k))
            if val is None or name == "skip" and val > 100:
                continue
            record[name] = round(val / scale, 3)
            if name in ("saves", "shares"):
                r[name] = int(val)
            record["at"] = now.isoformat()
    token = env("IG_DIRECT_TOKEN") or env("IG_ACCESS_TOKEN")
    uid = "me" if env("IG_DIRECT_TOKEN") else env("IG_USER_ID")
    base = (
        "https://graph.instagram.com/v24.0/"
        if env("IG_DIRECT_TOKEN")
        else "https://graph.facebook.com/v24.0/"
    )
    if (
        token
        and uid
        and env("IG_EXPECTED_USERNAME")
        and get(base + uid, {"fields": "username"}, token).get("username", "").lower()
        == env("IG_EXPECTED_USERNAME").lower()
    ):
        result = get(
            base + uid + "/insights",
            dict(
                metric="reached_audience_demographics",
                period="lifetime",
                metric_type="total_value",
                timeframe="this_month",
                breakdown="age",
            ),
            token,
        )
        buckets = ages(
            (v["dimension_values"][0], v["value"])
            for d in result.get("data", [])
            for b in d.get("total_value", {}).get("breakdowns", [])
            for v in b.get("results", [])
            if v.get("dimension_values")
        )
        if buckets:
            summary["instagram"] = dict(label="Accounts reached · this month", ages=buckets, at=now.isoformat())
            return
    items = query(["audience_age_name", "audience_age_size"])
    buckets = ages((x.get("audience_age_name"), x.get("audience_age_size")) for x in items)
    if buckets:
        summary["instagram"] = dict(label="Followers · lifetime", ages=buckets, at=now.isoformat())


def read_youtube(rows, summary, now, get):
    token = env("YT_ANALYTICS_REFRESH_TOKEN")
    if not token:
        summary["youtubeStatus"] = "permission"
        return
    oauth = requests.post(
        "https://oauth2.googleapis.com/token",
        timeout=12,
        data=dict(
            client_id=env("YT_ANALYTICS_CLIENT_ID") or env("YT_CLIENT_ID"),
            client_secret=env("YT_ANALYTICS_CLIENT_SECRET") or env("YT_CLIENT_SECRET"),
            refresh_token=token,
            grant_type="refresh_token",
        ),
    ).json()
    bearer = oauth.get("access_token")
    if not bearer:
        summary["youtubeStatus"] = "permission"
        return
    channel = env("YT_CHANNEL_ID")
    mine = get("https://www.googleapis.com/youtube/v3/channels", dict(part="id", mine="true"), bearer)
    if not channel or not any(x.get("id") == channel for x in mine.get("items", [])):
        summary["youtubeStatus"] = "channel"
        return

    def report(metrics, dimension, start, **kw):
        result = get(
            "https://youtubeanalytics.googleapis.com/v2/reports",
            dict(
                ids="channel==MINE",
                startDate=str(start),
                endDate=str(now.date()),
                metrics=metrics,
                dimensions=dimension,
                **kw
            ),
            bearer,
        )
        if "columnHeaders" not in result:
            summary["youtubeStatus"] = "unavailable"
        return result.get("rows", [])

    summary["youtubeStatus"] = "connected"
    month = (now - timedelta(days=29)).date()
    buckets = ages(report("viewerPercentage", "ageGroup", month))
    if buckets:
        summary["youtube"] = dict(label="YouTube viewers · 30 days", ages=buckets, at=now.isoformat())
    posts = {r["yt"]: r for r in rows if r.get("yt") and "youtube" in r["platforms"]}
    if not posts:
        return
    start = min(datetime.fromisoformat(r["date"]).date() for r in posts.values()) - timedelta(days=1)
    for offset in range(0, len(posts), 100):
        ids = ",".join(list(posts)[offset : offset + 100])
        stats = report(
            "estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,shares",
            "video",
            start,
            filters="video==" + ids,
            maxResults=100,
            sort="-estimatedMinutesWatched",
        )
        for code, minutes, avg, percent, subs, shares in stats:
            if code not in posts:
                continue
            rec = posts[code].setdefault("ytStats", {})
            rec.update(
                seconds=minutes * 60, avg=avg, percent=percent, subs=subs, shares=shares, at=now.isoformat()
            )
    # Rotate small batches to protect quota. Empty reports are retried as data matures.
    for code in sorted(posts, key=lambda k: posts[k].get("ytStats", {}).get("checked", ""))[:6]:
        points = report("audienceWatchRatio", "elapsedVideoTimeRatio", start, filters="video==" + code)
        rec = posts[code].setdefault("ytStats", {})
        rec["checked"] = now.isoformat()
        curve = [[round(x, 3), round(y, 4)] for x, y in points if 0 < x <= 1 and y >= 0]
        if len(curve) >= 5:
            rec.update(curve=sorted(curve), curveAt=now.isoformat())


def refresh(rows, previous, now, get):
    summary = dict(previous.get("audience") or {})
    if (
        env("GITHUB_EVENT_NAME") not in ("push", "workflow_dispatch", "workflow_run")
        and now.timestamp() - summary.get("sync", 0) < 3600
    ):
        return summary
    for fn in [read_instagram, read_youtube]:
        try:
            fn(rows, summary, now, get)
        except Exception as e:
            print("Private insights unavailable", fn.__name__, type(e).__name__)
    summary["sync"] = now.timestamp()
    print(
        "Private analytics coverage",
        any(r.get("igStats") for r in rows),
        summary.get("youtubeStatus", "unavailable"),
        "age groups available",
        bool(summary.get("youtube")),
        bool(summary.get("instagram")),
    )
    return summary
