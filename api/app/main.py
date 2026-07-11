from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.advanced_routes import advanced_router
from app.ai_providers import AIProviderChain
from app.config import Settings, get_settings
from app.database import Base, create_database_engine, create_session_factory
from app.errors import install_error_handlers
from app.intelligence_routes import intelligence_router
from app.outbox import process_outbox_once
from app.rate_limit import LoginRateLimiter
from app.routes import health_router, router
from app.seed import seed_database

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def create_app(
    settings: Settings | None = None,
    *,
    engine: Engine | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    active_settings = settings or get_settings()
    active_engine = engine or create_database_engine(active_settings.database_url)
    active_factory = session_factory or create_session_factory(active_engine)

    async def process_outbox_loop() -> None:
        while True:
            with active_factory() as db:
                process_outbox_once(db)
            await asyncio.sleep(2)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(active_engine)
        if active_settings.auto_seed:
            with active_factory() as db:
                seed_database(db)
        worker_task = asyncio.create_task(process_outbox_loop())
        try:
            yield
        finally:
            worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await worker_task
            active_engine.dispose()

    app = FastAPI(
        title="Tomorrow API",
        version="1.0.0",
        description=(
            "Backend-for-Frontend for an unofficial Friday interview concept. "
            "All customer data is fictional."
        ),
        lifespan=lifespan,
    )
    app.state.settings = active_settings
    app.state.engine = active_engine
    app.state.session_factory = active_factory
    app.state.ai_provider_chain = AIProviderChain(active_settings)
    app.state.login_rate_limiter = LoginRateLimiter(
        active_settings.auth_rate_limit, active_settings.auth_rate_window_seconds
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Idempotency-Key",
            "X-Client-Platform",
            "X-Step-Up-Token",
        ],
        expose_headers=["X-Request-ID", "Content-Disposition"],
    )

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        supplied = request.headers.get("X-Request-ID", "")
        request.state.request_id = (
            supplied if REQUEST_ID_PATTERN.fullmatch(supplied) else str(uuid4())
        )
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(router)
    app.include_router(advanced_router)
    app.include_router(intelligence_router)
    return app


app = create_app()
