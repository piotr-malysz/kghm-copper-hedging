"""Checks of the model and the positions file against figures KGHM publishes.

1. Copper extraction tax: the statutory rate on the previous month's average price, times own copper in concentrate,
   against the copper part of the tax in KGHM's statements.
2. Settled hedges: the volume of copper hedges that settled in a year, rebuilt from the quarterly snapshots of open
   positions, against KGHM's own statement of the share of copper sales hedged ("approx. N%").

KGHM reports the effect of hedges on revenue as one figure for copper, silver and the dollar together, so the
copper hedge result itself cannot be checked against a published number.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from . import tax

TOLERANCE = 0.10


def monthly_output(reported: pd.DataFrame, year: int) -> pd.Series | None:
    """Own copper in concentrate (t) by month: each quarter's figure over its three months, else the year's over twelve."""
    r = reported[(reported["item"] == "cu_in_concentrate") & (reported["year"] == year)]
    months = pd.period_range(f"{year}-01", f"{year}-12", freq="M")
    q = r[r["period"].str.startswith("Q")]
    if len(q) == 4:
        per_q = {int(p[1]): v * 1000 / 3 for p, v in zip(q["period"], q["value"])}
        return pd.Series([per_q[(m.month - 1) // 3 + 1] for m in months], index=months)
    a = r[r["period"] == "year"]
    if len(a) == 1:
        return pd.Series(a["value"].iloc[0] * 1000 / 12, index=months)
    return None


def copper_tax_check(panel: pd.DataFrame, reported: pd.DataFrame) -> pd.DataFrame:
    """Model copper tax per year against the reported figure, for years with both the tax and own output."""
    out = []
    price = panel["copper_pln"].copy()
    price.index = pd.PeriodIndex(price.index, freq="M")
    for _, row in reported[reported["item"] == "copper_tax"].iterrows():
        y = int(row["year"])
        q = monthly_output(reported, y)
        if q is None:
            continue
        total = 0.0
        for m, tonnes in q.items():
            coef, low = tax.coefficient(date(m.year, m.month, 1))
            total += tax.rate(price[m - 1], coef, low) * tonnes
        model = total / 1e6
        out.append({"year": y, "reported_pln_mn": row["value"], "model_pln_mn": round(model, 1),
                    "error": round(model / row["value"] - 1, 4), "output_kt": round(q.sum() / 1000, 1),
                    "within_10pct": abs(model / row["value"] - 1) <= TOLERANCE})
    return pd.DataFrame(out)


def structures(pos: pd.DataFrame) -> pd.DataFrame:
    """One row per hedge structure (legs share volume and period); bought calls and empty reports left out."""
    s = pos[(pos["structure"] != "none") & (pos["structure"] != "call")]
    return s.groupby("structure_id", as_index=False).first()


def settled_by_month(pos: pd.DataFrame) -> pd.Series:
    """Tonnes hedged for each month, read from the last report dated before the month starts."""
    st = structures(pos)
    st = st.assign(n=((st["settle_to"].dt.year - st["settle_from"].dt.year) * 12
                      + st["settle_to"].dt.month - st["settle_from"].dt.month + 1))
    reports = sorted(pos["as_of"].unique())
    first = pd.Period(pd.Timestamp(reports[0]), freq="M") + 1
    last = pd.Period(st["settle_to"].max(), freq="M")
    out = {}
    for m in pd.period_range(first, last, freq="M"):
        start = m.to_timestamp()
        prior = [r for r in reports if r < start]
        if not prior:
            continue
        snap = st[st["as_of"] == prior[-1]]
        live = snap[(snap["settle_from"] <= start) & (snap["settle_to"] >= start)]
        out[m] = float((live["volume"] / live["n"]).sum())
    return pd.Series(out).sort_index()


def settled_share_check(pos: pd.DataFrame, reported: pd.DataFrame) -> pd.DataFrame:
    """Settled hedge volume per year from the snapshots against KGHM's 'approx. N% of copper sales'."""
    by_m = settled_by_month(pos)
    sales = reported[reported["item"] == "copper_sales"].set_index("year")["value"]
    share = reported[reported["item"] == "settled_hedge_share"].set_index("year")["value"]
    out = []
    for y in sorted(set(sales.index) & set(share.index)):
        months = by_m[[m for m in by_m.index if m.year == y]]
        if len(months) < 12:
            continue
        model = months.sum()
        implied = share[y] / 100 * sales[y]
        band = 0.005 * sales[y]  # the reported share is rounded to whole percent
        out.append({"year": int(y), "reported_share_pct": share[y], "copper_sales_t": int(sales[y]),
                    "implied_t": round(implied), "positions_t": round(model), "model_share_pct": round(100 * model / sales[y], 1),
                    "error": round(model / implied - 1, 4) if implied else np.nan,
                    "within_rounding_or_10pct": abs(model - implied) <= max(band, TOLERANCE * implied)})
    return pd.DataFrame(out)
