"""Fixed choices: samples, tax law, company parameters, simulation settings.

Everything a result depends on is set here, so that a change shows in one diff.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

DATA = Path("data")
RESULTS = Path("results")
FIGURES = Path("figures")
INPUTS = Path("inputs")

# ---------------------------------------------------------------- samples
# Monthly returns are used from February 2002 (the NBP API starts on 2 January 2002).
RESEARCH = ("2002-01", "2017-12")
HOLDOUT = ("2018-01", "2026-11")
SCORE_ONCE = {"holdout"}
SEED = 20261221

# Hedge starts: the first needs 36 months of returns to price options; a start belongs to a sample only if its whole
# 12-month window does, so starts from February to December 2017 are in neither.
RESEARCH_STARTS = ("2005-01", "2017-01")
HOLDOUT_STARTS = ("2018-01", "2025-11")

# ---------------------------------------------------------------- extraction tax on copper
# Act of 2 March 2012 (Dz.U. 2012 poz. 362), in force from 18 April 2012; consolidated text Dz.U. 2026 poz. 454.
TAX_START = date(2012, 4, 18)
CAP_PLN_T = 16_000.0  # maximum rate per tonne, not indexed
HIGH_A, HIGH_B, HIGH_EXP = 0.033, 0.001, 2.5  # rate = [A*p + (B*p)**EXP] * coefficient, for p above the threshold
UPPER_THRESHOLD = 15_000.0  # PLN/t; indexed each year by the Minister of Finance (art. 9 ust. 2)
LOW_BASE = 12_000.0  # PLN/t; indexed likewise
LOW_MIN_SHARE = 0.005  # minimum rate below the threshold: 0.5% of the price

# (first day, high-formula coefficient, low-formula multiplier). The low multiplier was 0.44 in the original act and
# 0.374 (= 0.44 x 0.85) after the 2019 amendment (Dz.U. 2019 poz. 968, in force 1 July 2019).
# 2022-01-01..2022-11-30: art. 22a, coefficient 0.6 (high formula only).
# 2026: art. 22b ust. 1, 0.74; 2027-2028: art. 22b ust. 2, 0.68 (Dz.U. 2025 poz. 1804). From 2029 art. 7 applies again.
COEFFICIENTS = [
    (date(2012, 4, 18), 1.00, 0.44),
    (date(2019, 7, 1), 0.85, 0.374),
    (date(2022, 1, 1), 0.60, 0.374),
    (date(2022, 12, 1), 0.85, 0.374),
    (date(2026, 1, 1), 0.74, 0.374),
    (date(2027, 1, 1), 0.68, 0.374),
    (date(2029, 1, 1), 0.85, 0.374),
]

# ---------------------------------------------------------------- corporate income tax
CIT = 0.19  # the extraction tax is not deductible
CIT_VARIANT = 0.22  # the 2027 rise for the largest firms was vetoed on 27 November 2026; kept as a check

# ---------------------------------------------------------------- company (KGHM parent), annual budget 2026
OWN_OUTPUT_T = 395_900.0  # copper in concentrate from own mines, tonnes a year
UNIT_COST_PLN_T = 32_811.0  # unit cost per tonne; whether it includes the extraction tax is checked in validation
FUNDING_NEED_PLN = 4.1e9  # capital expenditure planned for 2026; dividend added when the data are in

# ---------------------------------------------------------------- simulation and pricing
HORIZON_MONTHS = 12
N_PATHS = 2_000
MEAN_BLOCK = 6  # stationary bootstrap, as in military-metals-geopolitics
VOL_WINDOW = 36  # months of returns behind the realised volatility used to price options
VOL_PREMIUMS = (0.0, 0.10, 0.20)
VOL_PREMIUM_MAIN = 0.10
PUT_MONEYNESS = (0.85, 0.90)
SOLD_PUT_MONEYNESS = 0.75
# ---------------------------------------------------------------- the decision studied
STRATEGIES = ("S1", "S2", "S3", "S4", "S5")
HEDGED_SHARE = 0.50  # share of the next 12 months' own output; 0.25 and 0.75 as checks
HEDGED_SHARES_CHECK = (0.25, 0.75)
TAX_LAW_MAIN = (0.85, 0.374)  # the permanent coefficient (art. 7: 2019-2025 apart from 2022, again from 2029) at every start
TAIL_Q = 0.05  # protection = change in this quantile of 12-month after-tax cash flow
WORTH_WEIGHT = 1.0  # zloty of expected cash flow per zloty of better 5th percentile; 0.5 and 2 as checks
WORTH_WEIGHTS_CHECK = (0.5, 2.0)
TREND_WINDOW = 12  # months behind the trend condition
LEVEL_WINDOW = 36  # months behind the average in the level condition
VOL_COND_WINDOW = 12  # months behind the volatility condition
TAX_GRID_PRICES = tuple(range(20_000, 72_500, 2_500))  # PLN/t, for the tax what-if
TAX_GRID_LAWS = ((0.68, 0.374), (0.74, 0.374), (0.85, 0.374))  # in force in 2027-2028, in 2026 and from 2029
TAX_LAW_NEXT = TAX_GRID_LAWS[0]  # meets a hedge of the next 12 months
