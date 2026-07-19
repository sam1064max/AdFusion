"""Dependency injection for the AdFusion API layer."""

from __future__ import annotations

from typing import Any, AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from backend.analytics.engine import AnalyticsEngine
from backend.config.settings import settings
from backend.storage.repository import get_session_factory


_analytics_engine = AnalyticsEngine()


async def _get_session() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory(settings.DATABASE_URL)
    async with factory() as session:
        yield session


def get_pipeline() -> None:
    """Return the AdDecisionPipeline singleton.

    The full pipeline implementation lives in ``backend.pipeline``.
    For the API layer we return ``None`` so routes can detect when
    the pipeline is not yet wired up and fall back to demo behaviour.
    """
    return None


def get_analytics() -> AnalyticsEngine:
    """Return the AnalyticsEngine singleton."""
    return _analytics_engine
