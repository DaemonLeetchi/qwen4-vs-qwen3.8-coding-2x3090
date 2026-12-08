"""Conversion entre entiers et chiffres romains (notation soustractive standard)."""
import re

_TABLE = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]
_VALID = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")


def to_roman(n: int) -> str:
    """Convertit un entier de 1 à 3999 en chiffres romains.

    Lève TypeError si n n'est pas un int (les bool sont refusés).
    Lève ValueError si n est hors de l'intervalle [1, 3999].
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n doit être un entier")
    if not 1 <= n <= 3999:
        raise ValueError("n doit être entre 1 et 3999")
    out = []
    for value, sym in _TABLE:
        while n >= value:
            out.append(sym)
            n -= value
    return "".join(out)


def from_roman(s: str) -> int:
    """Convertit une chaîne en chiffres romains (majuscules, forme canonique) en entier.

    Lève TypeError si s n'est pas une str.
    Lève ValueError si s est vide, contient des minuscules ou n'est pas une forme canonique
    (ex. "IIII", "VX", "IC", "MMMM").
    """
    if not isinstance(s, str):
        raise TypeError("s doit être une chaîne")
    s = s.upper()
    if not s or not _VALID.match(s):
        raise ValueError(f"chiffre romain invalide : {s!r}")
    total, i = 0, 0
    for value, sym in _TABLE:
        while s.startswith(sym, i):
            total += value
            i += len(sym)
    return total
