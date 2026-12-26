import io
import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cuhedge import book, cashflow, data, guard, metrics, pricing, simulate, strategies, tax, worth
from cuhedge.config import CAP_PLN_T, CIT, OWN_OUTPUT_T, TAX_GRID_LAWS


# ---------------------------------------------------------------- tax
@pytest.mark.parametrize("d,coef", [
    (date(2012, 4, 17), 0.0), (date(2012, 5, 1), 1.0), (date(2019, 6, 30), 1.0), (date(2019, 7, 1), 0.85),
    (date(2022, 6, 1), 0.6), (date(2022, 12, 1), 0.85), (date(2026, 3, 1), 0.74), (date(2027, 1, 1), 0.68),
    (date(2028, 12, 31), 0.68), (date(2029, 1, 1), 0.85)])
def test_coefficient_schedule(d, coef):
    assert tax.coefficient(d)[0] == coef


def test_rate_values_and_cap():
    assert tax.rate(49_194, 0.74, 0.374) == pytest.approx(13_762, abs=1)
    assert tax.rate(60_000, 0.74, 0.374) == CAP_PLN_T
    assert tax.cap_price(0.74) == pytest.approx(52_417, abs=1)
    assert tax.cap_price(0.68) == pytest.approx(54_310, abs=1)
    assert tax.cap_price(0.85) == pytest.approx(49_446, abs=1)


def test_low_branch_and_minimum():
    assert tax.rate(14_000, 0.74, 0.374) == pytest.approx(748.0)
    assert tax.rate(12_100, 0.74, 0.374) == pytest.approx(0.005 * 12_100)
    assert tax.rate(14_000, 1.0, 0.44) == pytest.approx(880.0)


def test_rate_rounds_up_to_the_grosz():
    r = tax.rate(45_000.123, 0.74, 0.374, round_up=True)
    assert r * 100 == pytest.approx(round(r * 100)) and r >= tax.rate(45_000.123, 0.74, 0.374)


def test_marginal_matches_finite_difference_and_is_zero_above_cap():
    p = 45_000.0
    fd = (tax.rate(p + 1, 0.74, 0.374) - tax.rate(p - 1, 0.74, 0.374)) / 2
    assert tax.marginal(p, 0.74, 0.374) == pytest.approx(fd, rel=1e-6)
    assert tax.marginal(60_000.0, 0.74, 0.374) == 0.0


def test_local_hedge_ratio_and_frestad_factor():
    d = date(2026, 12, 1)
    assert tax.local_hedge_ratio(49_194, d, CIT) == pytest.approx(0.18, abs=0.01)
    assert tax.local_hedge_ratio(60_000, d, CIT) == pytest.approx(1.0)
    # with a flat marginal rate t the ratio is Frestad's (1 - t_cit - t) / (1 - t_cit)
    t = float(tax.marginal_on(40_000, d))
    assert tax.local_hedge_ratio(40_000, d, CIT) == pytest.approx((1 - CIT - t) / (1 - CIT))


def test_no_tax_before_2012():
    assert tax.rate_on(50_000, date(2011, 12, 1)) == 0.0
    assert tax.marginal_on(50_000, date(2011, 12, 1)) == 0.0


# ---------------------------------------------------------------- pricing
def test_black76_put_call_parity():
    c = pricing.black76(10_000, 9_500, 0.7, 0.25, "call")
    p = pricing.black76(10_000, 9_500, 0.7, 0.25, "put")
    assert c - p == pytest.approx(500.0, abs=1e-6)


def test_asian_tends_to_black_and_is_cheaper_than_european():
    F, K, T = 10_000.0, 10_000.0, 1.0
    assert pricing.asian(F, K, T - 1e-7, T, 0.25, "call") == pytest.approx(pricing.black76(F, K, T, 0.25, "call"),
                                                                           rel=1e-4)
    assert pricing.asian(F, K, 0.0, T, 0.25, "call") < pricing.black76(F, K, T, 0.25, "call")


def test_asian_close_to_monte_carlo():
    rng = np.random.default_rng(1)
    F, K, sigma, t1, T, steps = 10_000.0, 9_800.0, 0.3, 0.5, 0.75, 60
    dt = T / (steps * T / (T - t1))
    times = np.linspace(0, T, int(round(T / dt)) + 1)
    z = rng.standard_normal((40_000, len(times) - 1))
    logf = np.cumsum(-0.5 * sigma**2 * np.diff(times) + sigma * np.sqrt(np.diff(times)) * z, axis=1)
    path = F * np.exp(np.column_stack([np.zeros(len(z)), logf]))
    avg = path[:, times >= t1].mean(axis=1)
    mc = np.maximum(K - avg, 0).mean()
    assert pricing.asian(F, K, t1, T, sigma, "put") == pytest.approx(mc, rel=0.05)


# ---------------------------------------------------------------- strategies
@pytest.mark.parametrize("name", ["S3", "S4"])
def test_zero_cost_structures(name):
    legs = strategies.build(name, 10_000, 0.25, 0.33, 0.25)
    assert strategies.premium(legs, 10_000, 0.25, 0.33, 0.25) == pytest.approx(0.0, abs=1e-6)


def test_payoffs():
    fwd = strategies.build("S1", 10_000, 0, 1 / 12, 0.2)
    assert strategies.net_payoff(fwd, np.array([9_000.0]), 0.0)[0] == pytest.approx(1_000.0)
    ps = strategies.build("S5", 10_000, 0, 1 / 12, 0.2)
    pay = strategies.net_payoff(ps, np.array([1_000.0, 8_000.0, 12_000.0]), 0.0)
    assert pay.tolist() == pytest.approx([1_500.0, 1_000.0, 0.0])
    cs = strategies.build("S8", 10_000, 0, 1 / 12, 0.2, call_spread=(11_000, 12_000))
    assert strategies.net_payoff(cs, np.array([13_000.0]), 0.0)[0] == pytest.approx(1_000.0)


def test_delta_of_forward_and_collar():
    fwd = strategies.build("S1", 10_000, 0, 1 / 12, 0.2)
    assert strategies.delta(fwd, 10_000, 0, 1 / 12, 0.2) == -1.0
    col = strategies.build("S3", 10_000, 0, 1 / 12, 0.2)
    assert -1.0 < strategies.delta(col, 10_000, 0, 1 / 12, 0.2) < 0.0


# ---------------------------------------------------------------- simulation, cash flow, metrics
def test_stationary_bootstrap_indices():
    rng = np.random.default_rng(0)
    idx = simulate.sb_indices(100, 5_000, 6, rng)
    assert idx.min() >= 0 and idx.max() < 100
    runs = np.sum(np.diff(idx) % 100 != 1) + 1
    assert 5_000 / runs == pytest.approx(6, rel=0.2)


def test_paths_start_from_level():
    rng = np.random.default_rng(0)
    pool = np.zeros((10, 2))
    out = simulate.paths(pool, np.array([100.0, 4.0]), 12, 3, 6, rng)
    assert np.allclose(out[:, :, 0], 100.0) and np.allclose(out[:, :, 1], 4.0)


def test_cash_flow_without_and_with_tax():
    cu = np.full((2, 12), 10_000.0)
    fx = np.full((2, 12), 4.0)
    start = pd.Period("2026-01", "M")
    no_tax = cashflow.annual_cash_flow(cu, fx, start, 40_000.0, with_tax=False, output_t=1200, unit_cost=20_000)
    assert no_tax[0] == pytest.approx((1 - CIT) * 100 * 12 * 20_000)
    with_tax = cashflow.annual_cash_flow(cu, fx, start, 40_000.0, output_t=1200, unit_cost=20_000)
    assert no_tax[0] - with_tax[0] == pytest.approx(100 * 12 * tax.rate(40_000, 0.74, 0.374))


def test_hedge_enters_only_cit():
    cu = np.full((1, 12), 10_000.0)
    fx = np.full((1, 12), 4.0)
    start = pd.Period("2026-01", "M")
    pay = np.full((1, 12), 100.0)
    a = cashflow.annual_cash_flow(cu, fx, start, 40_000.0, output_t=1200)
    b = cashflow.annual_cash_flow(cu, fx, start, 40_000.0, output_t=1200, hedge_usd_per_t=pay, hedged_share=0.5)
    assert b[0] - a[0] == pytest.approx((1 - CIT) * 0.5 * 100 * 12 * 100 * 4.0)


def test_effective_hedge_ratio_is_one_when_after_tax_flat():
    d = date(2026, 6, 1)
    kept = tax.kept_share(45_000, d, CIT)
    delta = -1_000 * kept / (1 - CIT)
    assert cashflow.effective_hedge_ratio(delta, 1_000, 45_000, d) == pytest.approx(1.0)


def test_metrics():
    cf0 = np.arange(100.0)
    cf1 = cf0 * 0.5 + 25
    s = metrics.summary(cf1, cf0, need=30)
    assert s["cost"] == pytest.approx(np.mean(cf0 - cf1))
    assert s["funding_gap"] == pytest.approx(np.mean(cf1 < 30))


# ---------------------------------------------------------------- worth it
def _panel(seed=5, start="2001-01", end="2014-12"):
    rng = np.random.default_rng(seed)
    idx = pd.period_range(start, end, freq="M")
    cu = 7_000 * np.exp(np.cumsum(rng.normal(0, 0.06, len(idx))))
    fx = 3.2 * np.exp(np.cumsum(rng.normal(0, 0.03, len(idx))))
    panel = pd.DataFrame({"copper_usd": cu, "usdpln": fx}, index=idx)
    panel["copper_pln"] = panel.copper_usd * panel.usdpln
    return panel


def test_forward_gain_is_after_tax_payoff():
    panel = _panel()
    start = pd.Period("2010-01", "M")
    pool = np.zeros((50, 2))
    r = worth.evaluate(panel, pool, start, np.random.default_rng(0), names=["S1"], share=0.5, n_paths=20,
                       tax_law=(0.85, 0.374), weight=1.0)[0]
    months = pd.period_range(start, periods=12, freq="M")
    f = panel.loc[start - 1, "copper_usd"]
    pay = ((f - panel.loc[months, "copper_usd"]) * panel.loc[months, "usdpln"]).sum()
    expected = (1 - CIT) * 0.5 * OWN_OUTPUT_T / 12 * pay / (OWN_OUTPUT_T * panel.loc[start - 1, "copper_pln"]) * 100
    assert r["gain_pct"] == pytest.approx(expected)
    assert r["tail_pct"] == pytest.approx(0.0, abs=1e-9)  # flat simulated paths: the forward pays nothing


def test_the_grid_uses_the_laws_in_force_and_a_lower_coefficient_moves_the_dip_up():
    assert [tax.coefficient(date(y, 6, 1)) for y in (2027, 2026, 2029)] == list(TAX_GRID_LAWS)
    pool = np.random.default_rng(4).normal(0, [0.07, 0.03], (120, 2))
    pool -= pool.mean(axis=0)
    dip = {}
    for law in TAX_GRID_LAWS:
        g = worth.tax_grid(pool, 3.6, 0.24, np.random.default_rng(1), prices=range(30_000, 70_000, 5_000), names=["S1"],
                           share=0.5, n_paths=2_000, tax_law=law, start=pd.Period("2026-12", "M"))
        dip[law[0]] = g.loc[g["tail_pct"].idxmin(), "price_pln"]
    assert dip[0.68] >= dip[0.74] >= dip[0.85] and dip[0.68] > dip[0.85]


def test_state_uses_only_the_past():
    panel = _panel()
    s1 = worth.state(panel, pd.Period("2010-01", "M"))
    p2 = panel.copy()
    p2.loc[pd.Period("2010-01", "M"):, "copper_pln"] *= 3
    assert worth.state(p2, pd.Period("2010-01", "M")) == s1


def test_block_interval_covers_mean():
    x = np.random.default_rng(1).normal(2.0, 1.0, 120)
    lo, hi = worth.block_interval(x, np.random.default_rng(2))
    assert lo < x.mean() < hi


def test_book_payoffs():
    assert book._leg_payoff("put", "bought", 6000, 5000) == 1000
    assert book._leg_payoff("call", "sold", 8000, 9000) == -1000
    assert book._leg_payoff("forward", "sold", 6000, 5500) == 500
    assert book._leg_payoff("option", "bought", float("nan"), 5000) == 0


# ---------------------------------------------------------------- data and guard
def test_parse_world_bank_and_nbp():
    sheet = pd.DataFrame([["title"] + [None] * 2, [None] * 3, [None] * 3, ["Updated"] + [None] * 2,
                          [None, "Aluminum", "Copper"], [None, "($/mt)", "($/mt)"],
                          ["2026M10", 2_900, 14_508], ["2026M11", 2_850, 13_109]])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf) as w:
        sheet.to_excel(w, sheet_name="Monthly Prices", header=False, index=False)
    s = data.parse_world_bank(buf.getvalue())
    assert s.loc[pd.Period("2026-11", "M")] == 13_109
    nbp = json.dumps({"rates": [{"effectiveDate": "2026-12-18", "mid": 4.1458}]}).encode()
    assert data.parse_nbp(nbp).iloc[0] == 4.1458


def test_positions_schema(tmp_path):
    f = tmp_path / "p.csv"
    cols = ",".join(data.POSITION_COLUMNS)
    good = "Q1 2026,2026-03-31,Q1-01,2026-04,2026-06,copper,collar,put,bought,9500,6000,t,-120,report,\n"
    f.write_text(cols + "\n" + good)
    assert len(data.load_positions(f)) == 1
    f.write_text(cols + "\n" + good.replace(",put,", ",cap,"))
    with pytest.raises(ValueError):
        data.load_positions(f)
    f.write_text(cols + "\n" + good.replace("2026-04,2026-06", "2026-01,2026-06"))
    with pytest.raises(ValueError):
        data.load_positions(f)  # settles before the report date


def test_score_once(tmp_path):
    guard.mark_scored("holdout", results=tmp_path)
    with pytest.raises(guard.AlreadyScored):
        guard.require_unscored("holdout", results=tmp_path)
    guard.require_unscored("holdout", force=True, results=tmp_path)
