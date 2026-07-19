"""SQLAlchemy database models and async engine configuration for AdFusion."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String, func
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all SQLAlchemy ORM models."""


class DecisionLog(Base):
    """Logs every ad decision produced by the pipeline for auditing and analytics."""

    __tablename__ = "decision_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    user_session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    selected_ad_id: Mapped[str] = mapped_column(String(255), nullable=False)
    candidate_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    ranking_scores: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    explanation: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    pipeline_stages: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    def __repr__(self) -> str:
        return (
            f"<DecisionLog id={self.id} ad={self.selected_ad_id} "
            f"latency={self.latency_ms:.1f}ms>"
        )


class CampaignPerformance(Base):
    """Daily aggregated performance metrics per campaign."""

    __tablename__ = "campaign_performance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    spend: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    revenue: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    def __repr__(self) -> str:
        return (
            f"<CampaignPerformance campaign={self.campaign_id} "
            f"date={self.date.date()}>"
        )


# ---------------------------------------------------------------------------
# Async engine & session factory
# ---------------------------------------------------------------------------

_ASYNC_DATABASE_URL = "sqlite+aiosqlite:///./adfusion.db"

async_engine: AsyncEngine = create_async_engine(
    _ASYNC_DATABASE_URL,
    echo=False,
    future=True,
)

async_session_factory = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Create all tables (idempotent)."""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_async_session() -> AsyncSession:  # type: ignore[misc]
    """Yield an async session for dependency injection."""
    async with async_session_factory() as session:
        try:
            yield session  # type: ignore[misc]
            await session.commit()
        except Exception:
            await session.rollback()
            raise
