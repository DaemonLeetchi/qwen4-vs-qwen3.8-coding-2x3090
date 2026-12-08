import inspect
import re
from decimal import Decimal

import pytest

import shop.cart as cart_mod
import shop.invoice as invoice_mod
import shop.quote as quote_mod
from shop.cart import Cart
from shop.invoice import invoice_total
from shop.pricing import compute_total
from shop.quote import quote_total


def test_compute_total_basic():
    assert compute_total([(2, "10.00"), (1, 5)]) == Decimal("30.00")


def test_compute_total_discount_single_rounding():
    # 3 x 19.99 = 59.97 ; -15 % = 50.9745 ; x1.2 = 61.1694 -> 61.17
    assert compute_total([(3, "19.99")], discount_pct=15) == Decimal("61.17")


def test_compute_total_rounds_once_at_the_end():
    # 0.125 x 1.2 = 0.15 (arrondir avant la TVA donnerait 0.16)
    assert compute_total([(1, "0.125")]) == Decimal("0.15")


@pytest.mark.parametrize("rate,expected", [("0.055", "21.10"), ("0.10", "22.00"), ("0.20", "24.00")])
def test_compute_total_vat_rates(rate, expected):
    assert compute_total([(2, Decimal("10"))], vat_rate=Decimal(rate)) == Decimal(expected)


def test_returns_decimal():
    assert isinstance(compute_total([(1, 1)]), Decimal)


def test_quote_rounding_bug_fixed():
    assert quote_total([(1, "0.125")]) == Decimal("0.15")


def test_all_three_consistent_with_vat():
    c = Cart()
    c.add("A", 3, "19.99")
    rate = Decimal("0.055")
    expected = compute_total([(3, "19.99")], discount_pct=15, vat_rate=rate)
    assert c.total(discount_pct=15, vat_rate=rate) == expected
    assert invoice_total([{"qty": 3, "price": "19.99"}], discount_pct=15, vat_rate=rate) == expected
    assert quote_total([(3, "19.99")], discount_pct=15, vat_rate=rate) == expected


@pytest.mark.parametrize("mod", [cart_mod, invoice_mod, quote_mod])
def test_modules_delegate_to_pricing(mod):
    src = inspect.getsource(mod)
    assert "compute_total" in src
    assert not re.search(r"""Decimal\(\s*["'](1\.2|1\.20|0\.20|0\.2)["']\s*\)""", src)
