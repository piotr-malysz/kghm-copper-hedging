"""Measures of a hedge on simulated annual cash flows."""

from __future__ import annotations

import numpy as np


def cash_flow_at_risk(cf: np.ndarray, q: float = 0.05) -> float:
    """The q-th percentile of annual cash flow (higher is better)."""
    return float(np.quantile(cf, q))


def funding_gap(cf: np.ndarray, need: float) -> float:
    """Probability that cash flow does not cover the funding need (capital expenditure and dividend)."""
    return float(np.mean(cf < need))


def expected_cost(cf_hedged: np.ndarray, cf_unhedged: np.ndarray) -> float:
    """Mean cash flow given up by hedging, on the same paths (positive = the hedge costs money)."""
    return float(np.mean(cf_unhedged - cf_hedged))


def forgone_upside(cf_hedged: np.ndarray, cf_unhedged: np.ndarray, q: float = 0.95) -> float:
    return float(np.quantile(cf_unhedged, q) - np.quantile(cf_hedged, q))


def summary(cf_hedged: np.ndarray, cf_unhedged: np.ndarray, need: float) -> dict[str, float]:
    return {"cfar5": cash_flow_at_risk(cf_hedged), "funding_gap": funding_gap(cf_hedged, need),
            "cost": expected_cost(cf_hedged, cf_unhedged), "forgone_upside": forgone_upside(cf_hedged, cf_unhedged)}
