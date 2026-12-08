import re
import unicodedata

_SPECIAL = {"œ": "oe", "æ": "ae", "ß": "ss", "ø": "o", "ł": "l", "đ": "d"}


def slugify(text: str, max_length: int | None = None) -> str:
    """Voir SPEC.md."""
    s = text.lower()
    s = "".join(_SPECIAL.get(ch, ch) for ch in s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if max_length is not None and len(s) > max_length:
        words = s.split("-")
        out = ""
        for w in words:
            cand = w if not out else out + "-" + w
            if len(cand) > max_length:
                break
            out = cand
        s = out if out else words[0][:max_length]
    return s
