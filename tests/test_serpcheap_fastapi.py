import types
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from serpcheap import SerpCheap

from serpcheap_fastapi import (
    AsyncSerpCheap,
    SerpCheapDep,
    get_client,
    init_app,
    install_exception_handler,
)

from ._harness import Server, json_body

SEARCH_BODY = {
    "search": "best running shoes",
    "page": 1,
    "organic": [{"position": 1, "title": "Nike", "link": "https://nike.test"}],
}
SCRAPE_BODY = {"url": "https://example.test", "title": "Example", "content": "hi"}
RANK_BODY = {
    "url": "nike.test",
    "search": "best running shoes",
    "gl": "us",
    "match_type": "domain",
    "pages_scanned": 1,
    "found": True,
    "rank": 1,
    "matches": [{"rank": 1, "page": 1, "position_on_page": 1, "link": "https://nike.test", "title": "Nike"}],
}


def ok_responder(recorder, raw):
    if recorder.path == "/v1/search":
        return 200, json_body(SEARCH_BODY), None
    if recorder.path == "/v1/scrape":
        return 200, json_body(SCRAPE_BODY), None
    if recorder.path == "/v1/rank":
        return 200, json_body(RANK_BODY), None
    return 404, json_body({"error": "not_found"}), None


def rate_limited_responder(recorder, raw):
    return 429, json_body({"error": "rate_limited", "retry_after_ms": 1500}), None


def make_app(base_url, **init_kwargs):
    app = FastAPI()
    install_exception_handler(app)
    init_app(app, api_key="k", base_url=base_url, max_retries=0, **init_kwargs)

    @app.get("/search")
    async def search(serp: SerpCheapDep):
        res = await serp.search("best running shoes", gl="us")
        return {"top": res.organic[0].title, "raw": type(serp.sync).__name__}

    @app.get("/scrape")
    async def scrape(serp: SerpCheapDep):
        return {"title": (await serp.scrape("https://example.test")).title}

    @app.get("/rank")
    async def rank(serp: SerpCheapDep):
        return {"rank": (await serp.rank("nike.test", "best running shoes")).rank}

    return app


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.server = Server(ok_responder)
        self.server.__enter__()
        self.addCleanup(self.server.__exit__)

    def test_search_dependency(self):
        with TestClient(make_app(self.server.base_url)) as c:
            r = c.get("/search")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"top": "Nike", "raw": "SerpCheap"})

    def test_scrape_and_rank(self):
        with TestClient(make_app(self.server.base_url)) as c:
            self.assertEqual(c.get("/scrape").json()["title"], "Example")
            self.assertEqual(c.get("/rank").json()["rank"], 1)

    def test_accepts_existing_sync_client(self):
        client = SerpCheap("k", base_url=self.server.base_url, max_retries=0)
        with TestClient(make_app(self.server.base_url, client=client)) as c:
            self.assertEqual(c.get("/search").json()["top"], "Nike")

    def test_accepts_existing_async_client(self):
        wrapped = AsyncSerpCheap(SerpCheap("k", base_url=self.server.base_url, max_retries=0))
        with TestClient(make_app(self.server.base_url, client=wrapped)) as c:
            self.assertEqual(c.get("/search").json()["top"], "Nike")


class ErrorHandlerTests(unittest.TestCase):
    def test_upstream_status_is_forwarded(self):
        with Server(rate_limited_responder) as server:
            with TestClient(make_app(server.base_url)) as c:
                r = c.get("/search")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["error"]["code"], "rate_limited")
        self.assertEqual(r.headers["retry-after"], "1")

    def test_network_error_uses_fallback_status(self):
        with TestClient(make_app("http://127.0.0.1:1")) as c:
            r = c.get("/search")
        self.assertEqual(r.status_code, 502)
        self.assertEqual(r.json()["error"]["code"], "network_error")


class ConfigTests(unittest.TestCase):
    def test_env_var_api_key(self):
        import os

        os.environ["SERPCHEAP_API_KEY"] = "from-env"
        try:
            app = FastAPI()
            client = init_app(app)
            self.assertEqual(client.sync.api_key, "from-env")
        finally:
            del os.environ["SERPCHEAP_API_KEY"]

    def test_get_client_without_init_raises(self):
        request = types.SimpleNamespace(app=types.SimpleNamespace(state=types.SimpleNamespace()))
        with self.assertRaises(RuntimeError):
            get_client(request)

    def test_dep_is_exported(self):
        self.assertIsNotNone(SerpCheapDep)


if __name__ == "__main__":
    unittest.main()
