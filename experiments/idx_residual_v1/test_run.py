"""Hand-computed tests for run.py (synthetic data only; no market data is read)."""
import numpy as np
import pandas as pd
import pytest

import run as r

UTC = "UTC"


def bars(times, closes, iid=1):
    idx = pd.DatetimeIndex(pd.to_datetime(times, utc=True))
    return pd.DataFrame({"close": closes, "instrument_id": iid, "volume": 1}, index=idx)


def test_price_at_uses_bar_end_and_staleness():
    b = bars(["2026-03-02 14:00", "2026-03-02 14:04"], [100.0, 101.0])
    g = pd.DatetimeIndex(pd.to_datetime(["2026-03-02 14:00", "2026-03-02 14:01", "2026-03-02 14:05",
                                         "2026-03-02 14:11"], utc=True))
    p = r.price_at(b, g)
    assert np.isnan(p.close.iloc[0])                 # the 14:00 bar closes at 14:01, not before
    assert p.close.iloc[1] == 100.0                  # at 14:01: the 14:00 bar
    assert p.close.iloc[2] == 101.0                  # at 14:05: the 14:04 bar
    assert np.isnan(p.close.iloc[3])                 # 14:11 - 14:05 = 6 min > 5 min: stale


def test_returns_nan_across_roll():
    px = pd.DataFrame({"close": [100.0, 101.0, 103.0], "iid": [1.0, 1.0, 2.0]},
                      index=pd.date_range("2026-03-02 14:00", periods=3, freq="5min", tz=UTC))
    ret = r.five_min_returns(px)
    assert np.isnan(ret.iloc[0])
    assert ret.iloc[1] == pytest.approx(1e4 * np.log(101 / 100))
    assert np.isnan(ret.iloc[2])                     # instrument changed


def synth(n, seed=0, b=(1.3, -0.1), rev=0.0):
    rng = np.random.default_rng(seed)
    es, zn = rng.normal(0, 10, n), rng.normal(0, 3, n)
    e = rng.normal(0, 3, n)
    nq = b[0] * es + b[1] * zn + e
    nq[1:] -= rev * e[:-1]                           # rev = 1: the residual reverses fully in the next 5 minutes
    idx = pd.date_range("2026-03-02 14:00", periods=n, freq="5min", tz=UTC)
    return pd.DataFrame({"NQ": nq, "ES": es, "ZN": zn}, index=idx)


def test_signals_fit_uses_only_rows_before_T():
    R = synth(40)
    R.iloc[-1] = [500.0, 0.0, 0.0]                   # an outlier at the last T
    S = r.signals(R, window=30)
    w = R.iloc[-31:-1]
    b, *_ = np.linalg.lstsq(w[["ES", "ZN"]].values, w.NQ.values, rcond=None)
    assert S.b_es.iloc[-1] == pytest.approx(b[0])
    assert S.b_zn.iloc[-1] == pytest.approx(b[1])
    assert S.gap.iloc[-1] == pytest.approx(500.0)    # ES and ZN are 0 at T, so the gap is NQ's move
    res = np.abs(w.NQ.values - w[["ES", "ZN"]].values @ b)
    srt = np.sort(res)
    pos = 0.9 * (len(res) - 1)                       # 0-based position of the rank 1 + 0.9 x (n - 1)
    lo = int(np.floor(pos))
    assert S.q.iloc[-1] == pytest.approx(srt[lo] + (pos - lo) * (srt[lo + 1] - srt[lo]))
    assert len(S) == 10


def test_signals_quantile_is_the_reels_rank():
    res = np.arange(1, 664, dtype=float)             # 663 residuals 1..663
    assert np.quantile(res, 0.9, method="linear") == pytest.approx(1 + 0.9 * 662)


def test_signals_skip_incomplete_rows():
    R = synth(40)
    R.iloc[5, 1] = np.nan
    S = r.signals(R, window=30)
    assert len(S) == 9                               # 39 complete rows, 30 in the first window


def test_leg_cost_bp():
    assert r.leg_cost_bp(25000.0, "NQ", "micro") == pytest.approx((0.745 + 0.603) / 25000 * 1e4)
    assert r.leg_cost_bp(5000.0, "ES", "emini", 2) == pytest.approx(2 * (0.25 + 2 * 2.236 / 50) / 5000 * 1e4)


def one_minute(times, nq, es, iid_nq=1.0, iid_es=1.0, zn=None):
    idx = pd.DatetimeIndex(pd.to_datetime(times, utc=True))
    zn = [110.0] * len(idx) if zn is None else zn
    return pd.DataFrame({"NQ_close": nq, "NQ_iid": iid_nq, "ES_close": es, "ES_iid": iid_es, "ZN_close": zn,
                         "ZN_iid": 1.0}, index=idx)


def test_trades_sign_hedge_and_cost():
    T0 = pd.Timestamp("2026-03-02 15:00", tz=UTC)    # 10:00 ET, inside RTH
    S = pd.DataFrame({"b_es": [1.5, 1.5], "b_zn": [0.0, 0.0], "gap": [-6.0, 2.0], "q": [5.0, 5.0]},
                     index=pd.DatetimeIndex([T0, T0 + pd.Timedelta(minutes=5)]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6)], [25000.0, 25010.0],
                   [5000.0, 4999.0])
    out = r.trades(S, P, lag=1, hold=5, tier="micro", rth=True)
    assert len(out) == 1                              # the second signal is under its threshold
    rn, re = 1e4 * np.log(25010 / 25000), 1e4 * np.log(4999 / 5000)
    assert out.d.iloc[0] == 1                         # NQ below its fit: buy NQ
    assert out.gross.iloc[0] == pytest.approx(rn - 1.5 * re)
    c = (0.745 + 0.603) / 25000 * 1e4 + 1.5 * (0.25 + 1.206 / 5) / 5000 * 1e4
    assert out.net1.iloc[0] == pytest.approx(out.gross.iloc[0] - c)
    assert out.net3.iloc[0] == pytest.approx(out.gross.iloc[0] - 3 * c)


def test_trades_lag_zero_enters_at_T():
    T0 = pd.Timestamp("2026-03-02 15:00", tz=UTC)
    S = pd.DataFrame({"b_es": [1.0], "b_zn": [0.0], "gap": [-6.0], "q": [5.0]}, index=pd.DatetimeIndex([T0]))
    P = one_minute([T0, T0 + pd.Timedelta(minutes=5)], [25000.0, 25005.0], [5000.0, 5000.0])
    out = r.trades(S, P, lag=0, hold=5)
    assert out.gross.iloc[0] == pytest.approx(1e4 * np.log(25005 / 25000))


def test_trades_short_side_and_rth_filter():
    T0 = pd.Timestamp("2026-03-02 15:00", tz=UTC)
    late = pd.Timestamp("2026-03-02 21:00", tz=UTC)  # 16:00 ET: outside RTH
    S = pd.DataFrame({"b_es": [1.0, 1.0], "b_zn": [0.0, 0.0], "gap": [7.0, 7.0], "q": [5.0, 5.0]},
                     index=pd.DatetimeIndex([T0, late]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6), late + pd.Timedelta(minutes=1),
                    late + pd.Timedelta(minutes=6)], [25000.0, 24990.0, 1.0, 1.0], [5000.0, 5000.0, 1.0, 1.0])
    out = r.trades(S, P, lag=1, hold=5, rth=True)
    assert len(out) == 1 and out.d.iloc[0] == -1
    assert out.gross.iloc[0] == pytest.approx(-1e4 * np.log(24990 / 25000))
    assert len(r.trades(S, P, lag=1, hold=5, rth=False)) == 2


def test_rth_edges():
    days = ["2026-03-02 14:30", "2026-03-02 14:35", "2026-03-02 20:50", "2026-03-02 20:55"]  # 09:30, 09:35, 15:50, 15:55 ET
    T = pd.DatetimeIndex(pd.to_datetime(days, utc=True))
    S = pd.DataFrame({"b_es": 1.0, "b_zn": 0.0, "gap": 7.0, "q": 5.0}, index=T)
    times = sorted(set(list(T + pd.Timedelta(minutes=1)) + list(T + pd.Timedelta(minutes=6))))
    P = one_minute(times, [25000.0] * len(times), [5000.0] * len(times))
    out = r.trades(S, P, rth=True)
    assert len(out) == 2                              # 09:35 and 15:50 only


def test_trades_drop_roll_inside_hold():
    T0 = pd.Timestamp("2026-03-02 15:00", tz=UTC)
    S = pd.DataFrame({"b_es": [1.0], "b_zn": [0.0], "gap": [7.0], "q": [5.0]}, index=pd.DatetimeIndex([T0]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6)], [25000.0, 24990.0],
                   [5000.0, 5000.0], iid_nq=[1.0, 2.0])
    assert len(r.trades(S, P)) == 0


def test_cluster_t_by_hand():
    m, se, t, G = r.cluster_t([1.0, 3.0, -1.0, 5.0], ["a", "a", "b", "b"])
    assert m == 2.0 and G == 2 and se == 0.0          # group sums 4 and 4 around a mean of 2 x 2
    m, se, t, G = r.cluster_t([1.0, 2.0, 3.0], ["a", "b", "c"])
    assert se == pytest.approx(np.sqrt(2.0) / 3 * np.sqrt(1.5))
    assert t == pytest.approx(2.0 / se)


def frame(gross, net1, net2, months, gross3=None, week=None):
    n = len(gross)
    return pd.DataFrame({"gross": gross, "net1": net1, "net2": net2, "month": months,
                         "gross3": gross if gross3 is None else gross3,
                         "week": [f"w{i}" for i in range(n)] if week is None else week})


def test_decide_verdicts():
    rng = np.random.default_rng(1)
    n = 400
    months = [f"2026-{1 + i % 10:02d}" for i in range(n)]
    g = rng.normal(3.0, 1.0, n)
    assert r.decide(frame(g, g - 1.4, g - 2.8, months)) == "PASS"
    assert r.decide(frame(g, g - 3.5, g - 7.0, months)) == "COST-DEAD"
    assert r.decide(frame(-g, -g - 1.4, -g - 2.8, months)) == "CONTINUATION"
    z = rng.normal(0.0, 1.0, n)
    assert r.decide(frame(z, z - 1.4, z - 2.8, months)) == "NULL"
    g2 = rng.normal(1.6, 1.0, n)                     # net 1x significant, 2x below 0
    assert r.decide(frame(g2, g2 - 1.0, g2 - 2.0, months)) == "FRAGILE"
    g3 = rng.normal(0.3, 2.0, n)                     # gross t about 3, net 1x slightly above 0, t < 2
    assert r.decide(frame(g3, g3 - 0.25, g3 - 0.5, months)) == "LEAN"
    assert r.decide(frame(g[:0], g[:0], g[:0], [])) == "NO-DATA"


def test_decide_one_month_carries():
    months = ["2026-01"] * 40 + [f"2026-{2 + i % 9:02d}" for i in range(360)]
    g = np.r_[np.full(40, 30.0), np.random.default_rng(2).normal(0.0, 1.0, 360)]
    assert r.decide(frame(g, g - 1.0, g - 2.0, months)) == "FRAGILE"


def hedged_next(R, S):
    sig = S[S.gap.abs() >= S.q]
    nxt = R.reindex(sig.index + pd.Timedelta(minutes=5))
    return -np.sign(sig.gap.values) * (nxt.NQ.values - sig.b_es.values * nxt.ES.values - sig.b_zn.values *
                                       nxt.ZN.values)


def test_reversion_is_seen_and_noise_is_not():
    R = synth(3000, seed=3, rev=1.0)
    assert np.nanmean(hedged_next(R, r.signals(R, window=300))) > 3.0   # full reversion of a >= P90 residual
    R0 = synth(3000, seed=3, rev=0.0)
    assert abs(np.nanmean(hedged_next(R0, r.signals(R0, window=300)))) < 0.6


def test_threshold_filters_a_tradable_signal():
    T0 = pd.Timestamp("2026-03-02 15:00", tz=UTC)
    S = pd.DataFrame({"b_es": [1.0], "b_zn": [0.0], "gap": [4.99], "q": [5.0]}, index=pd.DatetimeIndex([T0]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6)], [25000.0, 24990.0],
                   [5000.0, 5000.0])
    assert len(r.trades(S, P)) == 0                   # |gap| under q: no trade although prices exist
    S.loc[T0, "gap"] = 5.0
    assert len(r.trades(S, P)) == 1                   # at q: a trade


def months_frame(month_sums, per=40, seed=4):
    rng = np.random.default_rng(seed)
    net, months = [], []
    for i, s in enumerate(month_sums):
        x = rng.normal(0.0, 0.05, per)
        net += list(x - x.mean() + s / per)
        months += [f"2026-{i + 1:02d}"] * per
    net = np.array(net)
    return frame(net + 1.0, net, net, months)                    # net2 = net1: 2x stays above 0 when 1x does


def test_decide_needs_most_months_positive():
    f = months_frame([40, 40, 40, -1, -1, -1, -1, -1, -1, -1])   # 3 of 10 positive, best 40 / 113 = 0.35
    f["net2"] = f.net1                                            # 2x above 0
    assert r.decide(f) == "FRAGILE"
    g = months_frame([12, 12, 12, 12, 12, 12, 12, -1, -1, -1])   # 7 of 10 positive, best 12 / 81 = 0.15
    g["net2"] = g.net1
    assert r.decide(g) == "PASS"


def test_decide_one_month_share():
    f = months_frame([60, 8, 8, 8, 8, 8, 8, 8, 8, 8])            # all positive, best 60 / 132 = 0.45
    f["net2"] = f.net1
    assert r.decide(f) == "FRAGILE"


def test_decide_moderate_continuation():
    rng = np.random.default_rng(5)
    n = 400
    g = rng.normal(-0.4, 2.0, n)                                  # gross t about -4
    months = [f"2026-{1 + i % 10:02d}" for i in range(n)]
    assert r.decide(frame(g, g - 1.4, g - 2.8, months)) == "CONTINUATION"


def test_fit_rows_keep_regular_hours_only():
    idx = pd.DatetimeIndex(pd.to_datetime(["2026-03-02 14:30", "2026-03-02 14:35", "2026-03-02 21:00",
                                           "2026-03-02 21:05", "2026-03-07 15:00"], utc=True))  # 09:30, 09:35,
    R = pd.DataFrame({"NQ": 1.0, "ES": 1.0, "ZN": 1.0}, index=idx)                         # 16:00, 16:05 ET, a Saturday
    F = r.fit_rows(R)
    assert list(F.NQ.notna()) == [False, True, True, False, False]


def test_release_minutes_are_excluded():
    ny = ["2026-03-03 10:00", "2026-03-03 10:05", "2026-03-03 10:15", "2026-03-03 10:20", "2026-03-03 14:30",
          "2026-03-18 14:30", "2026-03-18 15:00", "2026-03-18 15:05"]   # 2026-03-18 is an FOMC statement day
    idx = pd.DatetimeIndex(pd.to_datetime(ny)).tz_localize(r.TZ).tz_convert(UTC)
    assert list(r.excluded(idx)) == [False, True, True, False, False, True, True, False]


def test_three_leg_gross_and_cost():
    T0 = pd.Timestamp("2026-03-02 15:30", tz=UTC)    # 10:30 ET
    S = pd.DataFrame({"b_es": [1.5], "b_zn": [-0.2], "gap": [-6.0], "q": [5.0]}, index=pd.DatetimeIndex([T0]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6)], [25000.0, 25010.0],
                   [5000.0, 4999.0], zn=[110.0, 110.1])
    out = r.trades(S, P)
    rn, re, rz = 1e4 * np.log(25010 / 25000), 1e4 * np.log(4999 / 5000), 1e4 * np.log(110.1 / 110.0)
    assert out.gross3.iloc[0] == pytest.approx(rn - 1.5 * re + 0.2 * rz)      # d = +1, minus b_zn x ZN
    c = (0.745 + 0.603) / 25000 * 1e4 + 1.5 * (0.25 + 1.206 / 5) / 5000 * 1e4
    cz = 0.2 * (1 / 64 + 3.7 / 1000) / 110.0 * 1e4
    assert out.net1_3.iloc[0] == pytest.approx(out.gross3.iloc[0] - c - cz)
    assert out.week.iloc[0] == "2026-W10"


def test_trades_need_zn_prices():
    T0 = pd.Timestamp("2026-03-02 15:30", tz=UTC)
    S = pd.DataFrame({"b_es": [1.0], "b_zn": [0.0], "gap": [7.0], "q": [5.0]}, index=pd.DatetimeIndex([T0]))
    P = one_minute([T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6)], [25000.0, 24990.0],
                   [5000.0, 5000.0], zn=[110.0, np.nan])
    assert len(r.trades(S, P)) == 0


def test_decide_zn_check_and_week_clustering():
    rng = np.random.default_rng(6)
    n = 400
    months = [f"2026-{1 + i % 10:02d}" for i in range(n)]
    g = rng.normal(3.0, 1.0, n)
    z = rng.normal(0.0, 1.0, n)
    assert r.decide(frame(g, g - 1.4, g - 2.8, months, gross3=z)) == "FRAGILE"     # the ZN check fails
    weeks = ["w0"] * 200 + ["w1"] * 200
    g2 = np.r_[np.full(200, 3.0), np.full(200, -1.5)] + rng.normal(0, 0.1, n)
    m = [f"2026-{1 + i % 10:02d}" for i in range(n)]
    assert r.cluster_t(g2, [f"w{i}" for i in range(n)])[2] > 5                    # per-row clusters: t large
    assert r.decide(frame(g2, g2 - 0.1, g2 - 0.2, m, week=weeks)) == "NULL"       # two weeks: t about 1


def test_trades_skip_release_minutes():
    T0 = pd.Timestamp("2026-03-03 10:05").tz_localize(r.TZ).tz_convert(UTC)    # just after the 10:00 release
    T1 = T0 + pd.Timedelta(minutes=15)                                          # 10:20: traded
    S = pd.DataFrame({"b_es": [1.0, 1.0], "b_zn": [0.0, 0.0], "gap": [7.0, 7.0], "q": [5.0, 5.0]},
                     index=pd.DatetimeIndex([T0, T1]))
    times = [T0 + pd.Timedelta(minutes=1), T0 + pd.Timedelta(minutes=6), T1 + pd.Timedelta(minutes=1),
             T1 + pd.Timedelta(minutes=6)]
    P = one_minute(times, [25000.0, 24990.0, 25000.0, 24990.0], [5000.0] * 4)
    out = r.trades(S, P)
    assert len(out) == 1 and out["T"].iloc[0] == T1


def test_month_flip_p_by_hand():
    # monthly means 1, 2, 3: of the 8 sign patterns, only all + and all - reach |mean| 2
    assert r.month_flip_p([1.0, 1.0, 2.0, 3.0], ["a", "a", "b", "c"]) == pytest.approx(2 / 8)
    # means 3, -1: |(+-3 +-1)/2| >= 1 for all 4 patterns
    assert r.month_flip_p([3.0, -1.0], ["a", "b"]) == pytest.approx(1.0)
    # unequal months: means 3, -1, 2 (mean 4/3); |(+-3 +-1 +-2)/3| >= 4/3 for 6 and 4 and their negatives: 4 of 8
    # (monthly sums 3, -4, 2 would give 1.0)
    assert r.month_flip_p([3.0, -1.0, -1.0, -1.0, -1.0, 2.0], list("abbbbc")) == pytest.approx(0.5)
    m = [f"m{i:02d}" for i in range(20)]                       # 20 months: random flips, seed 564
    assert r.month_flip_p(np.ones(20), m) < 0.001


def test_decide_gross_verdicts_need_the_months():
    rng = np.random.default_rng(7)
    n = 400
    months = [f"2026-{1 + i % 10:02d}" for i in range(n)]
    g = rng.normal(0.0, 1.0, n)
    g[np.array(months) == "2026-01"] += 4.0                    # one month carries a gross week-t near 3
    assert r.cluster_t(g, [f"w{i}" for i in range(n)])[2] > 2
    assert r.decide(frame(g, g - 3.0, g - 6.0, months)) == "NULL"
