"""Statistiques sur des logs d'accès HTTP.

Format d'une ligne (type nginx, avec le temps de réponse en secondes en dernier champ) :
    127.0.0.1 - - [10/Oct/2025:13:55:36 +0200] "GET /api/users/42?x=1 HTTP/1.1" 200 512 0.123
"""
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


def endpoint_stats(lines):
    raise NotImplementedError
