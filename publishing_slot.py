"""Return the eligible IST publishing slot for this runner's current time."""
from datetime import datetime, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))


EVENING_RELEASE = 20 * 60  # minutes after midnight IST


def current_slot(now):
    local = now.astimezone(IST)
    minute = local.hour * 60 + local.minute
    for name, start, end in (("morning", 465, EVENING_RELEASE), ("evening", EVENING_RELEASE, 1440)):
        if start <= minute < end:
            return f"{local.date()} {name}"
    return ""


if __name__ == "__main__":
    print(current_slot(datetime.now().astimezone()))


def guard_request(tag, now=None):
    """Never start a late write after the day or publishing window has closed."""
    if not tag:
        return
    local=(now or datetime.now(IST)).astimezone(IST)
    day,slot=tag.rsplit("-",1)
    if (day!=f"reels-slots/{local.date()}" or slot not in ("morning","evening")
            or local.hour*60+local.minute >= (EVENING_RELEASE if slot=="morning" else 1280)):
        raise RuntimeError("Publishing cutoff reached before upload")
