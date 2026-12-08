from decimal import ROUND_HALF_UP, Decimal


class Cart:
    def __init__(self):
        self.lines = []  # (sku, qty, unit_price: Decimal)

    def add(self, sku, qty, unit_price):
        self.lines.append((sku, qty, Decimal(str(unit_price))))

    def total(self, discount_pct=0):
        subtotal = sum((q * p for _, q, p in self.lines), Decimal("0"))
        subtotal = subtotal * (Decimal(100) - Decimal(discount_pct)) / Decimal(100)
        total = subtotal * Decimal("1.20")
        return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
