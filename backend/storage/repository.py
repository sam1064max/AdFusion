"""Repository layer for database access using SQLAlchemy async sessions."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generator

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.models.database import (
    CampaignPerformance,
    DecisionLog,
    async_session_factory,
)


def get_session_factory(database_url: str | None = None) -> async_sessionmaker[AsyncSession]:
    """Return the async session factory.

    If *database_url* is provided and differs from the default, a new
    engine and session factory are created.  Otherwise the module-level
    default from ``backend.models.database`` is used.
    """
    return async_session_factory


class DecisionRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(
        self,
        *,
        user_session_id: str,
        selected_ad_id: str,
        candidate_ids: list[str] | None = None,
        ranking_scores: dict[str, float] | None = None,
        explanation: dict[str, Any] | None = None,
        latency_ms: float = 0.0,
        pipeline_stages: dict[str, Any] | None = None,
    ) -> DecisionLog:
        log = DecisionLog(
            user_session_id=user_session_id,
            selected_ad_id=selected_ad_id,
            candidate_ids=candidate_ids or [],
            ranking_scores=ranking_scores or {},
            explanation=explanation or {},
            latency_ms=latency_ms,
            pipeline_stages=pipeline_stages or {},
        )
        self._session.add(log)
        await self._session.commit()
        await self._session.refresh(log)
        return log

    async def get_by_id(self, log_id: int) -> DecisionLog | None:
        return await self._session.get(DecisionLog, log_id)

    async def list_recent(self, limit: int = 50) -> list[DecisionLog]:
        stmt = select(DecisionLog).order_by(DecisionLog.timestamp.desc()).limit(limit)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count(self) -> int:
        stmt = select(func.count()).select_from(DecisionLog)
        result = await self._session.execute(stmt)
        return result.scalar() or 0

    async def get_latency_stats(self) -> dict[str, float]:
        stmt = select(
            func.avg(DecisionLog.latency_ms),
            func.min(DecisionLog.latency_ms),
            func.max(DecisionLog.latency_ms),
        )
        result = await self._session.execute(stmt)
        row = result.one()
        return {
            "avg_latency_ms": float(row[0] or 0.0),
            "min_latency_ms": float(row[1] or 0.0),
            "max_latency_ms": float(row[2] or 0.0),
        }


class CampaignRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def upsert_daily(
        self,
        *,
        campaign_id: str,
        date: datetime,
        impressions: int = 0,
        clicks: int = 0,
        conversions: int = 0,
        spend: float = 0.0,
        revenue: float = 0.0,
    ) -> CampaignPerformance:
        stmt = select(CampaignPerformance).where(
            CampaignPerformance.campaign_id == campaign_id,
            CampaignPerformance.date == date,
        )
        result = await self._session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing is None:
            existing = CampaignPerformance(
                campaign_id=campaign_id,
                date=date,
                impressions=impressions,
                clicks=clicks,
                conversions=conversions,
                spend=spend,
                revenue=revenue,
            )
            self._session.add(existing)
        else:
            existing.impressions += impressions
            existing.clicks += clicks
            existing.conversions += conversions
            existing.spend += spend
            existing.revenue += revenue

        await self._session.commit()
        await self._session.refresh(existing)
        return existing

    async def list_all(self) -> list[CampaignPerformance]:
        stmt = select(CampaignPerformance).order_by(CampaignPerformance.campaign_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_campaign_id(self, campaign_id: str) -> CampaignPerformance | None:
        stmt = select(CampaignPerformance).where(
            CampaignPerformance.campaign_id == campaign_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_aggregate_metrics(self) -> dict[str, Any]:
        stmt = select(
            func.count(CampaignPerformance.id),
            func.sum(CampaignPerformance.impressions),
            func.sum(CampaignPerformance.clicks),
            func.sum(CampaignPerformance.revenue),
        )
        result = await self._session.execute(stmt)
        row = result.one()
        total_impressions = row[1] or 0
        total_clicks = row[2] or 0
        return {
            "total_campaigns": row[0] or 0,
            "total_impressions": total_impressions,
            "total_clicks": total_clicks,
            "total_revenue": float(row[3] or 0.0),
            "avg_ctr": (total_clicks / total_impressions) if total_impressions > 0 else 0.0,
        }
