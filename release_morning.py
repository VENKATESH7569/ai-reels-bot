"""Release only a reserved, processed Instagram Reel at its reserved IST deadline."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime

from morning import IST, target, timer, wait_until


def record(tag):
    rows = json.loads(Path("posted.json").read_text(encoding="utf8"))
    row = next((r for r in reversed(rows) if r.get("slot_tag") == tag), None)
    return rows, row


def queue():
    tag = os.getenv("PUBLISH_TAG", "")
    if not tag.endswith(("-morning","-evening")) or os.getenv("STAGE_RELEASE") != "1":
        return
    _, row = record(tag)
    if not row or "instagram" in row["platforms"]:
        return
    remaining = target(tag).timestamp() - time.time()
    env = timer(remaining)
    print("Instagram target", target(tag).astimezone(IST).isoformat(), "timer", env)
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"tag={tag}", f"timer={env}", sep="\n", file=output)


def refresh():
    import publishing_state
    if publishing_state.enabled():
        return publishing_state.load()
    subprocess.run(["git", "pull", "--ff-only", "origin", "main"], check=True)


def released(tag):
    ref = "tags/instagram-publish/" + tag
    refs = subprocess.check_output(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/git/matching-refs/{ref}",
                                    "--jq", ".[].ref"], text=True)
    return "refs/" + ref in refs.splitlines()


def release():
    import publishing_state
    publishing_state.load()
    import requests
    import uploaders
    tag = os.environ["PUBLISH_TAG"]
    deadline = target(tag)
    epoch = deadline.timestamp()
    if epoch - time.time() > 5*3600 or time.time() >= epoch + (11.75 if tag.endswith("-morning") else 4.5)*3600:
        raise RuntimeError("Outside the allowed release period")
    if released(tag):
        print("Instagram request already reserved. No repost.")
        return
    rows, row = record(tag)
    if not row or "instagram" in row["platforms"] or row.get("instagram_media_id"):
        return
    if os.getenv("IG_PROVIDER")=="windsor" or row.get("instagram_provider")=="windsor":
        from windsor_publish import deliver
        wait_until(epoch-600)
        refresh()
        rows,row=record(tag)
        if released(tag) or row.get("instagram_media_id"):
            return
        script=download_reviewed(row,tag)
        media_id=deliver("recovery/reel.mp4",script,tag,rows,epoch)
        save_receipt(tag,media_id,"windsor")
        return
    # Check the existing container ahead of time, leaving room to rebuild if expired.
    print("Waiting for final checks for", deadline.astimezone(IST).isoformat())
    wait_until(epoch-1200)
    api, user_id, headers = uploaders.instagram_account()
    cid = row.get("instagram_container")
    if cid:
        response = requests.get(f"{api}/{cid}", params={"fields":"status_code"}, headers=headers, timeout=25)
        response.raise_for_status()
        status = response.json()["status_code"]
        if status == "PUBLISHED":
            raise RuntimeError("Container already published. Refusing another publish request.")
        if status in ("ERROR", "EXPIRED"):
            cid = None
        elif status != "FINISHED":
            raise RuntimeError("Container not ready: " + status)
    if not cid:
        subprocess.run(["gh", "run", "download", str(row["run_id"]), "-n", "reel", "-D", "recovery"], check=True)
        script = json.loads(Path("recovery/script.json").read_text(encoding="utf8"))
        if script["display_title"] != row["title"]:
            raise RuntimeError("Unexpected recovery video")
        api, user_id, headers, cid = uploaders.prepare_instagram("recovery/reel.mp4", script)
    wait_until(epoch-60)
    if released(tag):
        return
    recent = requests.get(f"{api}/{user_id}/media", headers=headers, timeout=20,
                          params={"fields":"timestamp,media_product_type,caption","limit":25})
    recent.raise_for_status()
    for item in recent.json()["data"]:
        if item.get("media_product_type") != "REELS":
            continue
        published = datetime.fromisoformat(item["timestamp"])
        if published >= deadline or (published.astimezone(IST).date() == deadline.astimezone(IST).date()
                                      and row["title"] in (item.get("caption") or "")):
            raise RuntimeError("A Reel may already have been posted manually. Skipping.")
    wait_until(epoch-8)
    # The existing GitHub tag is claimed atomically before this single irreversible call.
    media_id = uploaders.publish_instagram(api, user_id, headers, cid, release_at=epoch)
    save_receipt(tag,media_id,"meta")


def verify_approval(row,digest):
    approved=row.get("final_review_sha256")
    # This in-flight reservation passed cloud review before receipts had a review field.
    if approved is None and (row.get("slot_tag"),str(row.get("run_id"))) == (
            "reels-slots/2027-01-02-evening","53266110346"):
        # Read-only review run 53267689883
        approved="ea997c53a1afc035cee51c50ac6958c003fcc4dbd9a493458f2528d275ab8dae"
    if not digest or approved!=digest:
        raise RuntimeError("Missing or mismatched final review for Instagram")


def download_reviewed(row,tag):
    from hashlib import sha256
    if row.get("slot_tag")!=tag or not str(row["run_id"]).isdigit():
        raise RuntimeError("Unexpected slot for scheduled video")
    subprocess.run(["gh","run","download",str(row["run_id"]),"-n","reel","-D","recovery"],check=True,timeout=160)
    script=json.loads(Path("recovery/script.json").read_text(encoding="utf8"))
    if script["display_title"]!=row["title"] or script.get("topic_title")!=row.get("topic"):
        raise RuntimeError("Saved story changed")
    digest=sha256(Path("recovery/reel.mp4").read_bytes()).hexdigest()
    verify_approval(row,digest)
    if digest!=row.get("video_sha256"):
        raise RuntimeError("Scheduled MP4 checksum mismatch")
    return script


def save_receipt(tag,media_id,provider):
    refresh()
    rows, row = record(tag)
    if row.get("instagram_media_id") and str(row["instagram_media_id"])!=str(media_id):
        raise RuntimeError("Existing receipt differs, reconcile without reposting")
    row["instagram_provider"]=provider
    row.pop("instagram_queued",None)
    if "instagram" not in row["platforms"]:
        row["platforms"].append("instagram")
    row.pop("instagram_container", None)
    row["instagram_media_id"] = media_id
    Path("posted.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf8")
    import publishing_state
    if publishing_state.enabled():
        publishing_state.save()
        # Previously dispatched runners still have a final git-add step on main.
        subprocess.run(["git","restore","--","posted.json","series.json"],check=True)


def recoverable(rows, run, now):
    # Never target another slot, a manual cancellation, or an uncertain request.
    matches=[r for r in rows if str(r.get("release_run_id") or r.get("run_id"))==str(run)]
    if not str(run).isdigit() or len(matches)!=1:
        return None
    r=matches[0]
    tag=r.get("slot_tag","")
    if (not tag.endswith(("-morning","-evening")) or not r.get("instagram_queued")
        or r.get("instagram_provider")!="windsor" or r.get("platforms")!=["youtube"]
        or not r.get("youtube_video_id") or r.get("instagram_media_id") or not r.get("video_sha256")
        or sum(x.get("slot_tag")==tag for x in rows)!=1):
        return None
    local=now.astimezone(IST)
    if target(tag).astimezone(IST).date()!=local.date() or (target(tag)-now).total_seconds()>5*3600:
        return None
    from publishing_slot import guard_request
    guard_request(tag,now)
    return None if released(tag) else tag


def rescue():
    import publishing_state
    publishing_state.load()
    rows=json.loads(Path("posted.json").read_text(encoding="utf8"))
    tag=recoverable(rows,os.environ["FAILED_RUN"],datetime.now(IST))
    if tag:
        os.environ["PUBLISH_TAG"]=tag
        release()
    else:
        print("No eligible unsent reservation.")


if __name__ == "__main__":
    if sys.argv[1:] == ["queue"]:
        queue()
    elif sys.argv[1:] == ["release"]:
        release()
    else:
        sys.exit("Expected queue or release")
