import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("squeeze_up", Path(__file__).resolve().parent.parent / "scripts/run_squeeze_up.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def flat(n=1000, k=3):
    return np.full((n, k), 100.0), np.full((n, k), 1e6), np.zeros((n, k))


def test_roll_is_a_trailing_sum_with_the_current_row():
    x = np.arange(5.0)[:, None]
    assert np.isnan(R.roll(x, 3)[1, 0]) and R.roll(x, 3)[2, 0] == 3 and R.roll(x, 3)[4, 0] == 9


def test_the_signal_needs_the_rise_and_the_shorts_paying():
    c, v, f = flat()
    c[800:, 0] = 125
    c[800:, 1] = 125
    f[790, 0] = -6e-4
    f[790, 2] = -6e-4
    f[790, 1] = 1e-4
    ok, m = R.masks(c, v, f)
    assert ok[800].all()
    hit = np.flatnonzero(m["rule"][:, 0])
    assert hit[0] == 800 and hit[-1] == 813                    # the settlement of bar 790 leaves the 24 hours after bar 813
    assert not m["rule"][:, 1:].any() and m["up, longs pay"][801, 1] and m["not up, shorts pay"][800, 2]


def test_events_wait_for_the_end_of_the_trade():
    m = np.zeros((400, 1), bool)
    m[100:260] = True
    assert R.events(m, 50, 327) == [(0, 100), (0, 173), (0, 246)]


def test_a_trade_by_hand():
    c, v, f = flat()
    ok = np.ones(c.shape, bool)
    c[801:, 0] = 110                                           # in at bar 801, after the jump
    c[873:, 0] = 121                                           # out at bar 873: +10%
    c[873:, 1] = 102                                           # the basket is coins 1 and 2: +1%
    f[802, 0] = -1e-2                                          # settles at the entry: not received
    f[803, 0] = -1e-3
    f[873, 0] = -2e-3
    f[874, 0] = -5e-2                                          # after the exit
    f[850, 1] = 4e-4                                           # the short of the basket receives half of it
    t, skipped = R.trades([(0, 800)], c, f, ok)
    r = t.iloc[0]
    assert skipped == 0 and r.price == pytest.approx(0.10) and r.fund == pytest.approx(3e-3)
    assert r.basket == pytest.approx(0.01) and r.basket_fund == pytest.approx(2e-4)
    assert r.gross == pytest.approx(0.10 + 0.003 - 0.01 + 0.0002)


def test_a_coin_that_stops_trading_leaves_at_its_last_price_and_a_dead_entry_is_skipped():
    c, v, f = flat()
    ok = np.ones(c.shape, bool)
    c[820, 0] = 60
    c[821:, 0] = np.nan
    t, _ = R.trades([(0, 800)], c, f, ok)
    assert t.price[0] == pytest.approx(-0.4)
    assert t.dead[0] and R.trades([(0, 820), (1, 800)], c, f, ok)[1] == 1


def test_tstat_by_hand():
    m, t, crit, g = R.tstat([1, 3, -1, 1], [0, 0, 1, 1])
    assert (m, g) == (1, 2) and t == pytest.approx(1 / (np.sqrt((2**2 + 2**2) * 2) / 4)) and crit > 12


@pytest.mark.parametrize("mean,se,recent,word", [(130, 60, 10, "PASS"), (130, 60, -1, "OPEN"), (60, 60, 5, "OPEN"), (-10, 60, 5, "KILLED"), (5, 60, 5, "KILLED")])
def test_verdict(mean, se, recent, word):
    assert R.verdict({"mean_bp": mean, "t": mean / se, "crit": 1.97}, {"mean_bp": recent}) == word


def test_load_puts_a_settlement_on_the_bar_that_opens_with_it_and_leaves_shares_out(tmp_path):
    k, fd = tmp_path / "k", tmp_path / "f"
    k.mkdir()
    fd.mkdir()
    t = R.ms("2024-01-01") + np.arange(800) * R.H
    for s in ("AAAUSDT", "AAPLUSDT"):
        pd.DataFrame({"t": t, "close": 5.0, "volume": np.r_[np.ones(799), 0], "quote_volume": 7.0}).to_parquet(k / f"{s}.parquet")
        pd.DataFrame({"t": [t[8] + 3, t[16]], "rate": [1e-4, 2e-4]}).to_parquet(fd / f"{s}.parquet")
    grid, names, _, c, v, f = R.load([(k, fd)], "2024-01-01", "2024-02-04")
    assert names == ["AAAUSDT"] and f[8, 0] == 1e-4 and f[16, 0] == 2e-4 and f.sum() == pytest.approx(3e-4)
    assert np.isnan(c[799, 0]) and v[799, 0] == 0 and c[798, 0] == 5


def test_eligible_boundaries():
    c, v, _ = flat(1000, 4)
    c[850:853, 1] = np.nan                                     # 3 of the last 168 hours missing: 98.2%, allowed
    c[850:854, 2] = np.nan                                     # 4 missing: 97.6%, not allowed
    c[400:424, 3] = np.nan                                     # 24 of the last 744 missing: 720 left, not enough
    ok = R.eligible(c, v)
    assert ok[900].tolist() == [True, True, False, False] and not ok[742].any() and ok[743, 0]


def test_the_month_is_720_hours_and_the_basket_is_chosen_at_the_signal():
    c, v, f = flat()
    c[80:, 0] = 125
    f[790, 0] = -6e-4
    assert R.masks(c, v, f)[1]["rule"][799, 0] and not R.masks(c, v, f)[1]["rule"][800, 0]
    ok = np.ones(c.shape, bool)
    ok[800, 2] = False
    c[873:, 1], c[873:, 2] = 102, 150
    assert R.trades([(0, 800)], c, f, ok)[0].basket[0] == pytest.approx(0.02)


def test_the_funding_bar_is_strict():
    c, v, f = flat()
    c[780:, 0] = 125
    f[790, 0] = R.FUND
    assert not R.masks(c, v, f)[1]["rule"].any()


def test_read_charges_four_fills_and_counts_dead_exits():
    t = pd.DataFrame({"j": [0, 1, 0], "i": [0, 200, 400], "price": [0.0, -0.1, 0.0], "fund": 0.0, "basket": 0.0, "basket_fund": 0.0,
                      "n_basket": 5, "dead": [False, True, False], "no_funding": [True, False, False], "gross": [0.0, 0.0, 0.03]})
    r = R.read(t, np.arange(500) * R.H, ["A", "B"])
    assert r["mean_bp"] == pytest.approx(100 - 56) and r["one_x_bp"] == pytest.approx(100 - 28) and r["three_x_bp"] == pytest.approx(100 - 84)
    assert r["dead_exits"] == 1 and r["dead_at_half_bp"] == pytest.approx(44 - 4000 / 3) and r["trades_without_funding"] == 1


def test_the_critical_value_itself_passes():
    assert R.verdict({"mean_bp": 100, "t": 2.0, "crit": 2.0}, {"mean_bp": 1}) == "PASS"
