"""Once-only replacement for the owner's explicitly approved December 17 cut."""
import hashlib,json,os,subprocess,time
from pathlib import Path
from datetime import datetime
import requests
import publication,publishing_state,uploaders,windsor_publish
from publishing_slot import IST,current_slot

TAG="reels-slots/2026-12-17-morning"
SHA="324b1b4d84e8480d7f7a6ee0cb713c412e3b47422b2a6039d82300e7c3d17a30"
SLOT="2026-12-17 morning"
VIDEO=Path("output/reel.mp4")
def check(ok,label):
    if not ok: raise RuntimeError(label)

def feed():
    api,user,headers=uploaders.instagram_account()
    response=requests.get(f"{api}/{user}/media",headers=headers,timeout=25,
        params={"fields":"id,timestamp,media_product_type,permalink","limit":30})
    check(response.ok,"Instagram feed unavailable")
    data=response.json()["data"]
    check(bool(data),"Empty feed")
    return [x for x in data if x.get("media_product_type")=="REELS" and current_slot(datetime.fromisoformat(x["timestamp"]))==SLOT]

def save(rows):
    Path("posted.json").write_text(json.dumps(rows,indent=1,ensure_ascii=False),encoding="utf8")
    publishing_state.save()

def main():
    check(current_slot(datetime.now(IST))==SLOT and publishing_state.enabled(),"Wrong slot or repo")
    check(hashlib.sha256(VIDEO.read_bytes()).hexdigest()==SHA,"Wrong file")
    script=json.loads(Path("output/script.json").read_text(encoding="utf8"))
    publishing_state.load()
    rows=json.loads(Path("posted.json").read_text(encoding="utf8"))
    row,=[r for r in rows if r.get("slot_tag")==TAG]
    check(row["youtube_video_id"]=="YYfUOkpg3ZI" and str(row["instagram_media_id"])=="18086297819441771","Unexpected original receipts")
    check(script["topic_title"]==row["topic"] and script["display_title"]==row["title"],"Wrong episode")
    check(os.environ["YT_CHANNEL_ID"]=="UCAKCCDz66HygPVz3JFavx5w" and os.environ["IG_EXPECTED_USERNAME"].lstrip("@")=="the_unseen_realm09","Account mismatch")
    signature=publication.check(script,[r for r in rows if r!=row],rendered=True)
    check(not feed(),"Instagram slot occupied")
    print("Instagram Graph confirms morning slot empty")
    uploaders.check_youtube_history(os.environ["YT_CHANNEL_ID"],lambda s:current_slot(datetime.fromisoformat(s.replace("Z","+00:00")))==SLOT)
    client=windsor_publish.Windsor()
    client.verify()
    url=uploaders.host_video(str(VIDEO))
    for delay in (0,5,10,15):
        time.sleep(delay)
        with requests.get(url,headers={"Range":"bytes=0-127"},stream=True,timeout=20) as r:
            if r.ok and b"ftyp" in next(r.iter_content(128),b""):break
    else:raise RuntimeError("Hosted media unavailable")
    check(not feed(),"Instagram slot changed")
    subprocess.run(["gh","api","-X","POST",f"repos/{os.environ['GITHUB_REPOSITORY']}/git/refs",
        "-f",f"ref=refs/tags/approved-replacement/{TAG}/{SHA}","-f","sha="+uploaders.reservation_sha(),"--silent"],check=True)
    print("Reserved replacement")
    response=uploaders.upload_youtube(str(VIDEO),script)
    row["superseded"]={k:row.pop(k) for k in ("youtube_video_id","instagram_media_id","youtube_publish_at","run_id","video_sha256","time")}
    row.update(youtube_video_id=response["id"],platforms=["youtube"],time=int(time.time()),run_id=os.environ["GITHUB_RUN_ID"],
        frame_hashes=script["frame_hashes"],video_sha256=SHA,narration_hashes=signature)
    save(rows)
    check(not feed(),"Instagram slot changed")
    uploaders.reserve_instagram(TAG+"/replacement-"+SHA[:16])
    mid=client.publish(dict(video_url=url,caption=uploaders.caption(script,"instagram"),thumb_offset=script["cover_frame_ms"],share_to_feed=True,is_ai_generated=True))
    print("Instagram receipt",mid)
    row.update(instagram_media_id=mid,platforms=["youtube","instagram"])
    save(rows)
    for delay in (0,10,20,40):
        time.sleep(delay)
        items=feed()
        if len(items)==1 and str(items[0]["id"])==str(mid):
            print("Confirmed single Reel",items[0]["permalink"])
            return
    raise RuntimeError("Reconcile receipt without retry")
if __name__=="__main__":main()
