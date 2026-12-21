# Results

- `tax_table.csv`: extraction tax per tonne, average and marginal rate, share kept after CIT and the forward ratio
  that neutralises the after-tax price sensitivity, at seven prices for the 2025, 2026 and 2027 coefficients.
- `validation_tax.csv`, `validation_hedges.csv`: the checks against KGHM's reported figures (`python -m cuhedge
  validate`), described in DETAILS.md.
- `research/` and `holdout/` appear when `python -m cuhedge run` has been run on each sample.
