"""Tests for the Business Rule Engine."""

from __future__ import annotations

import pytest

from backend.business_rules.engine import BusinessRuleEngine
from backend.models.enums import RuleSeverity
from backend.models.schemas import BusinessRuleResult, CandidateAd, UserProfile


@pytest.fixture
def engine():
    return BusinessRuleEngine(frequency_cap=5)


@pytest.fixture
def active_ad():
    return CandidateAd(
        ad_id="ad_active",
        campaign_id="camp_001",
        campaign_name="Active Campaign",
        bid_amount=500.0,
        predicted_ctr=0.04,
        category="tech",
        target_audience={},
        budget_remaining=5000.0,
        quality_score=0.7,
        advertiser_id="adv_001",
        campaign_objective="conversion",
        status="active",
    )


@pytest.fixture
def user():
    return UserProfile(
        age=25,
        location="San Francisco",
        interests=["tech", "gadgets"],
        device="mobile",
        time_of_day="afternoon",
        browsing_history=[],
        session_id="sess_br_001",
    )


class TestBudgetExhausted:
    @pytest.mark.asyncio
    async def test_budget_available_passes(self, engine, active_ad, user):
        evaluations = await engine.evaluate([active_ad], user)
        budget_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "budget_exhausted"
        )
        assert budget_result.passed is True
        assert "Budget available" in budget_result.reason

    @pytest.mark.asyncio
    async def test_budget_exhausted_fails(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_broke",
            campaign_id="camp_broke",
            campaign_name="Broke Campaign",
            bid_amount=100.0,
            predicted_ctr=0.02,
            category="food",
            budget_remaining=0.0,
            advertiser_id="adv_broke",
            campaign_objective="conversion",
            status="active",
        )
        evaluations = await engine.evaluate([ad], user)
        budget_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "budget_exhausted"
        )
        assert budget_result.passed is False
        assert "exhausted" in budget_result.reason.lower()

    @pytest.mark.asyncio
    async def test_budget_exhausted_severity(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_broke",
            campaign_id="camp_broke",
            campaign_name="Broke",
            bid_amount=100.0,
            predicted_ctr=0.02,
            category="food",
            budget_remaining=0.0,
            advertiser_id="adv_broke",
            campaign_objective="conversion",
            status="active",
        )
        evaluations = await engine.evaluate([ad], user)
        budget_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "budget_exhausted"
        )
        assert budget_result.severity == RuleSeverity.CRITICAL.value


class TestAgeRestriction:
    @pytest.mark.asyncio
    async def test_age_in_range_passes(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_age",
            campaign_id="camp_age",
            campaign_name="Age Campaign",
            bid_amount=200.0,
            predicted_ctr=0.03,
            category="tech",
            target_audience={"min_age": 18, "max_age": 40},
            budget_remaining=1000.0,
            advertiser_id="adv_age",
            campaign_objective="conversion",
            status="active",
        )
        evaluations = await engine.evaluate([ad], user)
        age_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "age_restriction"
        )
        assert age_result.passed is True

    @pytest.mark.asyncio
    async def test_age_out_of_range_fails(self, engine):
        young_user = UserProfile(
            age=15,
            location="NYC",
            interests=[],
            device="mobile",
            time_of_day="morning",
            browsing_history=[],
            session_id="s_young",
        )
        ad = CandidateAd(
            ad_id="ad_age",
            campaign_id="camp_age",
            campaign_name="Age Campaign",
            bid_amount=200.0,
            predicted_ctr=0.03,
            category="tech",
            target_audience={"min_age": 18, "max_age": 65},
            budget_remaining=1000.0,
            advertiser_id="adv_age",
            campaign_objective="conversion",
            status="active",
        )
        evaluations = await engine.evaluate([ad], young_user)
        age_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "age_restriction"
        )
        assert age_result.passed is False
        assert "15" in age_result.reason

    @pytest.mark.asyncio
    async def test_age_no_restriction_passes(self, engine, active_ad, user):
        evaluations = await engine.evaluate([active_ad], user)
        age_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "age_restriction"
        )
        assert age_result.passed is True


class TestBrandSafety:
    @pytest.mark.asyncio
    async def test_safe_category_passes(self, engine, active_ad, user):
        evaluations = await engine.evaluate([active_ad], user)
        brand_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "brand_safety"
        )
        assert brand_result.passed is True
        assert "brand-safe" in brand_result.reason.lower()

    @pytest.mark.asyncio
    async def test_blocked_category_fails(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_blocked",
            campaign_id="camp_blocked",
            campaign_name="Blocked Campaign",
            bid_amount=300.0,
            predicted_ctr=0.03,
            category="gambling",
            budget_remaining=2000.0,
            advertiser_id="adv_blocked",
            campaign_objective="conversion",
            status="active",
        )
        engine.set_blocked_categories(["gambling", "alcohol"])
        evaluations = await engine.evaluate([ad], user)
        brand_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "brand_safety"
        )
        assert brand_result.passed is False
        assert "gambling" in brand_result.reason.lower()

    @pytest.mark.asyncio
    async def test_blocked_category_severity(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_blocked",
            campaign_id="camp_blocked",
            campaign_name="Blocked",
            bid_amount=300.0,
            predicted_ctr=0.03,
            category="gambling",
            budget_remaining=2000.0,
            advertiser_id="adv_blocked",
            campaign_objective="conversion",
            status="active",
        )
        engine.set_blocked_categories(["gambling"])
        evaluations = await engine.evaluate([ad], user)
        brand_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "brand_safety"
        )
        assert brand_result.severity == RuleSeverity.CRITICAL.value


class TestCampaignStatus:
    @pytest.mark.asyncio
    async def test_active_campaign_passes(self, engine, active_ad, user):
        evaluations = await engine.evaluate([active_ad], user)
        status_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "campaign_status"
        )
        assert status_result.passed is True

    @pytest.mark.asyncio
    async def test_paused_campaign_fails(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_paused",
            campaign_id="camp_paused",
            campaign_name="Paused Campaign",
            bid_amount=400.0,
            predicted_ctr=0.035,
            category="travel",
            budget_remaining=3000.0,
            advertiser_id="adv_paused",
            campaign_objective="consideration",
            status="paused",
        )
        evaluations = await engine.evaluate([ad], user)
        status_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "campaign_status"
        )
        assert status_result.passed is False
        assert "paused" in status_result.reason.lower()

    @pytest.mark.asyncio
    async def test_completed_campaign_fails(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_done",
            campaign_id="camp_done",
            campaign_name="Done",
            bid_amount=100.0,
            predicted_ctr=0.01,
            category="tech",
            budget_remaining=0.0,
            advertiser_id="adv_done",
            campaign_objective="conversion",
            status="completed",
        )
        evaluations = await engine.evaluate([ad], user)
        status_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "campaign_status"
        )
        assert status_result.passed is False

    @pytest.mark.asyncio
    async def test_campaign_status_severity(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_x",
            campaign_id="c_x",
            campaign_name="X",
            bid_amount=100.0,
            predicted_ctr=0.01,
            category="tech",
            budget_remaining=100.0,
            advertiser_id="adv_x",
            campaign_objective="conversion",
            status="budget_exhausted",
        )
        evaluations = await engine.evaluate([ad], user)
        status_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "campaign_status"
        )
        assert status_result.severity == RuleSeverity.CRITICAL.value


class TestRuleManagement:
    def test_register_and_list_rules(self, engine):
        custom_rules = engine.list_rules()
        assert "budget_exhausted" in custom_rules
        assert "campaign_status" in custom_rules
        assert "brand_safety" in custom_rules

    def test_register_custom_rule(self, engine):
        def my_rule(ad, user):
            return BusinessRuleResult(
                rule_name="custom_rule",
                passed=True,
                reason="Custom passed",
                severity="info",
            )

        engine.register_rule("custom_rule", my_rule, severity=RuleSeverity.INFO)
        assert "custom_rule" in engine.list_rules()

    def test_remove_rule(self, engine):
        assert "frequency_cap" in engine.list_rules()
        removed = engine.remove_rule("frequency_cap")
        assert removed is True
        assert "frequency_cap" not in engine.list_rules()

    def test_remove_nonexistent_rule(self, engine):
        removed = engine.remove_rule("nonexistent")
        assert removed is False

    @pytest.mark.asyncio
    async def test_competitor_exclusion(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_comp",
            campaign_id="camp_a",
            campaign_name="Competitor",
            bid_amount=300.0,
            predicted_ctr=0.03,
            category="tech",
            budget_remaining=2000.0,
            advertiser_id="adv_a",
            campaign_objective="conversion",
            status="active",
        )
        engine.set_competitor_map({"camp_a": {"camp_b"}})

        user_with_competitor = UserProfile(
            age=25,
            location="SF",
            interests=[],
            device="mobile",
            time_of_day="morning",
            browsing_history=["camp_b"],
            session_id="s_comp",
        )
        evaluations = await engine.evaluate([ad], user_with_competitor)
        comp_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "competitor_exclusion"
        )
        assert comp_result.passed is False


class TestEvaluate:
    @pytest.mark.asyncio
    async def test_evaluate_multiple_candidates(self, engine, user):
        ads = [
            CandidateAd(
                ad_id=f"ad_{i}",
                campaign_id=f"camp_{i}",
                campaign_name=f"Campaign {i}",
                bid_amount=200.0,
                predicted_ctr=0.03,
                category="tech",
                budget_remaining=1000.0,
                advertiser_id=f"adv_{i}",
                campaign_objective="conversion",
                status="active",
            )
            for i in range(3)
        ]
        evaluations = await engine.evaluate(ads, user)
        assert len(evaluations) == 3
        assert all(e["all_passed"] for e in evaluations)

    @pytest.mark.asyncio
    async def test_evaluate_all_passed_field(self, engine, active_ad, user):
        evaluations = await engine.evaluate([active_ad], user)
        assert evaluations[0]["all_passed"] is True
        assert evaluations[0]["critical_failures"] == []

    @pytest.mark.asyncio
    async def test_evaluate_critical_failures(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_fail",
            campaign_id="camp_fail",
            campaign_name="Fail",
            bid_amount=100.0,
            predicted_ctr=0.01,
            category="tech",
            budget_remaining=0.0,
            advertiser_id="adv_fail",
            campaign_objective="conversion",
            status="paused",
        )
        evaluations = await engine.evaluate([ad], user)
        assert evaluations[0]["all_passed"] is False
        assert len(evaluations[0]["critical_failures"]) > 0

    @pytest.mark.asyncio
    async def test_evaluate_empty_candidates(self, engine, user):
        evaluations = await engine.evaluate([], user)
        assert evaluations == []

    @pytest.mark.asyncio
    async def test_frequency_cap(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_freq",
            campaign_id="camp_freq",
            campaign_name="Freq",
            bid_amount=200.0,
            predicted_ctr=0.03,
            category="tech",
            budget_remaining=1000.0,
            advertiser_id="adv_freq",
            campaign_objective="conversion",
            status="active",
        )
        # No frequency yet — should pass
        evaluations = await engine.evaluate([ad], user)
        freq_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "frequency_cap"
        )
        assert freq_result.passed is True

        # Simulate user seeing the ad 5 times (cap = 5)
        for _ in range(5):
            engine.increment_frequency(user.session_id, ad.ad_id)

        evaluations = await engine.evaluate([ad], user)
        freq_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "frequency_cap"
        )
        assert freq_result.passed is False

    @pytest.mark.asyncio
    async def test_minimum_quality_score(self, engine, user):
        ad = CandidateAd(
            ad_id="ad_low_q",
            campaign_id="camp_lq",
            campaign_name="Low Quality",
            bid_amount=200.0,
            predicted_ctr=0.03,
            category="tech",
            budget_remaining=1000.0,
            quality_score=0.1,
            advertiser_id="adv_lq",
            campaign_objective="conversion",
            status="active",
        )
        evaluations = await engine.evaluate([ad], user)
        q_result = next(
            r for r in evaluations[0]["results"] if r.rule_name == "minimum_quality_score"
        )
        assert q_result.passed is False
        assert q_result.severity == RuleSeverity.WARNING.value
