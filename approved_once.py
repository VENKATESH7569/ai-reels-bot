import os,time,subprocess,hashlib,json,base64
from pathlib import Path
from datetime import datetime
from publishing_slot import IST,current_slot
import uploaders,windsor_publish
repo=os.environ["GITHUB_REPOSITORY"]
def gh(*args):
    return subprocess.check_output(["gh","api",*args],text=True)
path="approved/sudama.mp4"
sha=hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha=="52f39a11f1cb1c541e9ec709b38cd00ebfa0f9f270adf41ef5dc6965588bd8ab"
assert current_slot(datetime.now(IST))=="2026-12-17 evening"
assert os.environ["YT_CHANNEL_ID"]=="UCAKCCDz66HygPVz3JFavx5w"
assert os.environ["IG_EXPECTED_USERNAME"]=="the_unseen_realm09"
assert os.environ["WINDSOR_INSTAGRAM_ACCOUNT"]=="17841410655784449"
tag="reels-slots/2026-12-17-evening"
history=json.loads(base64.b64decode(json.loads(gh(f"repos/{repo}/contents/posted.json?ref=publishing-state"))["content"]))
assert not any(r.get("slot_tag")==tag or r.get("video_sha256")==sha for r in history)
assert not json.loads(gh(f"repos/{repo}/git/matching-refs/tags/instagram-publish/{tag}"))
script=json.loads(Path("sudama.json").read_text(encoding="utf8"))
script["cover_frame_ms"]=1450
uploaders.check_empty_slot(tag)
windsor_publish.preflight(tag,history,uploaders.caption(script))
print("Both histories checked. Posting exact approved SHA",sha)
gh("-X","POST",f"repos/{repo}/git/refs","-f","ref=refs/tags/approved-replacements/"+tag,"-f","sha="+os.environ["GITHUB_SHA"])
r=dict(slot_tag=tag,video_sha256=sha,time=int(time.time()),run_id=os.environ["GITHUB_RUN_ID"],platforms=[],topic=script["topic_title"],title=script["display_title"],kind="standalone",category="devotional",instagram_provider="windsor")
def save():
    Path("receipt.json").write_text(json.dumps(r,ensure_ascii=False))
save()
try:
    response=uploaders.upload_youtube(path,script)
    r["youtube_video_id"]=response["id"]
    r["platforms"].append("youtube")
    save()
    print("YouTube visibility",response["status"]["privacyStatus"])
finally:
    r["instagram_media_id"]=windsor_publish.deliver(path,script,tag,history,time.time())
    r["platforms"].append("instagram")
    save()
    print("Instagram receipt",r["instagram_media_id"])
