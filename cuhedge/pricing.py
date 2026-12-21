"""Option prices on the copper forward: Black-76 and the Turnbull-Wakeman (1991) average-price approximation.

KGHM settles its options on monthly average LME prices, so each monthly tranche is priced as an option on the
arithmetic average over that month. The forward is driftless under the pricing measure; rates are set to zero
unless given (the effect of discounting over a year is small next to the choice of volatility).
"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm


def black76(F, K, T, sigma, kind: str, r: float = 0.0):
    F, K, T, sigma = (np.asarray(x, dtype=float) for x in (F, K, T, sigma))
    disc = np.exp(-r * T)
    with np.errstate(divide="ignore", invalid="ignore"):
        sd = sigma * np.sqrt(T)
        d1 = (np.log(F / K) + 0.5 * sd**2) / sd
        d2 = d1 - sd
    if kind == "call":
        val = disc * (F * norm.cdf(d1) - K * norm.cdf(d2))
        intrinsic = disc * np.maximum(F - K, 0.0)
    elif kind == "put":
        val = disc * (K * norm.cdf(-d2) - F * norm.cdf(-d1))
        intrinsic = disc * np.maximum(K - F, 0.0)
    else:
        raise ValueError(kind)
    out = np.where(sd > 0, val, intrinsic)
    return out if out.ndim else float(out)


def average_moments(F: float, sigma: float, t1: float, T: float) -> tuple[float, float]:
    """First two moments of the arithmetic average of a driftless lognormal forward over [t1, T], with 0 <= t1 < T."""
    tau = T - t1
    s2 = sigma * sigma
    if s2 * T < 1e-12:
        return F, F * F
    x = s2 * tau
    # (e^x - 1 - x) / x^2, written to avoid cancellation for a short averaging window
    g = (math.expm1(x) - x) / (x * x) if x > 1e-4 else 0.5 + x / 6 + x * x / 24
    m2 = 2 * F * F * math.exp(s2 * t1) * g
    return F, m2


def asian(F: float, K: float, t1: float, T: float, sigma: float, kind: str, r: float = 0.0) -> float:
    """Turnbull-Wakeman: a lognormal with the average's first two moments, priced with Black-76 to expiry T."""
    if T - t1 < 1e-9:
        return float(black76(F, K, T, sigma, kind, r))
    m1, m2 = average_moments(F, sigma, t1, T)
    sig_a = math.sqrt(max(math.log(m2 / (m1 * m1)), 0.0) / T)
    return float(black76(m1, K, T, sig_a, kind, r))


def asian_delta(F: float, K: float, t1: float, T: float, sigma: float, kind: str, r: float = 0.0,
                h: float = 1e-4) -> float:
    """dPrice/dF by central difference (per unit of the underlying)."""
    up = asian(F * (1 + h), K, t1, T, sigma, kind, r)
    dn = asian(F * (1 - h), K, t1, T, sigma, kind, r)
    return (up - dn) / (2 * F * h)
