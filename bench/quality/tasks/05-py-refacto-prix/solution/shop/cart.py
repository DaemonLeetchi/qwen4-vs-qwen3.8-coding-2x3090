from decimal import Decimal

from shop.pricing import DEFAULT_VAT, compute_total


class Cart:
    def __init__(self):
        self.lines = []  # (sku, qty, unit_price: Decimal)

    def add(self, sku, qty, unit_price):
        self.lines.append((sku, qty, Decimal(str(unit_price))))

    def total(self, discount_pct=0, vat_rate=DEFAULT_VAT):
        return compute_total([(q, p) for _, q, p in self.lines], discount_pct, vat_rate)
