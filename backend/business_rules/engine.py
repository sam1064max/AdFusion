"""Business Rule Engine - Validates ad candidates against business constraints.

Provides a modular rule system with register_rule() and remove_rule() for
extensibility.  Built-in rules cover budget, frequency caps, competitor
exclusion, age/region restrictions, brand safety, category exclusion,
campaign status, and quality score thresholds.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any, Awaitable, Callable

from backend.models.enums import RuleSeverity
from backend.models.schemas import BusinessRuleResult, CandidateAd, UserProfile

logger = logging.getLogger(__name__)

# Type alias: (ad, user) -> BusinessRuleResult (sync or async)
RuleFunction = Callable[[CandidateAd, UserProfile], BusinessRuleResult | Awaitable[BusinessRuleResult]]


class BusinessRuleEngine:
    """Configurable business-rule engine with pluggable rules.

    Usage::

        engine = BusinessRuleEngine()
        engine.register_rule("custom", my_rule_fn, severity=RuleSeverity.WARNING)
        evaluations = await engine.evaluate(candidates, user)
        passed = [e for e in evaluations if e["all_passed"]]

    Built-in rules are registered automatically on construction.
    """

    def __init__(self, frequency_cap: int = 5) -> None:
        self._frequency_cap = frequency_cap
        self._rules: dict[str, tuple[RuleFunction, str]] = {}
        self._frequency_counters: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._competitor_map: dict[str, set[str]] = {}
        self._blocked_categories: list[str] = []
        self._register_builtin_rules()

    # ── Public API ───────────────────────────────────────────────────────

    def register_rule(
        self,
        name: str,
        fn: RuleFunction,
        *,
        severity: RuleSeverity = RuleSeverity.WARNING,
    ) -> None:
        """Register a new rule or replace an existing one."""
        if name in self._rules:
            logger.info("Replacing existing rule '%s'", name)
        self._rules[name] = (fn, severity.value)
        logger.debug("Registered rule '%s' (severity=%s)", name, severity.value)

    def remove_rule(self, name: str) -> bool:
        """Remove a rule by name. Returns ``True`` if the rule existed."""
        if name in self._rules:
            del self._rules[name]
            logger.debug("Removed rule '%s'", name)
            return True
        logger.warning("Attempted to remove unknown rule '%s'", name)
        return False

    def list_rules(self) -> list[str]:
        """Return the names of all registered rules."""
        return list(self._rules.keys())

    def set_competitor_map(self, competitor_map: dict[str, set[str]]) -> None:
        """Set the competitor exclusion map.

        Keys are campaign IDs, values are sets of competing campaign IDs.
        """
        self._competitor_map = competitor_map

    def set_blocked_categories(self, categories: list[str]) -> None:
        """Set the global brand-safety blocked category list."""
        self._blocked_categories = list(categories)

    def increment_frequency(self, user_id: str, ad_id: str) -> None:
        """Record that a user has seen an ad (called after serving)."""
        self._frequency_counters[user_id][ad_id] += 1

    def reset_frequency(self, user_id: str, ad_id: str | None = None) -> None:
        """Reset frequency counters for a user, or for a specific ad."""
        if ad_id is None:
            self._frequency_counters.pop(user_id, None)
        elif user_id in self._frequency_counters:
            self._frequency_counters[user_id].pop(ad_id, None)

    async def evaluate(
        self,
        candidates: list[CandidateAd],
        user: UserProfile,
    ) -> list[dict[str, Any]]:
        """Evaluate all candidates against every registered rule.

        Returns a list of dicts with keys: ``ad_id``, ``results``, ``all_passed``,
        ``critical_failures``.
        """
        await asyncio.sleep(0.003)

        evaluations: list[dict[str, Any]] = []
        for ad in candidates:
            results: list[BusinessRuleResult] = []
            for rule_name, (fn, severity) in self._rules.items():
                try:
                    result = fn(ad, user)
                    if hasattr(result, "__await__"):
                        result = await result
                    # Apply the severity from registration.
                    result = BusinessRuleResult(
                        rule_name=result.rule_name,
                        passed=result.passed,
                        reason=result.reason,
                        severity=severity,
                    )
                    results.append(result)
                except Exception:
                    logger.exception("Rule '%s' raised an exception for ad %s", rule_name, ad.ad_id)
                    results.append(
                        BusinessRuleResult(
                            rule_name=rule_name,
                            passed=False,
                            reason="Rule raised an unhandled exception",
                            severity=RuleSeverity.CRITICAL.value,
                        )
                    )

            all_passed = all(r.passed for r in results)
            critical_failures = [
                r for r in results if not r.passed and r.severity == RuleSeverity.CRITICAL.value
            ]
            evaluations.append({
                "ad_id": ad.ad_id,
                "results": results,
                "all_passed": all_passed,
                "critical_failures": critical_failures,
            })

        passed_count = sum(1 for e in evaluations if e["all_passed"])
        logger.info(
            "Business rules evaluated %d candidates → %d passed",
            len(candidates),
            passed_count,
        )
        return evaluations

    # ── Built-in rules (private) ─────────────────────────────────────────

    def _register_builtin_rules(self) -> None:
        """Register all built-in rules in evaluation order."""
        builtins: list[tuple[str, RuleFunction, RuleSeverity]] = [
            ("campaign_status", self._rule_campaign_status, RuleSeverity.CRITICAL),
            ("budget_exhausted", self._rule_budget_exhausted, RuleSeverity.CRITICAL),
            ("minimum_quality_score", self._rule_minimum_quality_score, RuleSeverity.WARNING),
            ("frequency_cap", self._rule_frequency_cap, RuleSeverity.WARNING),
            ("competitor_exclusion", self._rule_competitor_exclusion, RuleSeverity.CRITICAL),
            ("age_restriction", self._rule_age_restriction, RuleSeverity.CRITICAL),
            ("regional_restriction", self._rule_regional_restriction, RuleSeverity.WARNING),
            ("brand_safety", self._rule_brand_safety, RuleSeverity.CRITICAL),
            ("category_exclusion", self._rule_category_exclusion, RuleSeverity.WARNING),
        ]
        for name, fn, severity in builtins:
            self.register_rule(name, fn, severity=severity)

    # ── Rule implementations ─────────────────────────────────────────────

    def _rule_campaign_status(self, ad: CandidateAd, _user: UserProfile) -> BusinessRuleResult:
        """Only ACTIVE campaigns may serve ads."""
        passed = ad.status.lower() == "active"
        return BusinessRuleResult(
            rule_name="campaign_status",
            passed=passed,
            reason="Campaign is active" if passed else f"Campaign status is '{ad.status}'",
            severity=RuleSeverity.CRITICAL.value,
        )

    def _rule_budget_exhausted(self, ad: CandidateAd, _user: UserProfile) -> BusinessRuleResult:
        """Budget must be > 0."""
        passed = ad.budget_remaining > 0
        return BusinessRuleResult(
            rule_name="budget_exhausted",
            passed=passed,
            reason=(
                "Budget available"
                if passed
                else f"Budget exhausted (remaining=${ad.budget_remaining:.2f})"
            ),
            severity=RuleSeverity.CRITICAL.value,
        )

    def _rule_minimum_quality_score(self, ad: CandidateAd, _user: UserProfile) -> BusinessRuleResult:
        """Quality score must be >= 0.3."""
        threshold = 0.3
        passed = ad.quality_score >= threshold
        return BusinessRuleResult(
            rule_name="minimum_quality_score",
            passed=passed,
            reason=(
                f"Quality score {ad.quality_score:.2f} meets threshold"
                if passed
                else f"Quality score {ad.quality_score:.2f} below threshold {threshold}"
            ),
            severity=RuleSeverity.WARNING.value,
        )

    def _rule_frequency_cap(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
        """User must not have seen the ad more than the cap."""
        cap = ad.target_audience.get("frequency_cap", self._frequency_cap)
        current_count = self._frequency_counters[user.session_id].get(ad.ad_id, 0)
        if current_count == 0:
            current_count = sum(1 for h in user.browsing_history if ad.ad_id in h)
        passed = current_count < cap
        return BusinessRuleResult(
            rule_name="frequency_cap",
            passed=passed,
            reason=(
                f"Frequency {current_count}/{cap}"
                if passed
                else f"Frequency cap exceeded ({current_count}/{cap})"
            ),
            severity=RuleSeverity.WARNING.value,
        )

    def _rule_competitor_exclusion(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
        """Ad must not be from a campaign that competes with another ad already selected."""
        selected: set[str] = set(user.browsing_history)
        competitors = self._competitor_map.get(ad.campaign_id, set())
        conflict = selected & competitors
        passed = len(conflict) == 0
        return BusinessRuleResult(
            rule_name="competitor_exclusion",
            passed=passed,
            reason=(
                "No competitor conflict"
                if passed
                else f"Competing campaigns detected: {conflict}"
            ),
            severity=RuleSeverity.CRITICAL.value,
        )

    def _rule_age_restriction(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
        """User age must fall within the ad's target audience age range."""
        ta = ad.target_audience
        min_age = ta.get("min_age", 0)
        max_age = ta.get("max_age", 150)
        passed = min_age <= user.age <= max_age
        return BusinessRuleResult(
            rule_name="age_restriction",
            passed=passed,
            reason=(
                f"Age {user.age} within [{min_age}, {max_age}]"
                if passed
                else f"Age {user.age} outside allowed range [{min_age}, {max_age}]"
            ),
            severity=RuleSeverity.CRITICAL.value,
        )

    def _rule_regional_restriction(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
        """User location must be in the ad's allowed regions (if any are set)."""
        allowed = ad.target_audience.get("allowed_regions", [])
        if not allowed:
            return BusinessRuleResult(
                rule_name="regional_restriction",
                passed=True,
                reason="No regional restrictions configured",
                severity=RuleSeverity.WARNING.value,
            )
        passed = user.location in allowed
        return BusinessRuleResult(
            rule_name="regional_restriction",
            passed=passed,
            reason=(
                f"Location '{user.location}' is allowed"
                if passed
                else f"Location '{user.location}' not in allowed regions {allowed}"
            ),
            severity=RuleSeverity.WARNING.value,
        )

    def _rule_brand_safety(self, ad: CandidateAd, _user: UserProfile) -> BusinessRuleResult:
        """Ad category must not appear in the global blocked-categories list."""
        blocked = set(self._blocked_categories) | set(
            ad.target_audience.get("blocked_categories", [])
        )
        passed = ad.category.lower() not in {c.lower() for c in blocked}
        return BusinessRuleResult(
            rule_name="brand_safety",
            passed=passed,
            reason=(
                f"Category '{ad.category}' is brand-safe"
                if passed
                else f"Category '{ad.category}' is blocked by brand safety policy"
            ),
            severity=RuleSeverity.CRITICAL.value,
        )

    def _rule_category_exclusion(self, ad: CandidateAd, user: UserProfile) -> BusinessRuleResult:
        """Ad category must not be in the user's excluded categories."""
        excluded = set(ad.target_audience.get("excluded_user_categories", []))
        passed = ad.category.lower() not in {c.lower() for c in excluded}
        return BusinessRuleResult(
            rule_name="category_exclusion",
            passed=passed,
            reason=(
                f"Category '{ad.category}' not excluded"
                if passed
                else f"Category '{ad.category}' is excluded for this user segment"
            ),
            severity=RuleSeverity.WARNING.value,
        )
