"""What KGHM's own copper hedges did: settled payoffs from the positions file at realised monthly prices.

For each settlement month the book is the one in the last report dated before the month (quarter-end snapshots miss
hedges opened and settled within one quarter). Payoffs use the monthly average copper price, as KGHM's average-price
options do; premiums are charged on the tonnes settled; zloty at the month's average NBP rate.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import worth


def _leg_payoff(leg: str, side: str, strike: float, avg: float) -> float:
    sign = 1.0 if side == "bought" else -1.0
    if leg == "put":
        return sign * max(strike - avg, 0.0)
    if leg == "call":
        return sign * max(avg - strike, 0.0)
    if leg == "forward":
        return sign * (avg - strike)  # a sold forward pays strike - avg
    return 0.0  # 'option' with no disclosed strike


def settled(pos: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    """One row per structure and settlement month: tonnes, payoff and premium (USD/t), zloty result."""
    p = pos[pos["structure"] != "none"].copy()
    p["n"] = ((p["settle_to"].dt.year - p["settle_from"].dt.year) * 12
              + p["settle_to"].dt.month - p["settle_from"].dt.month + 1)
    reports = sorted(pos["as_of"].unique())
    first = pd.Period(pd.Timestamp(reports[0]), freq="M") + 1
    last = min(pd.Period(p["settle_to"].max(), freq="M"), panel.index[-1])
    rows = []
    for m in pd.period_range(first, last, freq="M"):
        start = m.to_timestamp()
        prior = [r for r in reports if r < start]
        if not prior:
            continue
        snap = p[(p["as_of"] == prior[-1]) & (p["settle_from"] <= start) & (p["settle_to"] >= start)]
        if snap.empty:
            continue
        avg, fx = float(panel.loc[m, "copper_usd"]), float(panel.loc[m, "usdpln"])
        for sid, legs in snap.groupby("structure_id"):
            tonnes = float(legs["volume"].iloc[0] / legs["n"].iloc[0])
            pay = sum(_leg_payoff(r.leg, r.side, r.strike, avg) for r in legs.itertuples() if not np.isnan(r.strike))
            prem = float(legs["premium"].fillna(0).sum())
            rows.append({"month": m, "structure_id": sid, "structure": legs["structure"].iloc[0], "tonnes": tonnes,
                         "avg_usd": avg, "usdpln": fx, "payoff_usd_t": pay, "premium_usd_t": prem,
                         "net_pln": tonnes * (pay + prem) * fx,
                         "is_hedge": legs["structure"].iloc[0] != "call"})
    return pd.DataFrame(rows)


def by_year(s: pd.DataFrame, panel: pd.DataFrame, output_t: float) -> pd.DataFrame:
    """Settled tonnes, share of own output, option payoff, premium and net result per calendar year (PLN million)."""
    s = s.assign(year=s["month"].map(lambda m: m.year))
    pln = panel["copper_pln"]
    out = []
    for y, g in s.groupby("year"):
        months = [m for m in pln.index if m.year == y]
        prev = [m for m in pln.index if m.year == y - 1]
        h = g[g["is_hedge"]]
        out.append({"year": int(y), "hedged_t": round(h.groupby("month")["tonnes"].sum().sum()),
                    "share_of_output": round(h["tonnes"].sum() / output_t, 3),
                    "payoff_pln_mn": round((g["tonnes"] * g["payoff_usd_t"] * g["usdpln"]).sum() / 1e6, 1),
                    "premium_pln_mn": round((g["tonnes"] * g["premium_usd_t"] * g["usdpln"]).sum() / 1e6, 1),
                    "net_pln_mn": round(g["net_pln"].sum() / 1e6, 1),
                    "zloty_price_change": round(float(pln[months].mean() / pln[prev].mean() - 1), 3) if prev else np.nan})
    return pd.DataFrame(out)


def by_entry_condition(pos: pd.DataFrame, s: pd.DataFrame, panel: pd.DataFrame, cuts: dict[str, float]) -> pd.DataFrame:
    """KGHM's result per tonne by the market state when each hedge first appeared in a report.

    A hedge is identified by structure and strikes; its entry is the first report listing it for that month.
    """
    p = pos[(pos["structure"] != "none")].copy()
    key_cols = ["structure", "leg", "side", "strike"]
    sig = (p.sort_values(key_cols).groupby("structure_id")
           .apply(lambda g: "|".join(f"{a}:{b}:{c}:{d}" for a, b, c, d in g[key_cols].itertuples(index=False)),
                  include_groups=False).rename("sig"))
    p = p.drop_duplicates("structure_id").join(sig, on="structure_id")
    s = s.join(p.set_index("structure_id")[["sig"]], on="structure_id")
    entries = {}
    for r in p.sort_values("as_of").itertuples():
        for m in pd.period_range(pd.Period(r.settle_from, "M"), pd.Period(r.settle_to, "M"), freq="M"):
            entries.setdefault((r.sig, m), pd.Period(r.as_of, "M") + 1)
    s = s.assign(entry=[entries.get((a, b)) for a, b in zip(s["sig"], s["month"])])
    s = s[s["is_hedge"] & s["entry"].notna()]
    states = {e: worth.state(panel, e) for e in s["entry"].unique()}
    for c in worth.CONDITIONS:
        s[c + "_hi"] = [int(states[e][c] > cuts[c]) for e in s["entry"]]
    s["net_usd_t"] = s["payoff_usd_t"] + s["premium_usd_t"]
    s["entry_price_usd"] = [float(panel.loc[e - 1, "copper_usd"]) for e in s["entry"]]
    rows = []
    for c, labels in worth.CONDITIONS.items():
        for v, lab in enumerate(labels):
            g = s[s[c + "_hi"] == v]
            w = g["tonnes"]
            rows.append({"condition": c, "side": lab, "tonnes": round(w.sum()),
                         "net_usd_t": round(float(np.average(g["net_usd_t"], weights=w)), 1) if len(g) else np.nan,
                         "net_pct_of_entry_price": round(float(np.average(100 * g["net_usd_t"] / g["entry_price_usd"],
                                                                         weights=w)), 2) if len(g) else np.nan})
    return pd.DataFrame(rows)
