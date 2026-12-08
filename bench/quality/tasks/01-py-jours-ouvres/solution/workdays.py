from datetime import date, timedelta


def business_days(start: date, end: date, holidays=()) -> int:
    """Nombre de jours ouvrés entre start et end inclus (lun-ven, hors jours fériés)."""
    if end < start:
        return 0
    holidays = set(holidays)
    count = 0
    d = start
    while d <= end:
        if d.weekday() < 5 and d not in holidays:
            count += 1
        d += timedelta(days=1)
    return count
