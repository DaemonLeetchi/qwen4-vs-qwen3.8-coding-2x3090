from decimal import ROUND_HALF_UP, Decimal

DEFAULT_VAT = Decimal("0.20")
CENT = Decimal("0.01")


def compute_total(lines, discount_pct=0, vat_rate=DEFAULT_VAT) -> Decimal:
    """Total TTC arrondi au centime. lines : itérable de (quantité, prix_unitaire)."""
    subtotal = sum((Decimal(str(q)) * Decimal(str(p)) for q, p in lines), Decimal("0"))
    subtotal = subtotal * (Decimal(100) - Decimal(str(discount_pct))) / Decimal(100)
    total = subtotal * (Decimal(1) + Decimal(str(vat_rate)))
    return total.quantize(CENT, rounding=ROUND_HALF_UP)
