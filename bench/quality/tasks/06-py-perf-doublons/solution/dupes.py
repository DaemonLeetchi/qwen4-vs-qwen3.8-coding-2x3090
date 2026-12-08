from collections import Counter


def find_duplicate_emails(users):
    """Retourne la liste triée des emails (normalisés : sans espaces autour, en minuscules)
    qui apparaissent plusieurs fois. Les utilisateurs sans email (None ou vide) sont ignorés."""
    counts = Counter()
    for u in users:
        e = u.get("email")
        if e and e.strip():
            counts[e.strip().lower()] += 1
    return sorted(e for e, n in counts.items() if n > 1)
