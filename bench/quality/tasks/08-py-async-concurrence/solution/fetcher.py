import asyncio


async def fetch_all(urls, fetch, limit=5, timeout=None):
    """Appelle fetch(url) pour chaque url, avec au plus `limit` appels simultanés.
    Retourne les résultats dans le même ordre que urls ; une exception levée par fetch
    (ou un TimeoutError si `timeout` est dépassé) est retournée à la place du résultat."""
    sem = asyncio.Semaphore(limit)

    async def worker(u):
        async with sem:
            try:
                if timeout is None:
                    return await fetch(u)
                return await asyncio.wait_for(fetch(u), timeout)
            except Exception as e:
                return e

    return await asyncio.gather(*(worker(u) for u in urls))
