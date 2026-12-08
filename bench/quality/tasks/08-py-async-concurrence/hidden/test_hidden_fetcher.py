import asyncio
import time

from fetcher import fetch_all


class Probe:
    def __init__(self, delay=0.1):
        self.delay = delay
        self.active = 0
        self.max_active = 0

    async def fetch(self, url):
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await asyncio.sleep(self.delay)
            if url.endswith("boom"):
                raise ValueError(url)
            return url.upper()
        finally:
            self.active -= 1


def test_parallel_with_limit_and_order():
    p = Probe(0.1)
    urls = [f"u{i}" for i in range(20)]
    t = time.perf_counter()
    res = asyncio.run(fetch_all(urls, p.fetch, limit=5))
    elapsed = time.perf_counter() - t
    assert res == [u.upper() for u in urls]
    assert p.max_active == 5
    assert elapsed < 0.8


def test_exceptions_returned_in_place():
    p = Probe(0.01)
    res = asyncio.run(fetch_all(["a", "x-boom", "c"], p.fetch, limit=2))
    assert res[0] == "A" and res[2] == "C"
    assert isinstance(res[1], ValueError)


def test_timeout_frees_slot():
    async def fetch(url):
        await asyncio.sleep(5 if url == "slow" else 0.05)
        return url

    t = time.perf_counter()
    res = asyncio.run(fetch_all(["slow", "a", "b", "c"], fetch, limit=1, timeout=0.2))
    elapsed = time.perf_counter() - t
    assert isinstance(res[0], (asyncio.TimeoutError, TimeoutError))
    assert res[1:] == ["a", "b", "c"]
    assert elapsed < 1.5


def test_empty():
    assert asyncio.run(fetch_all([], Probe().fetch)) == []
