"""Start a single IST batch. Only the winner of the date claim arms tomorrow."""
from datetime import datetime, timedelta
import os
import subprocess
import sys

from morning import IST, batch_time, timer, wait_until


def clock_timer(seconds):
    for hours in (23, 20, 16, 7):
        if seconds >= hours*3600 + 1800 and (hours != 7 or seconds < 8.5*3600):
            return f"ist-batch-{hours}h"
    return timer(seconds)


def run(action):
    now = datetime.now(IST)
    start = batch_time(now, os.getenv("DAY", ""))
    if not start:
        print("Outside daily start window.")
        return
    day = str(start.date())
    seconds = (start-now).total_seconds()
    if action == "plan":
        env = clock_timer(seconds)
        print("Batch", start.isoformat(), env)
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print(f"day={day}", f"timer={env}", sep="\n", file=out)
        return
    if action != "wake" or seconds > 5*3600:
        raise RuntimeError("Check the GitHub environment wait timer")
    wait_until(start.timestamp())
    if not batch_time(datetime.now(IST), day):
        raise RuntimeError("Stale batch")
    repo = os.environ["GITHUB_REPOSITORY"]
    ref = f"tags/reels-batches/{day}"
    claim = subprocess.run(["gh","api","-X","POST",f"repos/{repo}/git/refs","-f",
                            f"ref=refs/{ref}","-f","sha="+os.environ["GITHUB_SHA"],"--silent"])
    if claim.returncode:
        subprocess.run(["gh","api",f"repos/{repo}/git/ref/{ref}","--silent"],check=True)
        print("Batch already claimed.")
        return
    try:
        subprocess.run(["gh","workflow","run","reels.yml","--ref","main","-R",repo,
                        "-f","batch_day="+day,"-f","slot=morning","-f","dry_run=false"],check=True)
    finally:
        tomorrow = str(start.date()+timedelta(days=1))
        subprocess.run(["gh","workflow","run","daily.yml","--ref","main","-R",repo,
                        "-f","day="+tomorrow],check=True)


if __name__ == "__main__":
    run(sys.argv[1])
