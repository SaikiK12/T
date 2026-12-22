import importlib.util
from pathlib import Path

import numpy as np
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
    assert R.trades([(0, 820)], c, f, ok)[1] == 1


def test_tstat_by_hand():
    m, t, crit, g = R.tstat([1, 3, -1, 1], [0, 0, 1, 1])
    assert (m, g) == (1, 2) and t == pytest.approx(1 / (np.sqrt((2**2 + 2**2) * 2) / 4)) and crit > 12


@pytest.mark.parametrize("mean,se,recent,word", [(130, 60, 10, "PASS"), (130, 60, -1, "OPEN"), (60, 60, 5, "OPEN"), (-10, 60, 5, "KILLED"), (5, 60, 5, "KILLED")])
def test_verdict(mean, se, recent, word):
    assert R.verdict({"mean_bp": mean, "t": mean / se, "crit": 1.97}, {"mean_bp": recent}) == word
