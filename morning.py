"""Morning release times in IST, independent of the host timezone."""
from datetime import datetime, timedelta, timezone
import os
import time
from publishing_slot import IST, current_slot, EVENING_RELEASE

def resolve(now, slot, day, recovery=False):
    local = now.astimezone(IST)
    if day:
        cutoff = (1140 if recovery else 480) if slot=="evening" else (435 if recovery else 420)
        if day != str(local.date()) or not 240 <= local.hour*60+local.minute < cutoff or slot not in ("morning", "evening"):
            raise ValueError("Outside the batch window for this date and slot")
        return f"{day} {slot}"
    return current_slot(now)


def target(tag):
    day, slot = tag.rsplit("-", 1)
    dt = datetime.strptime(day, "reels-slots/%Y-%m-%d")
    # Keep old receipts comparable during audits.
    evening = 1170 if dt.date().isoformat() < "2026-12-19" else EVENING_RELEASE
    hour, minute = {"morning": (7, 45), "evening": divmod(evening, 60)}[slot]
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
    print(resolve(datetime.now(IST), os.getenv("SLOT", ""), os.getenv("BATCH_DAY", ""), os.getenv("ATTEMPT")=="recovery"))
