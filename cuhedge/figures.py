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
from .config import CIT  # noqa: E402

INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
# One hue, light to dark, because the three coefficients are ordered.
SHADES = {0.85: "#9cc4f2", 0.74: "#257de0", 0.68: "#0b4a99"}
LABELS = {0.85: "0.85 (Jul 2019-2025)", 0.74: "0.74 (2026)", 0.68: "0.68 (2027-2028)"}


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
