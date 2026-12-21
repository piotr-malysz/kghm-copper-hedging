"""Hedge structures on own output: payoffs per tonne of an average-price tranche, and their premiums.

S0 none, S1 forward, S2 bought put, S3 zero-cost collar, S4 seagull (zero-cost collar financed partly by a sold put),
S5 put spread (bought put, sold lower put, no call), S8 bought call spread just below the tax cap.
S6 (a ladder over 12 quarters) and S7 (KGHM's disclosed book) are built from these legs in the analysis.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from . import pricing


@dataclass(frozen=True)
class Leg:
    kind: str  # "put", "call" or "forward"
    side: int  # +1 bought, -1 sold
    strike: float  # USD/t; for a forward, the forward price


def leg_payoff(leg: Leg, avg) -> np.ndarray:
    a = np.asarray(avg, dtype=float)
    if leg.kind == "put":
        x = np.maximum(leg.strike - a, 0.0)
    elif leg.kind == "call":
        x = np.maximum(a - leg.strike, 0.0)
    elif leg.kind == "forward":
        x = a - leg.strike  # long forward; a sold forward has side -1
    else:
        raise ValueError(leg.kind)
    return leg.side * x


def leg_price(leg: Leg, F: float, t1: float, T: float, sigma: float) -> float:
    if leg.kind == "forward":
        return 0.0
    return leg.side * pricing.asian(F, leg.strike, t1, T, sigma, leg.kind)


def leg_delta(leg: Leg, F: float, t1: float, T: float, sigma: float) -> float:
    if leg.kind == "forward":
        return float(leg.side)
    return leg.side * pricing.asian_delta(F, leg.strike, t1, T, sigma, leg.kind)


def net_payoff(legs: list[Leg], avg, premium: float) -> np.ndarray:
    """Payoff at settlement per tonne minus the net premium paid at inception (USD/t)."""
    total = np.zeros_like(np.asarray(avg, dtype=float))
    for leg in legs:
        total = total + leg_payoff(leg, avg)
    return total - premium


def premium(legs: list[Leg], F: float, t1: float, T: float, sigma: float) -> float:
    return sum(leg_price(leg, F, t1, T, sigma) for leg in legs)


def delta(legs: list[Leg], F: float, t1: float, T: float, sigma: float) -> float:
    return sum(leg_delta(leg, F, t1, T, sigma) for leg in legs)


def zero_cost_call(F: float, t1: float, T: float, sigma: float, budget: float) -> float:
    """Strike of a sold average-price call whose premium equals `budget` (USD/t)."""
    if budget <= 0:
        return float("inf")
    f = lambda k: pricing.asian(F, k, t1, T, sigma, "call") - budget  # noqa: E731
    hi = F * 1.5
    while f(hi) > 0:
        hi *= 1.5
    return brentq(f, 1e-9 * F, hi) if f(1e-9 * F) > 0 else 0.0


def build(name: str, F: float, t1: float, T: float, sigma: float, *, put_m: float = 0.90, sold_put_m: float = 0.75,
          call_spread: tuple[float, float] | None = None) -> list[Leg]:
    """Legs of strategy `name` for one tranche settling on the average over [t1, T]."""
    kp, ks = put_m * F, sold_put_m * F
    if name == "S0":
        return []
    if name == "S1":
        return [Leg("forward", -1, F)]
    if name == "S2":
        return [Leg("put", +1, kp)]
    if name == "S3":
        budget = pricing.asian(F, kp, t1, T, sigma, "put")
        return [Leg("put", +1, kp), Leg("call", -1, zero_cost_call(F, t1, T, sigma, budget))]
    if name == "S4":
        budget = pricing.asian(F, kp, t1, T, sigma, "put") - pricing.asian(F, ks, t1, T, sigma, "put")
        return [Leg("put", -1, ks), Leg("put", +1, kp), Leg("call", -1, zero_cost_call(F, t1, T, sigma, budget))]
    if name == "S5":
        return [Leg("put", -1, ks), Leg("put", +1, kp)]
    if name == "S8":
        if call_spread is None:
            raise ValueError("S8 needs call_spread=(K1, K2) in USD/t")
        k1, k2 = call_spread
        return [Leg("call", +1, k1), Leg("call", -1, k2)]
    raise ValueError(f"unknown strategy {name}")
