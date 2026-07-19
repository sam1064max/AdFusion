"""SLM (Small Language Model) filtering engine.

This module provides the ``SLMFilterEngine`` which performs the first-pass
filtering of candidate ads.  In production this would wrap a small, fast
language model (e.g. a distilled BERT variant).  For the POC it implements
a feature-extraction + weighted-scoring pipeline that simulates the kind of
decisions a real SLM would make.
"""

from backend.slm.filter_engine import SLMFilterEngine, compute_features

__all__ = ["SLMFilterEngine", "compute_features"]
