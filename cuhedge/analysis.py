"""Tests H1-H3 on a sample; H4 and the effective hedge ratio need inputs/kghm_positions.csv.

H1  the zloty copper price varies less than the dollar price (variance ratio below 1).
H2  the extraction tax lowers the forward hedge ratio that maximises the 5th percentile of annual cash flow by at
    least 10 percentage points.
H3  between PLN 40,000/t and the tax cap, a put spread (S5) reaches a higher 5th percentile than a zero-cost
    collar (S3) at the same expected cost.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import cashflow, simulate, strategies, tax
from .config import (
    BIELAK_REGIME,
    H2_MIN_GAP_PP,
    H3_PRICE_BAND,
    HEDGE_GRID,
    HORIZON_MONTHS,
    MEAN_BLOCK,
    N_PATHS,
    OWN_OUTPUT_T,
    VOL_PREMIUM_MAIN,
    VOL_WINDOW,
)


def log_changes(panel: pd.DataFrame, sample: tuple[str, str]) -> pd.DataFrame:
    lv = np.log(panel[["copper_usd", "usdpln"]])
    d = lv.diff().dropna()
    return d.loc[pd.Period(sample[0], "M"):pd.Period(sample[1], "M")]


# ---------------------------------------------------------------- H1
def variance_ratio(d: pd.DataFrame) -> float:
    pln = d["copper_usd"] + d["usdpln"]
    return float(pln.var() / d["copper_usd"].var())


def h1(panel: pd.DataFrame, sample: tuple[str, str], n_boot: int, rng: np.random.Generator) -> dict:
    d = log_changes(panel, sample)
    arr = d.to_numpy()
    ratio = variance_ratio(d)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        s = arr[simulate.sb_indices(len(arr), len(arr), MEAN_BLOCK, rng)]
        boot[b] = np.var(s[:, 0] + s[:, 1], ddof=1) / np.var(s[:, 0], ddof=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    reg = d.loc[pd.Period(BIELAK_REGIME[0], "M"):pd.Period(BIELAK_REGIME[1], "M")]
    rest = d.drop(reg.index)
    return {"months": len(d), "corr": float(d.corr().iloc[0, 1]), "ratio": ratio, "ci_low": float(lo),
            "ci_high": float(hi), "p_one_sided": float((1 + np.sum(boot >= 1.0)) / (n_boot + 1)),
            "ratio_crisis_regime": variance_ratio(reg) if len(reg) > 24 else float("nan"),
            "ratio_other_months": variance_ratio(rest) if len(rest) > 24 else float("nan"),
            "supported": bool(hi < 1.0)}


# ---------------------------------------------------------------- shared simulation for H2 and H3
@dataclass
class StartSim:
    start: pd.Period  # first simulated month
    last_price_pln: float
    cu: np.ndarray  # paths x months, USD/t
    fx: np.ndarray
    sigma: float  # annualised volatility used for pricing, with the premium
    F: float  # forward for every tranche: last observed monthly average (zero basis)


def realised_vol(panel: pd.DataFrame, end: pd.Period, window: int = VOL_WINDOW) -> float:
    r = np.log(panel["copper_usd"]).diff().loc[:end].dropna().iloc[-window:]
    return float(r.std(ddof=1) * math.sqrt(12))


def simulate_start(panel: pd.DataFrame, pool: np.ndarray, start: pd.Period, rng: np.random.Generator,
                   n_paths: int = N_PATHS, vol_premium: float = VOL_PREMIUM_MAIN) -> StartSim:
    last = start - 1
    cu0, fx0 = panel.loc[last, "copper_usd"], panel.loc[last, "usdpln"]
    lv = simulate.paths(pool, np.array([cu0, fx0]), HORIZON_MONTHS, n_paths, MEAN_BLOCK, rng)
    return StartSim(start, float(cu0 * fx0), lv[:, :, 0], lv[:, :, 1],
                    realised_vol(panel, last) * (1 + vol_premium), float(cu0))


def tranche_payoffs(sim: StartSim, name: str, **kw) -> np.ndarray:
    """Net payoff per hedged tonne (USD) for each path and month, one average-price tranche per month."""
    out = np.empty_like(sim.cu)
    for m in range(sim.cu.shape[1]):
        t1, T = m / 12.0, (m + 1) / 12.0
        legs = strategies.build(name, sim.F, t1, T, sim.sigma, **kw)
        prem = strategies.premium(legs, sim.F, t1, T, sim.sigma)
        out[:, m] = strategies.net_payoff(legs, sim.cu[:, m], prem)
    return out


def hedge_term(sim: StartSim, payoff: np.ndarray, cit: float) -> np.ndarray:
    """Annual cash flow added per unit of hedged share: (1 - cit) * q * sum_m payoff_m * fx_m."""
    return (1 - cit) * (OWN_OUTPUT_T / 12.0) * np.sum(payoff * sim.fx, axis=1)


def best_ratio(base: np.ndarray, term: np.ndarray, grid=HEDGE_GRID, q: float = 0.05) -> tuple[float, float]:
    vals = [np.quantile(base + h * term, q) for h in grid]
    i = int(np.argmax(vals))
    return float(grid[i]), float(vals[i])


def newey_west_se(x: np.ndarray, lags: int) -> float:
    x = np.asarray(x, dtype=float) - np.mean(x)
    n = len(x)
    s = np.dot(x, x) / n
    for L in range(1, min(lags, n - 1) + 1):
        w = 1 - L / (lags + 1)
        s += 2 * w * np.dot(x[L:], x[:-L]) / n
    return math.sqrt(max(s, 0.0) / n)


def quarterly_starts(sample: tuple[str, str], panel: pd.DataFrame) -> list[pd.Period]:
    first = max(pd.Period(sample[0], "M"), pd.Period("2012-07", "M"))  # tax in force for the whole first year
    last = min(pd.Period(sample[1], "M"), panel.index.max() + 1)
    return [p for p in pd.period_range(first, last, freq="M") if p.month in (1, 4, 7, 10) and p - 1 in panel.index]


# ---------------------------------------------------------------- H2
def h2(panel: pd.DataFrame, pool: np.ndarray, starts: list[pd.Period], rng: np.random.Generator,
       cit: float, n_paths: int = N_PATHS) -> tuple[pd.DataFrame, dict]:
    rows = []
    for s in starts:
        sim = simulate_start(panel, pool, s, rng, n_paths)
        term = hedge_term(sim, tranche_payoffs(sim, "S1"), cit)
        common = dict(hedged_share=0.0, cit=cit)
        base_tax = cashflow.annual_cash_flow(sim.cu, sim.fx, s, sim.last_price_pln, **common)
        base_none = cashflow.annual_cash_flow(sim.cu, sim.fx, s, sim.last_price_pln, with_tax=False, **common)
        h_tax, _ = best_ratio(base_tax, term)
        h_none, _ = best_ratio(base_none, term)
        local = float(tax.local_hedge_ratio(sim.last_price_pln, s.to_timestamp().date(), cit))
        rows.append({"start": str(s), "price_pln": sim.last_price_pln, "h_tax": h_tax, "h_no_tax": h_none,
                     "gap_pp": 100 * (h_none - h_tax), "local_ratio": local})
    df = pd.DataFrame(rows)
    gap = df["gap_pp"].to_numpy()
    se = newey_west_se(gap, lags=4)
    mean = float(gap.mean())
    p = float(1 - norm.cdf((mean - H2_MIN_GAP_PP) / se)) if se > 0 else float(mean <= H2_MIN_GAP_PP)
    return df, {"starts": len(df), "mean_gap_pp": mean, "se": se, "ci_low": mean - 1.96 * se,
                "ci_high": mean + 1.96 * se, "p_one_sided": p, "supported": bool(mean - 1.96 * se >= H2_MIN_GAP_PP)}


# ---------------------------------------------------------------- H3
def frontier_gap(base: np.ndarray, term_collar: np.ndarray, term_spread: np.ndarray, base_unhedged: np.ndarray,
                 collar_ratios=(0.1, 0.2, 0.3, 0.4, 0.5)) -> float:
    """Mean over collar ratios of [best put-spread 5th percentile at no higher expected cost - collar's]."""
    grid = np.array(HEDGE_GRID)
    spread_cost = np.array([np.mean(base_unhedged - (base + h * term_spread)) for h in grid])
    spread_q = np.array([np.quantile(base + h * term_spread, 0.05) for h in grid])
    gaps = []
    for hc in collar_ratios:
        cf_c = base + hc * term_collar
        cost_c = np.mean(base_unhedged - cf_c)
        ok = spread_cost <= cost_c + 1e-9
        best = spread_q[ok].max() if ok.any() else np.quantile(base, 0.05)
        gaps.append(best - np.quantile(cf_c, 0.05))
    return float(np.mean(gaps))


def h3(panel: pd.DataFrame, pool: np.ndarray, starts: list[pd.Period], rng: np.random.Generator,
       cit: float, n_paths: int = N_PATHS) -> tuple[pd.DataFrame, dict]:
    rows = []
    for s in starts:
        d = s.to_timestamp().date()
        price = float(panel.loc[s - 1, "copper_usd"] * panel.loc[s - 1, "usdpln"])
        coef, _ = tax.coefficient(d)
        hi = H3_PRICE_BAND[1] or tax.cap_price(coef)
        if not (H3_PRICE_BAND[0] <= price <= hi):
            continue
        sim = simulate_start(panel, pool, s, rng, n_paths)
        base = cashflow.annual_cash_flow(sim.cu, sim.fx, s, sim.last_price_pln, cit=cit)
        tc = hedge_term(sim, tranche_payoffs(sim, "S3"), cit)
        ts = hedge_term(sim, tranche_payoffs(sim, "S5"), cit)
        rows.append({"start": str(s), "price_pln": price,
                     "gap_mln_pln": frontier_gap(base, tc, ts, base) / 1e6})
    df = pd.DataFrame(rows, columns=["start", "price_pln", "gap_mln_pln"])
    if len(df) < 3:
        return df, {"starts": len(df), "testable": False}
    g = df["gap_mln_pln"].to_numpy()
    se = newey_west_se(g, lags=4)
    mean = float(g.mean())
    p = float(1 - norm.cdf(mean / se)) if se > 0 else float(mean <= 0)
    return df, {"starts": len(df), "testable": True, "mean_gap_mln_pln": mean, "se": se,
                "ci_low": mean - 1.96 * se, "ci_high": mean + 1.96 * se, "p_one_sided": p,
                "supported": bool(mean - 1.96 * se > 0)}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(((p, k) for k, p in pvals.items() if p == p), key=lambda t: t[0])
    m, out, running = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out
