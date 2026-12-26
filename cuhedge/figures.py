"""Figure 1: the share of a price rise that KGHM keeps after the extraction tax and CIT, against the zloty price.

Its data are written beside it as CSV (computed from the tax formula; the marked price is the latest monthly
average of LME copper times the NBP rate)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import tax  # noqa: E402
from .config import CIT, TAX_LAW_NEXT  # noqa: E402

INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
# One hue, light to dark, because the three coefficients are ordered.
SHADES = {0.85: "#9cc4f2", 0.74: "#257de0", 0.68: "#0b4a99"}
LABELS = {0.85: "0.85 (Jul 2019-2025, from 2029)", 0.74: "0.74 (2026)", 0.68: "0.68 (2027-2028)"}
AFTER_2025 = {**LABELS, 0.85: "0.85 (from 2029)"}


def kept_curve(prices: np.ndarray, coef: float, cit: float = CIT) -> np.ndarray:
    return 1.0 - cit - tax.marginal(prices, coef, 0.374)


def figure1(out: Path, latest: tuple[str, float] | None = None, cit: float = CIT) -> pd.DataFrame:
    prices = np.arange(15_500, 70_001, 250, dtype=float)
    df = pd.DataFrame({"price_pln_t": prices})
    fig, ax = plt.subplots(figsize=(8.2, 4.6), constrained_layout=True)
    ax.grid(axis="y", color=GRID, linewidth=1.0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    for coef, color in SHADES.items():
        y = kept_curve(prices, coef, cit)
        df[f"kept_coef_{coef}"] = y
        cap = tax.cap_price(coef)
        below = prices < cap  # draw the two pieces apart: the rate jumps at the cap
        ax.plot(prices[below] / 1000, y[below], color=color, lw=2, solid_joinstyle="round", label=LABELS[coef])
        ax.plot(prices[~below] / 1000, y[~below], color=color, lw=2)
    ax.axhline(1 - cit, color=INK2, lw=1, ls=(0, (2, 2)))
    ax.text(15.8, 1 - cit + 0.012, f"above the cap only CIT applies: {1 - cit:.2f}", fontsize=8.5, color=INK2)
    if latest:
        label, p = latest
        k = float(kept_curve(np.array([p]), tax.coefficient(date(2026, 6, 1))[0], cit)[0])
        ax.axvline(p / 1000, color=INK2, lw=1)
        ax.scatter([p / 1000], [k], s=44, color=SHADES[0.74], edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(p / 1000 + 0.6, k - 0.03, f"{label}: PLN {p:,.0f}/t, kept {k:.2f}", fontsize=8.5, color=INK,
                va="top")
    leg = ax.legend(title="tax coefficient", loc="lower left", frameon=False, fontsize=8.5, title_fontsize=8.5)
    for t in leg.get_texts():
        t.set_color(INK)
    ax.set_xlim(15, 70)
    ax.set_ylim(0, 0.9)
    ax.set_xlabel("average copper price, thousand PLN per tonne", fontsize=9, color=INK2)
    ax.set_ylabel("share of a price rise kept\nafter extraction tax and CIT", fontsize=9, color=INK2)
    fig.suptitle("Below the cap the extraction tax takes most of a price rise", x=0.01, ha="left", fontsize=12,
                 color=INK)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return df


NAMES = {"S1": "forward", "S2": "put 90%", "S3": "zero-cost collar", "S4": "seagull (KGHM's)", "S5": "put spread 75/90"}
SIDE_COLORS = ("#257de0", "#f47230")  # categorical slots 1 and 2
SERIES = {"S1": "#257de0", "S2": "#f47230", "S4": "#00b894"}  # slots 1-3


def _style(ax):
    ax.grid(axis="x", color=GRID, linewidth=1.0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8.5, length=0)


def figure2(summary: pd.DataFrame, out: Path, period: str = "2005-2017") -> pd.DataFrame:
    """Realised gain of a 50% hedge on each side of each market condition (dumbbells)."""
    from .worth import CONDITIONS
    short = {"trend": ("after a 12-month fall", "after a 12-month rise"),
             "level": ("price below its 3-year average", "price above it"),
             "volatility": ("calm market", "turbulent market")}
    titles = {"trend": "Trend", "level": "Level", "volatility": "Volatility"}
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9), sharey=True, constrained_layout=True)
    names = list(NAMES)
    rows = []
    for ax, cond in zip(axes, CONDITIONS):
        _style(ax)
        lo_lab, hi_lab = CONDITIONS[cond]
        for i, name in enumerate(names):
            g = summary[(summary["condition"] == cond) & (summary["strategy"] == name)].set_index("side")
            a, b = g.loc[lo_lab, "gain_pct"], g.loc[hi_lab, "gain_pct"]
            ax.plot([a, b], [i, i], color=GRID, lw=2, zorder=1)
            ax.scatter([a], [i], s=46, color=SIDE_COLORS[0], edgecolor="white", linewidth=1.5, zorder=3,
                       label=short[cond][0] if i == 0 else None)
            ax.scatter([b], [i], s=46, color=SIDE_COLORS[1], edgecolor="white", linewidth=1.5, zorder=3,
                       label=short[cond][1] if i == 0 else None)
            rows.append({"condition": cond, "strategy": name, "side": short[cond][0], "gain_pct": a})
            rows.append({"condition": cond, "strategy": name, "side": short[cond][1], "gain_pct": b})
        ax.axvline(0, color=INK2, lw=1)
        ax.set_title(titles[cond], fontsize=9.5, color=INK, loc="left")
        ax.set_xlabel("realised gain, % of revenue", fontsize=8.5, color=INK2)
        leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.07), ncol=1, frameon=False, fontsize=8,
                        handletextpad=0.3)
        for t in leg.get_texts():
            t.set_color(INK)
    axes[0].set_yticks(range(len(names)), [NAMES[n] for n in names])
    axes[0].invert_yaxis()
    fig.suptitle(f"Hedging half of next year's own output, starts {period}: what the hedge added to after-tax cash flow",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    df = pd.DataFrame(rows)
    df.to_csv(out.parent / "data" / (out.stem + ".csv"), index=False)
    return df


def figure3(grid: pd.DataFrame, out: Path, cit: float = CIT) -> pd.DataFrame:
    """Left: simulated protection of a 50% hedge against the zloty price, under the coefficient that a hedge of the next
    12 months meets. Right: the forward share that protects best, under each coefficient."""
    coef, low = TAX_LAW_NEXT
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    cap = tax.cap_price(coef) / 1000
    for ax in (a1, a2):
        _style(ax)
        ax.grid(axis="y", color=GRID, linewidth=1.0)
        ax.set_xlabel("zloty copper price at the start, thousand PLN/t", fontsize=8.5, color=INK2)
    now = grid[grid["coefficient"] == coef]
    for name, color in SERIES.items():
        g = now[now["strategy"] == name]
        a1.plot(g["price_pln"] / 1000, g["tail_pct"], color=color, lw=2, marker="o", ms=4.5, label=NAMES[name])
    a1.set_ylim(bottom=0)
    a1.axvline(cap, color=INK2, lw=1, ls=(0, (2, 2)))
    a1.text(cap + 0.5, a1.get_ylim()[1] * 0.97, f"tax cap at {coef}", fontsize=8, color=INK2, va="top")
    a1.set_ylabel("rise of the 5th percentile of 12-month\nafter-tax cash flow, % of revenue", fontsize=8.5, color=INK2)
    a1.set_title(f"Half of output hedged, tax coefficient {LABELS[coef]}", fontsize=9.5, color=INK, loc="left")
    prices = np.linspace(grid["price_pln"].min(), grid["price_pln"].max(), 400)
    local = np.clip((1 - cit - tax.marginal(prices, coef, low)) / (1 - cit), 0, None)
    a2.plot(prices / 1000, local, color=INK2, lw=1.5, ls=(0, (4, 2)),
            label=f"share that leaves after-tax cash flow flat, {coef}")
    for k in sorted(grid["coefficient"].unique(), reverse=True):
        g = grid[(grid["coefficient"] == k) & (grid["strategy"] == "S1")]
        a2.plot(g["price_pln"] / 1000, g["best_forward_share"], color=SHADES[k], lw=2, marker="o", ms=4.5,
                label=f"share that lifts the 5th percentile most, {AFTER_2025[k]}")
    a2.set_ylim(0, 1.5)
    a2.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    a2.set_ylabel("forward, share of own output", fontsize=8.5, color=INK2)
    a2.set_title("How much of output to sell forward", fontsize=9.5, color=INK, loc="left")
    for ax, where in ((a1, "lower left"), (a2, "upper left")):
        leg = ax.legend(loc=where, frameon=False, fontsize=8)
        for t in leg.get_texts():
            t.set_color(INK)
    fig.suptitle("A forward protects least near the tax cap, with the coefficient of 2027-2028 between PLN 45,000 and "
                 "55,000/t", fontsize=10, color=INK, x=0.01, ha="left")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    df = grid.copy()
    df.to_csv(out.parent / "data" / (out.stem + ".csv"), index=False)
    return df
