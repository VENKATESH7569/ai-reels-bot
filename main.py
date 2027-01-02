import json, subprocess, sys, time
from config import *
from devotional import slot_episode
import scriptgen, series, video, uploaders, publication

POSTED = "posted.json"

def load_posted():
    with open(POSTED, encoding="utf-8") as f:
        rows = json.load(f)
    if not isinstance(rows, list):
        raise ValueError("Invalid publication history")
    return rows

def main():
    if not GEMINI_API_KEY:
        sys.exit("GEMINI_API_KEY missing")
    posted = load_posted()
    resume = os.environ.get("RESUME_RUN")
    if resume:
        record = next(row for row in posted if row.get("slot_tag") == os.environ["PUBLISH_TAG"]
                      and row.get("run_id") == resume and row["platforms"] == ["youtube"])
        subprocess.run(["gh", "run", "download", resume, "-n", "reel", "-D", "recovery"], check=True)
        with open("recovery/script.json", encoding="utf-8") as source:
            script = json.load(source)
        if os.getenv("REQUIRE_MOTION_CLIPS")=="1" and (not script.get("scenes") or any(
                sc.get("camera_renderer")!="verified-motion" or not sc.get("clip_source",{}).get("sha256")
                for sc in script["scenes"])):
            raise RuntimeError("Unverified motion scene")
        if script["display_title"] != record["title"]:
            raise RuntimeError("Saved video does not match the partial upload")
        if "cover_frame_ms" not in script:
            video.add_cover("recovery/reel.mp4", script)
            video.check_picture("recovery/reel.mp4")
        import film_review
        verified=film_review.check("recovery/reel.mp4",script)
        if record.get("video_sha256") and record["video_sha256"]!=verified:
            raise RuntimeError("Recovered video differs from original upload")
        if os.getenv("IG_PROVIDER")=="windsor":
            from windsor_publish import deliver
            record["instagram_media_id"]=deliver("recovery/reel.mp4",script,os.environ["PUBLISH_TAG"],posted,time.time())
            record["instagram_provider"]="windsor"
        else:
            record["instagram_media_id"] = uploaders.upload_instagram("recovery/reel.mp4", script)
        record["platforms"].append("instagram")
        with open(POSTED, "w", encoding="utf-8") as dest:
            json.dump(posted, dest, indent=1, ensure_ascii=False)
        return
    recent = [p.get("title", "") for p in posted[-25:]]
    state = series.load()
    plan = series.decide(state)
    if MODE == "standalone" and plan["kind"] != "standalone":      # manual override from the Run workflow form
        plan = {"kind": "standalone", "category": FIRST_CATEGORY}
    print(f"[main] plan={plan} language={LANGUAGE} standalone_left={state.get('standalone_left', 0)}")

    prepared = os.environ.get("PREPARED_RUN")
    import karna_dec31
    if karna_dec31.reserved():
        if plan["kind"] != "standalone":
            raise RuntimeError("Karna requires a standalone slot")
        script, path = karna_dec31.restore(posted)
        video.check_picture(path)
    elif prepared and plan["kind"] == "standalone":
        subprocess.run(["gh", "run", "download", prepared, "-n", "reel", "-D", "output"], check=True)
        with open("output/script.json", encoding="utf-8") as saved:
            script = json.load(saved)
        if script.get("benchmark_only") or script.get("replace_only"):
            raise RuntimeError("Camera benchmarks cannot be published")
        if script.get("topic_title") != slot_episode(posted,os.getenv("PUBLISH_TAG"))["title"]:
            raise RuntimeError("Prepared reel does not match the next episode in posted history")
        path = "output/reel.mp4"
        if os.getenv("REVIEW_SHA"):
            from hashlib import sha256
            from pathlib import Path
            if script.get("review_slot")!=os.environ["PUBLISH_TAG"] or sha256(Path(path).read_bytes()).hexdigest()!=os.environ["REVIEW_SHA"]:
                raise RuntimeError("Preview does not match reviewed slot or video")
            if not os.environ.get("DRY_RUN"):
                uploaders.check_empty_slot(os.environ["PUBLISH_TAG"])

        video.add_cover(path, script)
        with open("output/script.json", "w", encoding="utf-8") as dest:
            json.dump(script, dest, ensure_ascii=False)
        video.check_picture(path)
    else:
        n = 1
        if plan["kind"] == "series_part":
            act = state["active"]; n = act["next_part"]
            script = scriptgen.write_part(act, n, recent)
        elif plan["kind"] == "new_series":
            act = scriptgen.plan_series(plan["category"], slot_episode(posted,os.getenv("PUBLISH_TAG")), recent)
            state["active"] = act
            print(f"[main] NEW SERIES: {act['series_title']} ({act['total_parts']} parts, {act['category']})")
            script = scriptgen.write_part(act, 1, recent)
        else:
            import checkpoint
            episode = slot_episode(posted,os.getenv("PUBLISH_TAG"))
            from episode_library import grounded
            script = checkpoint.story(episode, LANGUAGE, lambda: scriptgen.write_standalone(plan["category"], grounded(episode), recent))
            if episode.get("episode_id"):
                script.update(episode_id=episode["episode_id"],central_deity=episode["deity"])

        if plan["kind"] != "standalone":
            act = state["active"]
            script.update(style=act["style"], characters=act["characters"], mood=act["mood"],
                          voice_gender=act["voice_gender"], seed=act["seed"], category=act["category"])
            script["badge"] = {"title": act["series_title"], "part": n, "total": act["total_parts"]}
            script["display_title"] = f"{act['series_title']} - {PART_WORD} {n}/{act['total_parts']} | {script['title']}"
            tags = list(dict.fromkeys(act.get("hashtags", []) + script.get("hashtags", [])))
            script["hashtags"] = tags
            script["series_line"] = f"{act['series_title']} - {PART_WORD} {n}/{act['total_parts']}"
        else:
            import discovery
            script["display_title"] = discovery.title_for(script, LANGUAGE)
        script["language"] = LANGUAGE
        print("[script]", script["display_title"], "| mood:", script["mood"], "| scenes:", len(script["scenes"]))

        publication.check(script, posted)
        path = video.build_video(script)
        with open(os.path.join(os.path.dirname(path), "script.json"), "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False)
    narration_hashes = publication.check(script, posted, rendered=True)
    import film_review
    verified=film_review.check(path,script)
    print("[review] Title, narration, artwork, music and speech mix checks passed")
    if DRY_RUN:
        print("DRY_RUN=1: skipping upload and state update"); return
    # Claim the slot only after the reel passes rendering and before any remote upload.
    tag = os.environ.get("PUBLISH_TAG")
    early = os.environ.get("STAGE_RELEASE") == "1"
    if early:
        from morning import target
        when = target(tag)
        if time.time() >= when.timestamp():
            raise RuntimeError("Missed staging deadline. Refusing an immediate upload.")
    if tag:
        from publishing_slot import guard_request
        guard_request(tag)
        repo = os.environ["GITHUB_REPOSITORY"]
        claim = subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/git/refs", "-f",
                                f"ref=refs/tags/{tag}", "-f", f"sha={uploaders.reservation_sha()}", "--silent"])
        if claim.returncode:
            subprocess.run(["gh", "api", f"repos/{repo}/git/ref/tags/{tag}", "--silent"], check=True)
            print("Publishing slot already reserved; skipping duplicate.")
            return
    done = []
    pending = {"final_review_sha256": verified, "video_sha256": verified}
    if YT_REFRESH_TOKEN:
        try:
            publish_at = when.strftime("%Y-%m-%dT%H:%M:%SZ") if early else None
            reply = uploaders.upload_youtube(path, script, publish_at)
            pending["youtube_video_id"] = reply["id"]
            done.append("youtube")
            if early:
                pending["youtube_publish_at"] = reply.get("status", {}).get("publishAt")
                if not pending["youtube_publish_at"]:
                    print("::warning::Verify YouTube scheduling in Studio. No second upload will be attempted.")

        except Exception as e: print("[youtube] FAILED:", e)
    solo = os.getenv("YOUTUBE_ONLY")=="true" and bool(os.getenv("REVIEW_SHA"))
    if not solo and os.getenv("IG_PROVIDER")=="windsor":
        from windsor_publish import Windsor, deliver
        from hashlib import sha256
        from pathlib import Path
        pending["instagram_provider"]="windsor"
        pending["video_sha256"]=sha256(Path(path).read_bytes()).hexdigest()
        if early:
            pending["instagram_queued"]=True
            try:
                Windsor().verify()
            except Exception as exc:
                print("::warning::Windsor preflight unavailable, release will recheck",type(exc).__name__)
        else:
            try:
                pending["instagram_media_id"]=deliver(path,script,tag,posted,time.time())
                done.append("instagram")
            except Exception as exc:
                print("::error::Windsor delivery unconfirmed",type(exc).__name__)
    elif not solo and (IG_DIRECT_TOKEN or (IG_ACCESS_TOKEN and IG_USER_ID)):
        try:
            if early:
                _, _, _, cid = uploaders.prepare_instagram(path, script)
                pending["instagram_container"] = cid
                print("[instagram] FINISHED. Container ready for scheduled release.")
            else:
                pending["instagram_media_id"] = uploaders.upload_instagram(path, script)
                done.append("instagram")
        except Exception as e: print("[instagram] FAILED:", e)
    if not done and not (pending.get("instagram_container") or pending.get("instagram_queued")):
        sys.exit("nothing was uploaded")
    series.after_post(state, plan, script)
    series.save(state)
    posted.append({**pending, "central_deity":script.get("central_deity"), "episode_id":script.get("episode_id"), "source":script.get("source"), "topic": script.get("topic_title") or script["display_title"], "title": script["display_title"],
                   "narration_hashes": narration_hashes, "frame_hashes": script["frame_hashes"],
                   "kind": plan["kind"], "category": script.get("category"), "platforms": done, "slot_tag": tag,
                   "run_id": os.environ.get("GITHUB_RUN_ID"), "time": int(time.time())})
    json.dump(posted, open(POSTED, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" or os.environ.get("PUBLISH_SLOT"):
        missing = {"youtube", "instagram"} - set(done)
        if solo or pending.get("instagram_container") or pending.get("instagram_queued"):
            missing.discard("instagram")
        if missing:
            sys.exit("Scheduled upload incomplete. Missing: " + ", ".join(sorted(missing)))

if __name__ == "__main__":
    main()
