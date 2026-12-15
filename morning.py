"""Morning release times in IST, independent of the host timezone."""
from datetime import datetime, timedelta, timezone
import os
import time
from publishing_slot import IST, current_slot

EARLY = {"13 22 * * *", "43 23 * * *", "12 1 * * *", "2 2 * * *"}


def resolve(now, slot, cron):
    local = now.astimezone(IST)
    if slot == "next-morning" and not cron:
        if local.hour*60+local.minute < 1170:
            raise ValueError("Next morning preparation is available from 19:30 IST")
        return f"{(local + timedelta(days=1)).date()} morning"
    if slot == "next-evening" and not cron:
        if not 480 <= local.hour*60+local.minute < 1170:
            raise ValueError("Evening preparation requires the current morning window")
        return f"{local.date()} evening"
    if cron in EARLY:
        if local.hour >= 19 or local.hour < 3:
            return ""
        return f"{local.date()} morning"
    return current_slot(now)


def target(tag):
    day, slot = tag.rsplit("-", 1)
    dt = datetime.strptime(day, "reels-slots/%Y-%m-%d")
    hour, minute = {"morning": (8, 0), "evening": (19, 30)}[slot]
    return dt.replace(hour=hour, minute=minute, tzinfo=IST).astimezone(timezone.utc)


def timer(seconds):
    for hours in (12, 11, 10):
        if seconds >= hours*3600 + 1800:
            return f"ist-release-{hours}h"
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
