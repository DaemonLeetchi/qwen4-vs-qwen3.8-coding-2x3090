import subprocess
import sys
from pathlib import Path

import pytest

from dupes import find_duplicate_emails


def test_behaviour():
    users = [
        {"email": "A@x.fr"},
        {"email": " a@x.fr "},
        {"email": "b@x.fr"},
        {"email": None},
        {"email": "   "},
        {},
        {"email": "c@x.fr"},
        {"email": "C@X.FR"},
        {"email": "c@x.fr"},
    ]
    assert find_duplicate_emails(users) == ["a@x.fr", "c@x.fr"]


def test_no_dupes():
    assert find_duplicate_emails([{"email": "a@b"}, {"email": "b@b"}]) == []
    assert find_duplicate_emails([]) == []


PERF_CODE = """
import time
from dupes import find_duplicate_emails
users = [{"email": f"user{i % 150000}@exemple.fr"} for i in range(200000)]
t = time.perf_counter()
res = find_duplicate_emails(users)
el = time.perf_counter() - t
assert len(res) == 50000 and res[0] == "user0@exemple.fr", len(res)
print(el)
"""


def test_performance():
    root = Path(__file__).resolve().parent.parent
    try:
        r = subprocess.run([sys.executable, "-c", PERF_CODE], cwd=root, capture_output=True,
                           text=True, timeout=10)
    except subprocess.TimeoutExpired:
        pytest.fail("trop lent : plus de 10 s pour 200 000 utilisateurs")
    assert r.returncode == 0, r.stderr
    assert float(r.stdout.strip()) < 1.5
