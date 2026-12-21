# How much should a copper miner hedge when the state taxes the price?

**Question.** KGHM sells copper in dollars, pays costs in złoty and pays Poland's extraction tax on every tonne it
mines. The tax is charged on the market price, rises faster than the price up to a cap, and ignores what the
company's hedges pay. How does that change the share of output the company should hedge, and with which
instruments: forwards, puts, collars or seagulls?

**What the tax does.** Below the cap the tax takes most of a price rise; above it only corporate income tax (19%)
applies. Because hedge payoffs enter only the income-tax base, the forward ratio that removes the after-tax price
sensitivity of own output is (1 − 0.19 − T′(p)) / (1 − 0.19), where T′ is the tax's marginal rate. That is the
factor in Frestad (2010), extended from a flat profit tax to a progressive price tax.

| price, PLN/t | marginal tax 2026 | kept after both taxes | forward ratio that neutralises it |
|---|---|---|---|
| 30,000 | 0.33 | 0.48 | 0.59 |
| 40,000 | 0.49 | 0.32 | 0.39 |
| 45,000 | 0.58 | 0.23 | 0.28 |
| 50,000 | 0.68 | 0.13 | 0.16 |
| 55,000 (above the cap of 52,417) | 0 | 0.81 | 1.00 |

![Share of a price rise kept](figures/fig1_kept_share.png)

**Status.** KGHM's copper hedges are transcribed into `inputs/kghm_positions.csv`: 809 structures (2,013 option
legs) from 78 reports, every quarter-end from Q1 2008 to Q3 2026 plus the year-ends 2005-2007. The tax model rebuilds
the copper part of KGHM's extraction tax within 5.2% in each of the six years the company reports it separately
(2013, 2015-2017, 2024, 2025). The copper hedge result cannot be checked, because KGHM reports one revenue adjustment
for copper, silver and the dollar together. The four tests below have not been run yet.

| test | question | rule |
|---|---|---|
| H1 | Does the złoty copper price vary less than the dollar price (natural currency hedge)? | bootstrap 95% interval of the variance ratio below 1 |
| H2 | Does the tax lower the forward ratio that maximises the 5th percentile of annual cash flow by at least 10 pp? | lower bound of the 95% interval ≥ 10 pp |
| H3 | Between PLN 40,000/t and the cap, does a put spread beat a zero-cost collar at the same expected cost? | 95% interval of the gain above 0 |
| H4 | Did KGHM add hedges after price rises or after falls? | Newey-West regression, two-sided |

Holm correction across the four tests; research sample 2002-2017, holdout 2018-2026 scored once. Not investment
advice and not a recommendation to the company.

## How it is done

- Cash flow: monthly own output times the złoty price, less unit cost, corporate income tax on that plus the hedge
  payoff, less the extraction tax on the previous month's average price.
- Prices: stationary bootstrap of joint monthly changes of LME copper (USD) and USD/PLN; a VAR with α-stable
  innovations after Bielak et al. (2021) as a check.
- Instruments: monthly average-price options priced with Turnbull and Wakeman (1991) on the forward, with realised
  volatility plus a premium of 0-20%. [DETAILS.md](DETAILS.md) has the formulas, the tax law year by year and
  every choice.

## Reproduce

```
pip install -r requirements-lock.txt && pip install -e . --no-deps
python -m cuhedge data                       # World Bank and NBP into data/ (not committed), SHA-256 in a manifest
python -m cuhedge tax-table                  # results/tax_table.csv
python -m cuhedge figures                    # figures/fig1_kept_share.png and its data
python -m cuhedge validate                   # tax and settled hedges against KGHM's figures, results/validation_*.csv
python -m cuhedge run --sample research      # H1-H3
python -m cuhedge run --sample holdout       # scored once; a second run needs --force
pytest -q
```

## Data and credits

World Bank Commodity Price Data (The Pink Sheet), monthly LME copper; Narodowy Bank Polski, table A USD/PLN; the
Act of 2 March 2012 on the tax on the extraction of certain minerals (consolidated text Dz.U. 2026 poz. 454) and its
amendments; KGHM Polska Miedź quarterly and annual reports. No source file is redistributed.

## License

MIT
