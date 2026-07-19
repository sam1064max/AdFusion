"""Pydantic schemas for the AdFusion AI-powered Federated Ad Decision Engine."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserProfile(BaseModel):
    """User profile used for ad targeting and personalization."""

    model_config = ConfigDict(str_strip_whitespace=True, frozen=True)

    age: int = Field(..., ge=0, le=150, description="User age in years")
    location: str = Field(..., min_length=1, description="User location (city, region, or country)")
    interests: list[str] = Field(default_factory=list, description="List of user interest tags")
    device: str = Field(..., min_length=1, description="Device type identifier (e.g. mobile, desktop)")
    time_of_day: str = Field(..., min_length=1, description="Current time-of-day bucket (e.g. morning, evening)")
    browsing_history: list[str] = Field(
        default_factory=list,
        description="Recent browsing history as list of URL paths or category tokens",
    )
    session_id: str = Field(..., min_length=1, description="Unique session identifier")


class CandidateAd(BaseModel):
    """A candidate advertisement considered during the decision pipeline."""

    model_config = ConfigDict(str_strip_whitespace=True)

    ad_id: str = Field(..., min_length=1, description="Unique ad identifier")
    campaign_id: str = Field(..., min_length=1, description="Parent campaign identifier")
    campaign_name: str = Field(..., min_length=1, description="Human-readable campaign name")
    bid_amount: float = Field(..., ge=0, description="Current bid amount in micro-currency units")
    predicted_ctr: float = Field(..., ge=0, le=1, description="Predicted click-through rate")
    category: str = Field(..., min_length=1, description="Ad category (e.g. tech, fashion)")
    target_audience: dict[str, Any] = Field(
        default_factory=dict,
        description="Target audience criteria as key-value pairs",
    )
    budget_remaining: float = Field(..., ge=0, description="Remaining campaign budget")
    creative_text: str = Field(default="", description="Ad creative copy text")
    creative_url: str = Field(default="", description="URL of the ad creative asset")
    quality_score: float = Field(default=0.5, ge=0, le=1, description="Ad quality score")
    advertiser_id: str = Field(..., min_length=1, description="Advertiser account identifier")
    campaign_objective: str = Field(..., min_length=1, description="Campaign objective string")
    status: str = Field(..., min_length=1, description="Current ad status")


class RankingResult(BaseModel):
    """Result of a single ad ranking by a scoring model."""

    model_config = ConfigDict()

    ad_id: str = Field(..., min_length=1, description="Ad identifier being ranked")
    slm_score: float = Field(default=0.0, ge=0, le=1, description="Small language model score")
    llm_score: float = Field(default=0.0, ge=0, le=1, description="Large language model score")
    combined_score: float = Field(default=0.0, ge=0, le=1, description="Final combined score")
    rank: int = Field(default=0, ge=0, description="Position in the ranked list (1-based)")
    features: dict[str, Any] = Field(default_factory=dict, description="Extracted feature vector")


class BusinessRuleResult(BaseModel):
    """Outcome of evaluating a single business rule against a candidate ad."""

    model_config = ConfigDict()

    rule_name: str = Field(..., min_length=1, description="Name of the business rule evaluated")
    passed: bool = Field(..., description="Whether the rule passed")
    reason: str = Field(default="", description="Human-readable explanation of the result")
    severity: str = Field(..., min_length=1, description="Severity level (critical, warning, info)")


class RevenueEstimate(BaseModel):
    """Revenue projection for a selected ad placement."""

    model_config = ConfigDict()

    expected_revenue: float = Field(default=0.0, ge=0, description="Projected revenue for this placement")
    expected_ctr: float = Field(default=0.0, ge=0, le=1, description="Expected click-through rate")
    expected_conversion_rate: float = Field(
        default=0.0, ge=0, le=1, description="Expected conversion rate"
    )
    campaign_spend: float = Field(default=0.0, ge=0, description="Current campaign spend")
    remaining_budget: float = Field(default=0.0, ge=0, description="Remaining campaign budget")
    revenue_lift: float = Field(default=0.0, description="Revenue lift compared to baseline")
    calculation_details: dict[str, Any] = Field(
        default_factory=dict,
        description="Step-by-step calculation breakdown",
    )


class AdDecision(BaseModel):
    """Final ad decision output from the full pipeline."""

    model_config = ConfigDict()

    selected_ad_id: str = Field(..., min_length=1, description="ID of the selected ad")
    ranking_scores: dict[str, float] = Field(
        default_factory=dict,
        description="Final ranking scores per ad_id",
    )
    slm_scores: dict[str, float] = Field(
        default_factory=dict,
        description="SLM scores per ad_id",
    )
    llm_scores: dict[str, float] = Field(
        default_factory=dict,
        description="LLM scores per ad_id",
    )
    business_rules_passed: dict[str, bool] = Field(
        default_factory=dict,
        description="Business rule pass/fail per ad_id",
    )
    budget_analysis: dict[str, Any] = Field(
        default_factory=dict,
        description="Budget optimization analysis results",
    )
    revenue_estimate: dict[str, Any] = Field(
        default_factory=dict,
        description="Revenue estimate for the selected ad",
    )
    explanation: dict[str, Any] = Field(
        default_factory=dict,
        description="Human-readable explanation of the decision",
    )
    latency_ms: float = Field(default=0.0, ge=0, description="Total pipeline latency in milliseconds")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp of the decision",
    )


class PipelineResult(BaseModel):
    """Full result of the ad decision pipeline including intermediate stages."""

    model_config = ConfigDict()

    candidate_count: int = Field(default=0, ge=0, description="Number of initial candidate ads")
    after_slm: int = Field(default=0, ge=0, description="Candidates remaining after SLM filtering")
    after_rules: int = Field(default=0, ge=0, description="Candidates remaining after business rules")
    final_winner: CandidateAd | None = Field(
        default=None,
        description="The winning candidate ad, or None if no ads passed",
    )
    all_rankings: list[RankingResult] = Field(
        default_factory=list,
        description="All ranked candidates from the pipeline",
    )
    revenue_estimate: RevenueEstimate = Field(
        default_factory=RevenueEstimate,
        description="Revenue estimate for the winning ad",
    )
    total_latency_ms: float = Field(default=0.0, ge=0, description="End-to-end pipeline latency")
    stage_latencies: dict[str, float] = Field(
        default_factory=dict,
        description="Latency breakdown per pipeline stage",
    )


class CampaignMetrics(BaseModel):
    """Aggregated performance metrics for a single campaign."""

    model_config = ConfigDict()

    campaign_id: str = Field(..., min_length=1, description="Campaign identifier")
    campaign_name: str = Field(..., min_length=1, description="Human-readable campaign name")
    impressions: int = Field(default=0, ge=0, description="Total impressions served")
    clicks: int = Field(default=0, ge=0, description="Total clicks received")
    conversions: int = Field(default=0, ge=0, description="Total conversions attributed")
    spend: float = Field(default=0.0, ge=0, description="Total amount spent")
    revenue: float = Field(default=0.0, ge=0, description="Total revenue generated")
    ctr: float = Field(default=0.0, ge=0, le=1, description="Click-through rate (clicks / impressions)")
    roas: float = Field(default=0.0, ge=0, description="Return on ad spend (revenue / spend)")


class AnalyticsOverview(BaseModel):
    """High-level analytics summary across all campaigns."""

    model_config = ConfigDict()

    total_campaigns: int = Field(default=0, ge=0, description="Number of active campaigns")
    total_impressions: int = Field(default=0, ge=0, description="Aggregate impressions across campaigns")
    total_clicks: int = Field(default=0, ge=0, description="Aggregate clicks across campaigns")
    total_revenue: float = Field(default=0.0, ge=0, description="Aggregate revenue across campaigns")
    avg_ctr: float = Field(default=0.0, ge=0, le=1, description="Average click-through rate")
    avg_latency_ms: float = Field(default=0.0, ge=0, description="Average decision pipeline latency")
    model_usage: dict[str, Any] = Field(
        default_factory=dict,
        description="Model usage statistics (e.g. SLM calls, LLM calls)",
    )
