import subprocess
import sys
from pathlib import Path

import pytest

from lru import LRUCache


def test_get_refreshes_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)
    assert c.get("a") == 1
    assert c.get("b") is None
    assert c.get("c") == 3


def test_put_existing_refreshes_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)
    c.put("c", 3)
    assert c.get("a") == 10
    assert c.get("b") is None


def test_len_and_capacity():
    c = LRUCache(3)
    for i in range(10):
        c.put(i, i)
    assert len(c) == 3
    assert [c.get(i) for i in (7, 8, 9)] == [7, 8, 9]


def test_default_value():
    assert LRUCache(1).get("x", "d") == "d"


def test_none_value_is_stored():
    c = LRUCache(1)
    c.put("k", None)
    assert c.get("k", "absent") is None


def test_invalid_capacity():
    with pytest.raises(ValueError):
        LRUCache(0)


PERF_CODE = """
import time
from lru import LRUCache
c = LRUCache(20000)
t = time.perf_counter()
for i in range(200000):
    c.put(i % 30000, i)
    c.get((i * 7) % 30000)
print(time.perf_counter() - t)
"""


def test_performance_large_cache():
    root = Path(__file__).resolve().parent.parent
    try:
        r = subprocess.run([sys.executable, "-c", PERF_CODE], cwd=root, capture_output=True,
                           text=True, timeout=15)
    except subprocess.TimeoutExpired:
        pytest.fail("trop lent : plus de 15 s")
    assert r.returncode == 0, r.stderr
    assert float(r.stdout.strip()) < 2.0
