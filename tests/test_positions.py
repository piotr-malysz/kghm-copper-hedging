import pandas as pd
import pytest

from cuhedge import data, validate


@pytest.fixture(scope="module")
def pos():
    return data.load_positions()


def test_positions_cover_every_quarter_from_2008(pos):
    reports = set(pos["as_of"].dt.to_period("Q").astype(str))
    expected = {str(p) for p in pd.period_range("2008Q1", "2026Q3", freq="Q")}
    assert expected <= reports
    assert {"2005Q4", "2006Q4", "2007Q4"} <= reports


def test_legs_of_a_structure_share_volume_and_period(pos):
    g = pos[pos["structure"] != "none"].groupby("structure_id")
    assert (g["volume"].nunique() == 1).all()
    assert (g["settle_from"].nunique() == 1).all() and (g["settle_to"].nunique() == 1).all()
    legs = g.size()
    sizes = pos.groupby("structure_id")["structure"].first().map(
        {"seagull": 3, "collar": 2, "put spread": 2, "synthetic put": 2}).fillna(1)
    assert (legs == sizes[legs.index]).all()


def test_seagull_sold_put_below_bought_put(pos):
    s = pos[pos["structure"] == "seagull"].pivot_table(index="structure_id", columns=["leg", "side"], values="strike")
    assert (s[("put", "sold")] < s[("put", "bought")]).all()


def test_collar_put_below_call(pos):
    s = pos[pos["structure"] == "collar"].pivot_table(index="structure_id", columns="leg", values="strike")
    assert (s["put"] < s["call"]).all()


def test_settled_by_month_reads_last_snapshot():
    rows = []
    for as_of, vol in (("2020-03-31", 30.0), ("2020-06-30", 60.0)):
        rows.append({"as_of": pd.Timestamp(as_of), "structure_id": as_of, "structure": "put", "leg": "put",
                     "side": "bought", "settle_from": pd.Timestamp("2020-07-01"), "settle_to": pd.Timestamp("2020-12-01"),
                     "volume": vol})
    by_m = validate.settled_by_month(pd.DataFrame(rows))
    assert by_m[pd.Period("2020-07", "M")] == pytest.approx(10.0)  # 60 t over six months, from the June report
    assert by_m[pd.Period("2020-05", "M")] == 0.0


def test_monthly_output_uses_quarters_when_given():
    rep = pd.DataFrame({"year": [2020] * 4, "period": ["Q1", "Q2", "Q3", "Q4"], "item": ["cu_in_concentrate"] * 4,
                        "value": [90.0, 99.0, 102.0, 105.0], "unit": ["kt"] * 4, "source": [""] * 4})
    q = validate.monthly_output(rep, 2020)
    assert q.iloc[0] == pytest.approx(30000) and q.iloc[-1] == pytest.approx(35000)
    assert q.sum() == pytest.approx(396000)
