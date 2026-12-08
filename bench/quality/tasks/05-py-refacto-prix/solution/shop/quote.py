from shop.pricing import DEFAULT_VAT, compute_total


def quote_total(lines, discount_pct=0, vat_rate=DEFAULT_VAT):
    """lines : liste de tuples (qty, unit_price)"""
    return compute_total(lines, discount_pct, vat_rate)
