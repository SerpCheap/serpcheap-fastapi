# serpcheap-fastapi — Google Search API for FastAPI

FastAPI integration for [serp.cheap](https://serp.cheap), the **cheap Google Search API** — real-time Google SERP data (organic results, ads, knowledge graph, page scraping, rank tracking) starting at **$0.0003 per search**. If you need the **cheapest Google Search API** to wire into an async Python service, this package drops it straight into FastAPI's dependency injection.

Async-first: the (synchronous) [`serpcheap`](https://pypi.org/project/serpcheap/) SDK runs in a worker thread so your event loop never blocks.

## Install

```bash
pip install serpcheap-fastapi
```

Get an API key at [app.serp.cheap](https://app.serp.cheap).

## Usage

```python
from fastapi import FastAPI
from serpcheap_fastapi import init_app, install_exception_handler, SerpCheapDep

app = FastAPI()
init_app(app, api_key="...")            # or set SERPCHEAP_API_KEY in the env
install_exception_handler(app)          # optional: maps SerpCheapError → HTTP status

@app.get("/search")
async def search(q: str, serp: SerpCheapDep):
    res = await serp.search(q, gl="us")
    return [{"title": r.title, "link": r.link} for r in res.organic]
```

`SerpCheapDep` injects an `AsyncSerpCheap` with `await serp.search(...)`, `await serp.scrape(...)`, and `await serp.rank(...)`. Reach the raw synchronous SDK client with `serp.sync` when you need it (e.g. `serp.sync.search_pages(...)`).

### Configuration

`init_app(app, ...)` reads `SERPCHEAP_API_KEY` from the environment by default, or take explicit args:

```python
init_app(
    app,
    api_key="...",
    base_url="https://api.serp.cheap",
    timeout_ms=15000,
    max_retries=2,
)
```

You can also pass an already-built client: `init_app(app, client=SerpCheap("..."))`.

### Error handling

`install_exception_handler(app)` turns a `SerpCheapError` into a JSON response that forwards the upstream HTTP status (or a sensible `502/503/504` gateway fallback) and sets `Retry-After` on rate limits:

```json
{ "error": { "code": "rate_limited", "message": "Rate limit exceeded; retry in 1500 ms." } }
```

## Why serp.cheap

- **Cheapest Google Search API** — $0.0003/cached, $0.0006/fresh search, no monthly minimum (~10× cheaper than SerpApi).
- Real Google SERP data: organic results, ads, knowledge graph, "people also ask", related searches.
- Also does page scraping and keyword rank tracking on the same key.

## License

MIT
