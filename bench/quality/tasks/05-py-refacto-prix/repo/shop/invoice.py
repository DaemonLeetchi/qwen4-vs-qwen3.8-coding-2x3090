from decimal import ROUND_HALF_UP, Decimal


def invoice_total(items, discount_pct=0):
    """items : liste de dicts {"qty": int, "price": str | Decimal}"""
    st = Decimal("0")
    for it in items:
        st += it["qty"] * Decimal(str(it["price"]))
    st = st - st * Decimal(discount_pct) / 100
    vat = st * Decimal("0.20")
    return (st + vat).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
