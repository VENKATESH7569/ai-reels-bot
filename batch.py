"""Schedule independent IST retry timers and a final audit."""
from datetime import datetime
import os
import json
import sys

from morning import IST, timer
from checks import eligible, alert, wake


def clock_timer(seconds):
    for hours in (26, 23, 20, 16, 7):
        if seconds >= hours*3600 + 1800 and (hours != 7 or seconds < 8.5*3600):
            return f"ist-batch-{hours}h"
    return timer(seconds)


def run(action):
    day = os.getenv("DAY","")
    if action=="plan":
        now = datetime.now(IST)
        slots = [{"at":at,"timer":clock_timer(seconds)} for at,seconds in eligible(now,day)]
        if slots:
            with open(os.environ["GITHUB_OUTPUT"],"a") as f:
                print("day="+(day or str(now.date())),file=f)
                print("matrix="+json.dumps({"include":slots}),file=f)
        print(slots)
        return
    repo = os.environ["GITHUB_REPOSITORY"]
    if action=="generation-failed":
        slot = os.environ["SLOT"]
        alert(repo,f"{day} IST {slot} video failed on the final attempt",
              "The 06:00 generation or staging job failed. Check platform receipts before retrying.")
    elif action=="alert":
        alert(repo,"Instagram release failed for "+os.environ["TAG"],"Check the platform and release logs before retrying.")
    elif action=="wake":
        wake(repo,day,os.environ["AT"])


if __name__ == "__main__":
    run(sys.argv[1])
