"""Is hedging copper worth it for KGHM, and in which market conditions?

For every monthly start t, KGHM hedges a share of its own output for months t..t+11 with one strategy, priced at t
from what was known before t. Two things are measured, both in per cent of the revenue at the start price:

- what the hedge did: realised after-tax cash flow with the hedge minus without it, on the prices that followed;
- what it protects: the change in the 5th percentile of 12-month after-tax cash flow, on bootstrap paths drawn
  from the research sample's joint monthly changes of copper and USD/PLN with the mean taken out, so the price
  drift of the past does not count as protection or cost.

Net benefit = realised gain + weight x change in the 5th percentile; with weight 1 a hedge is worth it when the
expected cash flow it costs is smaller than the improvement of the bad-year cash flow it buys. The price of
protection is that ratio: cost per zloty of better 5th percentile.

The tax works through the price level rather than through market moves: `tax_grid` simulates the same hedges from
a range of zloty prices under a given coefficient, because the history before 2018 never came near the tax cap.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import cashflow, simulate, strategies
from .config import (
    CIT,
    HORIZON_MONTHS,
    LEVEL_WINDOW,
    MEAN_BLOCK,
    OWN_OUTPUT_T,
    TAIL_Q,
    TREND_WINDOW,
    VOL_COND_WINDOW,
    VOL_PREMIUM_MAIN,
    VOL_WINDOW,
)

CONDITIONS = {
    "trend": ("price fell over 12 months", "price rose over 12 months"),
    "level": ("below its 36-month average", "above its 36-month average"),
    "volatility": ("calm: 12-month volatility below the research median", "turbulent: above it"),
}


def starts(first: str, last: str) -> list[pd.Period]:
    return list(pd.period_range(first, last, freq="M"))


def state(panel: pd.DataFrame, start: pd.Period) -> dict[str, float]:
    """Market state known before `start`, from the zloty price."""
    p = panel["copper_pln"].loc[: start - 1]
    r = np.log(p).diff().dropna()
    return {
        "trend": float(p.iloc[-1] / p.iloc[-1 - TREND_WINDOW] - 1),
        "level": float(p.iloc[-1] / p.iloc[-LEVEL_WINDOW:].mean() - 1),
        "volatility": float(r.iloc[-VOL_COND_WINDOW:].std(ddof=1) * math.sqrt(12)),
        "price_pln": float(p.iloc[-1]),
    }


def pricing_vol(panel: pd.DataFrame, start: pd.Period, vol_premium: float = VOL_PREMIUM_MAIN) -> float:
    r = np.log(panel["copper_usd"]).diff().loc[: start - 1].dropna().iloc[-VOL_WINDOW:]
    return float(r.std(ddof=1) * math.sqrt(12) * (1 + vol_premium))


def payoffs(name: str, F: float, sigma: float, cu: np.ndarray) -> np.ndarray:
    """Net payoff per hedged tonne (USD) for each path and month: one average-price tranche a month, premium paid."""
    cu = np.atleast_2d(cu)
    out = np.empty_like(cu, dtype=float)
    for m in range(cu.shape[1]):
        t1, T = m / 12.0, (m + 1) / 12.0
        legs = strategies.build(name, F, t1, T, sigma)
        out[:, m] = strategies.net_payoff(legs, cu[:, m], strategies.premium(legs, F, t1, T, sigma))
    return out


def _cash_flow(cu, fx, start, last_pln, hedge, share, tax_law):
    return cashflow.annual_cash_flow(cu, fx, start, last_pln, hedge_usd_per_t=hedge, hedged_share=share,
                                     tax_override=tax_law, cit=CIT)


def evaluate(panel: pd.DataFrame, pool: np.ndarray, start: pd.Period, rng: np.random.Generator, *, names, share: float,
             n_paths: int, tax_law: tuple[float, float] | None, weight: float) -> list[dict]:
    """Realised gain and simulated tail change of each strategy for one start, per cent of revenue at the start price.

    tax_law: (coefficient, low multiplier) of the extraction tax applied in every month, as if it had always been in
    force; None = the law in force on each date, with no tax before 18 April 2012.
    """
    last = start - 1
    cu0, fx0 = float(panel.loc[last, "copper_usd"]), float(panel.loc[last, "usdpln"])
    last_pln = cu0 * fx0
    revenue = OWN_OUTPUT_T * last_pln
    sigma = pricing_vol(panel, start)
    months = pd.period_range(start, periods=HORIZON_MONTHS, freq="M")
    cu_r = panel.loc[months, "copper_usd"].to_numpy()[None, :]
    fx_r = panel.loc[months, "usdpln"].to_numpy()[None, :]
    lv = simulate.paths(pool, np.array([cu0, fx0]), HORIZON_MONTHS, n_paths, MEAN_BLOCK, rng)
    cu_s, fx_s = lv[:, :, 0], lv[:, :, 1]
    base_r = _cash_flow(cu_r, fx_r, start, last_pln, None, 0.0, tax_law)[0]
    base_s = _cash_flow(cu_s, fx_s, start, last_pln, None, 0.0, tax_law)
    q_base = np.quantile(base_s, TAIL_Q)
    st = state(panel, start)
    out = []
    for name in names:
        h_r = payoffs(name, cu0, sigma, cu_r)
        h_s = payoffs(name, cu0, sigma, cu_s)
        gain = _cash_flow(cu_r, fx_r, start, last_pln, h_r, share, tax_law)[0] - base_r
        hedged_s = _cash_flow(cu_s, fx_s, start, last_pln, h_s, share, tax_law)
        d_tail = np.quantile(hedged_s, TAIL_Q) - q_base
        d_mean = hedged_s.mean() - base_s.mean()
        out.append({"start": str(start), "strategy": name, **st,
                    "price_change_12m": float(cu_r[0, -1] * fx_r[0, -1] / last_pln - 1),
                    "gain_pct": 100 * gain / revenue, "tail_pct": 100 * d_tail / revenue,
                    "sim_mean_pct": 100 * d_mean / revenue,
                    "net_pct": 100 * (gain + weight * d_tail) / revenue})
    return out


def split(df: pd.DataFrame, cuts: dict[str, float]) -> pd.DataFrame:
    """Add a 0/1 column per condition: 1 = the second label of CONDITIONS (rising, above, turbulent, more tax)."""
    df = df.copy()
    for c in CONDITIONS:
        df[c + "_hi"] = (df[c] > cuts[c]).astype(int)
    return df


def block_interval(x: np.ndarray, rng: np.random.Generator, block: int = HORIZON_MONTHS, n_boot: int = 2000,
                   level: float = 0.90) -> tuple[float, float]:
    """Moving-block bootstrap interval for the mean of overlapping 12-month outcomes."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return (float("nan"), float("nan"))
    b = min(block, n)
    k = math.ceil(n / b)
    means = np.empty(n_boot)
    for i in range(n_boot):
        idx = (rng.integers(0, n - b + 1, size=k)[:, None] + np.arange(b)[None, :]).ravel()[:n]
        means[i] = x[idx].mean()
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def summarise(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Average outcome per strategy, overall and on each side of each condition."""
    rows = []
    groups = [("all", "all", df)]
    for c, labels in CONDITIONS.items():
        for v, lab in enumerate(labels):
            groups.append((c, lab, df[df[c + "_hi"] == v]))
    for cond, label, g in groups:
        for name, s in g.groupby("strategy"):
            s = s.sort_values("start")
            fell = s[s["price_change_12m"] <= s["price_change_12m"].quantile(0.25)] if len(s) >= 4 else s.iloc[0:0]
            lo, hi = block_interval(s["net_pct"].to_numpy(), rng)
            rows.append({"condition": cond, "side": label, "strategy": name, "starts": len(s),
                         "gain_pct": s["gain_pct"].mean(), "paid_share": (s["gain_pct"] > 0).mean(),
                         "gain_when_price_fell_most_pct": fell["gain_pct"].mean() if len(fell) else np.nan,
                         "tail_pct": s["tail_pct"].mean(), "net_pct": s["net_pct"].mean(),
                         "price_of_protection": -s["gain_pct"].mean() / s["tail_pct"].mean()
                         if s["tail_pct"].mean() > 0 else np.nan,
                         "net_lo90": lo, "net_hi90": hi, "worth_it": bool(s["net_pct"].mean() > 0)})
    return pd.DataFrame(rows)



def patterns(summary: pd.DataFrame) -> pd.DataFrame:
    """Per strategy and condition: realised gain and net benefit on the second side minus the first."""
    rows = []
    s = summary[summary["condition"] != "all"]
    for (name, cond), g in s.groupby(["strategy", "condition"]):
        lo, hi = CONDITIONS[cond]
        a, b = g[g["side"] == lo].iloc[0], g[g["side"] == hi].iloc[0]
        rows.append({"strategy": name, "condition": cond, "comparison": f"{hi} minus {lo}",
                     "gain_gap_pp": b["gain_pct"] - a["gain_pct"], "net_gap_pp": b["net_pct"] - a["net_pct"]})
    return pd.DataFrame(rows)


def tax_grid(pool: np.ndarray, fx0: float, sigma: float, rng: np.random.Generator, *, prices, names, share: float,
             n_paths: int, tax_law: tuple[float, float], start: pd.Period, shares=tuple(i / 20 for i in range(21))):
    """Simulated effect of each hedge started at zloty price p under `tax_law`, per cent of revenue; for the forward
    also the share of output that lifts the 5th percentile most."""
    rows = []
    lv = simulate.paths(pool, np.array([1.0, fx0]), HORIZON_MONTHS, n_paths, MEAN_BLOCK, rng)  # same paths at every price
    for p in prices:
        cu0 = p / fx0
        cu_s, fx_s = lv[:, :, 0] * cu0, lv[:, :, 1]
        base = _cash_flow(cu_s, fx_s, start, p, None, 0.0, tax_law)
        rev = OWN_OUTPUT_T * p
        for name in names:
            h = payoffs(name, cu0, sigma, cu_s)
            hedged = _cash_flow(cu_s, fx_s, start, p, h, share, tax_law)
            row = {"price_pln": p, "strategy": name,
                   "tail_pct": 100 * (np.quantile(hedged, TAIL_Q) - np.quantile(base, TAIL_Q)) / rev,
                   "mean_pct": 100 * (hedged.mean() - base.mean()) / rev,
                   "sd_change": float(hedged.std() / base.std() - 1)}
            if name == "S1":
                q = [np.quantile(_cash_flow(cu_s, fx_s, start, p, h, sh, tax_law), TAIL_Q) for sh in shares]
                row["best_forward_share"] = float(shares[int(np.argmax(q))])
            rows.append(row)
    return pd.DataFrame(rows)
