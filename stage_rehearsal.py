"""Render a saved ten-shot rehearsal using no generation or publishing credentials."""

import json
import os
from pathlib import Path
from unittest.mock import patch
import publication
import video
import motion_clips


def rehearse():
    root = Path("take")
    script = json.loads((root / "script.json").read_text(encoding="utf8"))

    def recordings(s):
        tracks = []
        for i, scene in enumerate(s["scenes"]):
            name = f"work/narration-{i}.wav"
            video.run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    str(scene["start"]),
                    "-i",
                    str(root / "story.m4a"),
                    "-t",
                    str(scene["duration"]),
                    "-ar",
                    "44100",
                    name,
                ]
            )
            tracks.append(name)
        return tracks

    os.environ["REQUIRE_MOTION_CLIPS"] = "1"
    with patch.object(video, "paced_voice", recordings), patch.object(
        video.soundtrack, "prepare", return_value=None
    ), patch.object(motion_clips, "remote_clips", side_effect=RuntimeError("GPU quota unavailable")):
        video.build_video(script)
    publication.check(script, [], rendered=True)
    assert script["animation_engine"] == "project-2d"
    Path("output/script.json").write_text(json.dumps(script, ensure_ascii=False), encoding="utf8")
    print("Fallback render verified", script["duration_seconds"], flush=True)


if __name__ == "__main__":
    rehearse()
