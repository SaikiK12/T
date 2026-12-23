"""R580: the loader, the marks and the judgement against answers computed by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_rulebook as R  # noqa: E402
import run_world_rules as W  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore")


def file_of(tmp_path, rows, last=("ret",)):
    import zipfile
    d = pd.DataFrame(rows, columns=["location", "name", "n_stocks", "n_stocks_min", "date", *last])
    with zipfile.ZipFile(tmp_path / W.ZIP, "w") as z:
        z.writestr("x.csv", d.to_csv(index=False))
    return tmp_path


def test_countries_are_weighted_by_their_stocks_and_thin_ones_left_out(tmp_path):
    rows = [("deu", "f", 100, 9, "2014-01-31", 0.01), ("fra", "f", 300, 9, "2014-01-31", 0.03), ("ita", "f", 100, 9, "2014-01-31", 0.06),
            ("esp", "f", 900, 4, "2014-01-31", 9.0),                                          # four stocks on one side
            ("deu", "f", 100, 9, "2014-02-28", 0.01), ("fra", "f", 300, 9, "2014-02-28", 0.03),      # two countries only
            ("jpn", "f", 50, 9, "2014-02-28", 0.02), ("usa", "f", 50, 9, "2014-03-31", 0.05)]
    t = W.load(file_of(tmp_path, rows))
    assert t["Europe"].loc[2014 * 12, "f"] == pytest.approx((1 + 9 + 6) / 500)
    assert list(t["Europe"].index) == [2014 * 12]
    assert t["Japan"].loc[2014 * 12 + 1, "f"] == 0.02 and t["USA"].loc[2014 * 12 + 2, "f"] == 0.05


def tables(n=6, last=2025, seed=0, mean=None):
    rng = np.random.default_rng(seed)
    m = np.arange(1960 * 12, (last + 1) * 12)
    mean = np.linspace(0.001, 0.02, n) if mean is None else mean
    make = lambda: pd.DataFrame(0.03 * rng.standard_normal((len(m), n)) + mean, m, [f"s{i}" for i in range(n)])
    return {b: make() if b == W.HOME else make().loc[1986 * 12:] for b in W.BLOCKS}


def test_the_mark_is_american_and_from_the_paper_s_own_years():
    t = tables()
    w = W.strategies(t, {"s5": (2000, 1970, 1995), "s4": (2000, 1970, 1973), "nowhere": (2000, 1970, 1995)})
    ins = t["USA"].loc[1970 * 12:1996 * 12 - 1, "s5"]
    assert [s["name"] for s in w["Japan"]] == ["s5"]                   # s4 has 48 months of sample
    s = w["Japan"][0]
    assert s["t"] == pytest.approx(ins.mean() / ins.std() * np.sqrt(312))
    assert s["m"][s["n0"]] == 2001 * 12 and s["m"][0] == 1986 * 12      # live from the January after the paper
    late = W.strategies(t, {"s5": (2000, 1990, 1996)})
    assert late["USA"][0]["m"][0] == 1990 * 12 and late["Japan"][0]["m"][0] == 1986 * 12      # abroad, every month before the paper
    t["USA"]["s5"] = -t["USA"]["s5"]
    assert not W.strategies(t, {"s5": (2000, 1970, 1995)})["Japan"]     # it lost in its own sample


def test_live_window_and_the_36_months():
    t = tables()
    t["Japan"].loc[2016 * 12:, "s3"] = np.nan                           # 35 live months in the window for a paper of 2013
    w = W.strategies(t, {"s5": (2015, 1970, 1995), "s3": (2012, 1970, 1995), "s2": (2013, 1970, 1995)})
    t["Japan"].loc[2016 * 12 - 1:, "s2"] = np.nan
    x, used = W.live(W.strategies(t, {"s5": (2015, 1970, 1995), "s3": (2012, 1970, 1995), "s2": (2013, 1970, 1995)})["Japan"], W.WHEN)
    assert [s["name"] for s in used] == ["s3", "s5"] and x.shape == (156, 2)
    assert np.isfinite(x).sum(0).tolist() == [36, 120] and np.isnan(x[:36, 1]).all()
    assert x[36, 1] == t["Japan"].loc[2016 * 12, "s5"] and len(w["Japan"]) == 3


def test_the_record_elsewhere_never_sees_its_own_block_nor_a_live_month():
    t = tables()
    for b in W.ABROAD:
        t[b].loc[2001 * 12:, "s5"] = 99.0                               # live months would shout
    t["Japan"]["s5"] = 77.0
    t["USA"]["s5"] = t["USA"]["s5"].abs()
    w = W.strategies(t, {"s5": (2000, 1970, 1995)})
    v = W.record_elsewhere(w, "Japan", "s5", 2000)
    others = [t[b].loc[:2001 * 12 - 1, "s5"] for b in W.ABROAD if b != "Japan"]
    x = pd.concat([o / o.std() for o in others], axis=1).mean(axis=1)
    assert v == pytest.approx(x.mean() / x.std() * np.sqrt(180))
    assert np.isnan(W.record_elsewhere(w, "Japan", "s5", 1986))         # twelve months are no record


def rows(n, m=6, seed=5):
    return 0.01 * np.random.default_rng(seed).standard_normal((n, m)) + np.linspace(0, 0.01, m)


def yearly(x):
    """Each strategy against the others live, in units of its own volatility, a year."""
    z = x / np.nanstd(x, 0, ddof=1)
    z = z - np.nanmean(z, 1, keepdims=True)
    return np.array([z[np.isfinite(z[:, k]), k].mean() for k in range(x.shape[1])]) * np.sqrt(12)


def test_both_scales_put_the_best_third_one_above_all():
    v = np.array([3.0, 1.0, 2.0, 9.0, 0.5, 0.0, -1.0, 4.0, 2.5])
    assert W.best(v).tolist() == [True, False, False, True, False, False, False, True, False]
    for scale in (W.ladder, W.step):
        assert scale(v).mean() == pytest.approx(0) and scale(v)[W.best(v)].mean() == pytest.approx(1)
    assert (np.argsort(W.ladder(v)) == np.argsort(v)).all() and len(set(W.ladder(v))) == 9
    z = R.stats.norm.ppf((np.arange(9) + 0.5) / 9)
    assert np.sort(W.ladder(v)) == pytest.approx(z / z[6:].mean())


def test_the_step_is_the_best_third_less_all_and_the_ladder_is_a_slope():
    x, mark = rows(60, 10), np.array([3.0, 1.0, 2.0, 9.0, np.nan, 0.5, 0.0, 4.0, 2.5, -1.0])
    x[:30, 8] = np.nan                                                  # one came late: the others' mean is no longer zero
    known, names = np.isfinite(mark), [f"s{i}" for i in range(10)]
    a, v = yearly(x[:, known]), mark[known]
    gain, _, n = W.sorted_by(x, mark, names, {}, W.step)
    assert n == 9 and gain()[0] == pytest.approx(a[W.best(v)].mean() - a.mean()) and abs(a.mean()) > 0.01
    gain, _, n = W.sorted_by(x, mark, names, {})
    assert gain()[0] == pytest.approx(np.polyfit(W.ladder(v), a, 1)[0])


def test_the_parts_of_the_themes_add_to_nothing_and_are_distances_to_the_line():
    x, mark, names = rows(60), np.arange(6.0), list("abcdef")
    x[:30, 4] = np.nan                                                  # a late one: the mean of all is not zero
    gain, parts, _ = W.sorted_by(x, mark, names, dict(a="p", b="p", c="q", d="q", e="q"))         # f has no theme
    a, d = yearly(x), W.ladder(mark)
    miss = d * (a - a.mean() - gain()[0] * d) / (d @ d)
    assert {t: v[0] for t, v in parts().items()} == pytest.approx({"p": miss[:2].sum(), "q": miss[2:5].sum(), "none": miss[5]})
    assert sum(v[0] for v in parts().values()) == pytest.approx(0) and abs(miss[5]) > 1e-3


def test_blocks_are_averaged_and_a_theme_absent_from_one_counts_for_nothing_there():
    make = lambda g, p: (lambda c=None: np.array([g]), lambda c=None: {t: np.array([v]) for t, v in p.items()}, 9)
    gain, parts = W.average([make(0.1, dict(a=0.2, b=-0.2)), make(0.3, dict(b=0.4, c=-0.4))], list("abcd"))
    assert gain()[0] == pytest.approx(0.2) and parts()[:, 0] == pytest.approx([0.1, 0.1, -0.2, 0])


def test_the_error_adds_themes_to_months_and_takes_away_what_both_count():
    rng = np.random.default_rng(3)
    g, u = 0.05 * rng.standard_normal((2, 500)), 0.01 * rng.standard_normal((2, 3, 500))
    now = np.array([[0.09, -0.06, -0.03], [0.02, 0.05, -0.07]])
    count = "draws"
    gains = [lambda c=None, k=k: g[k] if c is count else None for k in (0, 1)]
    parts = [lambda c=None, k=k: u[k] if c is count else now[k][:, None] for k in (0, 1)]
    both = lambda x, y: ((x - x.mean()) * (y - y.mean())).sum() / 499
    want = np.array([[1.44 * both(g[i], g[j]) + 1.5 * (now[i] * now[j]).sum() - 1.44 * sum(both(u[i, t], u[j, t]) for t in range(3))
                      for j in (0, 1)] for i in (0, 1)])
    assert np.linalg.eigvalsh(want - 1.44 * np.cov(g)).min() > 0
    assert W.both_ways(gains, parts, count, 1.2) == pytest.approx(want)
    now[:] = 0                                                          # themes that differ less than their months explain
    assert W.both_ways(gains, parts, count, 1.2) == pytest.approx(1.44 * np.cov(g))


def test_the_gain_of_the_shared_book_is_the_optimised_one_less_the_equal_one():
    t = tables(12)
    w = W.strategies(t, {f"s{i}": (1999, 1970, 1995) for i in range(12)})
    months, b = R.books(w["Japan"], start=2000 * 12, rules=("equal", W.SHARE))      # nobody is live before 2000
    k = (months >= W.WHEN[0]) & (months < W.WHEN[1])
    y = lambda v: v[k].mean() / v[k].std(ddof=1) * np.sqrt(12)
    gain, _, n = W.gains(w, W.WHEN, {})["share"]["Japan"]
    assert n == 12 and gain()[0] == pytest.approx(y(b[W.SHARE]) - y(b["equal"])) and abs(gain()[0]) > 0.01


def test_a_book_starts_with_nine_live_strategies_known_for_four_years():
    t = tables(12)
    t["Japan"] = t["Japan"].loc[1998 * 12:]
    w = W.strategies(t, {f"s{i}": (1995 + i, 1970, 1990) for i in range(12)})["Japan"]
    b = W.shared(w, (1998 * 12, 2010 * 12), 0.0)["equal"][:, 0]
    assert np.isnan(b[:72]).all() and np.isfinite(b[72:]).all()                    # the ninth paper is of 2003: January 2004
    t["Japan"] = t["Japan"].loc[2002 * 12:]
    w = W.strategies(t, {f"s{i}": (1995, 1970, 1990) for i in range(12)})["Japan"]
    b = W.shared(w, (1998 * 12, 2010 * 12), 0.0)["equal"][:, 0]
    assert np.isnan(b[:96]).all() and np.isfinite(b[96:]).all()                    # 48 known months: January 2006


def fake(monkeypatch, home, there=0.08, sign=1):
    rng = np.random.default_rng(1)
    h, own = rng.standard_normal(2000), rng.standard_normal(2000)
    none = lambda c=None: {"a": np.zeros(1 if c is None else len(c)), "b": np.zeros(1 if c is None else len(c))}
    make = lambda actual, boot: ((lambda c=None: np.array([actual]) if c is None else boot[:len(c)]), none, 9)
    f = {k: {W.HOME: make(home, sign * 0.05 * h), "Japan": make(there, 0.02 * h + 0.03 * own)} for k in ("trust", "share")}
    f["abroad"] = {"Japan": make(there, 0.03 * own)}
    monkeypatch.setattr(W, "gains", lambda *a: f)
    return W.judge({}, W.WHEN, {})


def test_the_fresh_part_takes_out_what_home_announces(monkeypatch):
    r = fake(monkeypatch, 0.10)
    assert r["trust"]["b"] == pytest.approx(0.4, abs=0.03) and "fresh" not in r["abroad"] and "fresh" not in r["share"]
    assert r["trust"]["fresh"]["gain"] == pytest.approx(0.08 - r["trust"]["b"] * 0.10)
    assert r["trust"]["fresh"]["se"] == pytest.approx(0.03 * 1.2, rel=0.1) and r["abroad"]["se"] == pytest.approx(0.03 * 1.2, rel=0.1)
    assert r["trust"]["se"] == pytest.approx(np.hypot(0.02, 0.03) * 1.2, rel=0.1)
    assert r["share"]["se"] == pytest.approx(np.hypot(0.02, 0.03) * 1.8, rel=0.1)


def test_a_theme_seen_only_at_home_keeps_the_rows_in_line():
    t = tables(12)
    for b in W.ABROAD:
        t[b] = t[b].drop(columns=["s0"])
    w, theme = W.strategies(t, {f"s{i}": (2000, 1970, 1995) for i in range(12)}), {f"s{i}": "abc"[(i + 2) // 5] for i in range(1, 12)} | {"s0": "0"}
    g, count = W.gains(w, W.WHEN, theme, None)["trust"], R.draws(156)
    there, names = [v for b, v in g.items() if b != W.HOME], ["0", "a", "b", "c"]
    abroad, home = W.average(there, names), W.average([g[W.HOME]], names)
    assert abroad[1]()[0, 0] == 0 and abs(home[1]()[0, 0]) > 1e-4        # the theme of s0: nothing abroad, something at home
    want = W.both_ways(*zip(abroad, home), count, 1.2)
    r = W.judge(w, W.WHEN, theme, None)["trust"]
    assert r["se"] == pytest.approx(np.sqrt(want[0, 0])) and r["b"] == pytest.approx(max(want[0, 1] / want[1, 1], 0))


def test_a_loss_at_home_never_adds_to_the_gain(monkeypatch):
    r = fake(monkeypatch, -0.10)["trust"]
    assert r["b"] > 0.3 and r["fresh"]["gain"] == pytest.approx(0.08) and r["fresh"]["se"] == pytest.approx(r["se"])
    r = fake(monkeypatch, 0.10, sign=-1)["trust"]                       # nor does a market that moves against home
    assert r["b"] == 0 and r["fresh"]["gain"] == pytest.approx(0.08)


def test_the_judgement_has_twelve_degrees_of_freedom_on_thirteen_years():
    j = W.judged(0.1, 0.05 ** 2, 156)
    law = R.stats.t(12)
    assert j["t"] == pytest.approx(2) and j["p"] == pytest.approx(law.sf(2)) and j["high"] == pytest.approx(0.1 + 0.05 * law.ppf(0.95))


def test_a_theme_is_left_out_everywhere_and_the_others_ranked_again():
    w = W.strategies(tables(12), {f"s{i}": (2000, 1970, 1995) for i in range(12)})
    theme = {f"s{i}": "a" if i < 3 else "b" for i in range(12)}
    out = W.without_a_theme(w, W.WHEN, theme)
    rest = {b: [s for s in v if theme[s["name"]] == "b"] for b, v in w.items()}
    want = [W.gains(rest, W.WHEN, theme, None)["trust"][b][0]()[0] for b in W.ABROAD]
    assert out["a"]["trust"] == pytest.approx(np.mean(want)) and set(out["a"]) == {"trust", "abroad"}
    assert out["b"] == {}                                               # three strategies are too few to choose among


def test_themes_are_means_of_sharpe_over_factors_then_blocks():
    t = tables(4)
    w = W.strategies(t, {f"s{i}": (2000, 1970, 1995) for i in range(4)})
    out = W.by_theme(w, W.WHEN, {"s0": "a", "s1": "a", "s2": "b", "s3": "b"})
    y = [(t[b].loc[2013 * 12:, c] / t[b].loc[2013 * 12:, c].std()).mean() * np.sqrt(12) for b in W.ABROAD for c in ("s0", "s1")]
    assert out["a"]["sharpe"] == pytest.approx(np.mean(y)) and out["a"]["blocks"] == 6
    assert W.who(w, W.WHEN, {"s0": "a", "s1": "a", "s2": "b", "s3": "b"}) == {"a": (0, 2), "b": (1, 2)}


def test_words_in_their_order():
    res = lambda pa, ha, pt, ht: {"abroad": dict(p=pa, high=ha), "trust": dict(p=0.001, high=ht, fresh=dict(p=pt)), "share": dict(p=0, high=9)}
    assert W.verdicts(res(0.049, 0.2, 0.049, 0.2)) == {"abroad": "RULE WINS", "trust": "RULE WINS"}
    assert W.verdicts(res(0.051, 0.2, 0.001, 0.2)) == {"abroad": "OPEN", "trust": "OPEN"}          # the second waits for the first
    assert W.verdicts(res(0.9, 0.04, 0.001, 0.05)) == {"abroad": "STATIC STAYS", "trust": "STATIC STAYS"}
    assert W.verdicts(res(0.001, 0.04, 0.2, 0.051)) == {"abroad": "RULE WINS", "trust": "OPEN"}


def test_papers_of_the_real_table():
    path = W.ROOT / "data" / "jkp_202612" / W.PAPERS
    if not path.exists():
        pytest.skip("data not fetched")
    p = W.papers(path)
    assert len(p) == 142 and p["ret_12_1"] == (1993, 1965, 1989) and p["ni_me"] == (1983, 1963, 1979)
    assert "cop_at" not in p                                            # no paper named


def test_the_shape_is_read_without_a_return(tmp_path):
    rows = [("jpn", "f", 50, 9, "2014-02-28"), ("jpn", "f", 50, 4, "2014-03-31"), ("usa", "g", 50, 9, "2014-03-31")]
    t = W.load(file_of(tmp_path, rows, ()), returns=False)              # the file has no column of returns at all
    assert t["Japan"].to_dict() == {"f": {2014 * 12 + 1: 1.0}} and t["USA"].to_dict() == {"g": {2014 * 12 + 2: 1.0}}


def test_a_made_up_world_has_the_shape_and_the_truth_asked():
    t = tables(40)
    t["Japan"].loc[2000 * 12:2001 * 12, "s3"] = np.nan
    paper = {f"s{i}": (1995, 1970, 1990) for i in range(40)}
    form = ({b: x.notna().where(x.notna()).astype(float) for b, x in t.items()}, paper, {})
    made, p = W.made_up(1, form, kept=1.0, other=0.0, spread=2.0)
    assert set(p) == set(paper) and all((made[b].notna() == t[b].notna()[made[b].columns]).all().all() for b in W.BLOCKS)
    before, after = made["USA"].loc[:1996 * 12 - 1], made["USA"].loc[1996 * 12:]
    y = lambda x: (x.mean() / 0.03 * np.sqrt(12)).to_numpy()
    assert np.corrcoef(y(before), y(after))[0, 1] > 0.9                 # the whole distance to the others is kept
    made, _ = W.made_up(1, form, kept=0.0, other=0.0, spread=2.0)
    assert abs(np.corrcoef(y(made["USA"].loc[:1996 * 12 - 1]), y(made["USA"].loc[1996 * 12:]))[0, 1]) < 0.5
    assert y(made["USA"].loc[1996 * 12:]).mean() == pytest.approx(0.15, abs=0.15)
