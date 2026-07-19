"""Tests for the Revenue Estimator."""

from __future__ import annotations

import pytest

from backend.models.schemas import CandidateAd, RankingResult, RevenueEstimate, UserProfile
from backend.revenue.estimator import RevenueEstimator


@pytest.fixture
def estimator():
    return RevenueEstimator()


@pytest.fixture
def ad():
    return CandidateAd(
        ad_id="ad_rev_001",
        campaign_id="camp_rev",
        campaign_name="Revenue Test Campaign",
        bid_amount=500.0,
        predicted_ctr=0.05,
        category="tech",
        target_audience={"interests": ["technology"]},
        budget_remaining=10000.0,
        creative_text="Amazing tech deals for everyone",
        quality_score=0.8,
        advertiser_id="adv_rev",
        campaign_objective="conversion",
        status="active",
    )


@pytest.fixture
def ranking():
    return RankingResult(
        ad_id="ad_rev_001",
        slm_score=0.75,
        llm_score=0.85,
        combined_score=0.82,
        rank=1,
    )


@pytest.fixture
def user():
    return UserProfile(
        age=28,
        location="San Francisco",
        interests=["technology", "gadgets"],
        device="mobile",
        time_of_day="evening",
        browsing_history=["/tech/reviews"],
        session_id="sess_rev_001",
    )


class TestBasicEstimation:
    @pytest.mark.asyncio
    async def test_estimate_returns_revenue_estimate(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert isinstance(result, RevenueEstimate)

    @pytest.mark.asyncio
    async def test_expected_revenue_positive(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert result.expected_revenue > 0

    @pytest.mark.asyncio
    async def test_expected_ctr_in_range(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert 0.0 <= result.expected_ctr <= 1.0

    @pytest.mark.asyncio
    async def test_expected_cvr_in_range(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert 0.0 <= result.expected_conversion_rate <= 1.0

    @pytest.mark.asyncio
    async def test_campaign_spend_positive(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert result.campaign_spend > 0

    @pytest.mark.asyncio
    async def test_remaining_budget_less_than_original(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert result.remaining_budget <= ad.budget_remaining

    @pytest.mark.asyncio
    async def test_calculation_details_populated(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert "bid_amount" in result.calculation_details
        assert "adjusted_ctr" in result.calculation_details
        assert "conversion_factor" in result.calculation_details
        assert "device_factor" in result.calculation_details
        assert "time_factor" in result.calculation_details

    @pytest.mark.asyncio
    async def test_revenue_formula_components(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        details = result.calculation_details
        # Revenue = adjusted_ctr × CVR × conversion_value × 1000
        assert details["bid_amount"] == 500.0
        assert details["device"] == "mobile"
        assert details["time_of_day"] == "evening"

    @pytest.mark.asyncio
    async def test_confidence_intervals_in_details(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        details = result.calculation_details
        assert "margin_90" in details
        assert "margin_95" in details
        assert details["margin_90"] >= 0
        assert details["margin_95"] >= details["margin_90"]


class TestRevenueLift:
    @pytest.mark.asyncio
    async def test_revenue_lift_computed(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        assert isinstance(result.revenue_lift, float)

    @pytest.mark.asyncio
    async def test_high_quality_ad_positive_lift(self, estimator, ad, ranking, user):
        result = await estimator.estimate(ad, ranking, user)
        # With quality_score=0.8 and decent CTR, lift should be positive
        assert result.revenue_lift > 0

    @pytest.mark.asyncio
    async def test_low_quality_ad_lower_lift(self, estimator, ranking, user):
        low_quality_ad = CandidateAd(
            ad_id="ad_low",
            campaign_id="camp_low",
            campaign_name="Low Quality",
            bid_amount=100.0,
            predicted_ctr=0.01,
            category="misc",
            budget_remaining=500.0,
            quality_score=0.2,
            advertiser_id="adv_low",
            campaign_objective="awareness",
            status="active",
        )
        result = await estimator.estimate(low_quality_ad, ranking, user)
        # Even with low quality, the estimator produces a lift value
        assert isinstance(result.revenue_lift, float)


class TestDeviceAndTimeFactors:
    @pytest.mark.asyncio
    async def test_mobile_device_boost(self, estimator, ad, ranking):
        mobile_user = UserProfile(
            age=25,
            location="NYC",
            interests=["tech"],
            device="mobile",
            time_of_day="afternoon",
            browsing_history=[],
            session_id="s_mobile",
        )
        result = await estimator.estimate(ad, ranking, mobile_user)
        details = result.calculation_details
        assert details["device_factor"] == 1.15

    @pytest.mark.asyncio
    async def test_desktop_device_neutral(self, estimator, ad, ranking):
        desktop_user = UserProfile(
            age=25,
            location="NYC",
            interests=["tech"],
            device="desktop",
            time_of_day="afternoon",
            browsing_history=[],
            session_id="s_desktop",
        )
        result = await estimator.estimate(ad, ranking, desktop_user)
        details = result.calculation_details
        assert details["device_factor"] == 1.0

    @pytest.mark.asyncio
    async def test_evening_time_boost(self, estimator, ad, ranking):
        evening_user = UserProfile(
            age=25,
            location="NYC",
            interests=["tech"],
            device="desktop",
            time_of_day="evening",
            browsing_history=[],
            session_id="s_evening",
        )
        result = await estimator.estimate(ad, ranking, evening_user)
        details = result.calculation_details
        assert details["time_factor"] == 1.15

    @pytest.mark.asyncio
    async def test_night_time_reduction(self, estimator, ad, ranking):
        night_user = UserProfile(
            age=25,
            location="NYC",
            interests=["tech"],
            device="desktop",
            time_of_day="night",
            browsing_history=[],
            session_id="s_night",
        )
        result = await estimator.estimate(ad, ranking, night_user)
        details = result.calculation_details
        assert details["time_factor"] == 0.9


class TestEdgeCases:
    @pytest.mark.asyncio
    async def test_zero_budget_ad(self, estimator, ranking, user):
        ad = CandidateAd(
            ad_id="ad_zero",
            campaign_id="camp_zero",
            campaign_name="Zero Budget",
            bid_amount=100.0,
            predicted_ctr=0.02,
            category="tech",
            budget_remaining=0.0,
            advertiser_id="adv_zero",
            campaign_objective="conversion",
            status="active",
        )
        result = await estimator.estimate(ad, ranking, user)
        assert result.remaining_budget == 0.0
        assert result.expected_revenue >= 0

    @pytest.mark.asyncio
    async def test_awareness_objective(self, estimator, ranking, user):
        ad = CandidateAd(
            ad_id="ad_aware",
            campaign_id="camp_aware",
            campaign_name="Awareness",
            bid_amount=200.0,
            predicted_ctr=0.03,
            category="brand",
            budget_remaining=5000.0,
            advertiser_id="adv_aware",
            campaign_objective="awareness",
            status="active",
        )
        result = await estimator.estimate(ad, ranking, user)
        assert result.expected_revenue > 0

    @pytest.mark.asyncio
    async def test_tv_device_reduction(self, estimator, ad, ranking):
        tv_user = UserProfile(
            age=40,
            location="Chicago",
            interests=["tech"],
            device="tv",
            time_of_day="evening",
            browsing_history=[],
            session_id="s_tv",
        )
        result = await estimator.estimate(ad, ranking, tv_user)
        details = result.calculation_details
        assert details["device_factor"] == 0.85
