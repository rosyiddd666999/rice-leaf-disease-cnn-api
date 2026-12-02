import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from core.logging import get_logger, request_id_ctx
from core.metrics import observe_request

logger = get_logger("padicare.request")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get("X-Request-ID")
        request_id = incoming.strip()[:128] if incoming and incoming.strip() else uuid.uuid4().hex
        token = request_id_ctx.set(request_id)
        start = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.exception(
                "request failed",
                extra={
                    "event": "request_error",
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": duration_ms,
                    "client": request.client.host if request.client else None,
                },
            )
            raise
        else:
            duration = time.perf_counter() - start
            duration_ms = round(duration * 1000, 2)
            route = request.scope.get("route")
            path_label = getattr(route, "path", None) or "__unmatched__"

            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time-Ms"] = str(duration_ms)

            observe_request(request.method, path_label, response.status_code, duration)
            logger.info(
                "request completed",
                extra={
                    "event": "request",
                    "method": request.method,
                    "path": path_label,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                    "client": request.client.host if request.client else None,
                },
            )
            return response
        finally:
            request_id_ctx.reset(token)
