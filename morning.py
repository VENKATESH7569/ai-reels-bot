"""Morning release times in IST, independent of the host timezone."""
from datetime import datetime, timedelta, timezone
import os
import time
from publishing_slot import IST, current_slot

def batch_time(now, day=""):
    local = now.astimezone(IST)
    date = local.date()
    if day:
        date = datetime.strptime(day, "%Y-%m-%d").date()
    elif local.hour >= 20:
        date += timedelta(days=1)
    start = datetime(date.year, date.month, date.day, 5, tzinfo=IST)
    if -3600 < (start-local).total_seconds() <= 86400:
        return start


def resolve(now, slot, day):
    local = now.astimezone(IST)
    if day:
        if day != str(local.date()) or not 5 <= local.hour < 7 or slot not in ("morning", "evening"):
            raise ValueError("Batch renders must start between 05:00 and 06:59 IST on the intended date")
        return f"{day} {slot}"
    return current_slot(now)


def target(tag):
    day, slot = tag.rsplit("-", 1)
    dt = datetime.strptime(day, "reels-slots/%Y-%m-%d")
    hour, minute = {"morning": (7, 45), "evening": (19, 30)}[slot]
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
    print(resolve(datetime.now(IST), os.getenv("SLOT", ""), os.getenv("BATCH_DAY", "")))
