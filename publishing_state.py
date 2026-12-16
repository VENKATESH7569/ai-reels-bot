"""Keep runtime JSON on a data-only branch. Never check out or run code from it."""
import json
import os
from pathlib import Path
import subprocess
import sys

OWNER_REPO = "venkatesh7569/ai-reels-bot"
BRANCH = "publishing-state"
FILES = ("posted.json", "series.json")
BASE = Path(".git/reels-base")


def branch(repo):
    return BRANCH if repo.lower() == OWNER_REPO else "main"


def enabled():
    return branch(os.getenv("GITHUB_REPOSITORY", "")) == BRANCH


def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data).decode().strip()


def load():
    if not enabled():
        return
    git("fetch", "--quiet", "--no-tags", "--depth=1", "origin", "refs/heads/" + BRANCH)
    base = git("rev-parse", "FETCH_HEAD")
    for name in FILES:
        raw = subprocess.check_output(["git","show",base+":"+name])
        json.loads(raw)
        Path(name).write_bytes(raw)
    BASE.write_text(base)


def save(*, checkpoint=False):
    if not enabled():
        return
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise RuntimeError("Publishing records can only be saved by the main workflow")
    base = BASE.read_text().strip()
    entries = []
    for name in FILES:
        raw = Path(name).read_bytes()
        json.loads(raw)
        blob = git("hash-object","-w","--stdin",data=raw)
        entries.append(f"100644 blob {blob}\t{name}\n")
    tree = git("mktree", data="".join(entries).encode())
    unchanged = tree == git("rev-parse",base+"^{tree}")
    if checkpoint and not unchanged:
        raise RuntimeError("A permission check cannot change publication data")
    if unchanged and not checkpoint:
        return
    message = "Verify protected-branch publishing access" if checkpoint else "Record scheduled publication"
    commit = git("-c","user.name=reels-bot","-c","user.email=bot@users.noreply.github.com",
                 "commit-tree",tree,"-p",base,"-m",message)
    # A normal fast-forward push rejects stale writers. Never overwrite a newer receipt.
    git("push","origin",commit+":refs/heads/"+BRANCH)
    BASE.write_text(commit)


if __name__ == "__main__":
    {"load":load,"save":save}[sys.argv[1]]()
