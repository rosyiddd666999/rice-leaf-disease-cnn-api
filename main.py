import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import Settings, get_settings
from core.errors import register_exception_handlers
from core.logging import configure_logging, get_logger
from core.middleware import RequestContextMiddleware
from core.rate_limit import RateLimiter, RateLimitMiddleware
from routers import health, history, predict, profile
from services.ai_engine import get_model

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.preload_model:
            logger.info("Memuat model AI...")
            await asyncio.to_thread(get_model)
            logger.info("Model AI siap.")
        yield

    app = FastAPI(
        title=settings.app_name,
        version="2.0.0",
        lifespan=lifespan,
        debug=settings.debug,
    )
    app.state.settings = settings
    app.state.rate_limiter = RateLimiter(
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
        enabled=settings.rate_limit_enabled,
    )

    register_exception_handlers(app)

    app.add_middleware(
        RateLimitMiddleware,
        limiter=app.state.rate_limiter,
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time-Ms"],
    )

    app.include_router(health.router)
    app.include_router(predict.router)
    app.include_router(history.router)
    app.include_router(profile.router)

    return app


app = create_app()
