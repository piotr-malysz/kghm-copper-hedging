# Is hedging copper worth it for KGHM, and in which market conditions?

**Question.** KGHM sells copper in dollars, pays costs in złoty and pays Poland's extraction tax on every tonne it
mines. Hedging lifts the bad years' cash flow but costs something on average. When is that trade worth making, with
which instrument, and how does the tax change the answer?

**How it is answered.** Every month from January 2005, KGHM hedges half of the next 12 months' own output with one
of five structures, priced from what was known that day. Two numbers are kept for each start, in per cent of
revenue at the start price:

- what the hedge did to after-tax cash flow on the prices that followed (its realised gain or cost);
- how much it lifted the 5th percentile of 12-month after-tax cash flow on simulated paths (its protection).

A hedge is counted as worth it when the protection is larger than the cost, that is when the price of protection
(cost per złoty of better worst case) is below 1. The starts are grouped by the market at the time (trend, price
against its three-year average, volatility). The tax acts through the price level, so the same hedges are also
simulated from a range of złoty prices, under the tax coefficients of 2026 (0.74), of 2027-2028 (0.68) and from 2029
(0.85). KGHM's own book, transcribed from its reports, shows what the company's hedging actually did.

## Results

**Answer.** In both periods hedging half of next year's output bought more protection than it cost, with every
structure. Puts and put spreads gave the cheapest protection. Forwards, collars and seagulls placed in turbulent
markets cost less than those placed in calm ones. Timing on the price's own trend or level did not survive the check. Under the tax, a
forward should cover less near the cap.

### Research starts, January 2005 to January 2017

| hedge on half of own output | realised gain | protection | price of protection | net, 90% interval |
|---|---|---|---|---|
| forward | −1.65% | 6.27% | 0.26 | 4.62% (1.89; 8.14) |
| put at 90% | +0.18% | 3.40% | −0.05 | 3.59% (2.21; 5.01) |
| zero-cost collar | −1.26% | 4.55% | 0.28 | 3.30% (1.37; 5.71) |
| seagull, as KGHM uses | −1.38% | 3.03% | 0.45 | 1.65% (0.09; 3.46) |
| put spread 75/90 | −0.09% | 2.14% | 0.04 | 2.04% (1.36; 2.70) |

Per cent of revenue at the start price; the interval is a block bootstrap over the overlapping starts. Every start is
taxed with the permanent coefficient, 0.85. With the 0.68 of 2027-2028 the net benefits are a little larger, by up to
0.3 points.

- Hedging was worth it on average with every structure. Puts and put spreads came nearly free, because the
  premium was won back in the falls. Forwards and collars cost about a quarter of the protection they gave. The
  seagull KGHM uses cost the most per unit of protection: the sold put gives up cover in the deepest falls.
- It mattered when the hedge was placed. After a 12-month fall, with the price below its three-year average, or
  in a turbulent market, hedges cost little or paid. After a rise, above the average, or in a calm market, they cost
  several times more. For a forward the price of protection was 0.43 after a rise against 0.11 after a fall, 0.45
  above the average against 0.00 below it, and 0.39 in a calm market against 0.14 in a turbulent one. A seagull
  placed in a calm market cost 0.70 of its protection, and its interval reaches below zero.
- The tax: a forward protects least near the price at which the tax reaches its cap. With the coefficient of 2027-2028
  (0.68), which a hedge of the next 12 months meets, that is between PLN 45,000 and 55,000/t, and copper was there in
  November 2026. The forward share that lifts the bad years most falls to about 35% of own output, against 65% at
  PLN 20,000/t and 70% at PLN 70,000/t. With the coefficient from 2029 (0.85) the dip lies between 40,000 and 50,000 and
  reaches 30%. Near the cap a large hedge over-hedges, because the tax already absorbs most of a price fall.
- KGHM's own copper hedges from 2008 to 2017 netted PLN 139 million before income tax: +758 million in years when
  the złoty price fell, −619 million in years it rose. That includes PLN 1.47 billion of premiums. The premiums of
  puts bought in 2007 and early 2008 (settled in 2008 and the first half of 2009) are not disclosed, so those two
  years look better than they were. Hedges added after a price fall earned USD 179/t; those added after a rise
  lost USD 138/t.

![Realised gain by market condition](figures/fig2_conditions.png)

### Check on starts from January 2018 to November 2025, run once

Everything was fixed from the research run (the volatility median, the bootstrap sample, the patterns to check).

| hedge on half of own output | price of protection 2005-2017 | 2018-2025 | net 2018-2025, 90% interval |
|---|---|---|---|
| forward | 0.26 | 0.44 | 2.62% (0.30; 4.93) |
| put at 90% | −0.05 | 0.06 | 3.49% (3.13; 3.83) |
| zero-cost collar | 0.28 | 0.31 | 2.86% (1.47; 4.23) |
| seagull, as KGHM uses | 0.45 | 0.42 | 1.72% (0.31; 3.07) |
| put spread 75/90 | 0.04 | 0.08 | 2.30% (2.02; 2.64) |

- Hedging stayed worth it with every structure, and puts and put spreads stayed the cheapest protection.
- Volatility held: for all five structures the net benefit split the same way as in 2005-2017. Forwards, collars
  and seagulls placed in turbulent markets cost well under half as much per unit of protection as those placed in
  calm ones (forward 0.19 against 0.52, seagull 0.09 against 0.54). For puts and put spreads calm markets were the
  better time in both periods.
- Trend and level reversed: in 2018-2025, hedges placed after a rise or above the three-year average cost less,
  not more. Timing hedges on the price's own path did not survive, in line with the evidence that selective
  hedging on price views rarely pays.
- KGHM's own copper hedges lost PLN 2.88 billion before income tax from 2018 to November 2026. That includes
  2.00 billion in 2021, when the złoty price rose 50% through sold calls at USD 6,600-7,500/t, and 0.56 billion in
  2026. Hedges added after a rise lost USD 717/t, after a fall USD 211/t; added in calm markets USD 856/t, in
  turbulent ones USD 167/t. In 2021 the copper book's settlements before premiums (−PLN 1,656 million) were close
  to KGHM's reported revenue adjustment for all its hedges (−PLN 1,651 million).

![Realised gain by market condition, holdout](figures/fig4_conditions_holdout.png)

![Protection and best forward share against the zloty price](figures/fig3_tax_grid.png)

Not investment advice and not a recommendation to the company.

## What the tax does

Below the cap the tax takes most of a price rise; above it only corporate income tax (19%) applies. Hedge payoffs
enter only the income-tax base, so the forward share that leaves after-tax cash flow flat is
(1 − 0.19 − T′(p)) / (1 − 0.19), where T′ is the tax's marginal rate (Frestad 2010, extended to a price tax).

| price, PLN/t | marginal tax, 2026 / 2027-2028 | kept after both taxes | forward ratio that neutralises it |
|---|---|---|---|
| 30,000 | 0.33 / 0.30 | 0.48 / 0.51 | 0.59 / 0.63 |
| 40,000 | 0.49 / 0.45 | 0.32 / 0.36 | 0.39 / 0.44 |
| 45,000 | 0.58 / 0.54 | 0.23 / 0.27 | 0.28 / 0.34 |
| 50,000 | 0.68 / 0.62 | 0.13 / 0.19 | 0.16 / 0.23 |
| 55,000 (above the caps of 52,417 and 54,310) | 0 | 0.81 | 1.00 |

This ratio holds for a small price move. Over a whole year the price can cross the cap, so the share that lifts the bad
years most changes less with the price (figure above).

![Share of a price rise kept](figures/fig1_kept_share.png)

## Checks of the model and the data

- The model rebuilds the copper part of KGHM's extraction tax within 5.2% in each of the six years the company
  reports it separately (2013, 2015-2017, 2024, 2025).
- `inputs/kghm_positions.csv` holds KGHM's copper hedges: 809 structures (2,013 option legs) from 78 reports. It
  covers every quarter-end from Q1 2008 to Q3 2026 and the year-ends 2005-2007. The hedge result for copper alone
  cannot be checked: KGHM reports one revenue adjustment for copper, silver and the dollar.

[DETAILS.md](DETAILS.md) has the formulas, the tax law year by year, every choice and the sources.

## Reproduce

```
pip install -r requirements-lock.txt && pip install -e . --no-deps
python -m cuhedge data                       # World Bank and NBP into data/ (not committed), SHA-256 in a manifest
python -m cuhedge tax-table                  # results/tax_table.csv
python -m cuhedge figures                    # figures/fig1_kept_share.png and its data
python -m cuhedge validate                   # tax and settled hedges against KGHM's figures
python -m cuhedge run --sample research      # results/research/, figures 2 and 3
python -m cuhedge run --sample holdout       # 2018-2025 starts, once (run 21 Dec 2026); again needs --force
pytest -q
```

## Data and credits

World Bank Commodity Price Data (The Pink Sheet), monthly LME copper; Narodowy Bank Polski, table A USD/PLN; the
Act of 2 March 2012 on the tax on the extraction of certain minerals (consolidated text Dz.U. 2026 poz. 454) and its
amendments; KGHM Polska Miedź quarterly and annual reports. No source file is redistributed.

## License

MIT
