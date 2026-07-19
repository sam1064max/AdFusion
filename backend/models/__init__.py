"""AdFusion backend models package.

Re-exports every public schema, ORM model, and enum so callers can do::

    from backend.models import UserProfile, DecisionLog, CampaignObjective
"""

# Enums
from backend.models.enums import (
    AdStatus,
    CampaignObjective,
    DeviceType,
    PipelineStage,
    RuleSeverity,
)

# Pydantic schemas
from backend.models.schemas import (
    AdDecision,
    AnalyticsOverview,
    BusinessRuleResult,
    CandidateAd,
    CampaignMetrics,
    PipelineResult,
    RankingResult,
    RevenueEstimate,
    UserProfile,
)

# SQLAlchemy ORM models & engine helpers
from backend.models.database import (
    Base,
    CampaignPerformance,
    DecisionLog,
    async_engine,
    async_session_factory,
    get_async_session,
    init_db,
)

__all__ = [
    # Enums
    "AdStatus",
    "CampaignObjective",
    "DeviceType",
    "PipelineStage",
    "RuleSeverity",
    # Schemas
    "AdDecision",
    "AnalyticsOverview",
    "BusinessRuleResult",
    "CandidateAd",
    "CampaignMetrics",
    "PipelineResult",
    "RankingResult",
    "RevenueEstimate",
    "UserProfile",
    # Database
    "Base",
    "CampaignPerformance",
    "DecisionLog",
    "async_engine",
    "async_session_factory",
    "get_async_session",
    "init_db",
]
