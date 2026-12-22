"""R573's rule on prices built by hand."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("big_trend", ROOT / "scripts/run_big_trend.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def hours(start, prices):
    return pd.Series(np.asarray(prices, float), index=pd.date_range(start, periods=len(prices), freq="h"))


def test_the_signal_ends_before_midnight_and_the_fill_comes_an_hour_later():
    h = hours("2015-01-01", 100 + np.arange(96) * 0.1)
    fill, close = B.daily(h)
    assert close["2015-01-02"] == h["2015-01-01 23:00"] and fill["2015-01-02"] == h["2015-01-02 00:00"]
    late = h.drop(pd.date_range("2015-01-03 00:00", periods=3, freq="h"))
    assert B.daily(late)[0]["2015-01-03"] == h["2015-01-03 03:00"]
    gone = h.drop(pd.date_range("2015-01-03 00:00", periods=6, freq="h"))
    assert np.isnan(B.daily(gone)[0]["2015-01-03"])
    off = h[h.index.normalize() != "2015-01-02"]
    assert np.isnan(B.daily(off)[1]["2015-01-03"]) and B.daily(off)[1]["2015-01-04"] == h["2015-01-03 23:00"]


def test_a_bad_print_is_dropped_and_a_real_fall_is_kept():
    p = np.full(96, 100.0)
    p[24] = 500
    assert B.daily(hours("2015-01-01", p))[0]["2015-01-02"] == 100
    p = np.r_[np.full(24, 100.0), np.full(72, 60.0)] + np.arange(96) * 1e-3
    h = hours("2015-01-01", p)
    assert B.daily(h)[0]["2015-01-02"] == h["2015-01-02 03:00"]          # believed once three of the five hours before agree
    p = np.full(96, 100.0)
    p[23] = 130
    a = B.daily(hours("2015-01-01", p))[1]["2015-01-02"]
    p[24:27] = 130
    assert a == B.daily(hours("2015-01-01", p))[1]["2015-01-02"] == 100  # what comes after midnight does not change the signal
    p[23:27] = 124
    assert B.daily(hours("2015-01-01", p))[1]["2015-01-02"] == 124


def walk(n=140, seed=1, drift=0.0):
    r = np.random.default_rng(seed).normal(drift, 0.02, n)
    d = pd.date_range("2015-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(r)), index=d)


@pytest.mark.parametrize("drift,side", [(0.0, 0), (0.03, 1), (-0.03, -1)])
def test_one_position_by_hand(drift, side):
    c = walk(drift=drift)
    f = c * 1.001
    y, pos = B.book(pd.DataFrame({"A": f}), pd.DataFrame({"A": c}))
    d = c.index[100]
    lc = np.log(c)
    sd = lc.diff()[:d].iloc[-30:].std(ddof=1)
    z = np.mean([np.clip((lc[d] - lc[d - pd.Timedelta(days=k)]) / sd / np.sqrt(k), -2, 2) for k in (7, 14, 28, 56)])
    assert z * side > 1.5 or side == 0                       # the strong moves reach the cut at 2
    w = z * 0.10 / np.sqrt(365) / sd
    assert pos.A[d] == pytest.approx(w)
    n = d + pd.Timedelta(days=1)
    before = pos.A[d - pd.Timedelta(days=1)]
    r = f[n] / f[d] - 1
    assert y.gross[d] == pytest.approx(w * r)
    assert y.cost[d] == pytest.approx(7e-4 * abs(w - before))
    assert y.funding[d] == pytest.approx(-6e-4 * max(w, 0))
    assert y["size"][d] == pytest.approx(abs(w)) and y.long[d] + y.short[d] == pytest.approx(y.gross[d]) and (y.long[d] == 0 or w > 0)
    assert y.hold[d] == pytest.approx(0.10 / np.sqrt(365) / sd * (r - 6e-4))
    assert y.index[0] == c.index[56] and y.cost.iloc[0] == pytest.approx(7e-4 * abs(pos.A.iloc[56])) and y.index[-1] == c.index[-2]


def test_the_last_fill_of_a_coin_closes_it():
    c, e = walk(200), walk(200, 2)
    e.iloc[150:] = np.nan
    y, pos = B.book(pd.DataFrame({"A": c, "E": e}), pd.DataFrame({"A": c, "E": e}))
    assert pos.E.iloc[148] != 0 and (pos.E.iloc[149:] == 0).all() and pos.A.iloc[160] != 0 and pos.A.iloc[199] == 0


def test_a_coin_without_a_trade_that_night_does_not_change_the_other_one():
    c, e = walk(200), walk(200, 2)
    f = pd.DataFrame({"A": c, "E": e})
    g = f.copy()
    g.loc[g.index[180], "E"] = np.nan
    assert B.book(g, f)[1].A.iloc[180] == B.book(f, f)[1].A.iloc[180]


def test_nothing_later_changes_a_position():
    c = walk()
    k = c.copy()
    k.iloc[101:] *= 3
    a, b = (B.book(pd.DataFrame({"A": x}), pd.DataFrame({"A": x}))[1] for x in (c, k))
    assert np.allclose(a.iloc[:101], b.iloc[:101]) and not np.allclose(a.iloc[102:], b.iloc[102:])


def test_a_day_without_a_fill_keeps_the_position_and_its_return():
    c = walk()
    f = c.copy()
    f.iloc[100] = np.nan
    y, pos = B.book(pd.DataFrame({"A": f}), pd.DataFrame({"A": c}))
    assert pos.A.iloc[100] == pos.A.iloc[99]
    i = list(y.index).index(c.index[99])
    assert y.gross.iloc[i] == 0 and y.gross.iloc[i + 1] == pytest.approx(pos.A.iloc[99] * (c.iloc[101] / c.iloc[99] - 1)) and y.cost.iloc[i + 1] == 0


def test_never_short_keeps_the_longs_and_drops_the_rest():
    c = walk()
    d = pd.DataFrame({"A": c})
    (y, pos), (z, only) = B.book(d, d), B.book(d, d, pay=0.0, short=False)
    assert (pos.A < 0).any() and np.allclose(only.A, pos.A.clip(lower=0)) and np.allclose(z.gross, y.long) and (z.funding == 0).all() and np.allclose(z.hold, B.book(d, d, pay=0.0)[0].hold) and z.hold.sum() > y.hold.sum()


def test_two_coins_share_the_risk_once_both_are_alive():
    c = walk(200)
    e = walk(200, 2)
    e.iloc[:80] = np.nan
    _, one = B.book(pd.DataFrame({"A": c}), pd.DataFrame({"A": c}))
    _, two = B.book(pd.DataFrame({"A": c, "E": e}), pd.DataFrame({"A": c, "E": e}))
    assert two.A.iloc[100] == pytest.approx(one.A.iloc[100]) and two.A.iloc[180] == pytest.approx(one.A.iloc[180] / np.sqrt(2)) and two.E.iloc[100] == 0 and two.E.iloc[180] != 0


def test_a_market_that_travels_pays_and_one_that_returns_costs():
    d = pd.date_range("2015-01-01", periods=600)
    noise = np.random.default_rng(3).normal(0, 0.01, 600)
    up = pd.Series(100 * np.exp(np.cumsum(noise + 0.02 * np.sign(np.sin(np.arange(600) / 40)))), index=d)
    back = pd.Series(100 * np.exp(0.2 * np.sin(np.arange(600) * 2 * np.pi / 20) + noise), index=d)
    assert B.describe(B.book(pd.DataFrame({"A": up}), pd.DataFrame({"A": up}))[0])["bp_day_1x"] > 5
    assert B.describe(B.book(pd.DataFrame({"A": back}), pd.DataFrame({"A": back}))[0])["bp_day_1x"] < 0


def test_what_is_beyond_holding():
    h = np.array([1.0, 2, 3, 4, 5, 6])
    e = np.array([1.0, -1, 0, 0, -1, 1]) / 10
    m = 0.5 + 2 * h + e
    a, t, k = B.beyond(m, h)
    x = np.c_[np.ones(6), h]
    inv = np.linalg.inv(x.T @ x)
    v = sum(e[i] ** 2 * np.outer(inv @ x[i], inv @ x[i]) for i in range(6)) * 6 / 4
    assert (a, k) == (pytest.approx(0.5), pytest.approx(2)) and t == pytest.approx(0.5 / np.sqrt(v[0, 0]))


@pytest.mark.parametrize("a,t,m2,w", [(0.01, 1.7, 2, "PASS"), (0.01, 1.6, 2, "OPEN"), (0.01, 1.7, -1, "OPEN"), (-0.001, -0.2, 2, "KILLED"), (-0.001, -0.1, 2, "OPEN"), (0.001, 0.5, 2, "OPEN"), (-0.02, -3, 2, "KILLED")])
def test_the_words(a, t, m2, w):
    """-0.001 at t -0.2 is an error of 0.005: the seen 0.009 is two of them away, killed; at t -0.1 it is one away, open; above zero is never killed."""
    assert B.word({"beyond_holding_a_month": a, "t_beyond_holding": t, "crit": 1.66, "bp_day_2x": m2}) == w


def test_describe_counts_costs_once_twice_three_times():
    d = pd.date_range("2015-01-01", periods=120)
    y = pd.DataFrame({"gross": np.random.default_rng(1).normal(2e-3, 1e-3, 120), "funding": -1e-4, "cost": 2e-4, "size": 1.0, "long": 0.0, "short": 0.0, "hold": np.random.default_rng(2).normal(0, 1e-3, 120)}, index=d)
    r = B.describe(y)
    g = y.gross.mean() * 1e4
    assert [r["bp_day_1x"], r["bp_day_2x"], r["bp_day_3x"]] == [pytest.approx(g - 3), pytest.approx(g - 5), pytest.approx(g - 7)]
    m = (y.gross + y.funding - y.cost).groupby(d.strftime("%Y-%m")).sum()
    assert r["crit"] == pytest.approx(2.92, abs=0.001)       # one-sided 5%, two degrees of freedom
    assert r["bp_day_without_best_month"] == pytest.approx(1e4 * (m.sum() - m.max()) / 120) and r["months"] == 4 and r["best_month_share"] == pytest.approx(m.max() / m.sum())


def test_the_read_runs_once_on_the_two_coins(tmp_path, monkeypatch):
    import sys
    sys.path.insert(0, str(ROOT))
    import lab.prereg
    monkeypatch.setattr(lab.prereg, "verify", lambda p: None)
    monkeypatch.setattr(B, "EXP", tmp_path / "e")
    (tmp_path / "e").mkdir()
    import hashlib
    (tmp_path / "e/PREREG.md").write_text(" ".join(hashlib.sha256(q.read_bytes()).hexdigest() for q in (Path(B.__file__), ROOT / "tests/test_big_trend.py")))
    data = tmp_path / "d"
    data.mkdir()
    for i, k in enumerate(B.MAIN + B.REST):
        n = 24 * (400 - 10 * i)
        t = pd.date_range("2016-01-01", periods=n, freq="h")
        p = 100 * np.exp(np.cumsum(np.random.default_rng(i).normal(0, 0.004, n)))
        pd.DataFrame({"t": (t - pd.Timestamp(0)) // pd.Timedelta(seconds=1), "close": p, "volume": 1}).to_csv(data / f"{k}.csv", index=False)
    B.frozen(data)
    r = json.loads((tmp_path / "e/results/decision.json").read_text())
    y = B.book(*B.load(data, ("BTC", "ETH")))[0]
    z = B.book(*B.load(data, ("BTC", "ETH")), pay=0.0, short=False)[0]
    assert r["never short, coins held, 25 bp a fill"]["bp_day_1x"] == pytest.approx(1e4 * float((z.gross - z.cost * 25 / 7).mean()))
    assert r["BTC and ETH"]["bp_day_1x"] == pytest.approx(1e4 * float((y.gross + y.funding - y.cost).mean())) and r["decision"] == B.word(r["BTC and ETH"]) and len(r["sha256"]) == 12
    with pytest.raises(FileExistsError):
        B.frozen(data)
