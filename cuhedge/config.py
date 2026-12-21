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

# Bielak et al. (2021): the crisis regime runs from March 2006 to the second half of 2012.
BIELAK_REGIME = ("2006-03", "2012-09")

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
HEDGE_GRID = tuple(round(0.01 * i, 2) for i in range(0, 151))
H2_MIN_GAP_PP = 10.0
H3_PRICE_BAND = (40_000.0, None)  # from PLN 40,000/t up to the tax cap of the year
