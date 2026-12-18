"""Evaluate the latest remote receipts at each IST checkpoint."""
import json
import os
import subprocess
from datetime import datetime, timedelta
from morning import IST, target, wait_until

TIMES = ("04:00","05:00","06:00","07:25")
GENERATION_TIMES = TIMES[:-1]   # 04:00, 05:00, 06:00 build attempts; 07:25 only audits

# Windows (IST minutes) that reels.yml / morning.resolve / publishing_slot actually accept.
# catchup() must never dispatch a run those gates would refuse.
BATCH_START = 240               # 04:00, batch builds are refused earlier
MORNING_BATCH_END = 420         # 07:00, morning.resolve cutoff for a batch morning build
EVENING_RECOVERY_START = 420    # evening can be rebuilt (attempt=recovery) once the morning batch window is over
EVENING_RECOVERY_END = 1080     # 18:00, latest start that can still be staged for the 19:30 release
MORNING_RELEASE = 465           # 07:45, publishing_slot "morning" window opens (late, immediate publish)
EVENING_RELEASE = 1170          # 19:30, publishing_slot "evening" window opens (late, immediate publish)
LATE_MORNING_DEFAULT = "12:00"  # a missed morning reel is still published immediately until this time
LATE_EVENING_DEFAULT = "21:20"  # a missed evening reel is still published immediately until this time
RETRY_HOURS = 3                 # recovery/late builds are retried at most once per 3 hour bucket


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


def unclaim(repo, name):
    """Release a dispatch claim whose workflow run was never started.

    Only reels-batches/* (this scheduler's own bookkeeping) is ever removed. The
    publishing tags reels-slots/* and instagram-publish/* are never touched.
    """
    try:
        gh("api","-X","DELETE",f"repos/{repo}/git/refs/tags/reels-batches/{name}","--silent")
        print("Released unused claim", name)
    except Exception as exc:
        print("::warning::Could not release claim", name, type(exc).__name__)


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
        if (row.get("youtube_video_id") and row.get("instagram_media_id")
                and {"youtube","instagram"}.issubset(row.get("platforms",[]))):
            continue
        when = row.get("youtube_publish_at")
        if not row.get("youtube_video_id") or not when or datetime.fromisoformat(when.replace("Z","+00:00")) != target(tag):
            problems.append(slot+" YouTube schedule unconfirmed")
        if not (row.get("instagram_container") or row.get("instagram_media_id") or (row.get("instagram_queued") and row.get("video_sha256"))):
            problems.append(slot+" Instagram preparation unconfirmed")
    return missing, problems


def history(repo):
    from publishing_state import branch
    return json.loads(gh("api", f"repos/{repo}/contents/posted.json?ref={branch(repo)}",
                         "-H", "Accept: application/vnd.github.raw+json"))


def audit(repo, now, rows=None):
    """Alert even when no reel workflow was dispatched. Never upload from this check."""
    day = str(now.date())
    if now < instant(day, TIMES[-1]):
        return []
    if rows is None:
        rows = history(repo)
    missing, problems = check(day, rows)
    if problems:
        reason = ". ".join(problems) + "."
        if missing:
            attempts = gh("api", f"repos/{repo}/git/matching-refs/tags/reels-batches/{day}-",
                          "--jq", "length")
            if attempts == "0":
                reason += " No 04:00, 05:00 or 06:00 IST generation timer claimed the batch."
            else:
                reason += " Generation was attempted but preparation was not confirmed."
        alert(repo, f"Posting failed | {day} IST | Preparation incomplete",
              "**Reason** — " + reason + " Check the linked runs before retrying.")
    for slot, deadline in (("morning","08:05"),("evening","19:50")):
        if slot in missing or now < instant(day, deadline):
            continue
        row = next(r for r in reversed(rows) if r.get("slot_tag")==f"reels-slots/{day}-{slot}")
        absent = [name for name, key in (("YouTube","youtube_video_id"),("Instagram","instagram_media_id"))
                  if not row.get(key) or name.lower() not in row.get("platforms",[])]
        if absent:
            alert(repo, f"Posting unconfirmed | {day} {slot} IST",
                  "**Reason** — Missing delivery receipt for " + " and ".join(absent)
                  + ". Verify the profiles before retrying.")
    return problems


def _minutes(clock):
    hour, minute = clock.split(":")
    return int(hour)*60 + int(minute)


def _limit(name, default):
    """IST minute until which a late publish is allowed. Set the variable to off to disable."""
    value = os.getenv(name, "").strip().lower() or default
    return None if value in ("off", "false", "no", "0") else _minutes(value)


def _inputs(**values):
    return [arg for key, value in values.items() for arg in ("-f", f"{key}={value}")]


def decide(now, rows, reserved=()):
    """Return the dispatches that may be needed right now, in priority order, from the clock and saved receipts only.

    Nothing here trusts that a particular cron event arrived on time. Every tick asks the same
    question, so a delayed or dropped schedule event only postpones the answer.
    """
    local = now.astimezone(IST)
    day = str(local.date())
    minute = local.hour*60 + local.minute
    missing = [slot for slot in check(day, rows)[0] if slot not in reserved]
    if not missing:
        return []
    bucket = f"{local.hour//RETRY_HOURS:02d}"
    attempt = next((t for t in reversed(GENERATION_TIMES) if _minutes(t) <= minute), None)
    if BATCH_START <= minute < MORNING_BATCH_END and attempt:
        # Same decision wake() makes: morning first, and the evening follows it when both are missing.
        slot = missing[0]
        return [dict(claim=f"{day}-{attempt.replace(':','')}", slot=slot, label=f"{attempt} attempt",
                     args=_inputs(batch_day=day, slot=slot, dry_run="false", attempt=attempt,
                                  follow_evening=str(len(missing) == 2).lower()))]
    late_morning = _limit("LATE_MORNING_UNTIL", LATE_MORNING_DEFAULT)
    late_evening = _limit("LATE_EVENING_UNTIL", LATE_EVENING_DEFAULT)
    actions = []
    for slot in missing:   # morning is listed first, so it gets the first claim
        if slot == "morning":
            if late_morning and MORNING_RELEASE <= minute < min(late_morning,EVENING_RELEASE):
                actions.append(dict(claim=f"{day}-morning-late-{bucket}", slot=slot, label="late morning publish",
                                    args=_inputs(slot=slot, dry_run="false", attempt="late", follow_evening="false")))
        elif EVENING_RECOVERY_START <= minute < EVENING_RECOVERY_END:
            actions.append(dict(claim=f"{day}-evening-recovery-{bucket}", slot=slot, label="evening recovery build",
                                args=_inputs(batch_day=day, slot=slot, dry_run="false", attempt="recovery",
                                             follow_evening="false")))
        elif late_evening and EVENING_RELEASE <= minute < min(late_evening,1280):
            actions.append(dict(claim=f"{day}-evening-late-{minute//30}", slot=slot, label="late evening publish",
                                args=_inputs(slot=slot, dry_run="false", attempt="late", follow_evening="false")))
    return actions


def reserved_slots(repo, day, slots):
    """Slots whose reels-slots tag already exists. reels.yml would skip them as duplicates anyway."""
    held = set()
    for slot in slots:
        tag = f"reels-slots/{day}-{slot}"
        refs = gh("api", f"repos/{repo}/git/matching-refs/tags/{tag}", "--jq", ".[].ref")
        marker = f"instagram-publish/{tag}"
        sent = gh("api", f"repos/{repo}/git/matching-refs/tags/{marker}", "--jq", ".[].ref")
        if f"refs/tags/{tag}" in refs.splitlines() or f"refs/tags/{marker}" in sent.splitlines():
            held.add(slot)
    return held


def resume_instagram(repo, local, rows):
    """Only resume a known YouTube upload when the Instagram write never started."""
    day=str(local.date())
    minute=local.hour*60+local.minute
    if not MORNING_RELEASE <= minute < 1280:
        return []
    slot="evening" if minute>=EVENING_RELEASE else "morning"
    tag=f"reels-slots/{day}-{slot}"
    records=[r for r in rows if r.get("slot_tag")==tag]
    if len(records)!=1:
        return []
    row=records[0]
    if (row.get("platforms")!=["youtube"] or not row.get("youtube_video_id")
        or row.get("instagram_media_id") or not str(row.get("run_id","")).isdigit()):
        return []
    if gh("api",f"repos/{repo}/actions/runs/{row['run_id']}","--jq",".status")!="completed":
        return []
    for prefix,expected in (("",True),("instagram-publish/",False)):
        name=prefix+tag
        refs=gh("api",f"repos/{repo}/git/matching-refs/tags/{name}","--jq",".[].ref")
        if (f"refs/tags/{name}" in refs.splitlines())!=expected:
            return []
    return [dict(slot=slot,claim=f"{day}-{slot}-instagram-{minute//30}",
                 label="resume Instagram only",args=_inputs(slot=slot,dry_run="false",attempt="resume"))]


def catchup(repo, now, rows=None, dry_run=False):
    """Idempotent reconciler. Safe to run on every tick, from any trigger, any number of times."""
    local = now.astimezone(IST)
    day = str(local.date())
    rows = history(repo) if rows is None else rows
    missing = check(day, rows)[0]

    # A live render has no publish tag yet. Do not supersede its pending successor.
    busy = gh("run","list","-R",repo,"--workflow","reels.yml","--branch","main",
              "--limit","30","--json","status","--jq",
              '.[] | select(.status!="completed" and .status!="waiting") | .status')
    if busy:
        print("Render already running or queued")
        return []
    held = reserved_slots(repo, day, missing)
    plan = resume_instagram(repo,local,rows) + decide(local, rows, held)
    if not plan:
        print(f"{day} {local:%H:%M} IST: missing {missing}, reserved {sorted(held)}. No build is allowed now.")
        return []
    first = plan[0]
    print(f"{day} {local:%H:%M} IST: {first['label']} for {first['slot']} (claim {first['claim']})")
    if dry_run:
        print("Dry run. Nothing dispatched. Candidates:", [a["claim"] for a in plan])
        return plan
    # At most one dispatch per tick, so reels.yml (one pending run per concurrency group) never drops one.
    # Try candidates in priority order: a slot already claimed in this window must not starve the other.
    for action in plan:
        if not claim(repo, action["claim"]):
            print("Already handled:", action["claim"])
            continue
        print(f"Dispatching {action['label']} for {action['slot']}")
        try:
            print(gh("workflow","run","reels.yml","--ref","main","-R",repo,*action["args"]))
        except subprocess.CalledProcessError:
            # Only release the scheduler tag after confirming there is no new active run.
            if not gh("run","list","-R",repo,"-w","reels.yml","--limit","10",
                      "--json","status","--jq",'.[]|select(.status!="completed")|.status'):
                unclaim(repo, action["claim"])
            raise
        return [action]
    return []


def wake(repo,day,at):
    start = instant(day, at)
    if (start-datetime.now(IST)).total_seconds()>5*3600:
        raise RuntimeError("Check GitHub environment wait timers")
    wait_until(start.timestamp())
    now = datetime.now(IST)
    if day!=str(now.date()) or (at!=TIMES[-1] and at not in dict(eligible(now,""))):
        print("Stale check skipped")
        return
    name = day+"-"+at.replace(":","")
    claimed = at!=TIMES[-1]
    if claimed and not claim(repo, name):
        print("Already checked")
        return
    dispatched = False
    try:
        # A waiting job's checkout can predate an earlier attempt by hours.
        rows = history(repo)
        missing, problems = check(day,rows)
        if at == TIMES[-1]:
            if audit(repo, now, rows):
                raise RuntimeError("Final preparation check failed")
            print("Both releases prepared")
        elif missing:
            print("Prepare",missing)
            dispatched = True  # a lost workflow response is ambiguous
            print(gh("workflow","run","reels.yml","--ref","main","-R",repo,
                     *_inputs(batch_day=day, slot=missing[0], dry_run="false", attempt=at,
                              follow_evening=str(len(missing)==2).lower())))
        else:
            print("Both videos already rendered. No generation.")
    except Exception:
        if claimed and not dispatched:
            unclaim(repo, name)   # a failed lookup must not burn this attempt
        raise
    finally:
        if at=="04:00":
            tomorrow = str(start.date()+timedelta(days=1))
            print(gh("workflow","run","daily.yml","--ref","main","-R",repo,"-f","day="+tomorrow))
