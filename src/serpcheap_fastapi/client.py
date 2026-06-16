from functools import partial

import anyio.to_thread
from serpcheap import SerpCheap


class AsyncSerpCheap:
    """Async facade over the sync SDK client; calls run in a worker thread so the
    event loop is never blocked."""

    def __init__(self, client: SerpCheap):
        self._client = client

    @property
    def sync(self) -> SerpCheap:
        """The underlying synchronous SDK client."""
        return self._client

    async def search(self, q, **opts):
        return await anyio.to_thread.run_sync(partial(self._client.search, q, **opts))

    async def scrape(self, url, **opts):
        return await anyio.to_thread.run_sync(partial(self._client.scrape, url, **opts))

    async def rank(self, url, q, **opts):
        return await anyio.to_thread.run_sync(partial(self._client.rank, url, q, **opts))
