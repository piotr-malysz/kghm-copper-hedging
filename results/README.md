# Results

- `tax_table.csv`: extraction tax per tonne, average and marginal rate, share kept after CIT and the forward share
  that leaves after-tax cash flow flat, at seven prices for the 2025, 2026 and 2027 coefficients.
- `validation_tax.csv`, `validation_hedges.csv`: the checks against KGHM's reported figures (`python -m cuhedge
  validate`).
- `research/` (starts 2005-2017):
  - `starts.csv`: one row per start and strategy: market state, realised gain, protection, net benefit;
  - `worth_it.csv`: averages per strategy, overall and on each side of each condition, with 90% intervals;
  - `worth_it_checks.csv`: the same for 25% and 75% hedges, the tax law in force, weights 0.5 and 2, and the tax
    coefficient of 2027-2028 (0.68);
  - `patterns.csv`: the gap between the two sides of each condition, to be checked on the holdout;
  - `tax_grid.csv`: protection by złoty start price under the tax coefficients of 2027-2028 (0.68), 2026 (0.74) and
    from 2029 (0.85), and the best forward share;
  - `kghm_book_by_year.csv`, `kghm_book_by_entry_condition.csv`: what KGHM's own copper hedges did, 2008-2017;
  - `cuts.json`: the volatility median used to split both samples.
- `holdout/` (starts 2018-2025, run once on 21 December 2026, marker `.scored_holdout`): the same files as
  `research/` without the tax grid, plus `patterns_check.csv` (does each condition split the outcome in the 2005-2017
  direction?) and KGHM's book for 2018 to November 2026.
