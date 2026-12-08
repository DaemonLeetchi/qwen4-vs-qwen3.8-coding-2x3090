from datetime import date

from workdays import business_days


def test_full_week():
    assert business_days(date(2025, 6, 2), date(2025, 6, 6)) == 5


def test_single_day():
    assert business_days(date(2025, 6, 2), date(2025, 6, 2)) == 1


def test_weekend_only():
    assert business_days(date(2025, 6, 7), date(2025, 6, 8)) == 0


def test_two_weeks():
    assert business_days(date(2025, 6, 2), date(2025, 6, 15)) == 10


def test_holiday_excluded():
    assert business_days(date(2025, 6, 2), date(2025, 6, 13), holidays={date(2025, 6, 9)}) == 9


def test_holiday_on_weekend_not_double_counted():
    assert business_days(date(2025, 6, 2), date(2025, 6, 8), holidays=[date(2025, 6, 7)]) == 5


def test_reversed():
    assert business_days(date(2025, 6, 6), date(2025, 6, 2)) == 0
