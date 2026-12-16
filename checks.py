"""Evaluate the latest remote receipts at each IST checkpoint."""
import json
import os
import subprocess
from datetime import datetime, timedelta
from morning import IST, target, wait_until

TIMES = ("04:00","05:00","06:00","07:25")


def instant(day, at):
    return datetime.strptime(f"{day} {at}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)


def eligible(now, day):
    local = now.astimezone(IST)
    for at in TIMES:
        start = instant(day or str(local.date()), at)
        seconds = (start-local).total_seconds()
        # Explicit dispatch primes the timers. Cron only covers the current hour.
        if -(7200 if at == TIMES[-1] else 3600) < seconds <= (28*3600 if day else 0):
            yield at, seconds


def gh(*args):
    return subprocess.check_output(["gh",*args],text=True,timeout=60).strip()


def claim(repo, name):
    ref = f"tags/reels-batches/{name}"
    # Timers can hold an old workflow SHA after deployments. Tag current main.
    sha = gh("api",f"repos/{repo}/git/ref/heads/main","--jq",".object.sha")
    result = subprocess.run(["gh","api","-X","POST",f"repos/{repo}/git/refs","-f",
                             f"ref=refs/{ref}","-f","sha="+sha,"--silent"],timeout=60)
    if result.returncode:
        gh("api",f"repos/{repo}/git/ref/{ref}","--silent")
        return False
    return True


def alert(repo, title, details):
    owner = repo.split("/")[0]
    link = f"https://github.com/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    body = f"@{owner} {details}\n\n[Check workflow]({link}) · [Video runs](https://github.com/{repo}/actions/workflows/reels.yml)"
    print("::error::"+title)
    existing = gh("api",f"repos/{repo}/issues?state=all&per_page=50")
    if any(issue.get("title")==title and issue.get("user",{}).get("login")=="github-actions[bot]" for issue in json.loads(existing)):
        print("Already notified")
        return
    print(gh("api","-X","POST",f"repos/{repo}/issues","-f","title="+title,
             "-f","body="+body,"-f","assignees[]="+owner,"--jq",".html_url"))


def check(day, rows):
    missing, problems = [], []
    for slot in ("morning","evening"):
        tag = f"reels-slots/{day}-{slot}"
        row = next((r for r in reversed(rows) if r.get("slot_tag")==tag),None)
        if not row:
            problems.append(slot+" video missing")
            missing.append(slot)
            continue
        when = row.get("youtube_publish_at")
        if not row.get("youtube_video_id") or not when or datetime.fromisoformat(when.replace("Z","+00:00")) != target(tag):
            problems.append(slot+" YouTube schedule unconfirmed")
        if not (row.get("instagram_container") or row.get("instagram_media_id") or (row.get("instagram_queued") and row.get("video_sha256"))):
            problems.append(slot+" Instagram preparation unconfirmed")
    return missing, problems


def wake(repo,day,at):
    start = instant(day, at)
    if (start-datetime.now(IST)).total_seconds()>5*3600:
        raise RuntimeError("Check GitHub environment wait timers")
    wait_until(start.timestamp())
    now = datetime.now(IST)
    if at not in dict(eligible(now,"")) or day!=str(now.date()):
        print("Stale check skipped")
        return
    if at!=TIMES[-1] and not claim(repo, day+"-"+at.replace(":","")):
        print("Already checked")
        return
    try:
        # A waiting job's checkout can predate an earlier attempt by hours.
        from publishing_state import branch
        content = gh("api",f"repos/{repo}/contents/posted.json?ref={branch(repo)}","-H","Accept: application/vnd.github.raw+json")
        missing, problems = check(day,json.loads(content))
        if at == TIMES[-1]:
            if problems:
                alert(repo, f"Posting at risk | {day} IST | Preparation incomplete", "**Reason** — "+". ".join(problems)+". Check before reposting.")
                raise RuntimeError("Final preparation check failed")
            print("Both releases prepared")
        elif missing:
            print("Prepare",missing)
            print(gh("workflow","run","reels.yml","--ref","main","-R",repo,
                     "-f","batch_day="+day,"-f","slot="+missing[0],"-f","dry_run=false",
                     "-f","attempt="+at,"-f","follow_evening="+str(len(missing)==2).lower()))
        else:
            print("Both videos already rendered. No generation.")
    finally:
        if at=="04:00":
            tomorrow = str(start.date()+timedelta(days=1))
            print(gh("workflow","run","daily.yml","--ref","main","-R",repo,"-f","day="+tomorrow))
