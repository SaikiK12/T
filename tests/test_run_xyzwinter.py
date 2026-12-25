"""R1400's program on made-up candles whose answer is worked out by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_xyzwinter as W

H4 = W.BAR
FRI = int(pd.Timestamp("2025-12-05").value // 10 ** 6)


def candles(moves, friday=FRI, first=None, n=5):
    """moves: contract -> (price at Saturday 00:00, at Monday 00:00, next trade, at Monday 04:00)."""
    out = []
    for c, (a, b, o, x) in moves.items():
        born = friday - 6 * W.DAY if first is None else first.get(c, friday - 6 * W.DAY)
        out.append((c, born, 1., 1., 1., 1., 1., 1))
        for end, op, cl in ((friday + W.DAY, 7., a), (friday + 3 * W.DAY, 8., b), (friday + 3 * W.DAY + H4, o, x)):
            out.append((c, end - H4, op, 9., 1., cl, 1., n))
    return pd.DataFrame(out, columns="coin t o h l c v n".split())


UP, DOWN = 100 * np.exp(0.01), 100 * np.exp(-0.01)                  # 100 bp up and down in logs
FIVE = {"A": (100, UP, UP, UP * 0.996), "B": (100, DOWN, DOWN * 1.001, DOWN * 1.002), "C": (100, 100, 100, 150), "D": (100, 100, 100, 50), "E": (100, 100, 100, 100)}


def test_book_by_hand():
    d = W.moves(candles(FIVE), ["2025-12-05"])
    assert len(d) == 5 and d.move[0] == pytest.approx(100) and d.move[1] == pytest.approx(-100)
    b = W.book(d)                                                   # A sold: +40; B bought: +20; the middle ones not traded
    assert b.gross.iloc[0] == pytest.approx(30) and b.trades.iloc[0] == 2 and b.contracts.iloc[0] == 5
    assert W.book(d, "after_next").gross.iloc[0] == pytest.approx((40 + 1e4 * (1.002 / 1.001 - 1)) / 2)


def test_sides_weigh_the_same_whatever_their_number():
    m = dict(FIVE, F=(100, UP, UP, UP * 0.999), G=(100, 100, 100, 100))     # two sold (+40 and +10: +25), one bought (+20)
    assert W.book(W.moves(candles(m), ["2025-12-05"])).gross.iloc[0] == pytest.approx(22.5)


def test_the_median_move_is_taken_off():
    m = {k: (a, b * np.exp(0.02), o * np.exp(0.02), x * np.exp(0.02)) for k, (a, b, o, x) in FIVE.items()}
    b = W.book(W.moves(candles(m), ["2025-12-05"]))
    assert b.gross.iloc[0] == pytest.approx(30) and b.trades.iloc[0] == 2


def test_threshold_of_fifty_points():
    for bp, trades in ((49.9, 1), (50.1, 2)):
        m = dict(FIVE, F=(100, 100 * np.exp(bp / 1e4), 100, 100), B=(100, DOWN, DOWN, DOWN), A=(100, 100, 100, 100), G=(100, 100, 100, 100))
        b = W.book(W.moves(candles(m), ["2025-12-05"]))
        assert (b.trades.iloc[0] if len(b) else 1) == trades


def test_who_counts():
    late = W.moves(candles(FIVE, first={"C": FRI - 6 * W.DAY + H4}), ["2025-12-05"])
    assert set(late.coin) == set("ABDE") and W.book(late).empty      # four contracts are too few
    p = candles(FIVE)
    p.loc[(p.coin == "B") & (p.t == FRI + 3 * W.DAY - H4), "n"] = 0
    assert "B" not in set(W.moves(p, ["2025-12-05"]).coin)
    assert "B" not in set(W.moves(p[~((p.coin == "B") & (p.t == FRI + 3 * W.DAY))], ["2025-12-05"]).coin)
    one_side = dict(FIVE, B=(100, 100, 100, 100))
    assert W.book(W.moves(candles(one_side), ["2025-12-05"])).empty


def test_words():
    x = np.tile([30., 40, 50, 20, 35, 45], 3)
    assert W.word(x, x) == "HOLDS" and W.word(-x, x) == "ABSENT" and W.word(x, -x) == "UNDECIDED"
    assert W.word(x * 0, x) == "ABSENT"
    assert W.word(x[:12], x[:12]) == "HOLDS" and W.word(x[:11], x[:11]) == W.word(-x[:11], x[:11]) == "UNDECIDED"
    for n, over, under in ((18, 1.745, 1.735), (12, 1.80, 1.79)):    # the bar is 1.740 with 18 week-ends, 1.796 with 12
        y = np.array([1., -1] * (n // 2))
        s = y.std(ddof=1) / np.sqrt(n)
        assert W.word(y + over * s, x) == "HOLDS" and W.word(y + under * s, x) == "UNDECIDED"
    z = np.r_[np.zeros(17), 10.]                                    # everything from one week-end: t cannot pass 1
    assert W.tstat(z) == pytest.approx(1) and W.word(z, x) == "UNDECIDED"


def test_week_ends():
    d = W.days(W.FIRST, W.LAST)
    assert len(d) == 18 and d[0] == "2025-12-05" and d[-1] == "2026-04-24"
    assert not {"2026-01-16", "2026-02-13", "2026-04-03"} & set(d) and {"2025-12-26", "2026-01-02"} <= set(d)


def test_read_once_in_a_folder_of_its_own(tmp_path, capsys):
    days = W.days(W.FIRST, W.LAST)
    p = pd.concat([candles(FIVE, int(pd.Timestamp(f).value // 10 ** 6)).iloc[lambda q: (q.index % 4 > 0) | (i == 0)] for i, f in enumerate(days)])
    p = pd.concat([p, candles({"Z": (100, 100, 100, 100)}).assign(n=[1, 5, 5, 0])])
    p.loc[(p.coin == "A") & (p.t == int(pd.Timestamp("2026-04-27").value // 10 ** 6)), "c"] *= 0.999
    assert W.read(p, tmp_path) == "HOLDS"
    text = (tmp_path / "read.txt").read_text()
    assert text.splitlines()[0] == "word: HOLDS" and [x.split("week-ends:")[1].split(" bp")[0].strip() for x in text.splitlines()[1:6]] == ["+22.4", "+17.4", "+30.3", "+14.6", "+6.2"]
    assert "entry at 19:00 New York (to 27 February)             11 week-ends" in text
    assert "2025-12-05 5 contracts, 2 trades, +22.2" in text and "2026-04-24 5 contracts, 2 trades, +27.1" in text and "week-ends nobody read on any venue (to 20 February)  10 week-ends" in text
    assert "last candle, a thing known only after the entry: 1" in text      # Z on 5 December
    assert "without one contract, the mean after costs becomes: A " in text or "becomes: B " in text
    with pytest.raises(SystemExit):
        W.read(p, tmp_path)


def test_the_next_trade_pays_costs_too():
    low = {k: (a, b, (x * 1.0005 if k == "A" else o if k != "B" else x / 1.0005), x) for k, (a, b, o, x) in FIVE.items()}   # +5 bp a side from the next trade, under the cost
    d = pd.concat([W.moves(candles(low, int(pd.Timestamp(f).value // 10 ** 6)), [f]) for f in W.days(W.FIRST, W.LAST)])
    d.loc[d.index[0], "after"] -= 1
    assert W.report(d)[0] == "UNDECIDED"


def test_without_one_contract():
    m = dict(FIVE, F=(100, UP, UP, UP), G=(100, 100, 100, 100))
    d = pd.concat([W.moves(candles(m, int(pd.Timestamp(f).value // 10 ** 6)), [f]) for f in W.days(W.FIRST, W.LAST)])
    said = next(x for x in W.report(d)[1] if x.startswith("without one contract"))
    assert "A +2.2" in said and "F +22.2" in said and "C +12.2" in said and said.index("F +22.2") < said.index("C +12.2")   # in all +12.15: A gives 40, F nothing, B 20


def test_costs_and_euros():
    t = W.line("x", np.array([10., 20, 30]))
    assert "+20.0 bp" in t and "+7.2 bp of capital a day, +1.43 euros" in t and "without the best +15.0" in t and "worst +10" in t
