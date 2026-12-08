import csv
from decimal import Decimal

_SPACES = (" ", " ", " ")


def parse_amount(s):
    s = s.strip()
    for sp in _SPACES:
        s = s.replace(sp, "")
    return Decimal(s.replace(",", "."))


def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def totals_by_category(path):
    totals = {}
    for r in load(path):
        cat = r["categorie"]
        totals[cat] = totals.get(cat, Decimal("0")) + parse_amount(r["montant"])
    return totals
