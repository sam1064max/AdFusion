"""Revenue Estimator for the AdFusion decision pipeline.

Estimates expected revenue for showing a specific ad to a specific user
based on bid, predicted CTR, and a device-time conversion factor.  Also
computes a revenue lift over a random-selection baseline and confidence
intervals.
"""

from __future__ import annotations

import asyncio
import random
from typing import Any

from backend.models.schemas import CandidateAd, RankingResult, RevenueEstimate, UserProfile

# Baseline metrics for random ad selection.
_BASELINE_CTR = 0.025
_BASELINE_CVR = 0.03

# Device multipliers – mobile tends to convert slightly better.
_DEVICE_MULTIPLIER: dict[str, float] = {
    "mobile": 1.15,
    "desktop": 1.0,
    "tablet": 1.05,
    "tv": 0.85,
}

# Time-of-day multipliers.
_TIME_MULTIPLIER: dict[str, float] = {
    "early_morning": 0.6,
    "morning": 0.9,
    "mid_morning": 1.0,
    "noon": 1.05,
    "afternoon": 1.1,
    "late_afternoon": 1.05,
    "evening": 1.15,
    "night": 0.9,
    "late_night": 0.7,
}

# Campaign objective multipliers for conversion rate.
_OBJECTIVE_CVR_FACTOR: dict[str, float] = {
    "conversion": 1.5,
    "retention": 1.3,
    "consideration": 0.9,
    "awareness": 0.6,
}

# Confidence interval z-scores.
_Z_90 = 1.645
_Z_95 = 1.960


class RevenueEstimator:
    """Estimate per-impression revenue for ad-user pairs.

    Usage::

        estimator = RevenueEstimator()
        estimate = await estimator.estimate(ad, ranking, user)

    The estimator is stateless – all input is provided via arguments.
    """

    def __init__(self) -> None:
        self._rng = random.Random(77)

    async def estimate(
        self,
        ad: CandidateAd,
        ranking: RankingResult,
        user: UserProfile,
    ) -> RevenueEstimate:
        """Compute expected revenue and related metrics.

        Revenue formula::

            expected_revenue = bid_amount × predicted_ctr × conversion_factor × 1000

        ``conversion_factor`` is a product of device and time-of-day
        multipliers derived from the current request context.
        """
        await asyncio.sleep(0.002)

        # ── Conversion factor ────────────────────────────────────────────
        device_factor = _DEVICE_MULTIPLIER.get(user.device.lower(), 1.0)
        time_factor = _TIME_MULTIPLIER.get(user.time_of_day.lower(), 1.0)
        conversion_factor = round(device_factor * time_factor, 4)

        # ── Predicted CTR ────────────────────────────────────────────────
        predicted_ctr = self._predict_ctr(ad, user, ranking)
        adjusted_ctr = round(predicted_ctr * conversion_factor, 6)

        # ── Predicted CVR ────────────────────────────────────────────────
        predicted_cvr = self._predict_cvr(ad, user, adjusted_ctr)

        # ── Expected revenue (per 1000 impressions) ──────────────────────
        click_value = ad.bid_amount
        conversion_value = click_value * (1 + self._conversion_uplift(ad))
        expected_revenue = round(adjusted_ctr * predicted_cvr * conversion_value * 1000, 6)

        # ── Campaign spend & remaining budget ─────────────────────────────
        campaign_spend = round(ad.bid_amount * adjusted_ctr * 1000 * 0.5, 4)
        remaining_budget = round(max(0.0, ad.budget_remaining - campaign_spend), 4)

        # ── Baseline (random selection) ──────────────────────────────────
        baseline_revenue = round(_BASELINE_CTR * _BASELINE_CVR * ad.bid_amount * 1000, 6)

        # ── Revenue lift ─────────────────────────────────────────────────
        revenue_lift = (
            round((expected_revenue - baseline_revenue) / baseline_revenue, 4)
            if baseline_revenue > 0
            else 0.0
        )

        # ── Confidence intervals ─────────────────────────────────────────
        ctr_std_err = adjusted_ctr * 0.30
        margin_90 = ad.bid_amount * conversion_factor * _Z_90 * ctr_std_err * predicted_cvr * 1000
        margin_95 = ad.bid_amount * conversion_factor * _Z_95 * ctr_std_err * predicted_cvr * 1000

        # ── Calculation details ──────────────────────────────────────────
        calculation_details: dict[str, Any] = {
            "bid_amount": ad.bid_amount,
            "base_predicted_ctr": ad.predicted_ctr,
            "adjusted_ctr": adjusted_ctr,
            "predicted_cvr": round(predicted_cvr, 6),
            "device_factor": device_factor,
            "time_factor": time_factor,
            "conversion_factor": conversion_factor,
            "device": user.device,
            "time_of_day": user.time_of_day,
            "conversion_value": round(conversion_value, 4),
            "expected_revenue_formula": "adjusted_ctr × CVR × conversion_value × 1000",
            "impressions_basis": 1000,
            "confidence_level": 0.95,
            "ctr_uncertainty_relative": 0.30,
            "margin_90": round(margin_90, 6),
            "margin_95": round(margin_95, 6),
            "campaign_spend": campaign_spend,
            "baseline_ctr": _BASELINE_CTR,
            "baseline_cvr": _BASELINE_CVR,
        }

        estimate = RevenueEstimate(
            expected_revenue=expected_revenue,
            expected_ctr=adjusted_ctr,
            expected_conversion_rate=round(predicted_cvr, 6),
            campaign_spend=campaign_spend,
            remaining_budget=remaining_budget,
            revenue_lift=revenue_lift,
            calculation_details=calculation_details,
        )

        return estimate

    def _predict_ctr(
        self,
        ad: CandidateAd,
        user: UserProfile,
        ranking: RankingResult,
    ) -> float:
        """Predict click-through rate based on ad and user features."""
        base = ad.predicted_ctr
        quality_boost = (ad.quality_score - 0.5) * 0.02
        combined_boost = (ranking.combined_score - 0.5) * 0.01
        device_factor = _DEVICE_MULTIPLIER.get(user.device.lower(), 1.0)
        time_factor = _TIME_MULTIPLIER.get(user.time_of_day.lower(), 1.0)

        ctr = (base + quality_boost + combined_boost) * device_factor * time_factor
        return max(0.001, min(0.5, ctr))

    def _predict_cvr(
        self,
        ad: CandidateAd,
        user: UserProfile,
        predicted_ctr: float,
    ) -> float:
        """Predict conversion rate based on ad and user features."""
        base_cvr = _BASELINE_CVR
        obj_mult = _OBJECTIVE_CVR_FACTOR.get(ad.campaign_objective.lower(), 1.0)
        ctr_quality = min(predicted_ctr / _BASELINE_CTR, 2.0) if _BASELINE_CTR else 1.0
        cvr = base_cvr * obj_mult * (0.5 + 0.5 * ctr_quality)
        return max(0.001, min(0.3, cvr))

    @staticmethod
    def _conversion_uplift(ad: CandidateAd) -> float:
        """Compute conversion value uplift based on ad quality."""
        return (ad.quality_score - 0.5) * 0.4
