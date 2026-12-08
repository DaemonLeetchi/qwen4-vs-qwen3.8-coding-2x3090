from decimal import ROUND_HALF_UP, Decimal


def quote_total(lines, discount_pct=0):
    """lines : liste de tuples (qty, unit_price)"""
    st = sum((Decimal(q) * Decimal(str(p)) for q, p in lines), Decimal("0"))
    st = (st * (1 - Decimal(discount_pct) / 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return (st * Decimal("1.2")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
