"""Ad Decision Pipeline - Main orchestrator for the AdFusion decision engine.

Ties together all pipeline stages: candidate generation, SLM filtering,
business rule validation, LLM reranking, score combination, budget
optimization, final selection, revenue estimation, and decision explanation.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from backend.analytics.engine import AnalyticsEngine
from backend.budget.optimizer import BudgetOptimizer
from backend.business_rules.engine import BusinessRuleEngine
from backend.explainer.decision_explainer import DecisionExplainer
from backend.llm.rerank_engine import LLMRerankEngine
from backend.models.enums import PipelineStage
from backend.models.schemas import (
    BusinessRuleResult,
    CandidateAd,
    PipelineResult,
    RankingResult,
    RevenueEstimate,
    UserProfile,
)
from backend.ranking.combiner import ScoreCombiner
from backend.revenue.estimator import RevenueEstimator
from backend.slm.filter_engine import SLMFilterEngine


class LatencyTracker:
    """Tracks per-stage and total pipeline latency."""

    def __init__(self) -> None:
        self._stage_starts: dict[str, float] = {}
        self._stage_latencies: dict[str, float] = {}
        self._pipeline_start: float = 0.0

    def start_pipeline(self) -> None:
        """Mark the start of the full pipeline."""
        self._pipeline_start = time.perf_counter()

    def start_stage(self, stage: str) -> None:
        """Mark the start of a pipeline stage."""
        self._stage_starts[stage] = time.perf_counter()

    def end_stage(self, stage: str) -> float:
        """Mark the end of a pipeline stage and return its latency in ms."""
        start = self._stage_starts.pop(stage, self._pipeline_start)
        elapsed_ms = (time.perf_counter() - start) * 1000
        self._stage_latencies[stage] = round(elapsed_ms, 3)
        return elapsed_ms

    def total_ms(self) -> float:
        """Return total elapsed pipeline time in milliseconds."""
        return round((time.perf_counter() - self._pipeline_start) * 1000, 3)

    def snapshot(self) -> dict[str, float]:
        """Return a copy of all recorded stage latencies."""
        return dict(self._stage_latencies)


class AdDecisionPipeline:
    """Main orchestrator for the AdFusion ad decision pipeline.

    Executes all stages in sequence, tracks latency per stage, and returns
    a complete PipelineResult with the winning ad, rankings, revenue estimate,
    and human-readable explanation.
    """

    def __init__(
        self,
        slm_top_k: int = 10,
        llm_top_k: int = 3,
        budget_utilization_target: float = 0.8,
        frequency_cap: int = 5,
    ) -> None:
        self._slm = SLMFilterEngine()
        self._slm_top_k = slm_top_k
        self._llm = LLMRerankEngine()
        self._llm_top_k = llm_top_k
        self._business_rules = BusinessRuleEngine(frequency_cap=frequency_cap)
        self._score_combiner = ScoreCombiner()
        self._budget_optimizer = BudgetOptimizer()
        self._revenue_estimator = RevenueEstimator()
        self._explainer = DecisionExplainer()
        self._analytics = AnalyticsEngine()

    async def run(
        self,
        candidates: list[CandidateAd],
        user: UserProfile,
    ) -> PipelineResult:
        """Execute the full ad decision pipeline.

        Args:
            candidates: Initial set of candidate advertisements.
            user: User profile for targeting and personalization.

        Returns:
            Complete PipelineResult with winner, rankings, revenue, and explanation.
        """
        tracker = LatencyTracker()
        tracker.start_pipeline()

        # ── Stage 1: Candidate Generation ──────────────────────────────
        tracker.start_stage(PipelineStage.CANDIDATE_GENERATION)
        initial_candidates = list(candidates)
        candidate_count = len(initial_candidates)
        tracker.end_stage(PipelineStage.CANDIDATE_GENERATION)

        # ── Stage 2: SLM Filtering ─────────────────────────────────────
        tracker.start_stage(PipelineStage.SLM_FILTERING)
        slm_rankings = await self._slm.filter(initial_candidates, user, self._slm_top_k)
        after_slm = len(slm_rankings)
        slm_candidate_ids = {r.ad_id for r in slm_rankings}
        slm_candidates = [ad for ad in initial_candidates if ad.ad_id in slm_candidate_ids]
        tracker.end_stage(PipelineStage.SLM_FILTERING)

        # ── Stage 3: Business Rule Validation ──────────────────────────
        tracker.start_stage(PipelineStage.BUSINESS_RULES)
        rule_evaluations = await self._business_rules.evaluate(slm_candidates, user)
        surviving_candidates, rule_results = self._apply_rule_results(
            slm_candidates, rule_evaluations
        )
        after_rules = len(surviving_candidates)
        surviving_ids = {c.ad_id for c in surviving_candidates}
        surviving_rankings = [r for r in slm_rankings if r.ad_id in surviving_ids]
        tracker.end_stage(PipelineStage.BUSINESS_RULES)

        if not surviving_candidates:
            tracker.end_stage(PipelineStage.LLM_RERANKING)
            tracker.end_stage(PipelineStage.BUDGET_OPTIMIZATION)
            tracker.end_stage(PipelineStage.FINAL_SELECTION)
            tracker.end_stage(PipelineStage.REVENUE_ESTIMATION)
            tracker.end_stage(PipelineStage.DECISION_EXPLANATION)
            return PipelineResult(
                candidate_count=candidate_count,
                after_slm=after_slm,
                after_rules=0,
                final_winner=None,
                all_rankings=slm_rankings,
                revenue_estimate=RevenueEstimate(),
                total_latency_ms=tracker.total_ms(),
                stage_latencies=tracker.snapshot(),
            )

        # ── Stage 4: LLM Reranking ────────────────────────────────────
        tracker.start_stage(PipelineStage.LLM_RERANKING)
        llm_rankings = await self._llm.rerank(surviving_rankings, user)
        tracker.end_stage(PipelineStage.LLM_RERANKING)

        # ── Stage 5: Score Combination ─────────────────────────────────
        tracker.start_stage(PipelineStage.BUDGET_OPTIMIZATION)
        combined_rankings = await self._score_combiner.combine(
            surviving_rankings, llm_rankings
        )
        tracker.end_stage(PipelineStage.BUDGET_OPTIMIZATION)

        # ── Stage 6: Budget Optimization ───────────────────────────────
        budget_optimised = await self._budget_optimizer.optimize(
            combined_rankings, {}
        )
        optimized_rankings = [br.ranking for br in budget_optimised]

        # ── Stage 7: Final Selection ───────────────────────────────────
        tracker.start_stage(PipelineStage.FINAL_SELECTION)
        if optimized_rankings:
            winner_id = optimized_rankings[0].ad_id
            winner = next((c for c in surviving_candidates if c.ad_id == winner_id), None)
            winner_ranking = optimized_rankings[0]
        else:
            winner = None
            winner_ranking = RankingResult(ad_id="", combined_score=0.0)
        tracker.end_stage(PipelineStage.FINAL_SELECTION)

        # ── Stage 8: Revenue Estimation ────────────────────────────────
        tracker.start_stage(PipelineStage.REVENUE_ESTIMATION)
        if winner:
            revenue = await self._revenue_estimator.estimate(winner, winner_ranking, user)
        else:
            revenue = RevenueEstimate()
        tracker.end_stage(PipelineStage.REVENUE_ESTIMATION)

        # ── Stage 9: Decision Explanation ───────────────────────────────
        tracker.start_stage(PipelineStage.DECISION_EXPLANATION)
        all_rule_results = self._flatten_rule_results(rule_results)
        if winner:
            explanation = await self._explainer.explain(
                winner, optimized_rankings, user, all_rule_results, revenue
            )
        else:
            explanation = {"error": "No valid ad candidates passed all pipeline stages"}
        tracker.end_stage(PipelineStage.DECISION_EXPLANATION)

        total_latency = tracker.total_ms()
        stage_latencies = tracker.snapshot()

        pipeline_result = PipelineResult(
            candidate_count=candidate_count,
            after_slm=after_slm,
            after_rules=after_rules,
            final_winner=winner,
            all_rankings=optimized_rankings,
            revenue_estimate=revenue,
            total_latency_ms=total_latency,
            stage_latencies=stage_latencies,
        )

        await self._analytics.log_decision(pipeline_result)

        return pipeline_result

    def _apply_rule_results(
        self,
        candidates: list[CandidateAd],
        evaluations: list[dict[str, Any]],
    ) -> tuple[list[CandidateAd], dict[str, list[BusinessRuleResult]]]:
        """Filter candidates based on business rule evaluations.

        Returns:
            Tuple of (surviving candidates, rule results per ad_id).
        """
        surviving: list[CandidateAd] = []
        rule_results: dict[str, list[BusinessRuleResult]] = {}

        eval_map = {e["ad_id"]: e["results"] for e in evaluations}

        for ad in candidates:
            results = eval_map.get(ad.ad_id, [])
            rule_results[ad.ad_id] = results

            has_critical_failure = any(
                not r.passed and r.severity == "critical" for r in results
            )

            if not has_critical_failure:
                surviving.append(ad)

        return surviving, rule_results

    def _flatten_rule_results(
        self, rule_results: dict[str, list[BusinessRuleResult]]
    ) -> list[BusinessRuleResult]:
        """Flatten per-ad rule results into a single list for the explainer."""
        flat: list[BusinessRuleResult] = []
        seen_rules: set[str] = set()

        for results in rule_results.values():
            for result in results:
                key = f"{result.rule_name}_{result.passed}"
                if key not in seen_rules:
                    seen_rules.add(key)
                    flat.append(result)

        return flat
