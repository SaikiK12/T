"""R599's reader on numbers computed by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_four_books as F  # noqa: E402

FRI = pd.date_range("2026-10-09", periods=4, freq="7D")


def table(**k):
    return pd.DataFrame({n: pd.Series(v, FRI[: len(v)]) for n, v in k.items()})


def test_whole_weeks_run_from_saturday_to_friday_and_drop_the_broken_ones():
    d = pd.Series(1.0, pd.date_range("2026-10-02", "2026-10-18"))             # a Friday, two whole weeks, a Saturday and a Sunday
    w = F.whole_weeks(d)
    assert list(w.index) == list(FRI[:2]) and list(w) == [7, 7]
    assert list(F.whole_weeks(d.drop(pd.Timestamp("2026-10-05"))).index) == [FRI[1]]


def test_pooled_mean_and_error_by_hand():
    x = table(a=[1.0, 3.0], b=[2.0, 0.0, 4.0, 2.0])
    m, s = F.pooled(x, {"a": 0.5, "b": 0.25}, less=0.2)
    assert m == pytest.approx(0.5 * 2 + 0.25 * 2 - 0.2)
    e = np.array([-0.25, 0.25 - 0.125, 0.125, 0.0])                             # share x (gain - mean) / weeks of that book
    want = e @ e + 2 * (2 / 3) * (e[1:] @ e[:-1]) + 2 * (1 / 3) * (e[2:] @ e[:-2])
    assert s == pytest.approx(want ** 0.5)


def test_the_words(monkeypatch):
    names = list(F.SHARE)
    monkeypatch.setattr(F, "pooled", lambda b: (monkeypatch.t, 1.0), raising=True)
    x = pd.DataFrame({k: [0.01, 0.02] for k in names})
    for t, one, two in ((2.0, "PAYS", "PAYS"), (1.99, "GO ON", "PAYS"), (1.5, "GO ON", "PAYS"), (1.49, "GO ON", "UNDECIDED"), (0.01, "GO ON", "UNDECIDED"), (0.0, "GO ON", "GONE"), (-0.99, "GO ON", "GONE"), (-1.0, "STOP", "GONE")):
        monkeypatch.t = t
        assert (F.word(x, 1), F.word(x, 2)) == (one, two), t
    monkeypatch.t = 9.0                                                          # one book carries all, the others lose
    y = pd.DataFrame({k: [0.5, 0.5] if k == "sale" else [-0.01, -0.01] for k in names})
    assert (F.word(y, 1), F.word(y, 2)) == ("GO ON", "UNDECIDED")


def test_nothing_is_opened_before_the_four_lanes_have_read(tmp_path):
    e = tmp_path / "experiments"
    assert F.waiting(1, tmp_path) == F.waiting(2, tmp_path) == ["R569", "R574", "R593", "R597"]
    for f, t in (("kraken_fast_v1/results/daily.csv.gz", ""), ("big_trend_fwd_v1/results/days_2027-03-31.csv", ""), ("vol_paper_v1/results/weeks_1.csv", ""), ("vol_paper_v1/results/word_1.txt", "GO ON"), ("vol_weekend_v1/results/look1.txt", "ANSWER: UNDECIDED; x")):
        (e / f).parent.mkdir(parents=True, exist_ok=True)
        (e / f).write_text(t)
    assert F.waiting(1, tmp_path) == [] and F.waiting(2, tmp_path) == ["R574", "R593", "R597"]
    (e / "big_trend_fwd_v1/results/look_2027-03-31.json").write_text('{"word": "GOES ON"}')
    assert "R574" in F.waiting(2, tmp_path)
    (e / "big_trend_fwd_v1/results/look_2027-03-31.json").write_text('{\n "word": "STOP"}')
    (e / "vol_paper_v1/results/word_1.txt").write_text("PAYS\n")
    (e / "vol_weekend_v1/results/look1.txt").write_text("ANSWER: ABSENT; x")
    assert F.waiting(2, tmp_path) == []


def test_the_four_books_are_put_on_the_same_weeks(tmp_path, monkeypatch):
    import run_vol_weekend as V
    import subprocess
    e = tmp_path / "experiments"
    for f in ("kraken_fast_v1", "big_trend_fwd_v1", "vol_paper_v1"):
        (e / f / "results").mkdir(parents=True)
    days = pd.date_range("2026-10-03", "2026-10-16")
    pd.concat([pd.DataFrame({"fixed20_2x": v, "fixed20_1x": 9.0, "pair": p}, days) for p, v in (("kraken+hyperliquid", 0.001), ("binance+kraken", 5.0))]).to_csv(e / "kraken_fast_v1/results/daily.csv.gz")
    pd.DataFrame({"book": 0.002, "never short": 9.0}, days[7:]).to_csv(e / "big_trend_fwd_v1/results/days_2027-03-31.csv")
    pd.DataFrame({"coin": ["BTC", "ETH", "BTC"], "friday": ["2026-10-02", "2026-10-02", "2026-10-09"], "gross": [100.0, 50, 10], "cost": [10.0, 20, 30]}).to_csv(e / "vol_paper_v1/results/weeks_1.csv", index=False)
    (e / "vol_paper_v1/results/weeks_2.csv").write_text((e / "vol_paper_v1/results/weeks_1.csv").read_text())
    monkeypatch.setattr(F, "ROOT", tmp_path)
    monkeypatch.setattr(V, "fetch", lambda last: ({"BVIV": 0.03, "EVIV": 0.01}, None))
    monkeypatch.setattr(V, "leg", lambda d, sats: pd.Series([d, d, d if d > 0.02 else np.nan] + [np.nan] * (len(sats) - 3), sats))   # the third week lacks one contract
    monkeypatch.setattr(V, "costs", lambda q, n, sats: (pd.Series(0.005, sats), 2))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: type("R", (), {"stdout": "utc,contract\n2026-10-03T09:00:00Z,BVIV\n"}))
    b = F.books(1)
    assert list(b.index) == list(FRI[:2])
    assert np.allclose(b.carry, 0.007) and np.isnan(b.trend.iloc[0]) and b.trend.iloc[1] == pytest.approx(0.014)
    c = F.books(2).trend.dropna()                                                # the trend stopped at its first look: zeros until the last day of the second
    assert c.iloc[0] == pytest.approx(0.014) and (c.iloc[1:] == 0).all() and (c.index[-1], len(c)) == (pd.Timestamp("2027-12-10"), 61)
    assert np.allclose(b.weekend, 0.015) and np.allclose(b.sale, [0.006, -0.002])
