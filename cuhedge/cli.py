"""Command line: cuhedge data | tax-table | figures | run --sample research|holdout [--force] [--reason TEXT]."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import analysis, data, figures, guard, tax
from .config import CIT, FIGURES, HOLDOUT, INPUTS, RESEARCH, RESULTS, SEED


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


def cmd_run(args) -> None:
    sample = {"research": RESEARCH, "holdout": HOLDOUT}[args.sample]
    guard.require_unscored(args.sample, force=args.force)
    rng = np.random.default_rng(SEED + (0 if args.sample == "research" else 1))
    panel = data.monthly_panel()
    out = RESULTS / args.sample
    res = {"sample": list(sample), "cit": CIT}
    res["H1"] = analysis.h1(panel, sample, args.n_boot, rng)
    pool = analysis.log_changes(panel, sample).to_numpy()
    starts = analysis.quarterly_starts(sample, panel)
    h2_rows, res["H2"] = analysis.h2(panel, pool, starts, rng, CIT, args.n_paths)
    h3_rows, res["H3"] = analysis.h3(panel, pool, starts, rng, CIT, args.n_paths)
    _write(h2_rows, out / "h2_starts.csv")
    _write(h3_rows, out / "h3_starts.csv")
    positions = INPUTS / "kghm_positions.csv"
    have_positions = positions.exists() and len(data.load_positions(positions)) > 0
    res["H4"] = {"status": "pending: inputs/kghm_positions.csv has no rows"} if not have_positions else \
        {"status": "positions present; H4 is computed in the next version"}
    pvals = {k: res[k].get("p_one_sided", float("nan")) for k in ("H1", "H2", "H3")}
    res["holm"] = analysis.holm(pvals)
    res["holm_note"] = "over the tests available; final Holm includes H4"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(_jsonable(res), indent=2))
    guard.mark_scored(args.sample, note=args.reason or "")
    print(json.dumps(_jsonable(res), indent=2))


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
    r = sub.add_parser("run", help="H1-H3 on a sample")
    r.add_argument("--sample", choices=["research", "holdout"], required=True)
    r.add_argument("--force", action="store_true")
    r.add_argument("--reason", default="")
    r.add_argument("--n-boot", type=int, default=2000)
    r.add_argument("--n-paths", type=int, default=2000)
    r.set_defaults(func=cmd_run)
    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
