"""FastAPI application factory for the AdFusion decision engine."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.config.settings import settings
from backend.models.database import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler: initialise DB on startup."""
    logger.info("Initialising AdFusion database …")
    await init_db()
    logger.info("Database ready.")
    yield
    logger.info("AdFusion shutting down.")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AdFusion",
        version="0.1.0",
        description="AI-powered Federated Ad Decision Engine",
        lifespan=lifespan,
    )

    # CORS – allow everything for POC
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    return app
