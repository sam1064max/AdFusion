"""Enums for the AdFusion AI-powered Federated Ad Decision Engine."""

from enum import StrEnum


class CampaignObjective(StrEnum):
    """Objective of an advertising campaign."""

    AWARENESS = "awareness"
    CONSIDERATION = "consideration"
    CONVERSION = "conversion"
    RETENTION = "retention"


class DeviceType(StrEnum):
    """User device type for ad targeting."""

    MOBILE = "mobile"
    DESKTOP = "desktop"
    TABLET = "tablet"
    TV = "tv"


class AdStatus(StrEnum):
    """Current status of an advertisement or campaign."""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    BUDGET_EXHAUSTED = "budget_exhausted"


class RuleSeverity(StrEnum):
    """Severity level for business rule evaluation results."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class PipelineStage(StrEnum):
    """Stages in the ad decision pipeline."""

    CANDIDATE_GENERATION = "candidate_generation"
    SLM_FILTERING = "slm_filtering"
    BUSINESS_RULES = "business_rules"
    LLM_RERANKING = "llm_reranking"
    BUDGET_OPTIMIZATION = "budget_optimization"
    FINAL_SELECTION = "final_selection"
    REVENUE_ESTIMATION = "revenue_estimation"
    DECISION_EXPLANATION = "decision_explanation"
