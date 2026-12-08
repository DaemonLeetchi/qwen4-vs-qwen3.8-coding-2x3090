from decimal import Decimal

import pytest

from transactions import parse_amount, totals_by_category

CSV = (
    "date,libelle,categorie,montant\n"
    '2025-01-02,"CARREFOUR, PARIS 11",Courses,"-45,20"\n'
    '2025-01-03,SALAIRE,Revenus,"2 500,00"\n'
    '2025-01-05,"AMAZON ""PRIME""",Abonnements,"-6,99"\n'
    '2025-01-09,"LECLERC, NANTES",Courses,"-1 254,86"\n'
    '2025-01-12,REMBOURSEMENT,Revenus,"+12,50"\n'
    '2025-01-15,"BOULANGERIE ""CHEZ PAUL"", LYON",Courses,"-0,10"\n'
    '2025-01-16,"BOULANGERIE",Courses,"-0,20"\n'
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1 234,56", "1234.56"),
        ("1 234,56", "1234.56"),
        ("1 234,56", "1234.56"),
        ("-12,50", "-12.50"),
        ("+3,40", "3.40"),
        ("12", "12"),
        (" 7,05 ", "7.05"),
    ],
)
def test_parse_amount(raw, expected):
    assert Decimal(str(parse_amount(raw))) == Decimal(expected)


def test_totals(tmp_path):
    p = tmp_path / "releve.csv"
    p.write_text(CSV, encoding="utf-8")
    t = totals_by_category(str(p))
    assert set(t) == {"Courses", "Revenus", "Abonnements"}
    assert Decimal(str(t["Courses"])) == Decimal("-1300.36")
    assert Decimal(str(t["Revenus"])) == Decimal("2512.50")
    assert Decimal(str(t["Abonnements"])) == Decimal("-6.99")


def test_totals_are_exact_decimal(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("date,libelle,categorie,montant\n" + "".join(
        f'2025-02-{i:02d},X,Divers,"0,10"\n' for i in range(1, 11)), encoding="utf-8")
    t = totals_by_category(str(p))
    assert isinstance(t["Divers"], Decimal)
    assert t["Divers"] == Decimal("1.00")
