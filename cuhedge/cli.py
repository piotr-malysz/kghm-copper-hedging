"""Command line: cuhedge data | tax-table | figures | validate | run --sample research|holdout [--force] [--reason TEXT]."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import book as kbook
from . import data, figures, guard, tax, worth
from .config import (
    CIT,
    FIGURES,
    HEDGED_SHARE,
    HOLDOUT_STARTS,
    OWN_OUTPUT_T,
    RESEARCH,
    RESEARCH_STARTS,
    RESULTS,
    SEED,
    STRATEGIES,
    TAX_GRID_LAWS,
    TAX_GRID_PRICES,
    TAX_LAW_MAIN,
    TAX_LAW_NEXT,
    WORTH_WEIGHT,
    WORTH_WEIGHTS_CHECK,
)


def _write(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, float_format="%.6g")


def cmd_data(args) -> None:
    panel = data.monthly_panel(refresh=args.refresh)
    print(f"monthly panel: {panel.index.min()} to {panel.index.max()}, {len(panel)} months")
    print(panel.tail(3).round(2).to_string())
    print(f"manifest: {data.MANIFEST}")


def tax_table(prices=(30_000, 40_000, 45_000, 50_000, 52_000, 55_000, 60_000), cit: float = CIT) -> pd.DataFrame:
    rows = []
    for d in (date(2025, 6, 1), date(2026, 6, 1), date(2027, 6, 1)):
        coef, low = tax.coefficient(d)
        for p in prices:
            rows.append({"year": d.year, "coefficient": coef, "price_pln_t": p,
                         "tax_pln_t": tax.rate(p, coef, low, round_up=True),
                         "average_rate": tax.rate(p, coef, low) / p, "marginal_tax": tax.marginal(p, coef, low),
                         "kept_after_cit": 1 - cit - tax.marginal(p, coef, low),
                         "local_hedge_ratio": (1 - cit - tax.marginal(p, coef, low)) / (1 - cit),
                         "cap_price_pln_t": tax.cap_price(coef)})
    return pd.DataFrame(rows)


def cmd_tax_table(args) -> None:
    df = tax_table()
    _write(df, RESULTS / "tax_table.csv")
    print(df.round(3).to_string(index=False))


def cmd_figures(args) -> None:
    panel = data.monthly_panel()
    last = panel.index.max()
    df = figures.figure1(FIGURES / "fig1_kept_share.png", (f"{last.strftime('%b %Y')}",
                                                          float(panel.loc[last, "copper_pln"])))
    _write(df, FIGURES / "data" / "fig1_kept_share.csv")
    print(f"wrote {FIGURES / 'fig1_kept_share.png'}")


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def _evaluate(panel, pool, starts, seed, *, share, tax_law, n_paths):
    rng = np.random.default_rng(seed)
    rows = []
    for st in starts:
        rows += worth.evaluate(panel, pool, st, rng, names=STRATEGIES, share=share, n_paths=n_paths, tax_law=tax_law,
                               weight=WORTH_WEIGHT)
    return pd.DataFrame(rows)


def _pattern_check(research: pd.DataFrame, now: pd.DataFrame) -> pd.DataFrame:
    """Do the gaps between the two sides of each condition keep their research sign?"""
    m = research.merge(now, on=["strategy", "condition", "comparison"], suffixes=("_research", "_holdout"))
    m["gain_gap_same_sign"] = np.sign(m["gain_gap_pp_research"]) == np.sign(m["gain_gap_pp_holdout"])
    m["net_gap_same_sign"] = np.sign(m["net_gap_pp_research"]) == np.sign(m["net_gap_pp_holdout"])
    return m


def cmd_run(args) -> None:
    research = args.sample == "research"
    guard.require_unscored(args.sample, force=args.force)
    panel = data.monthly_panel()
    pool = np.log(panel.loc[pd.Period(RESEARCH[0], "M"):pd.Period(RESEARCH[1], "M"), ["copper_usd", "usdpln"]]).diff()
    pool = pool.dropna().to_numpy()
    pool = pool - pool.mean(axis=0)  # risk only: the drift of the past is not protection
    span = RESEARCH_STARTS if research else HOLDOUT_STARTS
    starts = worth.starts(*span)
    out = RESULTS / args.sample
    out.mkdir(parents=True, exist_ok=True)
    seed = SEED + (0 if research else 1)
    df = _evaluate(panel, pool, starts, seed, share=HEDGED_SHARE, tax_law=TAX_LAW_MAIN, n_paths=args.n_paths)
    if research:
        st = df.drop_duplicates("start")
        cuts = {"trend": 0.0, "level": 0.0, "volatility": float(st["volatility"].median())}
        (out / "cuts.json").write_text(json.dumps(cuts, indent=2))
    else:
        cuts = json.loads((RESULTS / "research" / "cuts.json").read_text())
    df = worth.split(df, cuts)
    rng = np.random.default_rng(seed + 7)
    summ = worth.summarise(df, rng)
    _write(df.drop(columns=["price_pln"]), out / "starts.csv")  # no price levels: only statistics are published
    _write(summ.round(3), out / "worth_it.csv")
    checks = []
    for label, kw in [("share 25%", dict(share=0.25, tax_law=TAX_LAW_MAIN)),
                      ("share 75%", dict(share=0.75, tax_law=TAX_LAW_MAIN)),
                      ("tax law in force", dict(share=HEDGED_SHARE, tax_law=None))]:
        d = worth.split(_evaluate(panel, pool, starts, seed, n_paths=args.n_paths, **kw), cuts)
        checks.append(worth.summarise(d, rng).assign(check=label))
    for w in WORTH_WEIGHTS_CHECK:
        d = df.assign(net_pct=df["gain_pct"] + w * df["tail_pct"])
        checks.append(worth.summarise(d, rng).assign(check=f"weight {w}"))
    if research:
        d = worth.split(_evaluate(panel, pool, starts, seed, n_paths=args.n_paths, share=HEDGED_SHARE,
                                  tax_law=TAX_LAW_NEXT), cuts)
        checks.append(worth.summarise(d, rng).assign(check=f"tax coefficient {TAX_LAW_NEXT[0]}"))
    _write(pd.concat(checks).round(3), out / "worth_it_checks.csv")
    pat = worth.patterns(summ)
    _write(pat.round(3), out / "patterns.csv")
    if not research:
        _write(_pattern_check(pd.read_csv(RESULTS / "research" / "patterns.csv"), pat).round(3),
               out / "patterns_check.csv")
    if research:
        last = panel.index[-1]
        sigma = float(np.median([worth.pricing_vol(panel, st) for st in starts]))
        grid = pd.concat([
            worth.tax_grid(pool, float(panel.loc[last, "usdpln"]), sigma, np.random.default_rng(seed + 11),
                           prices=TAX_GRID_PRICES, names=STRATEGIES, share=HEDGED_SHARE, n_paths=4 * args.n_paths,
                           tax_law=law, start=last + 1).assign(coefficient=law[0])
            for law in TAX_GRID_LAWS], ignore_index=True)  # the same paths under every coefficient
        grid = grid[["coefficient", *grid.columns.drop("coefficient")]]
        _write(grid.round(3), out / "tax_grid.csv")
    pos = data.load_positions()
    s = kbook.settled(pos, panel)
    lo, hi = (2008, 2017) if research else (2018, 2026)
    s = s[s["month"].map(lambda m: lo <= m.year <= hi)]
    _write(kbook.by_year(s, panel, OWN_OUTPUT_T), out / "kghm_book_by_year.csv")
    s_entry = kbook.by_entry_condition(pos, s, panel, cuts)
    _write(s_entry, out / "kghm_book_by_entry_condition.csv")
    if research:
        figures.figure2(summ, FIGURES / "fig2_conditions.png")
        figures.figure3(grid, FIGURES / "fig3_tax_grid.png")
    else:
        figures.figure2(summ, FIGURES / "fig4_conditions_holdout.png", period="2018-2025")
    guard.mark_scored(args.sample, note=args.reason or "")
    print(summ[summ["condition"] == "all"].round(2).to_string(index=False))


def cmd_validate(args) -> None:
    from . import validate
    panel = data.monthly_panel()
    reported = data.load_reported()
    positions = data.load_positions()
    RESULTS.mkdir(parents=True, exist_ok=True)
    t = validate.copper_tax_check(panel, reported)
    h = validate.settled_share_check(positions, reported)
    t.to_csv(RESULTS / "validation_tax.csv", index=False)
    h.to_csv(RESULTS / "validation_hedges.csv", index=False)
    print("Copper extraction tax, model against KGHM's statements:")
    print(t.to_string(index=False))
    print("\nSettled copper hedges, quarter-end snapshots against KGHM's share of sales:")
    print(h.to_string(index=False))
    print(f"\ntax within 10% in every year: {bool(t['within_10pct'].all())}")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="cuhedge")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("data", help="download the copper price and USD/PLN into data/")
    d.add_argument("--refresh", action="store_true")
    d.set_defaults(func=cmd_data)
    sub.add_parser("tax-table", help="extraction tax and the share kept at a few prices").set_defaults(
        func=cmd_tax_table)
    sub.add_parser("figures", help="Figure 1 and its data").set_defaults(func=cmd_figures)
    sub.add_parser("validate", help="check the tax model and the positions file against KGHM's figures").set_defaults(
        func=cmd_validate)
    r = sub.add_parser("run", help="is hedging worth it, and when: research sample, or the holdout once")
    r.add_argument("--sample", choices=["research", "holdout"], required=True)
    r.add_argument("--force", action="store_true")
    r.add_argument("--reason", default="")
    r.add_argument("--n-paths", type=int, default=2000)
    r.set_defaults(func=cmd_run)
    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
