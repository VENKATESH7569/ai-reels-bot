"""Schedule independent IST retry timers and a final audit."""
from datetime import datetime, timedelta
import os
import json
import sys

from morning import IST, timer
from checks import eligible, alert, wake, audit, catchup, TIMES, instant


def plan(now, day):
    local = now.astimezone(IST)
    if not day:
        # A delayed schedule must still arm upcoming checks or audit today's batch.
        day = str(local.date() + timedelta(days=int(local.hour >= 20)))
    slots = list(eligible(local, day))
    if not slots and day == str(local.date()) and local >= instant(day, TIMES[-1]):
        slots = [(TIMES[-1], 0)]
    if not slots:
        raise ValueError("No valid timers for this batch date")
    return day, [{"at": at, "timer": clock_timer(seconds)} for at, seconds in slots]


def clock_timer(seconds):
    for hours in (26, 23, 20, 16, 7):
        if seconds >= hours*3600 + 1800 and (hours != 7 or seconds < 8.5*3600):
            return f"ist-batch-{hours}h"
    return timer(seconds)


def run(action):
    day = os.getenv("DAY","")
    if action=="plan":
        now = datetime.now(IST)
        day, slots = plan(now, day)
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:
            print("day="+day,file=f)
            print("matrix="+json.dumps({"include":slots}),file=f)
        print(slots)
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    if action=="audit":
        audit(repo,datetime.now(IST))
    elif action=="catchup":
        catchup(repo,datetime.now(IST),dry_run=os.getenv("DRY_RUN")=="1")
    elif action=="timer-failure":
        # A failed final audit already sent the more specific preparation notice.
        date = day or str(datetime.now(IST).date())
        now = datetime.now(IST)
        if date == str(now.date()) and now >= instant(date, TIMES[-1]):
            if audit(repo, now):
                return
        alert(repo,f"Posting at risk | {date} IST | Timer failure",
              "**Reason** — A scheduler job failed. Verify generation and the scheduled slots in the linked run.")
    elif action=="generation-failed":
        slot = os.environ["SLOT"]
        from failure_notice import notify
        notify(repo,f"{day or datetime.now(IST).date()} {slot or 'automatic'}")
    elif action=="alert":
        from failure_notice import notify
        notify(repo,os.environ["TAG"].split("/")[-1],True)
    elif action=="wake":
        wake(repo,day,os.environ["AT"])


if __name__ == "__main__":
    run(sys.argv[1])
