import os

try:
    from typing import Annotated
except ImportError:  # pragma: no cover
    from typing_extensions import Annotated

from fastapi import Depends, FastAPI, Request
from serpcheap import SerpCheap

from .client import AsyncSerpCheap

_STATE_KEY = "serpcheap_client"


def init_app(
    app: FastAPI,
    *,
    api_key=None,
    base_url=None,
    timeout_ms=None,
    max_retries=None,
    client=None,
) -> AsyncSerpCheap:
    """Configure serp.cheap on a FastAPI app once at startup. Stores the async
    client on ``app.state`` so the ``SerpCheapDep`` dependency can inject it."""
    if client is None:
        kwargs = {
            k: v
            for k, v in (("base_url", base_url), ("timeout_ms", timeout_ms), ("max_retries", max_retries))
            if v is not None
        }
        client = AsyncSerpCheap(SerpCheap(api_key or os.environ.get("SERPCHEAP_API_KEY", ""), **kwargs))
    elif isinstance(client, SerpCheap):
        client = AsyncSerpCheap(client)

    setattr(app.state, _STATE_KEY, client)
    return client


def get_client(request: Request) -> AsyncSerpCheap:
    client = getattr(request.app.state, _STATE_KEY, None)
    if client is None:
        raise RuntimeError("serp.cheap is not configured — call serpcheap_fastapi.init_app(app) at startup.")
    return client


SerpCheapDep = Annotated[AsyncSerpCheap, Depends(get_client)]
