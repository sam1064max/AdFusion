"""Decision Explainer - Generates human-readable explanations for ad decisions."""

from __future__ import annotations

import asyncio
import random
from typing import Any

from backend.models.schemas import (
    BusinessRuleResult,
    CandidateAd,
    RankingResult,
    RevenueEstimate,
    UserProfile,
)


class DecisionExplainer:
    """Generates rich, human-readable explanations for ad selection decisions.

    Produces multiple explanation sections including why the winner was chosen,
    why other candidates lost, expected performance metrics, and LLM-generated
    natural language reasoning.
    """

    def __init__(self) -> None:
        self._llm_endpoint: str | None = None
        self._explanation_cache: dict[str, dict[str, Any]] = {}

    async def explain(
        self,
        winner: CandidateAd,
        all_rankings: list[RankingResult],
        user: UserProfile,
        business_results: list[BusinessRuleResult],
        revenue: RevenueEstimate,
    ) -> dict[str, Any]:
        """Generate a comprehensive explanation for the ad selection decision.

        Args:
            winner: The selected winning advertisement.
            all_rankings: Complete list of ranking results for all candidates.
            user: The user profile for whom the ad is being served.
            business_results: Business rule evaluation results.
            revenue: Revenue estimate for the winning ad.

        Returns:
            Dictionary containing multiple explanation sections.
        """
        winner_ranking = self._find_ranking(winner.ad_id, all_rankings)
        losers = [r for r in all_rankings if r.ad_id != winner.ad_id]

        why_this_ad = await self._explain_why_winner(winner, winner_ranking, user, business_results)
        why_others_lost = await self._explain_why_others_lost(losers, winner, user)
        llm_reasoning = await self._generate_llm_reasoning(
            winner, winner_ranking, user, business_results, revenue
        )
        key_factors = await self._extract_key_factors(winner, winner_ranking, user, business_results)

        return {
            "why_this_ad_won": why_this_ad,
            "why_others_lost": why_others_lost,
            "expected_ctr": {
                "value": revenue.expected_ctr,
                "confidence": self._calculate_confidence(winner, winner_ranking),
                "explanation": self._ctr_explanation(revenue.expected_ctr, winner, user),
            },
            "expected_revenue": {
                "value": revenue.expected_revenue,
                "breakdown": revenue.calculation_details,
                "revenue_lift": revenue.revenue_lift,
                "explanation": self._revenue_explanation(revenue),
            },
            "budget_considerations": await self._budget_analysis(winner, revenue),
            "target_audience_match": await self._audience_match_analysis(winner, user),
            "campaign_objective_match": await self._objective_match_analysis(winner),
            "llm_reasoning": llm_reasoning,
            "key_factors": key_factors,
        }

    async def _explain_why_winner(
        self,
        winner: CandidateAd,
        ranking: RankingResult | None,
        user: UserProfile,
        business_results: list[BusinessRuleResult],
    ) -> dict[str, Any]:
        """Generate detailed reasons why this ad won."""
        reasons: list[str] = []

        if ranking:
            if ranking.combined_score > 0.8:
                reasons.append(
                    f"Strong overall score of {ranking.combined_score:.2f} across all evaluation criteria"
                )
            elif ranking.combined_score > 0.6:
                reasons.append(
                    f"Competitive combined score of {ranking.combined_score:.2f} that topped all alternatives"
                )
            else:
                reasons.append(
                    f"Highest combined score of {ranking.combined_score:.2f} among viable candidates"
                )

            if ranking.slm_score > 0.7:
                reasons.append(
                    f"SLM model identified strong relevance with score {ranking.slm_score:.2f}"
                )

            if ranking.llm_score > 0.7:
                reasons.append(
                    f"LLM reranker assigned high quality score of {ranking.llm_score:.0f}"
                )

        if winner.predicted_ctr > 0.05:
            reasons.append(
                f"High predicted CTR of {winner.predicted_ctr:.1%} indicates strong user engagement potential"
            )

        if winner.quality_score > 0.7:
            reasons.append(
                f"Ad quality score of {winner.quality_score:.2f} ensures good user experience"
            )

        category_match = self._check_category_match(winner.category, user)
        if category_match:
            reasons.append(f"Category alignment: {category_match}")

        interest_overlap = self._compute_interest_overlap(winner.target_audience, user.interests)
        if interest_overlap > 0.5:
            reasons.append(
                f"Strong interest targeting match ({interest_overlap:.0%} overlap with user interests)"
            )

        passed_rules = [r for r in business_results if r.passed]
        if len(passed_rules) == len(business_results):
            reasons.append("Passed all business rule validations without issues")

        return {
            "reasons": reasons,
            "primary_reason": reasons[0] if reasons else "Selected based on overall ranking",
            "confidence_level": "high" if len(reasons) >= 4 else "medium" if len(reasons) >= 2 else "low",
        }

    async def _explain_why_others_lost(
        self,
        losers: list[RankingResult],
        winner: CandidateAd,
        user: UserProfile,
    ) -> list[dict[str, Any]]:
        """Generate specific reasons why each non-winner lost."""
        explanations: list[dict[str, Any]] = []

        for loser in losers:
            reasons: list[str] = []

            score_gap = winner.predicted_ctr - loser.combined_score
            if score_gap > 0.3:
                reasons.append(
                    f"Significantly lower combined score ({loser.combined_score:.2f}) "
                    f"compared to winner"
                )

            if loser.slm_score < 0.4:
                reasons.append(
                    f"Low SLM relevance score ({loser.slm_score:.2f}) indicates poor initial match"
                )

            if loser.llm_score < 0.5:
                reasons.append(
                    f"LLM reranker scored lower at {loser.llm_score:.2f}, "
                    f"suggesting weaker contextual fit"
                )

            ad_features = loser.features
            if ad_features.get("budget_exhausted"):
                reasons.append("Campaign budget is nearly exhausted")
            if ad_features.get("frequency_cap_hit"):
                reasons.append("User has reached frequency cap for this ad")
            if ad_features.get("rule_violations"):
                rule_violations = ad_features["rule_violations"]
                if isinstance(rule_violations, list) and rule_violations:
                    reasons.append(f"Failed business rules: {', '.join(rule_violations[:3])}")

            if not reasons:
                reasons.append(
                    f"Score of {loser.combined_score:.2f} was lower than the winning candidate"
                )

            explanations.append({
                "ad_id": loser.ad_id,
                "rank": loser.rank,
                "score": loser.combined_score,
                "reasons": reasons,
            })

        return explanations

    async def _generate_llm_reasoning(
        self,
        winner: CandidateAd,
        ranking: RankingResult | None,
        user: UserProfile,
        business_results: list[BusinessRuleResult],
        revenue: RevenueEstimate,
    ) -> str:
        """Generate natural language reasoning using LLM.

        In production, this would call the actual LLM service. For POC,
        we generate deterministic but natural-sounding explanations.
        """
        await asyncio.sleep(0.01)  # Simulate LLM latency

        score_desc = "strong" if (ranking and ranking.combined_score > 0.7) else "moderate"
        ctr_desc = "high" if winner.predicted_ctr > 0.05 else "average"

        audience_desc = self._describe_audience_match(winner, user)

        passed_rules = sum(1 for r in business_results if r.passed)
        total_rules = len(business_results)
        rules_desc = (
            f"all {total_rules} business rules"
            if passed_rules == total_rules
            else f"{passed_rules} of {total_rules} business rules"
        )

        reasoning = (
            f"Ad '{winner.campaign_name}' was selected with a {score_desc} combined score "
            f"due to its {ctr_desc} predicted click-through rate of {winner.predicted_ctr:.1%} "
            f"and strong relevance to the user's interests. "
            f"{audience_desc} "
            f"The ad passed {rules_desc} validation checks. "
            f"Revenue projection is ${revenue.expected_revenue:.4f} with a "
            f"{'positive' if revenue.revenue_lift > 0 else 'neutral'} lift of "
            f"{revenue.revenue_lift:.2%} over baseline performance."
        )

        return reasoning

    async def _extract_key_factors(
        self,
        winner: CandidateAd,
        ranking: RankingResult | None,
        user: UserProfile,
        business_results: list[BusinessRuleResult],
    ) -> list[dict[str, Any]]:
        """Extract the top 5 key factors that influenced the decision."""
        factors: list[dict[str, Any]] = []

        if ranking:
            factors.append({
                "factor": "Combined Score",
                "value": f"{ranking.combined_score:.2f}",
                "weight": 0.30,
                "impact": "high" if ranking.combined_score > 0.7 else "medium",
            })

        factors.append({
            "factor": "Predicted CTR",
            "value": f"{winner.predicted_ctr:.1%}",
            "weight": 0.25,
            "impact": "high" if winner.predicted_ctr > 0.05 else "medium",
        })

        if ranking:
            factors.append({
                "factor": "SLM Relevance",
                "value": f"{ranking.slm_score:.2f}",
                "weight": 0.20,
                "impact": "high" if ranking.slm_score > 0.7 else "medium",
            })

        factors.append({
            "factor": "Ad Quality",
            "value": f"{winner.quality_score:.2f}",
            "weight": 0.15,
            "impact": "high" if winner.quality_score > 0.7 else "medium",
        })

        interest_overlap = self._compute_interest_overlap(winner.target_audience, user.interests)
        factors.append({
            "factor": "Audience Match",
            "value": f"{interest_overlap:.0%}",
            "weight": 0.10,
            "impact": "high" if interest_overlap > 0.5 else "medium" if interest_overlap > 0.25 else "low",
        })

        factors.sort(key=lambda x: x["weight"], reverse=True)
        return factors[:5]

    async def _budget_analysis(
        self,
        winner: CandidateAd,
        revenue: RevenueEstimate,
    ) -> dict[str, Any]:
        """Analyze budget impact of showing this ad."""
        budget_ratio = (
            (winner.budget_remaining - revenue.campaign_spend) / winner.budget_remaining
            if winner.budget_remaining > 0
            else 0.0
        )

        if budget_ratio > 0.5:
            budget_health = "healthy"
            budget_message = "Campaign has substantial budget remaining for continued delivery"
        elif budget_ratio > 0.2:
            budget_health = "moderate"
            budget_message = "Campaign budget is being utilized; monitor for pacing"
        else:
            budget_health = "low"
            budget_message = "Campaign budget is running low; consider adjusting bid or budget"

        return {
            "budget_remaining": winner.budget_remaining,
            "estimated_cost": revenue.campaign_spend,
            "budget_utilization": 1.0 - budget_ratio,
            "budget_health": budget_health,
            "message": budget_message,
        }

    async def _audience_match_analysis(
        self,
        winner: CandidateAd,
        user: UserProfile,
    ) -> dict[str, Any]:
        """Analyze how well the user matches the target audience."""
        match_score = self._compute_interest_overlap(winner.target_audience, user.interests)
        demographic_score = self._compute_demographic_match(winner.target_audience, user)
        overall_score = (match_score + demographic_score) / 2

        if overall_score > 0.7:
            fit_level = "excellent"
            fit_desc = "User is an excellent match for the target audience"
        elif overall_score > 0.4:
            fit_level = "good"
            fit_desc = "User has good alignment with the target audience"
        else:
            fit_level = "partial"
            fit_desc = "User partially matches the target audience criteria"

        return {
            "match_score": overall_score,
            "interest_match": match_score,
            "demographic_match": demographic_score,
            "fit_level": fit_level,
            "description": fit_desc,
        }

    async def _objective_match_analysis(
        self,
        winner: CandidateAd,
    ) -> dict[str, Any]:
        """Analyze how well the ad aligns with campaign objectives."""
        objective = winner.campaign_objective.lower()

        objective_insights: dict[str, dict[str, str]] = {
            "awareness": {
                "alignment": "Brand awareness campaigns prioritize broad reach and impressions",
                "metric_focus": "Focus on impressions and reach over direct conversions",
            },
            "consideration": {
                "alignment": "Consideration campaigns aim to drive interest and engagement",
                "metric_focus": "Focus on CTR and engagement metrics as leading indicators",
            },
            "conversion": {
                "alignment": "Conversion campaigns target direct response and sales",
                "metric_focus": "Focus on conversion rate and ROAS as primary success metrics",
            },
            "retention": {
                "alignment": "Retention campaigns re-engage existing customers",
                "metric_focus": "Focus on repeat purchases and customer lifetime value",
            },
        }

        insight = objective_insights.get(
            objective,
            {
                "alignment": f"Campaign objective is '{objective}'",
                "metric_focus": "Standard performance metrics apply",
            },
        )

        return {
            "objective": objective,
            "alignment": insight["alignment"],
            "metric_focus": insight["metric_focus"],
            "score": self._objective_score(objective),
        }

    def _find_ranking(self, ad_id: str, rankings: list[RankingResult]) -> RankingResult | None:
        """Find the ranking result for a specific ad."""
        for ranking in rankings:
            if ranking.ad_id == ad_id:
                return ranking
        return None

    def _calculate_confidence(self, winner: CandidateAd, ranking: RankingResult | None) -> float:
        """Calculate confidence level for the CTR prediction."""
        if not ranking:
            return 0.5

        base_confidence = 0.6
        if ranking.combined_score > 0.8:
            base_confidence += 0.2
        if winner.quality_score > 0.7:
            base_confidence += 0.1
        if ranking.slm_score > 0.6 and ranking.llm_score > 0.6:
            base_confidence += 0.1

        return min(base_confidence, 0.95)

    def _ctr_explanation(self, ctr: float, winner: CandidateAd, user: UserProfile) -> str:
        """Generate natural language explanation for CTR prediction."""
        if ctr > 0.08:
            level = "very high"
        elif ctr > 0.05:
            level = "high"
        elif ctr > 0.02:
            level = "moderate"
        else:
            level = "low"

        return (
            f"The predicted CTR of {ctr:.1%} is {level} for this ad category. "
            f"This prediction considers the user's browsing patterns, device type ({user.device}), "
            f"and time-of-day engagement trends ({user.time_of_day})."
        )

    def _revenue_explanation(self, revenue: RevenueEstimate) -> str:
        """Generate natural language explanation for revenue estimate."""
        if revenue.revenue_lift > 0.1:
            lift_desc = "significant positive lift"
        elif revenue.revenue_lift > 0:
            lift_desc = "modest improvement"
        else:
            lift_desc = "baseline performance"

        return (
            f"Expected revenue of ${revenue.expected_revenue:.4f} represents {lift_desc} "
            f"over baseline. This accounts for a {revenue.expected_ctr:.1%} CTR and "
            f"{revenue.expected_conversion_rate:.1%} conversion rate."
        )

    def _check_category_match(self, category: str, user: UserProfile) -> str | None:
        """Check if ad category matches user interests."""
        category_lower = category.lower()
        for interest in user.interests:
            if category_lower in interest.lower() or interest.lower() in category_lower:
                return f"Direct match between ad category '{category}' and user interest '{interest}'"
        return None

    def _compute_interest_overlap(
        self, target_audience: dict[str, Any], user_interests: list[str]
    ) -> float:
        """Compute overlap between target audience interests and user interests."""
        if not user_interests or not target_audience:
            return 0.3

        target_interests_raw = target_audience.get("interests", [])
        if isinstance(target_interests_raw, str):
            target_interests = [t.strip().lower() for t in target_interests_raw.split(",")]
        elif isinstance(target_interests_raw, list):
            target_interests = [str(t).strip().lower() for t in target_interests_raw]
        else:
            target_interests = []

        user_interests_lower = [i.strip().lower() for i in user_interests]

        if not target_interests:
            return 0.3

        overlap = sum(1 for t in target_interests if any(t in u or u in t for u in user_interests_lower))
        return overlap / max(len(target_interests), 1)

    def _compute_demographic_match(
        self, target_audience: dict[str, Any], user: UserProfile
    ) -> float:
        """Compute demographic match score."""
        score = 0.5

        age_range = target_audience.get("age_range")
        if age_range:
            if isinstance(age_range, dict):
                min_age = age_range.get("min", 0)
                max_age = age_range.get("max", 150)
                if min_age <= user.age <= max_age:
                    score += 0.3
            elif isinstance(age_range, list) and len(age_range) == 2:
                if age_range[0] <= user.age <= age_range[1]:
                    score += 0.3

        target_location = target_audience.get("location")
        if target_location and isinstance(target_location, str):
            if target_location.lower() in user.location.lower():
                score += 0.2

        return min(score, 1.0)

    def _describe_audience_match(self, winner: CandidateAd, user: UserProfile) -> str:
        """Describe audience match in natural language."""
        overlap = self._compute_interest_overlap(winner.target_audience, user.interests)
        if overlap > 0.6:
            return f"The user's interests strongly align with the target audience ({overlap:.0%} overlap)."
        elif overlap > 0.3:
            return f"The user shows moderate alignment with the target audience ({overlap:.0%} overlap)."
        else:
            return f"The user has limited but relevant overlap with the target audience."

    def _objective_score(self, objective: str) -> float:
        """Return a base score multiplier based on campaign objective."""
        objective_scores: dict[str, float] = {
            "awareness": 0.7,
            "consideration": 0.8,
            "conversion": 0.9,
            "retention": 0.75,
        }
        return objective_scores.get(objective, 0.7)
