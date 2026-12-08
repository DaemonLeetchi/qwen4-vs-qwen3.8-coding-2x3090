from decimal import Decimal

from shop.cart import Cart
from shop.invoice import invoice_total
from shop.quote import quote_total


def test_cart_total():
    c = Cart()
    c.add("A", 2, "10.00")
    c.add("B", 1, "5")
    assert c.total() == Decimal("30.00")
    assert c.total(discount_pct=10) == Decimal("27.00")


def test_invoice_total():
    assert invoice_total([{"qty": 2, "price": "10.00"}]) == Decimal("24.00")


def test_quote_total():
    assert quote_total([(2, "10.00"), (1, "5")], discount_pct=10) == Decimal("27.00")
