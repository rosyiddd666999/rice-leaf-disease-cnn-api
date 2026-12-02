import asyncio
import time
from collections import deque
from typing import Deque, Dict, FrozenSet

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from core.logging import get_logger, request_id_ctx
from core.metrics import RATE_LIMITED

logger = get_logger(__name__)

DEFAULT_EXEMPT_PATHS: FrozenSet[str] = frozenset(
    {"/", "/health", "/ready", "/metrics", "/docs", "/redoc", "/openapi.json"}
)


class RateLimiter:
    def __init__(
        self,
        limit: int,
        window_seconds: int,
        enabled: bool = True,
        exempt_paths: FrozenSet[str] = DEFAULT_EXEMPT_PATHS,
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self.enabled = enabled
        self.exempt_paths = exempt_paths
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = asyncio.Lock()
        self._calls = 0

    async def check(self, key: str, path: str) -> int | None:
        """Return retry-after seconds when limited, otherwise None."""
        if not self.enabled or path in self.exempt_paths:
            return None

        now = time.monotonic()
        cutoff = now - self.window_seconds

        async with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= cutoff:
                hits.popleft()

            if len(hits) >= self.limit:
                retry_after = max(1, int(self.window_seconds - (now - hits[0])) + 1)
                return retry_after

            hits.append(now)
            self._calls += 1
            if self._calls % 1000 == 0:
                self._cleanup(cutoff)

        return None

    def _cleanup(self, cutoff: float) -> None:
        stale = [key for key, hits in self._hits.items() if not hits or hits[-1] <= cutoff]
        for key in stale:
            self._hits.pop(key, None)

    def reset(self) -> None:
        self._hits.clear()
        self._calls = 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limiter: RateLimiter) -> None:
        super().__init__(app)
        self.limiter = limiter

    async def dispatch(self, request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        retry_after = await self.limiter.check(client, request.url.path)

        if retry_after is not None:
            RATE_LIMITED.inc()
            logger.warning(
                "rate limit exceeded",
                extra={"event": "rate_limit", "method": request.method, "path": request.url.path, "client": client},
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Terlalu banyak permintaan. Silakan coba lagi nanti.",
                    "request_id": request_id_ctx.get(),
                },
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
