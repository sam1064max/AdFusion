"""Score combiner that merges SLM and LLM outputs into a final ranking.

The combiner applies configurable weight blending and a diversity boost to
avoid repeatedly showing ads from the same campaign category.
"""

from __future__ import annotations

from collections import defaultdict

from backend.models.schemas import RankingResult


# ── Diversity boost logic ───────────────────────────────────────────────────

def _diversity_boost(
    ranked: list[RankingResult],
    penalty_per_consecutive: float = 0.12,
) -> list[RankingResult]:
    """Penalise consecutive ads from the same campaign to encourage diversity.

    The first ad from a campaign is unaffected.  The second consecutive ad
    from the *same* campaign receives ``penalty_per_consecutive`` deduction;
    the third receives 2×, and so on.

    Parameters
    ----------
    ranked:
        Input list sorted by ``combined_score`` descending (will be mutated
        in place and also returned).
    penalty_per_consecutive:
        Fractional penalty applied per extra consecutive ad from the same
        campaign.  Must be in (0, 1).

    Returns
    -------
    list[RankingResult]
        The same list, re-sorted after diversity adjustments.
    """
    campaign_streak: dict[str, int] = defaultdict(int)

    for result in ranked:
        campaign_id = result.features.get("campaign_id", "")
        streak = campaign_streak[campaign_id]
        if streak > 0:
            penalty = penalty_per_consecutive * streak
            result.combined_score = max(0.0, result.combined_score - penalty)
        campaign_streak[campaign_id] += 1

    # Re-sort after applying penalties.
    ranked.sort(key=lambda r: r.combined_score, reverse=True)
    return ranked


# ── Combiner ────────────────────────────────────────────────────────────────


class ScoreCombiner:
    """Merge SLM and LLM scores into a final ``combined_score``.

    The combiner supports:
      * Configurable SLM/LLM weight ratio.
      * Optional diversity boost to avoid ad fatigue.
      * Ranking position assignment.

    Architecture notes
    ------------------
    In a production system the combiner could also incorporate signals from
    the budget optimiser, business rules, and explainer modules.  The current
    implementation keeps the interface clean so additional inputs can be
    layered in without breaking consumers.
    """

    def __init__(
        self,
        slm_weight: float = 0.3,
        llm_weight: float = 0.7,
        diversity_boost: bool = True,
        diversity_penalty: float = 0.12,
    ) -> None:
        total = slm_weight + llm_weight
        if total <= 0:
            raise ValueError("slm_weight + llm_weight must be > 0")
        self.slm_weight = slm_weight / total
        self.llm_weight = llm_weight / total
        self.diversity_boost = diversity_boost
        self.diversity_penalty = diversity_penalty

    async def combine(
        self,
        slm_results: list[RankingResult] | None = None,
        llm_results: list[RankingResult] | None = None,
        weights: tuple[float, float] = (0.3, 0.7),
    ) -> list[RankingResult]:
        """Combine SLM and LLM scored results into a final ranking.

        Parameters
        ----------
        slm_results:
            Results from the SLM filter stage.  If ``None``, ``llm_results``
            are used directly (LLM-only mode).
        llm_results:
            Results from the LLM rerank stage.  If ``None``, ``slm_results``
            are used directly (SLM-only mode).
        weights:
            ``(slm_weight, llm_weight)`` override for this call.  The
            constructor defaults are used when both results are provided.

        Returns
        -------
        list[RankingResult]
            Final list with ``combined_score`` populated and ``rank``
            assigned.
        """
        # Resolve which result set(s) are available.
        if slm_results is not None and llm_results is not None:
            merged = self._merge(slm_results, llm_results, weights)
        elif llm_results is not None:
            merged = [
                r.model_copy(update={"combined_score": r.llm_score})
                for r in llm_results
            ]
        elif slm_results is not None:
            merged = [
                r.model_copy(update={"combined_score": r.slm_score})
                for r in slm_results
            ]
        else:
            return []

        # Diversity boost.
        if self.diversity_boost:
            merged = _diversity_boost(merged, self.diversity_penalty)

        # Assign ranking positions (1-based).
        for idx, result in enumerate(merged, start=1):
            result.rank = idx

        return merged

    # ── Internals ──────────────────────────────────────────────────────

    def _merge(
        self,
        slm_results: list[RankingResult],
        llm_results: list[RankingResult],
        weights: tuple[float, float],
    ) -> list[RankingResult]:
        """Merge two result lists by ad_id, blending their scores."""
        slm_w, llm_w = weights
        total_w = slm_w + llm_w
        if total_w > 0:
            slm_w /= total_w
            llm_w /= total_w

        # Index LLM results by ad_id for fast lookup.
        llm_map: dict[str, RankingResult] = {r.ad_id: r for r in llm_results}

        merged: list[RankingResult] = []

        for slm_r in slm_results:
            ad_id = slm_r.ad_id
            llm_r = llm_map.pop(ad_id, None)

            if llm_r is not None:
                combined = slm_w * slm_r.slm_score + llm_w * llm_r.llm_score
                enriched = slm_r.model_copy(update={
                    "llm_score": llm_r.llm_score,
                    "features": {
                        **slm_r.features,
                        **{k: v for k, v in llm_r.features.items() if k != "_llm_reasoning"},
                        "_llm_reasoning": llm_r.features.get("_llm_reasoning", ""),
                        "_llm_sub_scores": llm_r.features.get("_llm_sub_scores", {}),
                    },
                    "combined_score": combined,
                })
            else:
                # SLM only – no LLM result for this ad.
                enriched = slm_r.model_copy(update={
                    "combined_score": slm_w * slm_r.slm_score,
                })

            merged.append(enriched)

        # Any LLM results that didn't have an SLM match.
        for llm_r in llm_map.values():
            merged.append(llm_r.model_copy(update={
                "combined_score": llm_w * llm_r.llm_score,
            }))

        return merged
