"""Local publication checks. These are editorial safeguards, not YouTube thresholds."""
import os
import hashlib
from pathlib import Path
import unicodedata


def words(value):
    value = unicodedata.normalize("NFC", value).casefold()
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in value).split()


def signature(script):
    tokens = words(" ".join(scene["narration"] for scene in script["scenes"]))
    if len(tokens) < 36 or len(set(tokens)) < 18:
        raise ValueError("Review required: narration is too short or repetitive")
    return sorted({hashlib.sha256(" ".join(tokens[i:i+4]).encode()).hexdigest()[:16]
                   for i in range(len(tokens)-3)})


def frames(paths):
    return [hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16] for p in paths]


def check(script, history, rendered=False):
    title = words(script.get("display_title", ""))
    if not title or not script.get("source") or not script.get("topic_title"):
        raise ValueError("Missing title, story or source")
    tokens = set(signature(script))
    art = script.get("frame_hashes", [])
    if rendered:
        if os.getenv("REQUIRE_MOTION_CLIPS")=="1" and (not script.get("scenes") or any(
                scene.get("camera_renderer")!="verified-motion" or not scene.get("clip_source",{}).get("sha256")
                for scene in script["scenes"])):
            raise ValueError("Unverified motion scene")
        if len(art) != len(script["scenes"]) or len(set(art)) < len(art)*0.8:
            raise ValueError("Review required: missing or repetitive illustrations")
        if script.get("audio_mix", {}).get("gap_lu", 0) < 21.5:
            raise ValueError("Missing or outdated speech mix. Render a fresh preview.")
        selection = script.get("music_selection", {})
        track = selection.get("track")
        if track != "original" and (not track or not script.get("music_credit") or
                track not in script.get("music_search", {}).get("qualified", [])):
            raise ValueError("Music selection is missing its credit or match record")
    for row in history:
        if script.get("episode_id") and row.get("episode_id")==script["episode_id"]:
            raise ValueError("Previously used scripture episode")
        if title == words(row.get("title") or ""):
            raise ValueError("Previously published title. Regenerate this episode.")
        previous = set(row.get("narration_hashes", []))
        if previous and len(previous & tokens) >= 0.55 * min(len(previous), len(tokens)):
            raise ValueError("Narration substantially repeats a published script")
        if rendered and len(set(art).intersection(row.get("frame_hashes", []))) >= 0.5*len(art):
            raise ValueError("Too many illustrations repeated from one previous upload")
    return sorted(tokens)
