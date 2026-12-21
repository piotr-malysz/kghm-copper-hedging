# Details

## Method

### The extraction tax on copper

The tax is due on each tonne of copper in concentrate produced from the taxpayer's own ore. For an average price
p above the threshold the rate per tonne is

    T(p) = min{ [0.033 p + (0.001 p)^2.5] × k , 16,000 PLN }

and below it T(p) = max{ (p − 12,000) × m , 0.005 p } (Act of 2 March 2012, art. 7). p is the arithmetic mean of
the LME official prices of the previous month in USD, converted at the mean of the NBP rates of that month
(art. 8), so the producer's own sales price and hedge payoffs never enter it. Rates are rounded up to the grosz.
The tax is not a deductible cost for corporate income tax. The thresholds (15,000 and 12,000 PLN) are indexed each
year by the Minister of Finance; the copper price in złoty has stayed above the threshold since the tax began, so the
code keeps the statutory amounts.

| in force from | k (above threshold) | m (below) | law |
|---|---|---|---|
| 18 Apr 2012 | 1.00 | 0.44 | Dz.U. 2012 poz. 362 |
| 1 Jul 2019 | 0.85 | 0.374 | Dz.U. 2019 poz. 968 |
| 1 Jan 2022 | 0.60 | 0.374 | art. 22a, until 30 Nov 2022 |
| 1 Dec 2022 | 0.85 | 0.374 | art. 7 again |
| 1 Jan 2026 | 0.74 | 0.374 | art. 22b ust. 1, Dz.U. 2025 poz. 1804 |
| 1 Jan 2027 | 0.68 | 0.374 | art. 22b ust. 2, until 31 Dec 2028 |
| 1 Jan 2029 | 0.85 | 0.374 | art. 7 again; part of 2026-2028 investment becomes deductible from the tax |

The cap binds at PLN 49,446/t with k = 0.85, 52,417 with 0.74 and 54,310 with 0.68.

### Cash flow

For own output only (copper from purchased concentrate pays no extraction tax and is bought at LME-linked prices):

    CF_m = (1 − τ) [ Q (p_m − c) + H_m ] − Q T(p_{m−1})

with Q = own output per month (395.9 kt a year in the 2026 budget), c = unit cost per tonne, τ = 19% and H the hedge
payoff in złoty. Annual cash flow is the sum over 12 months.

### Effective hedge ratio

A hedge book with delta Δ (tonnes, negative when short) removes the share

    h_eff = −(1 − τ) Δ / [ Q (1 − τ − T′(p)) ]

of the after-tax price sensitivity of a month's own output. Option legs enter through their delta from the pricing
model, as in the delta-adjusted hedge ratios of studies of gold miners (Tufano 1996; Callahan 2002).

### Simulation and pricing

- Joint paths of monthly average copper (USD) and USD/PLN for 12 months from each quarterly start: stationary
  bootstrap of the sample's joint monthly log changes, mean block 6 months, 2,000 paths. Check: VAR(1) with α-stable
  innovations, with the regimes of Bielak et al. (2021).
- Each month is a tranche settled on that month's average price. Options on the average are priced with the
  Turnbull and Wakeman (1991) approximation on the forward; the forward is the last monthly average (zero basis,
  ±2% as a check); volatility is the realised volatility of the previous 36 months plus a premium of 10% (0% and 20%
  as checks), because commodity variance risk premia are negative (Prokopczuk et al. 2017).

| strategy | legs per hedged tonne |
|---|---|
| S0 | none |
| S1 | sold forward |
| S2 | bought put at 0.90 F (0.85 F as a check) |
| S3 | bought put at 0.90 F, sold call at the strike that makes the premium zero |
| S4 | sold put at 0.75 F, bought put at 0.90 F, sold call at the zero-premium strike (KGHM's seagull) |
| S5 | sold put at 0.75 F, bought put at 0.90 F (put spread, no call) |
| S6 | S3 spread evenly over 12 quarters ahead (ladder) |
| S7 | KGHM's disclosed positions |
| S8 | bought call spread just below the tax cap, scaled by the marginal tax rate |

## Hypotheses and tests

| | statement | test | supported if |
|---|---|---|---|
| H1 | Monthly changes of the dollar copper price and USD/PLN are negatively related, so the złoty price varies less | variance ratio Var(Δ ln p_PLN) / Var(Δ ln p_USD), stationary bootstrap (mean block 6, 2,000 draws); also in Bielak et al.'s crisis regime (March 2006 to the second half of 2012; September 2012 used here) and the other months | upper end of the 95% interval < 1 |
| H2 | The tax lowers the forward ratio that maximises the 5th percentile of annual cash flow by at least 10 pp | ratio on a grid of 0-150% in steps of 1 pp, with and without the extraction tax, for each quarterly start; mean gap with Newey-West errors (4 lags) | lower end of the 95% interval ≥ 10 pp |
| H3 | Between PLN 40,000/t and the cap, a put spread (S5) beats a zero-cost collar (S3) at the same expected cost | for collar ratios 10-50%, the best S5 5th percentile at no higher expected cost minus the collar's, averaged; mean over starts with Newey-West errors | lower end of the 95% interval > 0 |
| H4 | KGHM's quarterly additions to hedges depend on the 12-month złoty price return | regression with Newey-West errors (4 lags), two-sided; value of the programme (S7) against a ladder (S6) with the same mean ratio | p < 0.05 after Holm |

Holm's correction runs over the four one-sided p-values. The research sample is 2002-2017 (returns and quarterly
starts from July 2012, the first full year of the tax), the holdout 2018 - November 2026, scored once
(`results/.scored_holdout`). Power is checked before the holdout on data with planted effects.

From 2012 to 2017 the złoty copper price stayed below PLN 40,000/t, so H3 has no eligible start in the research
sample and is tested in the holdout only (the code reports it as not testable rather than passing or failing).

Choices that are mine, not the literature's: the 10 pp margin in H2, the 40,000 PLN band and the 10-50% collar
ratios in H3, the 10% volatility premium, zero basis, mean block 6 and the 36-month volatility window.

## Checks

- Validation before any comparison: rebuild the tax paid and the hedge revenue adjustment from the data and the
  positions file; the error must stay within 10% in every year.
- VAR(1) with α-stable innovations instead of the bootstrap.
- Volatility premium 0%, 10%, 20%; basis ±2%.
- Corporate income tax 22% (the 2027 rise for the largest firms was vetoed on 27 November 2026).
- Tax coefficient 0.85, 0.74, 0.68 and no tax.
- Own output 5% below and above budget.

## KGHM positions file

`inputs/kghm_positions.csv`, one row per leg as disclosed in the notes on derivatives of KGHM's quarterly and annual
reports:

| column | meaning |
|---|---|
| report | report the row comes from, e.g. `Q1 2026` |
| as_of | balance-sheet date of the report |
| settle_from, settle_to | settlement period of the tranche |
| underlying | `copper`, `silver` or `usdpln` |
| structure | `collar`, `seagull`, `put`, `put spread`, `forward` |
| leg | `put`, `call` or `forward` |
| side | `bought` or `sold` |
| strike | USD/t (copper), USD/oz (silver) or PLN per USD |
| volume | tonnes, ounces or USD for the period |
| unit | `t`, `oz` or `USD` |
| source | note and page |

## References

Bielak, Grzesiek, Janczura, Wyłomańska (2021), Resources Policy, doi:10.1016/j.resourpol.2021.102308.
Callahan (2002), Financial Markets, Institutions & Instruments, doi:10.1111/1468-0416.11401.
Frestad (2010), Energy Economics, doi:10.1016/j.eneco.2009.10.009.
Froot, Scharfstein, Stein (1993), Journal of Finance, doi:10.1111/j.1540-6261.1993.tb05123.x.
Jiang, Kapadia, Xing, Zhang (2024), SSRN, doi:10.2139/ssrn.4709420.
MacKay, Moeller (2007), Journal of Finance, doi:10.1111/j.1540-6261.2007.01239.x.
Politis, Romano (1994), Journal of the American Statistical Association, doi:10.1080/01621459.1994.10476870.
Prokopczuk, Symeonidis, Wese Simen (2017), Journal of Banking & Finance, doi:10.1016/j.jbankfin.2017.05.003.
Tufano (1996), Journal of Finance, doi:10.1111/j.1540-6261.1996.tb04064.x.
Turnbull, Wakeman (1991), Journal of Financial and Quantitative Analysis, doi:10.2307/2331213.
