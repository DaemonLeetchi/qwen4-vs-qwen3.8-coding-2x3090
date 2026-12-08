"""Statistiques sur des logs d'accès HTTP.

Format d'une ligne (type nginx, avec le temps de réponse en secondes en dernier champ) :
    127.0.0.1 - - [10/Oct/2025:13:55:36 +0200] "GET /api/users/42?x=1 HTTP/1.1" 200 512 0.123
"""
import math
import re

_LINE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "(?P<method>[A-Z]+) (?P<target>\S+) HTTP/[\d.]+" '
    r"(?P<status>\d{3}) (?P<size>\d+|-) (?P<rt>\d+(?:\.\d+)?)$"
)


def parse_line(line: str):
    """Retourne un dict (method, target, status:int, rt:float) ou None si la ligne est mal formée."""
    m = _LINE.match(line.strip())
    if not m:
        return None
    return {
        "method": m["method"],
        "target": m["target"],
        "status": int(m["status"]),
        "rt": float(m["rt"]),
    }


def _normalise(target: str) -> str:
    path = target.split("?", 1)[0]
    segs = ["" if i == 0 else (":id" if s.isdigit() else s) for i, s in enumerate(path.split("/"))]
    path = "/".join(segs)
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/") or "/"
    return path or "/"


def _rank(sorted_vals, p):
    return sorted_vals[max(0, math.ceil(p / 100 * len(sorted_vals)) - 1)]


def endpoint_stats(lines):
    groups = {}
    for ln in lines:
        rec = parse_line(ln)
        if rec is None:
            continue
        key = f"{rec['method']} {_normalise(rec['target'])}"
        groups.setdefault(key, []).append(rec)
    out = {}
    for key, recs in groups.items():
        rts = sorted(r["rt"] for r in recs)
        errors = sum(1 for r in recs if r["status"] >= 500)
        out[key] = {
            "count": len(recs),
            "p50": _rank(rts, 50),
            "p95": _rank(rts, 95),
            "error_rate": round(errors / len(recs), 4),
        }
    return out
