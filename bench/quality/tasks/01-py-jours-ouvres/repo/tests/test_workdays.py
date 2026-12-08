from datetime import date

from workdays import business_days


def test_reversed_range_is_zero():
    assert business_days(date(2025, 6, 6), date(2025, 6, 2)) == 0
