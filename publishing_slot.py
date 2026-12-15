"""Return the eligible IST publishing slot for this runner's current time."""
from datetime import datetime, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))


def current_slot(now):
    local = now.astimezone(IST)
    minute = local.hour * 60 + local.minute
    for name, start, end in (("morning", 465, 1170), ("evening", 1170, 1440)):
        if start <= minute < end:
            return f"{local.date()} {name}"
    return ""


if __name__ == "__main__":
    print(current_slot(datetime.now().astimezone()))
