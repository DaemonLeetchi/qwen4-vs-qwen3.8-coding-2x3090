def parse_amount(s):
    return float(s)


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        header = f.readline().strip().split(",")
        for line in f:
            values = line.strip().split(",")
            rows.append(dict(zip(header, values)))
    return rows


def totals_by_category(path):
    totals = {}
    for r in load(path):
        totals[r["categorie"]] = totals.get(r["categorie"], 0) + parse_amount(r["montant"])
    return totals
