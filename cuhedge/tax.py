"""The Polish tax on the extraction of copper (podatek od wydobycia niektorych kopalin), per tonne of copper.

The base is the previous month's average LME price converted to zloty at NBP rates, not the price the producer
realised, so hedge payoffs never enter it. The rate is not deductible for corporate income tax.
"""

from __future__ import annotations

from datetime import date

import numpy as np
from scipy.optimize import brentq

from .config import (
    CAP_PLN_T,
    COEFFICIENTS,
    HIGH_A,
    HIGH_B,
    HIGH_EXP,
    LOW_BASE,
    LOW_MIN_SHARE,
    TAX_START,
    UPPER_THRESHOLD,
)


def coefficient(d: date) -> tuple[float, float]:
    """(high-formula coefficient, low-formula multiplier) in force on day d; (0, 0) before the tax existed."""
    if d < TAX_START:
        return 0.0, 0.0
    coef, low = 0.0, 0.0
    for start, c, lo in COEFFICIENTS:
        if d >= start:
            coef, low = c, lo
    return coef, low


def rate(price, coef: float, low_mult: float, *, threshold: float = UPPER_THRESHOLD, low_base: float = LOW_BASE,
         round_up: bool = False):
    """Tax per tonne (PLN) at average price `price` (PLN/t). Works on scalars and arrays."""
    p = np.asarray(price, dtype=float)
    high = np.minimum((HIGH_A * p + (HIGH_B * p) ** HIGH_EXP) * coef, CAP_PLN_T)
    low = np.maximum((p - low_base) * low_mult, LOW_MIN_SHARE * p)
    out = np.where(p > threshold, high, low)
    if coef == 0.0 and low_mult == 0.0:
        out = np.zeros_like(p)
    if round_up:
        out = np.ceil(np.round(out * 100, 6)) / 100
    return out if out.ndim else float(out)


def marginal(price, coef: float, low_mult: float, *, threshold: float = UPPER_THRESHOLD, low_base: float = LOW_BASE):
    """d(rate)/d(price): the share of an extra zloty of price that goes to this tax."""
    p = np.asarray(price, dtype=float)
    uncapped = (HIGH_A * p + (HIGH_B * p) ** HIGH_EXP) * coef < CAP_PLN_T
    high = np.where(uncapped, (HIGH_A + HIGH_EXP * HIGH_B * (HIGH_B * p) ** (HIGH_EXP - 1)) * coef, 0.0)
    low = np.where((p - low_base) * low_mult > LOW_MIN_SHARE * p, low_mult, LOW_MIN_SHARE)
    out = np.where(p > threshold, high, low)
    if coef == 0.0 and low_mult == 0.0:
        out = np.zeros_like(p)
    return out if out.ndim else float(out)


def cap_price(coef: float) -> float:
    """Price (PLN/t) at which the rate reaches the cap."""
    return brentq(lambda p: (HIGH_A * p + (HIGH_B * p) ** HIGH_EXP) * coef - CAP_PLN_T, UPPER_THRESHOLD, 1e6)


def rate_on(price, d: date, **kw):
    c, lo = coefficient(d)
    return rate(price, c, lo, **kw)


def marginal_on(price, d: date, **kw):
    c, lo = coefficient(d)
    return marginal(price, c, lo, **kw)


def kept_share(price, d: date, cit: float):
    """Share of an extra zloty of price that the producer keeps after this tax and CIT (tax not CIT-deductible)."""
    return 1.0 - cit - marginal_on(price, d)


def local_hedge_ratio(price, d: date, cit: float):
    """Forward ratio on own output that removes the after-tax price sensitivity locally: (1 - cit - T') / (1 - cit).

    With a flat rate this is Frestad's (2010) factor (1 - t_CIT - t_SPT) / (1 - t_CIT); here it moves with the price.
    """
    return kept_share(price, d, cit) / (1.0 - cit)
