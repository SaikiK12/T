"""R574's book against numbers computed by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_big_trend as B  # noqa: E402
import run_big_trend_fwd as W  # noqa: E402

T = pd.date_range("2026-01-01", "2026-06-10 23:00", freq="h")


def made(seed, drift=2e-4):
    g = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(drift + 0.005 * g.standard_normal(len(T)))), index=T)


P = {"BTC": made(1), "ETH": made(2, -4e-4)}
R = {k: pd.Series(1e-5 * (1 + np.arange(len(T)) % 24) * np.where(np.arange(len(T)) % 24 == 0, 11, 1), index=T) for k in P}      # hour h: (1 + h) / 100,000; hour 0: 11 / 100,000
R = {k: r.where(r.index >= "2026-05-21", r / 2) for k, r in R.items()}                           # half of that before 21 May


def test_one_day_by_hand():
    y = W.books(P, R, "2026-05-01", "2026-06-05")
    d, e = pd.Timestamp("2026-05-20"), pd.Timedelta(days=1)
    f, c = (pd.DataFrame({k: B.daily(h)[i] for k, h in P.items()}) for i in (0, 1))
    pos = B.book(f, c, pay=0.0)[1]
    assert pos.loc[d, "BTC"] > 0 > pos.loc[d, "ETH"]
    gain = sum(pos.loc[d, k] * (P[k][d + e] / P[k][d] - 1) for k in P)                           # filled at the close of the first hour, held to the next fill
    pay = pos.loc[d].sum() * 1e-5 * (299 / 2 + 11)                                               # the 24 hours from 01:00: hours 1 to 23 at half (299 / 2), then hour 0 of the 21st (11)
    turn = (pos.loc[d] - pos.loc[d - e]).abs().sum()
    assert y.loc[d, "book"] == pytest.approx(gain - pay - 7e-4 * turn)
    assert y.loc[d, "funding paid"] == pytest.approx(pay)
    held = pos.loc[d].clip(lower=0)
    assert y.loc[d, "never short"] == pytest.approx(held.BTC * (P["BTC"][d + e] / P["BTC"][d] - 1) - held.BTC * 1.605e-3 - 7e-4 * (held - pos.loc[d - e].clip(lower=0)).abs().sum())
    assert y.loc[d, "prop firm costs"] == pytest.approx(gain - pos.loc[d].abs().sum() * 0.30 / 365 - 8.5e-4 * turn)


def test_the_first_day_pays_for_the_whole_book():
    a, b = W.books(P, R, "2026-05-01", "2026-06-05"), W.books(P, R, "2026-04-20", "2026-06-05")
    pos = B.book(*(pd.DataFrame({k: B.daily(h)[i] for k, h in P.items()}) for i in (0, 1)), pay=0.0)[1]
    d = pd.Timestamp("2026-05-01")
    assert b.book[d] - a.book[d] == pytest.approx(7e-4 * (pos.loc[d].abs().sum() - (pos.loc[d] - pos.loc[d - pd.Timedelta(days=1)]).abs().sum()))
    assert np.allclose(a.book[1:], b.book[a.index[1:]])


def test_a_missing_day_stops_the_reading():
    with pytest.raises(AssertionError, match="price"):
        W.books({**P, "ETH": P["ETH"][P["ETH"].index.normalize() != "2026-05-10"]}, R, "2026-05-01", "2026-06-05")
    r = {**R, "ETH": R["ETH"].drop([pd.Timestamp("2026-05-10 05:00"), pd.Timestamp("2026-05-10 06:00")])}
    d = pd.Timestamp("2026-05-10")
    pos = B.book(*(pd.DataFrame({k: B.daily(h)[i] for k, h in P.items()}) for i in (0, 1)), pay=0.0)[1].loc[d]
    whole, less = W.books(P, R, "2026-05-01", "2026-06-05"), W.books(P, r, "2026-05-01", "2026-06-05")
    day = 0.5e-5 * (299 + 11)                                                                    # hours 1 to 23, then hour 0 of the next day, all at half before 21 May
    assert less["funding paid"][d] - whole["funding paid"][d] == pytest.approx(pos.ETH * ((day - 0.5e-5 * 13) * 24 / 22 - day))      # hours 5 and 6 (6 + 7 = 13) replaced by the day's mean
    with pytest.raises(AssertionError, match="funding"):
        W.books(P, {**R, "ETH": R["ETH"].drop([pd.Timestamp(f"2026-05-10 0{h}:00") for h in (5, 6, 7)])}, "2026-05-01", "2026-06-05")
    with pytest.raises(AssertionError, match="funding"):
        W.books(P, {**R, "ETH": R["ETH"][:"2026-06-01"]}, "2026-05-01", "2026-06-05")


def test_the_fall_and_the_word():
    x = pd.Series([-0.1, 0.05, -0.16, 0.3])
    assert W.fall(x) == pytest.approx(-0.21) and W.fall(pd.Series([0.1, -0.05, 0.02])) == pytest.approx(-0.05)
    y = pd.DataFrame({k: x for k in ("book", "steps of a tenth", "at most half", "never short", "prop firm costs", "size", "funding paid")})
    assert W.table(y)["word"] == "STOP" and W.table(y * 0.9)["word"] == "GOES ON"
    assert W.table(y)["book"]["bp_day"] == pytest.approx(225) and W.table(y)["book"]["up_days"] == 0.5


def test_the_cut_to_half_of_the_capital():
    a = W.books({k: 100 * (h / 100) ** 0.1 for k, h in P.items()}, R, "2026-05-01", "2026-06-05")  # ten times calmer: a book ten times larger
    d = a.index[(a["size"] > 0.5) & (a["size"].shift(1) > 0.5)][0]
    before = a["size"][d - pd.Timedelta(days=1)]
    assert a["size"][d] > 0.5 and before > 0.5
    f, c = (pd.DataFrame({k: B.daily(100 * (h / 100) ** 0.1)[i] for k, h in P.items()}) for i in (0, 1))
    pos = B.book(f, c, pay=0.0)[1]
    p, q = pos.loc[d] * 0.5 / a["size"][d], pos.loc[d - pd.Timedelta(days=1)] * 0.5 / before
    r = f.loc[d + pd.Timedelta(days=1)] / f.loc[d] - 1
    assert a.loc[d, "at most half"] == pytest.approx(float((p * r).sum() - a.loc[d, "funding paid"] * 0.5 / a["size"][d] - 7e-4 * (p - q).abs().sum()))


def test_a_look_waits_for_its_last_day_and_is_one_of_two():
    with pytest.raises(AssertionError, match="not over"):
        W.fetch("/nonexistent", "2027-12-15")
    with pytest.raises(AssertionError, match="not a look"):
        W.fetch("/nonexistent", "2026-12-01")
    with pytest.raises(AssertionError, match="not a look"):
        W.look("/nonexistent", "2027-02-01")
