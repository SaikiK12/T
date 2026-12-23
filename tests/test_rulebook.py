"""R576 and R577: every rule against a hand-computed answer, and no rule may read the month it trades."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_market_rule as M  # noqa: E402
import run_rulebook as R  # noqa: E402


def strat(r, n1, n0, pub=2000, m0=None):
    r = np.asarray(r, float)
    x = r[:n1]
    mu, sd = x.mean(), x.std(ddof=1)
    m0 = (pub + 1) * 12 - n0 if m0 is None else m0
    return dict(name="s", pub=pub, end=pub, cat="Price", m=np.arange(m0, m0 + len(r)), r=r, n1=n1, n0=n0, mu=mu, sd=sd,
                t=mu / sd * math.sqrt(n1))


@pytest.fixture
def noisy():
    rng = np.random.default_rng(3)
    return strat(0.005 + 0.03 * rng.standard_normal(400), 200, 230)


ALL = {f"{d}.{k}": f for d, g in R.RULES.items() for k, f in g.items()}


@pytest.mark.parametrize("name", ALL)
def test_no_rule_reads_the_month_it_trades(noisy, name):
    """Change month 300 and everything after: weights up to and including month 300 must not move."""
    other = dict(noisy, r=noisy["r"].copy())
    other["r"][300:] = -0.5
    a, b = ALL[name](noisy), ALL[name](other)
    assert np.allclose(a[:301], b[:301])


@pytest.mark.parametrize("name", [n for n in ALL if n != "hold.past120"])
def test_every_rule_moves_when_the_past_turns(noisy, name):
    other = dict(noisy, r=noisy["r"].copy())
    other["r"][240:330] = np.tile([-0.10, -0.02, -0.12], 30)
    assert not np.allclose(ALL[name](noisy)[230:], ALL[name](other)[230:])


def test_learned_reads_no_year_it_trades():
    raw = R.prepare(R.world("momentum", 5, n=40))
    a = R.learned(raw)
    cut = 2005 * 12
    b = R.learned([dict(s, r=np.where(s["m"] >= cut, -0.3, s["r"])) for s in raw])
    for s in raw:
        k = s["m"] <= cut
        assert np.allclose(a[s["name"]][k], b[s["name"]][k])


def test_past_windows_by_hand():
    r = np.array([1.0, 2, 4, 8, 16])
    assert np.allclose(R.past_sum(r, 2)[2:], [3, 6, 12]) and np.isnan(R.past_sum(r, 2)[:2]).all()
    assert R.past_sd(r, 3)[3] == pytest.approx(np.std([1, 2, 4], ddof=1))


def test_size_by_volatility_by_hand():
    calm, wild = [0.02, -0.01] * 40, [0.08, -0.04] * 20
    s = strat(calm + wild, 80, 80)
    w = R.by_vol(12, 1)(s)
    assert w[80] == pytest.approx(1) and w[95] == pytest.approx(0.25)
    assert R.by_vol(12, 2)(s)[95] == pytest.approx(0.0625)
    calmer = strat([0.08, -0.04] * 40 + [0.002, -0.001] * 20, 80, 80)
    assert R.by_vol(12, 1)(calmer)[95] == R.CAP


def test_hold_rules_by_hand():
    s = strat([0.01] * 100 + [-0.05, 0.02, 0.02, 0.02], 100, 100)
    assert R.on_past(1)(s)[100:].tolist() == [1, 0, 1, 1] and R.on_past(3)(s)[101:].tolist() == [0, 0, 0]
    assert R.sign_past(3)(s)[101:].tolist() == [-1, -1, -1]
    f = R.forget(24)(s)
    assert f[100] == pytest.approx(1) and f[101] == pytest.approx(1 + (1 - 0.5 ** (1 / 24)) * (-6))
    g = R.gupta_kelly(1)(strat([0.02, -0.01] * 60, 60, 60))
    sd = np.std([0.02, -0.01] * 18, ddof=1) * math.sqrt(12)
    assert g[61] == pytest.approx(0.02 / sd) and g[62] == pytest.approx(-0.01 / sd)


def test_speed_by_hand():
    """Twelve and two months both up: long; both down: short; correction: the ratio of its own past months."""
    rng = np.random.default_rng(1)
    s = strat(0.002 + 0.03 * rng.standard_normal(300), 100, 100)
    w, r = R.speed(s), s["r"]
    a, b = R.past_sum(r, 12), R.past_sum(r, 2)
    t = next(i for i in range(200, 300) if a[i] > 0 >= b[i])
    k = np.arange(12, t)
    up, down, corr = k[(a[k] > 0) & (b[k] > 0)], k[(a[k] <= 0) & (b[k] <= 0)], k[(a[k] > 0) & (b[k] <= 0)]
    both = np.concatenate([up, down])
    q = (r[both] ** 2).mean()
    c = len(up) / len(both) * r[up].mean() / q - len(down) / len(both) * r[down].mean() / q
    expected = np.clip(r[corr].mean() / (r[corr] ** 2).mean() / c, -1, 1) if c > 0 else 0
    assert w[t] == pytest.approx(expected)
    i = next(i for i in range(100, 300) if a[i] <= 0 and b[i] <= 0)
    assert w[i] == -1


def slow_speed(r, t):
    """Equations 8 to 10 of the paper, month by month."""
    s = {i: (r[i - 12:i].sum() > 0, r[i - 2:i].sum() > 0) for i in range(12, t + 1)}
    now, past = s[t], np.arange(12, t)
    if now[0] == now[1]:
        return 1.0 if now[0] else -1.0
    if len(past) < 60:
        return 0.0
    bull = np.array([i for i in past if s[i] == (True, True)], int)
    bear = np.array([i for i in past if s[i] == (False, False)], int)
    same = np.array([i for i in past if s[i] == now], int)
    both = np.concatenate([bull, bear])
    if not len(both) or not len(same):
        return 0.0
    part = lambda k: len(k) / len(both) * r[k].mean() / (r[both] ** 2).mean() if len(k) else 0.0
    c = part(bull) - part(bear)
    return float(np.clip(r[same].mean() / (r[same] ** 2).mean() / c, -1, 1)) if c > 0 else 0.0


def test_speed_against_the_equations():
    between = 0
    for seed in range(4):
        r = 0.006 + 0.03 * np.random.default_rng(seed).standard_normal(260)
        w = R.speed(strat(r, 100, 100))
        slow = np.array([slow_speed(r, t) for t in range(12, 260)])
        assert np.allclose(w[12:], slow) and (w[:12] == 1).all()
        between += int(((np.abs(slow) > 0.02) & (np.abs(slow) < 0.98)).sum())
    assert between > 50


def test_gupta_kelly_volatility_windows(noisy):
    r, g = noisy["r"], R.gupta_kelly(12)(noisy)
    y = math.sqrt(12)
    for t, j in ((300, 120), (100, 36), (200, 120)):
        assert g[t] == pytest.approx(np.clip(r[t - 12:t].sum() / (r[t - j:t].std(ddof=1) * y), -2, 2))
    assert R.gupta_kelly(3)(noisy)[300] == pytest.approx(np.clip(r[297:300].sum() / (r[264:300].std(ddof=1) * y), -2, 2))


def test_forgetting_stays_between_zero_and_two():
    s = strat([0.02, -0.01] * 50 + [-0.05] * 12 + [0.3] * 12, 100, 100)
    f = R.forget(24)(s)
    assert f.min() == 0 and f.max() == R.CAP


def test_learned_against_a_regression_written_out():
    strats, year = R.prepare(R.world("momentum", 5, n=40)), 2005
    rows, ys = [], []
    line = lambda r, i: [1] + [r[i - j:i].mean() / r[i - 36:i].std(ddof=1) for j in (1, 12, 36, 120)] + [
        r[i - 12:i].std(ddof=1) / r[i - 36:i].std(ddof=1)]
    for s in strats:
        if s["pub"] < year:
            for i in range(120, len(s["r"])):
                if s["m"][i] < year * 12:
                    rows.append(line(s["r"], i)), ys.append(s["r"][i] / s["r"][i - 36:i].std(ddof=1))
    x = np.array(rows)
    b = np.linalg.solve(x.T @ x, x.T @ np.array(ys))
    base, w = (x @ b).mean(), R.learned(strats)
    for s in [s for s in strats if s["pub"] < year][:5]:
        i = int(np.flatnonzero(s["m"] == year * 12 + 6)[0])
        assert w[s["name"]][i] == pytest.approx(np.clip(np.dot(line(s["r"], i), b) / base, 0, 2), rel=1e-4)
    late = next(s for s in strats if s["pub"] >= year)
    assert (w[late["name"]][late["m"] < (late["pub"] + 1) * 12] == 1).all()


def test_stops_by_hand():
    base = [0.02, -0.01] * 50                                          # sd 0.0151, one yearly volatility 0.0523
    s = strat(base + [-0.03] * 4 + [0.02] * 6, 100, 100)
    w = R.stop_sum(s)
    # sums of the 12 months before: 0.06, 0.04 - 0.03, 0.05 - 0.06, 0.03 - 0.09 = -0.06, 0.04 - 0.12, 0.02 - 0.12 + 0.02,
    # then 0.03 - 0.12 + 0.04 = -0.05: back above -0.0522
    assert w[100:].tolist() == [1, 1, 1, 0, 0, 0, 1, 1, 1, 1]
    f = R.stop_fall(strat(base + [-0.03] * 3 + [0.0] * 8, 100, 100))
    assert f[100:].tolist() == [1, 1, 1] + [0] * 6 + [1, 1]            # fall 0.09 > 0.0784, six months out
    g = R.grossman_zhou(strat(base + [-0.03, -0.03, 0.06], 100, 100))
    lim = 3 * np.std(base, ddof=1) * math.sqrt(12)
    assert g[100:].tolist() == pytest.approx([1, 1 - 0.03 / lim, 1 - 0.06 / lim])
    m = R.stop_month(strat(base + [-0.05, 0.0, 0.0], 100, 100))
    assert m[100:].tolist() == [1, 0, 1]


def test_retirement_is_for_good():
    base = [0.02, -0.01] * 50
    s = strat(base + [-0.001] * 40 + [0.05] * 40, 100, 100)
    w = R.retire_mean(36)(s)
    assert w[:136].all() and not w[136:].any()
    c = R.retire_cusum(s)                                              # each month adds (0.0025 + 0.001) / 0.0151 = 0.232
    first = int(np.flatnonzero(c == 0)[0])
    assert first == 100 + math.floor(8 / ((s["mu"] / 2 + 0.001) / s["sd"])) + 1 and not c[first:].any()
    p = R.retire_penance(strat(base + [-0.01] * 9, 100, 100))
    limit = (1.645 * s["sd"]) ** 2 / (4 * s["mu"])                     # 0.0308: passed after 4 months of -0.01
    assert 0.03 < limit < 0.04 and p[100:].tolist() == [1] * 4 + [0] * 5
    t = R.retire_t(strat(base + [-0.012, 0.008] * 30, 100, 100))
    x = np.array([-0.012, 0.008] * 30)
    k = next(n for n in range(36, 60) if x[:n].mean() / x[:n].std(ddof=1) * math.sqrt(n) < -1)
    assert t[100:].tolist() == [1] * k + [0] * (60 - k)


def test_costs_by_hand():
    s = strat([0.01] * 4 + [0.02, 0.03, -0.01], 4, 4)
    out = R.net(s, np.array([9, 9, 9, 9, 1, -1, 0.5]), cost=0.001, holding=0.002)
    assert out == pytest.approx([0.02 - 0.001 - 0.002, -0.03 - 0.002 - 0.002, -0.005 - 0.0015 - 0.001])


def test_sharpe_counts_months_and_gives_zero_to_cash():
    x = np.array([[0.01, 0.0], [0.03, 0.0], [np.nan, 0.0]] * 8)
    v = np.array([0.01, 0.03] * 8)
    assert R.sharpe(x)[0] == pytest.approx([v.mean() / v.std(ddof=1) * math.sqrt(12), 0])
    count = np.zeros((1, 24))
    count[0, 0], count[0, 1] = 10, 5
    w = np.array([0.01] * 10 + [0.03] * 5)
    assert R.sharpe(x, count)[0, 0] == pytest.approx(w.mean() / w.std(ddof=1) * math.sqrt(12))


def test_draws_keep_the_number_of_months_and_blocks():
    c = R.draws(120, reps=300)
    assert (c.sum(1) == 120).all() and c.mean() == pytest.approx(1)
    x = np.repeat([1.0, -1.0], 60)                                     # a slow series: blocks must widen its error
    assert (c @ x / 120).std() > 2.5 / math.sqrt(120)


def test_shares_by_hand():
    rng = np.random.default_rng(2)
    z = rng.standard_normal((120, 4))
    z[-12:] = [2, 1, -1, -2]
    t = np.array([1.0, 2, 3, 4])
    assert R.shares("equal", z, t, None).tolist() == [0.25] * 4
    assert R.shares("in_sample_t", z, t, None) == pytest.approx(t / 10)
    assert R.shares("winners12", z, t, None) == pytest.approx([0.5, 0.5, 0, 0])
    assert R.shares("learned", z, t, np.array([1.0, 3, 0, 0])) == pytest.approx([0.25, 0.75, 0, 0])
    x = z - z.mean(0)
    s = x.T @ x / 120
    mu = np.trace(s) / 4
    d2 = ((s - mu * np.eye(4)) ** 2).sum() / 4
    b2 = min(sum(((np.outer(v, v) - s) ** 2).sum() for v in x) / 4 / 120 ** 2, d2)
    assert R.shrunk_cov(z) == pytest.approx(b2 / d2 * mu * np.eye(4) + (d2 - b2) / d2 * s)
    m = z.mean(0)
    noise, spread = (z.var(0, ddof=1) / 120).mean(), ((m - m.mean()) ** 2).sum() / 1
    assert R.james_stein(z) == pytest.approx(m.mean() + max(0, 1 - noise / spread) * (m - m.mean()))
    past = np.maximum(z[-60:].mean(0), 0)
    assert R.shares("past60", z, t, None) == pytest.approx(past / past.sum())


def test_shares_that_need_a_covariance_or_a_memory():
    rng = np.random.default_rng(8)
    z = rng.standard_normal((200, 6)) @ np.triu(np.full((6, 6), 0.5) + np.eye(6)) + np.linspace(0, 0.3, 6)
    last = z[-120:]
    pos = lambda v: np.maximum(v, 0) / np.maximum(v, 0).sum()
    inv = np.linalg.inv(R.shrunk_cov(last))
    assert R.shares("min_variance", z, None, None) == pytest.approx(pos(inv @ np.ones(6)))
    assert R.shares("mean_variance", z, None, None) == pytest.approx(pos(inv @ R.james_stein(last)))
    assert R.shares("shrunk", z, None, None) == pytest.approx(pos(R.james_stein(last)))
    assert not np.allclose(R.james_stein(last), last.mean(0))
    a = z[-1]
    assert R.shares("winners1", z, None, None) == pytest.approx(pos((a >= np.median(a)) * 1.0))
    e = np.exp(0.1 * sum(0.99 ** (199 - i) * z[i] for i in range(200)))
    assert R.shares("hedge", z, None, None) == pytest.approx(e / e.sum())


def test_prepare_by_hand():
    r = np.concatenate([np.tile([0.02, -0.01], 66), np.full(60, 0.5)])     # January 1980 on: 132 months to the end of 1990
    raw = dict(name="a", pub=1992, end=1990, cat="Price", m=np.arange(1980 * 12, 1996 * 12), r=r)
    s = R.prepare([raw])[0]
    x = r[:132]
    assert (s["n1"], s["n0"]) == (132, 156) and s["mu"] == pytest.approx(0.005)
    assert s["t"] == pytest.approx(0.005 / x.std(ddof=1) * math.sqrt(132))
    losing, short = dict(raw, r=-r), dict(raw, end=1983)
    assert R.prepare([losing, short]) == []


def test_region_files(tmp_path):
    for region in R.REGIONS:
        (tmp_path / f"{region}_5_Factors.csv").write_text(
            "words\n\n,Mkt-RF,SMB,HML,RMW,CMA,RF\n199912, 9, 1.0, 2.0, 3.0, -99.99, 0.3\n202609, 9, -1.0, 2.0, 3.0, 4.0, 0.3\n"
            "202610, 9, 7, 7, 7, 7, 0.3\n\n Annual Factors\n,Mkt-RF,SMB,HML,RMW,CMA,RF\n 2025, 9, 8, 8, 8, 8, 8\n")
        (tmp_path / f"{region}_MOM_Factor.csv").write_text("words\n,WML\n202601  , 5.0\n")
    s = {x["name"]: x for x in R.load_regions(tmp_path)}
    assert len(s) == 20 and s["Japan SMB"]["r"] == pytest.approx([0.01, -0.01])
    assert s["Japan SMB"]["m"].tolist() == [1999 * 12 + 11, 2026 * 12 + 8] and s["Europe CMA"]["m"].tolist() == [2026 * 12 + 8]
    assert s["Emerging WML"]["r"] == pytest.approx([0.05]) and s["Emerging WML"]["m"].tolist() == [2026 * 12]


def test_marks_by_hand(noisy):
    sr = lambda x: x.mean() / x.std(ddof=1)
    r, k = noisy["r"], R.marks(noisy)                                  # 200 months in sample, live from month 230
    assert k["last60"] == pytest.approx(sr(r[140:200])) and k["to_live"] == pytest.approx(sr(r[:230]))
    assert k["after_sample"] == pytest.approx(sr(r[200:230]))
    assert k["sharpe"] == pytest.approx(sr(r[:200])) and k["price"] == 1 and k["accounting"] == 0
    assert set(k) == set(R.TRUST)                                      # every mark is used and none is a date


def test_grid_and_gain_by_hand():
    a = strat([0.01] * 3 + [0.02, 0.03, 0.04], 3, 3, m0=100)
    b = strat([0.01] * 3 + [0.05, 0.06], 3, 3, m0=102)
    months, x = R.grid([a, b], [a["r"][3:], b["r"][3:]])
    assert months.tolist() == [103, 104, 105, 106]
    assert np.nan_to_num(x, nan=-1).tolist() == [[0.02, -1], [0.03, -1], [0.04, 0.05], [-1, 0.06]]
    rng = np.random.default_rng(0)
    u, v = rng.standard_normal((2, 60, 3))
    s = lambda y: y.mean(0) / y.std(0, ddof=1) * math.sqrt(12)
    assert R.mean_gain(u, v)[0] == pytest.approx((s(u) - s(v)).mean())
    even = np.arange(100001) / 100000                                  # middle 68% of an even spread: 0.682690
    j = R.judge(0.2, np.append(even, 1e9), 156)                        # one absurd draw changes nothing
    assert j["se"] == pytest.approx(0.341345, abs=1e-4) and j["high"] == pytest.approx(0.2 + 1.7823 * j["se"], abs=1e-4)
    assert R.judge(1.7823 * 0.341345, even, 156)["p"] == pytest.approx(0.05, abs=1e-4)      # Student, 13 blocks of a year
    assert R.judge(1.6909 * 0.341345, even, 420)["p"] == pytest.approx(0.05, abs=1e-4)      # 35 blocks


def many(n=9, live=60):
    """n strategies, live from January 2005; the k-th has the k-th best record and the k-th best live months."""
    rng, out = np.random.default_rng(6), []
    for k in range(n):
        x = np.concatenate([0.002 * (n - k) + 0.02 * np.tile([1, -1], 60), 0.01 * (n - k) + 0.03 * rng.standard_normal(live + k)])
        out.append(dict(strat(x, 120, 120, pub=2004), name=f"s{k}"))
    return out


def test_contest_leaves_out_short_lives_and_measures_the_gain():
    ss = many(live=33)                                                 # 33 to 41 live months: six have at least 36
    half = {s["name"]: np.where(np.arange(len(s["r"])) % 2, 0.5, 1.0) for s in ss}
    c = R.contest(ss, R.FIRST, cost=0.001, rules={}, extra={"x": {"half": half}})
    assert c["_static"]["strategies"] == 6
    s = lambda y: y.mean() / y.std(ddof=1) * math.sqrt(12)
    gains, x, b = [], np.full((41, 6), np.nan), np.full((41, 6), np.nan)
    for k, q in enumerate(ss[3:]):
        r = q["r"][120:]
        w = half[q["name"]][120:]
        x[:len(r), k], b[:len(r), k] = w * r - 0.001 * np.abs(np.diff(w, prepend=0)), r - 0.001 * (np.arange(len(r)) == 0)
        gains.append(s(x[:len(r), k]) - s(b[:len(r), k]))
    years = [R.mean_gain(np.delete(x, y, 0), np.delete(b, y, 0))[0] for y in (range(12), range(12, 24), range(24, 36), range(36, 41))]
    assert c["x"]["half"]["least"] == pytest.approx(min(years)) and c["x"]["half"]["least_without"] == 2005 + int(np.argmin(years))
    assert c["x"]["half"]["se"] == pytest.approx(R.judge(0, R.mean_gain(x, b, R.draws(41)), 41)["se"])
    assert c["x"]["half"]["gain"] == pytest.approx(np.mean(gains)) and c["x"]["half"]["size"] == pytest.approx(0.75, abs=0.01)
    assert c["x"]["half"]["acts"] == pytest.approx(0.5, abs=0.02)


def test_trust_compares_the_same_months():
    ss = many(live=60)                                                 # 60 to 68 live months, all from January 2005
    c = R.trust_contest(ss, R.FIRST, cost=0.0)
    z = [x["r"][120:] / x["r"][120:].std(ddof=1) for x in ss]
    mean = [np.mean([v[m] for v in z if len(v) > m]) for m in range(68)]
    above = np.array([np.mean(v - mean[:len(v)]) * math.sqrt(12) for v in z])
    assert c["t"]["kept"] == 3 and c["t"]["gain"] == pytest.approx(above[:3].mean() - above.mean())
    assert c["price"]["kept"] == 9 and c["price"]["gain"] == pytest.approx(0, abs=1e-12)


def test_trust_gives_no_credit_for_a_good_decade():
    rng, ss = np.random.default_rng(8), []
    for k in range(30):                                                # half go live in 1995 with a better t; 1995-2002 pays all
        pub, first = (1994, 1.0) if k < 15 else (2002, 0.4)
        r = np.concatenate([0.01 * first + 0.03 * np.tile([1, -1], 60), 0.03 * rng.standard_normal((2013 - pub - 1) * 12)])
        s = dict(strat(r, 120, 120, pub=pub), name=f"s{k}")
        s["r"] = s["r"] + np.where((s["m"] >= 1995 * 12) & (s["m"] < 2003 * 12), 0.02, 0) * (np.arange(len(r)) >= 120)
        ss.append(s)
    j = R.trust_contest(ss, R.FIRST, cost=0.0)["t"]
    whole = [x["r"][120:].mean() / x["r"][120:].std(ddof=1) * math.sqrt(12) for x in ss]
    assert np.mean(whole[:15]) - np.mean(whole) > 0.3 and abs(j["gain"]) < 0.1
    assert j["p"] == pytest.approx(stats.t.sf(j["t"], 17)) and 0.001 < j["p"] < 0.999      # 1995 to 2012: 18 years


def test_other_contests_count_their_blocks_of_a_year():
    law = lambda v, months: v["p"] == pytest.approx(stats.t.sf(v["t"], months / 12 - 1)) and 1e-6 < v["p"] < 0.999999
    half = {s["name"]: np.where(np.arange(len(s["r"])) % 7, 0.9, 1.0) for s in many(live=33)}
    assert law(R.contest(many(live=33), R.FIRST, cost=0.0, rules={}, extra={"x": {"half": half}})["x"]["half"], 41)
    rng, months = np.random.default_rng(5), np.arange(2000 * 12, 2010 * 12)
    books = {n: rng.normal(0.01, 0.03, 120) for n in ("equal", *R.ALLOC)}
    assert all(law(v, 120) for k, v in R.share_contest(months, books, R.FIRST).items() if k in R.ALLOC)
    d, e, f = M.world("plain", 3)["Japan"]
    assert law(M.contest({"Japan": (d, e, f)}, {"Japan": 0}, M.LAST, rules=["faber"])["faber"], 423)      # 1991-07 to 2026-09


def test_mean_by_strategy_counts_draws():
    e = np.vstack([np.full((12, 2), 0.1), [[0.4, np.nan]] * 12])
    out = R.mean_by_strategy(e, np.array([[1.0] * 24, [2.0] * 6 + [0.0] * 6 + [1.0] * 12, [0.5] * 12 + [1.0] * 12]))
    y = math.sqrt(12)
    assert out[:2] == pytest.approx(np.array([[0.25 * y, 0.1 * y], [0.25 * y, 0.1 * y]]))
    assert out[2, 0] == pytest.approx((0.1 * 6 + 0.4 * 12) / 18 * y) and np.isnan(out[2, 1])


def test_without_a_year_finds_the_year_that_carries():
    m = np.arange(2010 * 12, 2013 * 12)
    x = np.where(m // 12 == 2011, 3.0, 1.0)
    out = R.without_a_year(lambda c: c @ x / c.sum(1), m)
    assert out == dict(least=pytest.approx(1.0), least_without=2011)


def test_haircut_is_a_ratio_of_sums():
    ss = many()
    h = R.haircut(ss, 1900 * 12, 2013 * 12)
    live = sum(s["r"][120:].mean() / s["sd"] for s in ss)
    assert h["share"] == pytest.approx(live / sum(s["mu"] / s["sd"] for s in ss)) and h["strategies"] == 9
    assert R.haircut(ss, 2006 * 12, 2013 * 12)["strategies"] == 9
    assert R.haircut(ss, 2007 * 12, 2013 * 12)["strategies"] == 9 and h["above_zero"] == pytest.approx(
        np.mean([s["r"][120:].mean() > 0 for s in ss]))


def test_one_endless_block_draws_every_month_once():
    assert (R.draws(100, reps=5, block=1e15) == 1).all()


def test_a_book_holds_only_published_strategies():
    rng = np.random.default_rng(4)
    a, b = 0.01 * rng.standard_normal(240), 0.03 * rng.standard_normal(240)
    ss = [dict(strat(a, 100, 120, pub=1995, m0=1986 * 12), name="a"), dict(strat(b, 100, 168, pub=1999, m0=1986 * 12), name="b")]
    out = R.books(ss, cost=0.0, start=1996 * 12, rules=("equal",))[1]["equal"]
    t = 167                                                            # December 1999: b is live from January 2000
    assert out[t - 120] == pytest.approx(a[t] / a[t - 60:t].std(ddof=1))
    t = 168
    assert out[t - 120] == pytest.approx(0.5 * a[t] / a[t - 60:t].std(ddof=1) + 0.5 * b[t] / b[t - 60:t].std(ddof=1))


def test_book_is_the_equal_risk_mean_less_costs():
    rng = np.random.default_rng(4)
    a, b = 0.01 * rng.standard_normal(200), 0.03 * rng.standard_normal(200)
    ss = [dict(strat(a, 100, 120, pub=1995, m0=1986 * 12), name="a"), dict(strat(b, 100, 120, pub=1995, m0=1986 * 12), name="b")]
    months, out = R.books(ss, cost=0.0, start=1996 * 12, rules=("equal",))
    t = 150
    sa, sb = a[t - 60:t].std(ddof=1), b[t - 60:t].std(ddof=1)
    assert out["equal"][t - 120] == pytest.approx(0.5 * a[t] / sa + 0.5 * b[t] / sb)
    dear = R.books(ss, cost=0.01, start=1996 * 12, rules=("equal",))[1]["equal"]
    va, vb = a[t - 61:t - 1].std(ddof=1), b[t - 61:t - 1].std(ddof=1)
    turn = abs(0.5 / sa - 0.5 / va) + abs(0.5 / sb - 0.5 / vb)
    assert dear[t - 120] == pytest.approx(out["equal"][t - 120] - 0.01 * turn)


def test_holm_and_words():
    assert R.holm(dict(a=0.01, b=0.02, c=0.5)) == dict(a=True, b=True, c=False)
    assert R.holm(dict(a=0.02, b=0.02, c=0.02)) == dict(a=False, b=False, c=False)
    g = lambda t, gain=0.1: dict(gain=gain, se=gain / t, t=t, p=0.5 * math.erfc(t / math.sqrt(2)), high=gain * (1 + 1.6449 / t))
    res = {w: {d: {"x": g(4 if w == "first" else 5), "y": g(1)} for d in R.DECISIONS} for w in ("first", "second")}
    res["second"]["size"]["x"] = dict(gain=-0.1, se=0.05, t=-2, p=0.98, high=-0.018)
    res["second"]["stop"]["x"] = dict(gain=0.05, se=0.05, t=1, p=0.16, high=0.13)
    res["second"]["share"]["x"] = dict(gain=0.02, se=0.002, t=10, p=0.0, high=0.0233)      # sure, and too small to matter
    res["first"]["trust"] = {k: dict(gain=-0.01, se=0.1, t=-0.1) for k in "xy"}
    v = R.verdicts(res)
    assert {d: v[d]["word"] for d in v} == dict(size="STATIC STAYS", hold="RULE WINS", stop="OPEN", retire="RULE WINS",
                                                share="STATIC STAYS", trust="NO RULE")
    assert all(v[d]["rule"] == "x" for d in v if d != "trust") and v["trust"]["rule"] is None and v["trust"]["second"] is None


def test_a_decision_without_a_rule_still_counts_in_holm():
    lost, poor = dict(gain=-0.01, se=0.1, t=-0.1), dict(gain=0.1, se=0.1, t=1, p=0.16, high=0.26)
    first = {d: {"x": dict(gain=0.1, se=0.02)} for d in R.DECISIONS} | {"trust": {"x": lost}}
    second = {d: {"x": poor} for d in R.DECISIONS} | {"hold": {"x": dict(poor, p=0.009)}}
    v = R.verdicts(dict(first=first, second=second))
    assert v["trust"]["word"] == "NO RULE" and v["hold"]["word"] == "OPEN"              # 0.05 / 6 < 0.009 < 0.05 / 5


def test_pick_is_the_largest_gain():
    group = dict(sure=dict(gain=0.04, se=0.001), wild=dict(gain=0.2, se=0.4), good=dict(gain=0.08, se=0.05), _static=1)
    assert R.pick(group) == "wild" and R.pick(dict(a=dict(gain=-0.1), b=dict(gain=-0.2))) is None


def test_inputs_must_be_the_frozen_ones(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "x.csv").write_text("1")
    digest = R.hashlib.sha256(b"1").hexdigest()
    (tmp_path / "inputs.json").write_text(R.json.dumps(dict(sha256={"osap/x.csv": digest})))
    R.check_inputs(tmp_path / "PREREG.md", dict(osap=tmp_path / "d"))
    (tmp_path / "d" / "x.csv").write_text("2")
    with pytest.raises(ValueError):
        R.check_inputs(tmp_path / "PREREG.md", dict(osap=tmp_path / "d"))


def test_windows_do_not_overlap():
    m = np.arange(2012 * 12, 2014 * 12)
    assert (R.window(m, R.FIRST) ^ R.window(m, R.SECOND)).all() and R.window(m, R.SECOND).argmax() == 12


# ---- R577 -----------------------------------------------------------------------------------------------------------
@pytest.fixture
def market():
    return M.world("plain", 7)["Europe"]


@pytest.mark.parametrize("rule", M.RULES)
def test_market_rules_read_only_the_past(market, rule):
    d, e, f = market
    k = 4000
    bad = e.copy()
    bad[k:] = np.where(np.arange(len(e) - k) % 2, 0.05, -0.08)
    a, b = M.exposure(rule, e, f, d), M.exposure(rule, bad, f, d)
    assert np.allclose(a[:k + 1], b[:k + 1]) and not np.allclose(a[k + 1:], b[k + 1:])


def test_market_month_ends_and_months():
    d = np.array([20200130, 20200131, 20200203, 20200228, 20200302])
    assert M.month_ends(d).tolist() == [1, 3, 4]
    r, b = M.monthly(np.array([0.1, 0.1, 0, 0, 0.5]), np.zeros(5), M.month_ends(d))
    assert r == pytest.approx([0.21, 0, 0.5]) and b.tolist() == [0, 0, 0]


def test_faber_and_momentum_by_hand():
    d = np.array([y * 10000 + m * 100 + 1 for y in (2000, 2001) for m in range(1, 13)])
    e = np.array([0.0] * 12 + [-0.05, 0.2] + [0.0] * 10)
    f = np.zeros(24)
    w = M.exposure("faber", e, f, d)
    # level 1 for 12 months, 0.95 in month 13 (out in month 14), 1.14 in month 14 (in from month 15)
    assert w[13] == 0 and w[14] == 1
    m = M.exposure("momentum", e, f, d)
    assert m[13] == 0 and m[14] == 1 and m[12] == 0                    # twelve flat months do not beat the bill
    two = M.exposure("two_speeds", np.array([0.01] * 12 + [-0.02] * 2 + [0.0] * 10), f, d)
    assert two[13] == 0.5


def test_cushion_and_sizes_by_hand():
    d = np.array([y * 10000 + m * 100 + k for y in (2000, 2001) for m in range(1, 13) for k in range(1, 22)])
    e = np.zeros(len(d))
    e[251] = -0.25                                                     # last day of 2000: a quarter lost from the top
    assert M.exposure("cushion", e, np.zeros(len(d)), d)[252] == pytest.approx(0.5)
    x = np.where(np.arange(len(d)) % 2, 0.01, -0.01) * np.where(np.arange(len(d)) >= 252, 2.0, 1.0)
    w = M.exposure("vol", x, np.zeros(len(d)), d)
    assert w[200] == pytest.approx(1) and w[272] == pytest.approx(1) and w[-1] == pytest.approx(0.5)
    v = M.exposure("variance", x, np.zeros(len(d)), d)                 # month 13 has four times the variance of the first 12
    assert v[272] == pytest.approx(1) and v[273] == pytest.approx((12 + 4) / 13 / 4)


def test_daily_average_waits_a_day():
    e = np.zeros(300)
    e[250] = -0.1
    w = M.exposure("average200", e, np.zeros(300), np.arange(300))
    assert w[199] == 1 and w[250] == 0 or w[250] == 1                  # flat index: never above its own mean after day 200
    e = np.full(300, 0.001)
    e[250] = -0.3
    w = M.exposure("average200", e, np.zeros(300), np.arange(300))
    assert w[250] == 1 and w[251] == 0


def test_market_net_and_sharpe():
    d = np.arange(20200101, 20200104)
    out = M.net("hold", np.array([0.01, 0.02, -0.01]), np.zeros(3), d, cost=0.001, size=2.0, spread=0.0252)
    assert out == pytest.approx([0.02 - 0.0001, 0.04 - 0.0001, -0.02 - 0.0001])
    x = np.tile([0.01, -0.005], 150)
    s = M.sums(x, np.full(300, 20200101), [202001])
    assert M.sharpe(s, np.ones((1, 1)))[0] == pytest.approx(x.mean() / x.std() * math.sqrt(252))


def test_describe_by_hand():
    d = np.array([y * 10000 + m * 100 + k for y in (2020, 2021) for m in range(1, 13) for k in range(1, 21)])     # 20 days a month
    e, f = np.zeros(480), np.full(480, 0.0001)
    e[0], e[30] = -0.2, 0.1
    b = M.describe("hold", e, f, d, 202001, 202112)
    assert b["growth"] == pytest.approx((0.8001 * 1.1001 * 1.0001 ** 478) ** 0.5 - 1) and b["fall"] == pytest.approx(1 - 0.8001)
    assert b["years"] == 2 and b["cash"] == pytest.approx(1.0001 ** 240 - 1)
    assert b["bp_over_bill"] == pytest.approx(-0.1 / 730.5 * 1e4) and b["bp"] == pytest.approx((-0.1 + 0.048) / 730.5 * 1e4)
    x = e + f
    assert b["se_bp"] == pytest.approx(x.std() * math.sqrt(480) / 730.5 * 1e4) and b["vol"] == pytest.approx(x.std() * math.sqrt(252))
    month = np.array([np.prod(1 + x[a:a + 20]) - 1 for a in range(0, 480, 20)])
    assert (b["best_month"], b["worst_month"]) == (pytest.approx(month[1]), pytest.approx(month[0])) and b["months_up"] == pytest.approx(23 / 24)
    assert b["skew_month"] == pytest.approx(((month - month.mean()) ** 3).mean() / month.std() ** 3)
    late = M.describe("hold", e, f, d, 202101, 202112)
    assert late["years"] == 1 and late["fall"] == 0 and late["bp_over_bill"] == pytest.approx(0)


def slow_exposure(rule, e, f, d, m):
    """Exposure held during the m-th month, from everything up to the last day of the month before."""
    month = d // 100
    names = sorted(set(month))[:m]
    if not names:
        return 1.0
    total = [np.prod(1 + e[month == k] + f[month == k]) for k in names]
    bill = [np.prod(1 + f[month == k]) for k in names]
    level = np.cumprod(total)
    beat = lambda n: 1.0 if m < n else float(np.prod(total[-n:]) > np.prod(bill[-n:]))
    v = [math.sqrt(np.mean(e[:np.flatnonzero(month == k)[-1] + 1][-21:] ** 2)) for k in names]
    ma = 1.0 if m < 10 else float(level[-1] > np.mean(level[-10:]))
    size = min(1.0, np.median(v) / v[-1])
    return dict(faber=ma, momentum=beat(12), two_speeds=(beat(12) + beat(1)) / 2, vol=size, faber_vol=ma * size,
                variance=min(1.5, np.mean(np.square(v)) / v[-1] ** 2))[rule]


@pytest.mark.parametrize("rule", ["faber", "momentum", "two_speeds", "vol", "variance", "faber_vol"])
def test_monthly_rules_written_out(rule):
    rng = np.random.default_rng(12)
    d = np.array([y * 10000 + m * 100 + k for y in range(2000, 2008) for m in range(1, 13) for k in range(1, 22)])
    e = 0.0002 + 0.01 * rng.standard_normal(len(d)) * np.repeat(np.exp(0.5 * rng.standard_normal(96)), 21)
    f = np.repeat(0.0004 * rng.random(96), 21)
    w = M.exposure(rule, e, f, d)
    slow = [slow_exposure(rule, e, f, d, m) for m in range(96)]
    assert w[::21] == pytest.approx(slow) and np.ptp(w) > 0.4


def test_market_costs_are_paid_on_changes():
    d = np.repeat([20200101, 20200201, 20200301], 21)
    e = np.concatenate([np.tile([0.01, -0.01], 11)[:21], np.tile([0.04, -0.04], 11)[:21], np.zeros(21)])
    w = M.exposure("vol", e, np.zeros(63), d)
    assert w[41] == 1 and w[42] == pytest.approx(0.025 / 0.04)
    out = M.net("vol", e, np.zeros(63), d, cost=0.002)
    assert out[42] == pytest.approx(-0.002 * 0.375) and out[43] == 0


def test_market_contest_skips_the_first_year():
    d, e, f = M.world("plain", 3)["Japan"]
    c = M.contest({"Japan": (d, e, f)}, {"Japan": 0}, M.LAST, rules=["faber"])
    k = d // 100 >= sorted(set(d // 100))[12]
    s = lambda x: x.mean() / x.std() * math.sqrt(252)
    assert c["_hold"]["Japan"] == pytest.approx(s(e[k]))
    assert c["faber"]["gain"] == pytest.approx(s(M.net("faber", e, f, d)[k]) - s(e[k]))
    assert c["faber"]["held"]["Japan"] == pytest.approx(M.exposure("faber", e, f, d)[k].mean())


def test_american_rules_remember_the_years_before_2000():
    markets = M.world("plain", 3)
    d, e, f = markets["United States"]
    c = M.contest(markets, M.from_month(markets, M.SPLIT, 0), M.LAST, rules=["vol", "variance", "cushion"])
    k = d // 100 >= M.SPLIT
    s = lambda x: x.mean() / x.std() * math.sqrt(252)
    for r in ("vol", "variance", "cushion"):
        assert c[r]["by_market"]["United States"] == pytest.approx(s(M.net(r, e, f, d)[k]) - s(e[k]))
        assert c[r]["gain"] == pytest.approx(np.mean(list(c[r]["by_market"].values())))
        q, g, h = markets["Japan"]
        late = q // 100 >= 199107                                      # its own second year, not the year 2000
        assert c[r]["by_market"]["Japan"] == pytest.approx(s(M.net(r, g, h, q)[late]) - s(g[late]))
    short = d // 100 >= M.SPLIT - 100
    assert np.abs(M.exposure("vol", e, f, d)[k] - M.exposure("vol", e[short], f[short], d[short])[-k.sum():]).max() > 0.05


def test_what_is_borrowed_pays_more_than_the_bill():
    d, e, f = M.world("plain", 3)["Japan"]
    w = M.exposure("variance", e, f, d)
    free = M.net("variance", e, f, d, spread=0.0)
    assert (w > 1.2).any() and free - M.net("variance", e, f, d) == pytest.approx(np.maximum(w - 1, 0) * 0.01 / 252)


def test_market_decision_words_and_windows(monkeypatch):
    calls = []

    def fake(markets, first, last, cost=M.COST, rules=M.RULES):
        calls.append((markets, first, last))
        poor = dict(gain=0.05, se=0.01, t=5, p=0.4, high=2.0)
        late = {"faber": dict(poor, gain=0.5, se=0.01)} if last == M.LAST else {}      # the best of the read is not the pick
        return {**{r: poor for r in M.RULES}, "vol": dict(gain=0.1, se=0.03, t=3.0, **now), **late}
    monkeypatch.setattr(M, "contest", fake)
    made = M.world("plain", 1)
    for now, word in ((dict(p=0.04, high=0.3), "RULE WINS"), (dict(p=0.30, high=0.04), "HOLDING STAYS"), (dict(p=0.30, high=0.2), "OPEN"),
                      (dict(p=0.01, high=0.04), "HOLDING STAYS")):
        r = M.decide(made)
        assert (r["pick"], r["word"]) == ("vol", word)
    (one, a, b), (four, c, e) = calls[:2]
    assert list(one) == ["United States"] and a == {"United States": 0} and 199912 <= b < 200001
    assert len(four) == 4 and four["United States"][0][0] == made["United States"][0][0] and e == M.LAST
    assert c == {"United States": 200001, "Europe": 0, "Japan": 0, "Asia-Pacific": 0}
    monkeypatch.setattr(M, "contest", lambda *a, **k: {r: dict(gain=-0.1, se=0.1) for r in M.RULES})
    assert (M.decide(made)["pick"], M.decide(made)["word"]) == (None, "NO RULE")


def test_market_file(tmp_path):
    (tmp_path / M.FILES["Japan"]).write_text("text\n\n,Mkt-RF,SMB,RF\n20260929,  1.50, 0.1, 0.02\n20260930, -0.50, 0.1, 0.01\n"
                                             "20261001,  9.00, 0.1, 0.01\n\nCopyright\n")
    d, e, f = M.load(tmp_path, "Japan")
    assert d.tolist() == [20260929, 20260930] and e == pytest.approx([0.015, -0.005]) and f == pytest.approx([0.0002, 0.0001])
    (tmp_path / M.FILES["Japan"]).write_text(",Mkt-RF,RF\n20260929, -99.99, 0.02\n")
    with pytest.raises(ValueError):
        M.load(tmp_path, "Japan")
