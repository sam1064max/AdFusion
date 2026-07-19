"""Latency measurement utilities for the AdFusion pipeline.

Provides:
* ``LatencyTracker`` – a context-manager / manual tracker that records stage timings.
* ``@measure_latency`` – an async decorator that logs total elapsed time.
"""

from __future__ import annotations

import functools
import time
from collections import OrderedDict
from typing import Any, Awaitable, Callable, TypeVar

_F = TypeVar("_F", bound=Callable[..., Awaitable[Any]])


class LatencyTracker:
    """Accumulate per-stage wall-clock timings and emit a summary dict.

    Usage::

        tracker = LatencyTracker()
        with tracker.stage("slm_filter"):
            await run_slm(...)
        with tracker.stage("llm_rerank"):
            await run_llm(...)
        print(tracker.to_dict())  # {"slm_filter": 12.3, "llm_rerank": 34.7}
    """

    __slots__ = ("_stages", "_active")

    def __init__(self) -> None:
        self._stages: OrderedDict[str, float] = OrderedDict()
        self._active: _ActiveStage | None = None

    # ── Context-manager stage ──────────────────────────────────────────

    def stage(self, name: str) -> _ActiveStage:
        """Return a context-manager that records *name*'s wall-clock time."""
        return _ActiveStage(self, name)

    def _record(self, name: str, elapsed_ms: float) -> None:
        if name in self._stages:
            name = f"{name}_{len(self._stages)}"  # de-duplicate keys
        self._stages[name] = elapsed_ms

    # ── Manual API ─────────────────────────────────────────────────────

    def start(self, name: str) -> None:
        """Begin timing *name* (manual alternative to ``stage``)."""
        if self._active is not None:
            raise RuntimeError(
                f"Cannot start '{name}' while '{self._active.name}' is still active. "
                "Close the current stage first.",
            )
        self._active = _ActiveStage(self, name)
        self._active.__enter__()

    def stop(self) -> float:
        """Stop the current stage and return its elapsed time in ms."""
        if self._active is None:
            raise RuntimeError("No active stage to stop.")
        self._active.__exit__(None, None, None)
        elapsed = list(self._stages.values())[-1]
        return elapsed

    # ── Output ─────────────────────────────────────────────────────────

    @property
    def total_ms(self) -> float:
        """Sum of all recorded stage durations in milliseconds."""
        return sum(self._stages.values())

    def to_dict(self) -> dict[str, float]:
        """Return an ordered mapping of ``{stage_name: elapsed_ms}``."""
        return dict(self._stages)

    def summary(self) -> str:
        """Human-readable multi-line summary."""
        lines = [f"  {name}: {ms:.1f} ms" for name, ms in self._stages.items()]
        lines.append(f"  TOTAL: {self.total_ms:.1f} ms")
        return "\n".join(lines)

    def __repr__(self) -> str:
        stages = ", ".join(f"{k}={v:.1f}ms" for k, v in self._stages.items())
        return f"LatencyTracker({stages})"


class _ActiveStage:
    """Thin context-manager that delegates timing to its parent tracker."""

    __slots__ = ("_tracker", "name", "_start")

    def __init__(self, tracker: LatencyTracker, name: str) -> None:
        self._tracker = tracker
        self.name = name
        self._start = 0.0

    def __enter__(self) -> _ActiveStage:
        self._start = time.perf_counter()
        self._tracker._active = self  # type: ignore[attr-defined]
        return self

    def __exit__(self, *_: Any) -> None:
        elapsed_ms = (time.perf_counter() - self._start) * 1000.0
        self._tracker._active = None  # type: ignore[attr-defined]
        self._tracker._record(self.name, elapsed_ms)


def measure_latency(_fn: _F) -> _F:
    """Decorator for **async** functions that logs total elapsed time.

    Usage::

        @measure_latency
        async def run_pipeline(request):
            ...
    """

    @functools.wraps(_fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:  # type: ignore[misc]
        start = time.perf_counter()
        try:
            return await _fn(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            logger_name = getattr(_fn, "__module__", "adfusion")
            import logging

            logging.getLogger(logger_name).info(
                "%s completed in %.1f ms",
                _fn.__qualname__,
                elapsed_ms,
            )

    return wrapper  # type: ignore[return-value]
