from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from serpcheap import SerpCheapError

_FALLBACK_STATUS = {
    "client_timeout": 504,
    "result_timeout": 504,
    "network_error": 502,
    "service_temporarily_unavailable": 503,
}


def install_exception_handler(app: FastAPI) -> None:
    """Register a handler that turns a SerpCheapError into a JSON response carrying
    the upstream status (or a sensible gateway fallback) and the error code."""

    @app.exception_handler(SerpCheapError)
    async def _handle(request: Request, exc: SerpCheapError):
        status = exc.status or _FALLBACK_STATUS.get(exc.code, 502)
        headers = {}
        if exc.retry_after_ms is not None:
            headers["Retry-After"] = str(max(1, exc.retry_after_ms // 1000))
        return JSONResponse(
            status_code=status,
            content={"error": {"code": exc.code, "message": str(exc)}},
            headers=headers or None,
        )
