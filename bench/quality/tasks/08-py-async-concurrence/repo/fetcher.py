import asyncio


async def fetch_all(urls, fetch, limit=5):
    """Appelle fetch(url) pour chaque url, avec au plus `limit` appels simultanés.
    Retourne les résultats dans le même ordre que urls ; une exception levée par fetch
    est retournée à la place du résultat."""
    results = []
    sem = asyncio.Semaphore(limit)

    async def worker(u):
        async with sem:
            pass
        try:
            return await fetch(u)
        except Exception as e:
            return e

    for u in urls:
        results.append(await worker(u))
    return results
