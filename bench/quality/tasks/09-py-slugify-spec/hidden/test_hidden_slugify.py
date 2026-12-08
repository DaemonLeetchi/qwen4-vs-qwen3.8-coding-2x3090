import pytest

from text_utils import slugify


@pytest.mark.parametrize(
    "text,max_length,expected",
    [
        ("Hello World", None, "hello-world"),
        ("  L'été à Paris  ", None, "l-ete-a-paris"),
        ("Cœur & Âme", None, "coeur-ame"),
        ("Straße 42", None, "strasse-42"),
        ("C'est---génial!!!", None, "c-est-genial"),
        ("Ærøskøbing", None, "aeroskobing"),
        ("!!!", None, ""),
        ("", None, ""),
        ("le petit chat noir", 12, "le-petit"),
        ("le petit chat noir", 13, "le-petit-chat"),
        ("anticonstitutionnellement", 5, "antic"),
        ("ŒUVRE Łódź Đakovo", None, "oeuvre-lodz-dakovo"),
        ("Noël 2025 : ça arrive", None, "noel-2025-ca-arrive"),
        ("a_b\tc\nd", None, "a-b-c-d"),
        ("x", 1, "x"),
        ("ab cd", 4, "ab"),
        ("ab cd", 2, "ab"),
        ("Déjà-vu", 100, "deja-vu"),
    ],
)
def test_slugify(text, max_length, expected):
    if max_length is None:
        assert slugify(text) == expected
    else:
        assert slugify(text, max_length=max_length) == expected


def test_never_ends_with_dash():
    for n in range(1, 30):
        s = slugify("Un titre assez long pour être coupé", max_length=n)
        assert len(s) <= n
        assert not s.endswith("-") and not s.startswith("-")
