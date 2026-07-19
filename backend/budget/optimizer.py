"""Budget Optimizer for the AdFusion decision pipeline.

Adjusts ad rankings based on campaign budget health, pacing, and spend
projections.  Campaigns that are overspending are penalised; campaigns with
healthy budgets receive a bid boost.
"""

from __future__ import annotations

import logging
from typing import Any

from backend.models.schemas import CampaignMetrics, RankingResult

logger = logging.getLogger(__name__)

# Pacing thresholds
_ON_TRACK_UPPER = 1.15
_ON_TRACK_LOWER = 0.85
_OVERSPENDING_THRESHOLD = 1.25
_BID_PENALTY_FACTOR = 0.5
_BID_BOOST_FACTOR = 1.2
_MAX_BID_ADJUSTMENT = 2.0
_MIN_BID_ADJUSTMENT = 0.2


class BudgetAnalysis:
    """Budget health analysis for a campaign."""

    __slots__ = (
        "campaign_id",
        "budget_remaining",
        "budget_utilization",
        "pacing_status",
        "pacing_ratio",
        "recommended_bid_adjustment",
        "spend_projection",
        "overspending_risk",
    )

    def __init__(
        self,
        *,
        campaign_id: str = "",
        budget_remaining: float = 0.0,
        budget_utilization: float = 0.0,
        pacing_status: str = "unknown",
        pacing_ratio: float = 1.0,
        recommended_bid_adjustment: float = 1.0,
        spend_projection: float = 0.0,
        overspending_risk: bool = False,
    ) -> None:
        self.campaign_id = campaign_id
        self.budget_remaining = budget_remaining
        self.budget_utilization = budget_utilization
        self.pacing_status = pacing_status
        self.pacing_ratio = pacing_ratio
        self.recommended_bid_adjustment = recommended_bid_adjustment
        self.spend_projection = spend_projection
        self.overspending_risk = overspending_risk

    def to_dict(self) -> dict[str, Any]:
        return {
            "campaign_id": self.campaign_id,
            "budget_remaining": self.budget_remaining,
            "budget_utilization": self.budget_utilization,
            "pacing_status": self.pacing_status,
            "pacing_ratio": self.pacing_ratio,
            "recommended_bid_adjustment": self.recommended_bid_adjustment,
            "spend_projection": self.spend_projection,
            "overspending_risk": self.overspending_risk,
        }


class BudgetOptimisedResult:
    """A ranking result enriched with budget analysis."""

    __slots__ = ("ranking", "adjusted_score", "rank", "budget_analysis")

    def __init__(
        self,
        ranking: RankingResult,
        adjusted_score: float = 0.0,
        rank: int = 0,
        budget_analysis: BudgetAnalysis | None = None,
    ) -> None:
        self.ranking = ranking
        self.adjusted_score = adjusted_score
        self.rank = rank
        self.budget_analysis = budget_analysis

    def to_dict(self) -> dict[str, Any]:
        return {
            "ad_id": self.ranking.ad_id,
            "original_score": self.ranking.combined_score,
            "adjusted_score": self.adjusted_score,
            "rank": self.rank,
            "budget_analysis": self.budget_analysis.to_dict() if self.budget_analysis else None,
        }


class BudgetOptimizer:
    """Re-ranks ads based on campaign budget health.

    Usage::

        optimizer = BudgetOptimizer()
        optimised = await optimizer.optimize(rankings, campaigns)

    The optimizer is stateless – all input is provided via arguments.
    """

    async def optimize(
        self,
        rankings: list[RankingResult],
        campaigns: dict[str, CampaignMetrics],
    ) -> list[BudgetOptimisedResult]:
        """Analyse budget health for each ranked ad and re-score accordingly.

        Steps:
        1. Compute ``BudgetAnalysis`` for every distinct campaign.
        2. Adjust each ad's effective bid using pacing information.
        3. Re-calculate composite scores and re-rank.
        4. Attach the budget analysis and spend projection to each result.
        """
        if not rankings:
            return []

        metrics_by_campaign: dict[str, CampaignMetrics] = {}
        for m in campaigns.values():
            metrics_by_campaign[m.campaign_id] = m

        analyses: dict[str, BudgetAnalysis] = {}
        for campaign_id, metrics in metrics_by_campaign.items():
            analyses[campaign_id] = self._analyse_campaign(metrics)

        results: list[BudgetOptimisedResult] = []

        for ranking in rankings:
            campaign_id = ranking.features.get("campaign_id")
            analysis = analyses.get(campaign_id)

            if analysis is None:
                results.append(
                    BudgetOptimisedResult(
                        ranking=ranking,
                        adjusted_score=ranking.combined_score,
                        budget_analysis=BudgetAnalysis(
                            campaign_id=campaign_id or "unknown",
                            budget_remaining=0.0,
                            budget_utilization=0.0,
                            pacing_status="no_data",
                            pacing_ratio=1.0,
                            recommended_bid_adjustment=1.0,
                            spend_projection=0.0,
                            overspending_risk=False,
                        ),
                    )
                )
                continue

            adjustment = analysis.recommended_bid_adjustment
            adjusted_score = 0.6 * ranking.combined_score + 0.4 * (ranking.combined_score * adjustment)
            adjusted_score = round(min(adjusted_score, 1.0), 6)

            analysis.spend_projection = self._project_spend(metrics_by_campaign.get(campaign_id))

            results.append(
                BudgetOptimisedResult(
                    ranking=ranking,
                    adjusted_score=adjusted_score,
                    budget_analysis=analysis,
                )
            )

        results.sort(key=lambda r: r.adjusted_score, reverse=True)
        for idx, result in enumerate(results, start=1):
            result.rank = idx

        logger.info("Budget optimisation complete – %d ads re-ranked", len(results))
        return results

    def _analyse_campaign(self, metrics: CampaignMetrics) -> BudgetAnalysis:
        """Compute budget health metrics for a single campaign."""
        total_spend = metrics.spend
        estimated_budget = total_spend * 1.2 if total_spend > 0 else 1.0
        budget_remaining = max(0.0, estimated_budget - total_spend)
        utilization = total_spend / estimated_budget if estimated_budget > 0 else 0.0

        expected_ctr = metrics.ctr if metrics.ctr > 0 else 0.01
        pacing_ratio = expected_ctr / 0.01

        if pacing_ratio > _OVERSPENDING_THRESHOLD:
            pacing_status = "overspending"
            adjustment = _BID_PENALTY_FACTOR
            overspending_risk = True
        elif pacing_ratio > _ON_TRACK_UPPER:
            pacing_status = "slightly_over"
            adjustment = 0.8
            overspending_risk = False
        elif pacing_ratio < _ON_TRACK_LOWER:
            pacing_status = "underspending"
            adjustment = _BID_BOOST_FACTOR
            overspending_risk = False
        else:
            pacing_status = "on_track"
            adjustment = 1.0
            overspending_risk = False

        adjustment = max(_MIN_BID_ADJUSTMENT, min(_MAX_BID_ADJUSTMENT, adjustment))

        return BudgetAnalysis(
            campaign_id=metrics.campaign_id,
            budget_remaining=budget_remaining,
            budget_utilization=utilization,
            pacing_status=pacing_status,
            pacing_ratio=round(pacing_ratio, 4),
            recommended_bid_adjustment=round(adjustment, 4),
            spend_projection=0.0,
            overspending_risk=overspending_risk,
        )

    @staticmethod
    def _project_spend(metrics: CampaignMetrics | None) -> float:
        """Extrapolate total spend based on current rate."""
        if metrics is None:
            return 0.0
        return round(metrics.spend, 2)
