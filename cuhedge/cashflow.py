"""After-tax cash flow from own output, in zloty, on simulated monthly paths.

CF_m = (1 - cit) * [Q (p_m - c) + H_m] - Q * T(p_{m-1}),   p = copper USD price x USD/PLN.

The hedge payoff H enters only the corporate income tax base; the extraction tax T is charged on the previous
month's market price, whatever the hedge paid.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from . import tax
from .config import CIT, OWN_OUTPUT_T, UNIT_COST_PLN_T


def month_dates(start: pd.Period, horizon: int) -> list[date]:
    return [(start + i).to_timestamp().date() for i in range(horizon)]


def annual_cash_flow(cu_usd: np.ndarray, fx: np.ndarray, start: pd.Period, last_price_pln: float, *,
                     hedge_usd_per_t: np.ndarray | None = None, hedged_share: float = 0.0, cit: float = CIT,
                     output_t: float = OWN_OUTPUT_T, unit_cost: float = UNIT_COST_PLN_T, with_tax: bool = True,
                     tax_override: tuple[float, float] | None = None) -> np.ndarray:
    """Sum over the horizon of monthly after-tax cash flow, one value per path (PLN).

    cu_usd, fx: arrays (paths x months) of monthly averages. hedge_usd_per_t: payoff per hedged tonne in USD for
    each path and month (net of premium); hedged_share: share of monthly own output hedged.
    tax_override: (coefficient, low-formula multiplier) applied in every month instead of the law in force, e.g. today's
    law as if it had always applied.
    """
    n, h = cu_usd.shape
    q = output_t / 12.0
    p = cu_usd * fx
    prev = np.column_stack([np.full(n, last_price_pln), p[:, :-1]])
    cf = (1 - cit) * q * (p - unit_cost)
    if hedge_usd_per_t is not None and hedged_share:
        cf = cf + (1 - cit) * hedged_share * q * hedge_usd_per_t * fx
    if with_tax:
        for m, d in enumerate(month_dates(start, h)):
            c, lo = tax_override if tax_override is not None else tax.coefficient(d)
            cf[:, m] -= q * tax.rate(prev[:, m], c, lo)
    return cf.sum(axis=1)


def effective_hedge_ratio(delta_t: float, output_t_month: float, price_pln: float, d: date, cit: float = CIT) -> float:
    """Share of the after-tax price sensitivity of one month's own output that a hedge book with delta `delta_t`
    (tonnes of copper, negative for a short book) removes. 1 = no sensitivity left; above 1 = net short after tax."""
    kept = output_t_month * tax.kept_share(price_pln, d, cit)
    if kept <= 0:
        return float("inf")
    return -(1 - cit) * delta_t / kept
