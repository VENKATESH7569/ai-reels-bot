"""Resume only the same scheduled story and its individually approved shots."""
import hashlib
import json
import os
from pathlib import Path
import shutil


def folder():
    if os.getenv("PUBLISH_TAG") and (os.getenv("STAGE_RELEASE")=="1" or os.getenv("SAVE_SLOT_PROGRESS")=="1"):
        return Path("render-progress")
    return None


def story(episode, language, generate):
    root=folder()
    if not root:
        return generate()
    root.mkdir(exist_ok=True)
    path=root/"story.json"
    identity=[os.environ["PUBLISH_TAG"],language,episode]
    try:
        saved=json.loads(path.read_text(encoding="utf8"))
        if saved["identity"]==identity and saved["story"]["topic_title"]==episode["title"]:
            print("[resume] using the validated script for this slot")
            return saved["story"]
    except (OSError,ValueError,KeyError,TypeError):
        pass
    value=generate()
    path.write_text(json.dumps({"identity":identity,"story":value}),encoding="utf8")
    return value


def art(script):
    root=folder()
    if not root:
        return None
    key=hashlib.sha256(json.dumps(script,sort_keys=True).encode()).hexdigest()
    path=root/key
    path.mkdir(parents=True,exist_ok=True)
    return path


def remember(root,i,source):
    if root:
        shutil.copyfile(source,root/f"{i}.jpg")
        (root/f"{i}.retry").unlink(missing_ok=True)
