from shop.pricing import DEFAULT_VAT, compute_total


def invoice_total(items, discount_pct=0, vat_rate=DEFAULT_VAT):
    """items : liste de dicts {"qty": int, "price": str | Decimal}"""
    return compute_total([(it["qty"], it["price"]) for it in items], discount_pct, vat_rate)
