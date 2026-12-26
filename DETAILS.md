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

The cost c drops out of every comparison below, which are differences between hedged and unhedged cash flow.

### The decision

At the start of each month t KGHM hedges a share h of its own output for months t to t + 11 with one structure,
one average-price tranche per month. Everything about the hedge is fixed from data up to month t − 1: the forward
is the last monthly average (zero basis), option volatility is the realised volatility of the previous 36 months
plus 10% (commodity variance risk premia are negative; Prokopczuk et al. 2017), and options on the monthly average
are priced with the Turnbull and Wakeman (1991) approximation.

| strategy | legs per hedged tonne |
|---|---|
| S1 | sold forward |
| S2 | bought put at 0.90 F |
| S3 | bought put at 0.90 F, sold call at the strike that makes the premium zero |
| S4 | sold put at 0.75 F, bought put at 0.90 F, sold call at the zero-premium strike (KGHM's seagull) |
| S5 | sold put at 0.75 F, bought put at 0.90 F (put spread, no call) |

The main case hedges h = 50% and applies the permanent coefficient (k = 0.85, m = 0.374) at every date, so that 2005 and
2016 are judged under the same rules. A hedge placed now meets a lower one: k is 0.74 until the end of 2026 and 0.68 in
2027-2028.

### What is measured

For each start and strategy, in per cent of revenue at the start price (own output × last złoty price):

- realised gain: 12-month after-tax cash flow with the hedge minus without it, on the prices that followed;
- protection: the rise of the 5th percentile of 12-month after-tax cash flow on 2,000 simulated paths. The paths
  are a stationary bootstrap (Politis and Romano 1994; mean block 6 months) of the research sample's joint monthly
  log changes of copper and USD/PLN with their mean removed, so the price trend of the past counts neither as
  protection nor as cost;
- net benefit = realised gain + protection; price of protection = −realised gain / protection.

A hedge is worth it when the net benefit is above zero, i.e. when it buys more improvement of the bad-year cash
flow than it costs on average. Weighting a złoty of worst case equal to a złoty of average cash flow is my choice;
under Froot, Scharfstein and Stein (1993) a shortfall that cuts investment is worth more, so the weight 1 is
conservative (0.5 and 2 are reported). Averages over starts come with 90% moving-block bootstrap intervals (blocks of
12 starts), since consecutive 12-month windows overlap.

### Market conditions

Known before each start, from the złoty price:

| condition | sides |
|---|---|
| trend | the price fell / rose over the previous 12 months |
| level | the price is below / above its 36-month average |
| volatility | 12-month realised volatility is below / above the research median (15.9% a year) |

The tax is not a market condition in this sense: it depends on the price level, which drifts over two decades, and the
research years never came near the cap. Its effect is shown by simulation instead: the same hedges started from złoty
prices of PLN 20,000 to 70,000/t under each of the coefficients 0.68, 0.74 and 0.85, on the same 8,000 bootstrap paths
at every price, with the median research pricing volatility (24% a year, premium included). For the forward the
simulation also finds the share of output (0 to 100% in steps of 5) that lifts the 5th percentile most, to compare
with the share that leaves after-tax cash flow flat, (1 − τ − T′(p)) / (1 − τ) (Frestad 2010).

### KGHM's own hedges

From `inputs/kghm_positions.csv`: for each settlement month the book is the one in the last report dated before the
month. Each leg pays on the month's average price (KGHM uses average-price options), premiums are charged on the
tonnes settled and the result is converted at the month's average NBP rate. Results are reported by calendar year,
and per tonne by the market condition in the month after the report that first listed each hedge. Quarter-end
snapshots miss hedges opened and settled within one quarter (see the checks below).

### Samples

Starts from January 2005 (the first with 36 months of returns for pricing) to January 2017 form the research sample;
its 12-month windows end by December 2017. Starts from January 2018 to November 2025 form the holdout, kept aside.
Starts from February to December 2017 belong to neither, so no holdout month enters a research window. The holdout is
run once (`results/.scored_holdout`) with everything fixed from the research run: the volatility median, the
bootstrap sample and the patterns to check (`results/research/patterns.csv`). The check asks whether each condition
splits the realised gain and the net benefit in the same direction as in 2005-2017.

Choices that are mine, not the literature's: half of output as the main share, the 12-month horizon, the 90% and
75% strikes, the 10% volatility premium, zero basis, the 36-month windows, the weight of 1 on protection, and the
cut-offs of the conditions.

## Checks of the model and the data

- Validation before any comparison (`python -m cuhedge validate`):
  - Copper extraction tax: the statutory rate on the previous month's average price times own copper in
    concentrate (quarterly output spread over its months), against the copper line of KGHM's tax note. The error
    must stay within 10% in every year with a published split. Result: 2013 +2.1%, 2015 +3.0%, 2016 -5.2%,
    2017 +0.3%, 2024 -2.0%, 2025 -4.2% (`results/validation_tax.csv`). For 2014 own output and for 2018-2023 the
    copper part of the tax is not in the reports read, so those years are not checked.
  - Hedge result: not checkable. KGHM reports the revenue adjustment from hedges as one figure for copper, silver
    and the dollar.
  - Settled hedges, in its place: the tonnes settled in a year, read month by month from the last report before the
    month, against KGHM's "approx. N% of copper sales" (`results/validation_hedges.csv`). The snapshots give 73-94%
    of the stated volume (2014-2025), always below: hedges opened and settled within one quarter appear in no
    quarter-end report. This bounds what the positions file can show and is reported, not used as a pass mark.
- Variants of the main analysis (`results/<sample>/worth_it_checks.csv`): hedging 25% and 75% of own output; the
  tax law in force on each date (no tax before 18 April 2012) instead of the permanent coefficient; weights of 0.5
  and 2 on protection; for the research starts also the coefficient of 2027-2028, 0.68, at every date.

## KGHM positions file

`inputs/kghm_positions.csv`: KGHM's copper hedges of its own output (strategic risk management), one row per option
leg, as open at each balance-sheet date. Coverage: every quarter-end from Q1 2008 to Q3 2026 and the year-ends
2005-2007 (earlier quarterly reports do not list positions); 809 structures, 2,013 legs.

| column | meaning |
|---|---|
| report, as_of | report and its balance-sheet date, e.g. `Q1 2026`, `2026-03-31` |
| structure_id | groups the legs of one structure |
| settle_from, settle_to | first and last settlement month; the volume is spread evenly over the months |
| underlying | `copper` |
| structure | `seagull`, `collar`, `put`, `put spread`, `producer put`, `forward`, `synthetic put`, `call`, `unspecified`, `none` |
| leg, side | `put`, `call`, `forward` or `option`; `bought` or `sold` |
| strike | USD/t (forwards: the fixed price) |
| volume | tonnes for the whole settlement period |
| premium | weighted average premium of the structure, USD/t, negative when paid; on its first bought leg |
| source | report and file on kghm.com |
| note | anything read from elsewhere or corrected |

How it was read. Tables were taken from the PDF text and page layout of the English reports, structure by structure,
and every period and year block was checked against the totals KGHM prints under it; where the layout defeated the
parser the table was typed by hand from the report. Between consecutive reports each hedge was followed month by
month: every change is a new hedge, a settlement or a restructuring the report describes. A second reading of 40
random structures found each one in its report.

Points to know:
- Only strategic hedges of own output. Short swaps that adjust the net trading position (QP adjustments) are left out.
- 2005-2007: the annual tables give volume and price by maturity bucket only; settlement over the calendar year is
  assumed. Q1-Q3 2008: volumes by period from the text, strikes from the neighbouring tables; 36 kt of options
  bought in Q3 2008 for Q4 2008 have no disclosed strike (`unspecified`).
- Q1-Q2 2016: only the summary table (average strike of the put programme, no premium).
- Producer puts (2009-2012) had a deferred premium quoted as a percentage; the file converts it to USD/t
  (strike × (1 − 1/(1 + pct))), which reproduces the "minimal effective hedging price" in the reports.
- 2021: restructured seagulls with the bought put above the sold call, and bought calls that reopened upside
  (`call`); these are as printed.
- Q1 2025: one seagull is printed as 9 000 t; the block total, the same seagull's monthly volume in other quarters
  and the next reports give 4 500 t, which the file uses (see `note`).
- Q4 2015, Q4 2023 and Q1 2024: no open copper hedges (`none`, volume 0).

`inputs/kghm_reported.csv` holds the figures used in the checks, each with its report: the copper part of the
extraction tax, own copper in concentrate by quarter, copper sales and the share of sales hedged.

## Corrections

**26 December 2026.** The texts and Figure 3 called 0.85 today's coefficient. The law sets 0.74 for 2026 and 0.68 for
2027-2028, and 0.85 returns in 2029. The main comparison keeps 0.85, now under its proper name, and the simulation by
price covers all three coefficients. Every number published for 0.85 is the same as before.

## References

Frestad (2010), Energy Economics, doi:10.1016/j.eneco.2009.10.009.
Froot, Scharfstein, Stein (1993), Journal of Finance, doi:10.1111/j.1540-6261.1993.tb05123.x.
Politis, Romano (1994), Journal of the American Statistical Association, doi:10.1080/01621459.1994.10476870.
Prokopczuk, Symeonidis, Wese Simen (2017), Journal of Banking & Finance, doi:10.1016/j.jbankfin.2017.05.003.
Turnbull, Wakeman (1991), Journal of Financial and Quantitative Analysis, doi:10.2307/2331213.
