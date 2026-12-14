"""Morning release times in IST, independent of the host timezone."""
from datetime import datetime, timedelta, timezone
import os
import time
from publishing_slot import IST, current_slot

EARLY = {"13 22 * * *", "43 23 * * *", "12 1 * * *", "2 2 * * *"}


def resolve(now, slot, cron):
    local = now.astimezone(IST)
    if slot == "next-morning" and not cron:
        if local.hour < 20:
            raise ValueError("Next morning preparation is available after 20:00 IST")
        return f"{(local + timedelta(days=1)).date()} morning"
    if cron in EARLY:
        if local.hour >= 19 or local.hour < 3:
            return ""
        return f"{local.date()} morning"
    return current_slot(now)


def target(tag):
    dt = datetime.strptime(tag, "reels-slots/%Y-%m-%d-morning")
    return dt.replace(hour=8, tzinfo=IST).astimezone(timezone.utc)


def timer(seconds):
    for hours in (8, 5, 2):
        if seconds >= hours*3600 + 1800:
            return f"ist-morning-{hours}h"
    return "ist-morning-ready"


def wait_until(epoch):
    while True:
        remaining = epoch - time.time()
        if remaining <= 0:
            return
        time.sleep(min(remaining, 60))


if __name__ == "__main__":
    print(resolve(datetime.now(IST), os.getenv("SLOT", ""), os.getenv("CRON", "")))
