"""Export the committed project with blank state and the new owner's review rules."""
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path


def export(repo, target):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[\w.-]+",repo,re.ASCII):
        raise ValueError("Provide GitHubUsername/Repository")
    owner,name=repo.split("/")
    if name in (".","..") or repo.lower()=="venkatesh7569/ai-reels-bot":
        raise ValueError("Choose your own new repository")
    skip={".github/workflows/replace-review.yml",".github/workflows/instagram-check.yml",
          "instagram_check.py","create_starter.py","setup_wizard.py","setup.bat","update.bat"}
    archive=subprocess.check_output(["git","archive","--format=zip","HEAD"],cwd=Path(__file__).resolve().parent)
    with zipfile.ZipFile(io.BytesIO(archive)) as source, zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as out:
        for path in source.namelist():
            if path in skip or path.endswith("/"):
                continue
            content=source.read(path)
            if path=="posted.json":
                content=b"[]\n"
            elif path=="series.json":
                content=json.dumps(dict(active=None,history=[],standalone_left=0,recent_categories=[])).encode()
            elif path=="restore_rig.py":
                content=b'print("Use automatic pose detection for this installation.")\n'
            elif path in (".github/CODEOWNERS","CONTRIBUTING.md",".github/workflows/reels.yml","publishing_state.py"):
                content=content.replace(b"venkatesh7569/ai-reels-bot",repo.lower().encode())
                content=content.replace(b"VENKATESH7569/ai-reels-bot",repo.encode())
                content=content.replace(b"@VENKATESH7569",("@"+owner).encode())
            elif path=="README.md":
                content=b"# Devotional Reels and ReelScope\n\n[Start here](RECREATE.md#install-the-starter).\n"
            out.writestr(path,content)


if __name__=="__main__":
    if len(sys.argv)!=3:
        sys.exit("python create_starter.py GitHubUsername/Repository starter.zip")
    export(sys.argv[1],sys.argv[2])
