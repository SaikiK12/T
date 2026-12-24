"""R598's program on numbers computed by hand."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_one_account as R  # noqa: E402

T = pd.date_range("2026-01-05", periods=4, freq="4h")                     # closing times


def side(close, high, low, paid):
    k = pd.DataFrame({"close": close, "high": high, "low": low}, index=T, dtype=float)
    hours = pd.date_range(T[0], T[-1], freq="h")
    return pd.Series(paid, index=hours, dtype=float), k


SOLD = side([100, 101, 99, 98], [200, 103, 101, 100], [90, 99, 98, 97], 2e-4)
BOUGHT = side([50, 50, 50.5, 50], [60, 51, 51, 51], [10, 49, 50, 49.5], 1e-4)


def test_prices_payments_and_the_worst_instant_by_hand():
    h = R.hold(SOLD, BOUGHT, "2026-01-05", "2026-01-06")
    assert h.price.tolist() == pytest.approx([0, -0.01, 0.02, 0.02])          # 50.5/50 - 99/100; 50/50 - 98/100
    assert h.worst.tolist() == pytest.approx([0, 49 / 50 - 1.03, 1 - 1.01, 0.99 - 1.0])
    # the payment at 04:00 is on the 04:00 close; none at the instant of entry
    got = 2e-4 * (3 * 1.0 + 4 * 1.01 + 4 * 0.99 + 0.98)
    assert h.got.iloc[-1] == pytest.approx(got) and h.got.iloc[0] == 0
    assert h.gave.iloc[-1] == pytest.approx(1e-4 * (3 + 4 + 4 * 1.01 + 1))
    assert h.got.iloc[1] == pytest.approx(2e-4 * (3 + 1.01))


def test_the_book_and_its_words():
    get = {"a": SOLD, "b": BOUGHT}.__getitem__
    r, x = R.read([("a", "b", 2.0, 5.0, 0.07)], get, "2026-01-05", "2026-01-06")
    row = r.iloc[0]
    assert row.cost == 20 and row.price == pytest.approx(400)
    assert row.net == pytest.approx(row.got - row.gave + 400 - 20)
    assert x["days"] == 0.5 and x["net"] == pytest.approx(row.net / 0.5) and x["twice"] == pytest.approx((row.net - 20) / 0.5)
    h = R.hold(SOLD, BOUGHT, "2026-01-05", "2026-01-06")
    assert x["left"] == pytest.approx(1e4 + 2e4 * (h.worst + h.got - h.gave - 0.07 * np.array([2, 1.03, 1.01, 1])).min() - 10)
    ok = dict(net=3.0, over_cash=1.79, twice=2.0, error=1.0, left=5000)
    assert R.word(ok) == "PAYS"
    assert R.word(dict(ok, error=1.3)) == "UNDECIDED" and R.word(dict(ok, twice=1.2)) == "UNDECIDED"
    assert R.word(dict(ok, left=-1)) == "NOT" and R.word(dict(ok, over_cash=-0.1)) == "NOT"


def test_two_pairs_add_and_the_later_one_waits():
    late = tuple(x[x.index >= T[1]] for x in SOLD)
    get = {"a": SOLD, "b": BOUGHT, "c": late}.__getitem__
    r, x = R.read([("a", "b", 1.0, 5.0, 0.07), ("c", "b", 0.5, 5.0, 0.1)], get, "2026-01-05", "2026-01-06")
    assert r.days.tolist() == pytest.approx([0.5, 8 / 24]) and x["days"] == 0.5
    assert x["net"] == pytest.approx(r.net.sum() / 0.5)
    assert r.cost.tolist() == [10, 5]
    assert x["left"] == pytest.approx(1e4 + 1e4 * (R.hold(SOLD, BOUGHT, "2026-01-05", "2026-01-06").eval("worst + got - gave - 0.07 * grown") + 0.5 * R.hold(late, BOUGHT, "2026-01-05", "2026-01-06").eval("worst + got - gave - 0.1 * grown").reindex(T).fillna(0)).min() - 7.5)


def test_error_of_a_mean_with_linked_days():
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert R.newey(x, 0) == pytest.approx(np.sqrt(1.25 / 4))
    assert R.newey(x, 1) == pytest.approx(np.sqrt((1.25 + 2 * 0.5 * (0.75 + -0.25 + 0.75) / 4) / 4))


def test_a_look_is_read_once_and_not_before_its_day():
    assert R.LOOKS[2][2] == "2027-01-20" and R.LOOKS[1][1] == R.LOOKS[2][0] and R.LOOKS[3] == ("2026-11-21", "2027-04-05", "2027-04-05")


def test_error_adds_the_two_parts():
    """Forty days, prices of the two legs apart by turns, payments that change with the day."""
    t = pd.date_range("2026-01-05", periods=241, freq="4h")
    hours = pd.date_range(t[0], t[-1], freq="h")
    k = pd.DataFrame({c: 100.0 for c in ("close", "high", "low")}, index=t)
    apart = k.assign(close=100 * np.exp(0.001 * (np.arange(241) % 2)))
    rate = pd.Series(1e-5 * (hours.dayofyear.to_numpy() % 20 < 10), index=hours)
    zero = pd.Series(1e-6, index=hours)
    get = {"a": (rate, k), "b": (zero, apart)}.__getitem__
    _, x = R.read([("a", "b", 2.0, 5.0, 0.07)], get, "2026-01-05", "2026-02-14")
    h = R.hold(*map(get, "ab"), "2026-01-05", "2026-02-14")
    end = (h.got - h.gave).to_numpy()[::6]                                      # midnight to midnight
    assert R.by_day(h).to_numpy() == pytest.approx(np.diff(end)) and len(end) == 41
    prices = 2 * 1e4 * h.ratio.std()
    payments = 2 * 1e4 * R.newey(np.diff(end), 14)
    assert x["days"] == 40 and x["error"] == pytest.approx(np.hypot(prices * 2 ** 0.5 / 40, payments))
    # two pairs that part together weigh twice, not the square root of two
    _, y = R.read([("a", "b", 1.0, 5.0, 0.07)] * 2, get, "2026-01-05", "2026-02-14")
    assert y["error"] == pytest.approx(x["error"])


def test_a_pair_that_closes_keeps_its_last_value():
    early = tuple(x[x.index <= T[1]] for x in SOLD)
    get = {"a": SOLD, "b": BOUGHT, "c": early}.__getitem__
    _, x = R.read([("b", "a", 1.0, 0.0, 0.0), ("b", "c", 1.0, 0.0, 0.0)], get, "2026-01-05", "2026-01-06")
    one = R.hold(BOUGHT, SOLD, "2026-01-05", "2026-01-06").eval("worst + got - gave").to_numpy()
    assert one.argmin() == 3 and x["left"] == pytest.approx(1e4 * (1 + one[3] + one[1]))


def test_files_give_hours_and_closing_times(tmp_path):
    for sub in ("funding", "candles_4h"):
        (tmp_path / sub).mkdir()
    ms = lambda s: int(pd.Timestamp(s).timestamp() * 1000)
    pd.DataFrame({"time": [ms("2026-01-05 01:00") + 57, ms("2026-01-05 02:00") - 40], "fundingRate": ["0.1", "0.2"], "premium": ["0", "0"]}).to_parquet(tmp_path / "funding/a.parquet")
    pd.DataFrame({"open_ms": [ms("2026-01-05 00:00")], "open": ["1"], "high": ["2"], "low": ["1"], "close": ["1.5"], "volume": ["9"]}).to_parquet(tmp_path / "candles_4h/a.parquet")
    f, k = R.load("a", tmp_path)
    assert f.to_dict() == {pd.Timestamp("2026-01-05 01:00"): 0.1, pd.Timestamp("2026-01-05 02:00"): 0.2}
    assert k.close.to_dict() == {pd.Timestamp("2026-01-05 04:00"): 1.5}
