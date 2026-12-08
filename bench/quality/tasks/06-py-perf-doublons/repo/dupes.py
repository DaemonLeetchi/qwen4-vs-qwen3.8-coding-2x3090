def find_duplicate_emails(users):
    """Retourne la liste triée des emails (normalisés : sans espaces autour, en minuscules)
    qui apparaissent plusieurs fois. Les utilisateurs sans email (None ou vide) sont ignorés."""
    dupes = []
    for i, u in enumerate(users):
        if not u.get("email") or not u["email"].strip():
            continue
        for j, v in enumerate(users):
            if not v.get("email") or not v["email"].strip():
                continue
            if i != j and u["email"].strip().lower() == v["email"].strip().lower():
                e = u["email"].strip().lower()
                if e not in dupes:
                    dupes.append(e)
    return sorted(dupes)
