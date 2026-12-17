"""Compare generated narration and timing to a second listening pass."""

import base64, json, os, requests
from pathlib import Path

root = Path("take")
s = json.loads((root / "script.json").read_text())
lines = [c["text"] for scene in s["scenes"] for c in scene["captions"]]
import subprocess

data = base64.b64encode(
    subprocess.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "take/story.m4a",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "48k",
            "-f",
            "mp3",
            "-",
        ]
    )
).decode()
prompt = (
    "Listen carefully to this Telugu story. For each caption below give its actual audible onset in seconds (decimal seconds, not mm:ss). Return JSON object with starts (array of numbers in order, one per caption), issues (missing, repeated or mispronounced words). Pay attention to the washing feet line. "
    + json.dumps(lines, ensure_ascii=False)
)
for model in ("gemini-flash-lite-latest", "gemini-flash-latest"):
    r = requests.post(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + model
        + ":generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={
            "contents": [
                {
                    "parts": [
                        {"inline_data": {"mime_type": "audio/mpeg", "data": data}},
                        {"text": prompt},
                    ]
                }
            ],
            "generationConfig": {
                "maxOutputTokens": 4096,
                "responseMimeType": "application/json",
            },
        },
        timeout=130,
    )
    if r.ok:
        print("Listen:", r.json()["candidates"][0]["content"]["parts"][-1]["text"])
        break
    print(model, r.status_code)
