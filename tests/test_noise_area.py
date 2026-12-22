import importlib.util
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

spec = importlib.util.spec_from_file_location("noise_area", Path(__file__).resolve().parent.parent / "scripts/run_noise_area.py")
N = importlib.util.module_from_spec(spec)
spec.loader.exec_module(N)


def quiet(n=17, size=390):
    """Sessions whose close is 100 or 101 in turn and that move 1% and back inside the day, so sigma is 1% after the first minutes."""
    c = np.full((n, size), 100.0)
    c[:, 10:-1] = 101.0
    c[::2, -1] = 101.0
    return pd.date_range("2024-01-01", periods=n, freq="B"), c, np.full(n, 100.0)


def test_a_long_day_by_hand():
    days, c, o = quiet()
    c[16, :] = 100
    c[16, 59:] = 103                                                        # above 101 x 1.01 at 10:30, not at 10:00
    c[16, 60:119] = 104
    c[16, 119:] = 102                                                       # 102 is under the band: out at 11:30... the mark of minute 119
    vol = pd.Series(c[1:16, -1] / c[:15, -1] - 1).iloc[-14:].std(ddof=1)
    r = N.rule(days, c, c, o).iloc[-1]
    size = min(4, 0.02 / vol)
    assert c[15, -1] == 100 and r["size"] == pytest.approx(size) and r.orders == 1 + 1
    assert r.gross == pytest.approx(size * (102 - 103) / 100) and r.fills == pytest.approx(2 * size)
    late = N.rule(days, c, c, o, late=1).iloc[-1]
    assert late.gross == pytest.approx(size * (102 - 104) / 100)


def test_the_band_starts_from_the_last_close_and_the_average_price_can_veto():
    days, c, o = quiet()
    c[16, :] = 101.5
    assert N.rule(days, c, c, o).fills.iloc[-1] == 0                        # 101.5 < 101 x 1.01 would trade from the open alone: here last close is 100
    c2 = c.copy()
    c2[15, -1] = 99.0
    c2[16, :] = 98.4
    o2 = o.copy()
    o2[16] = 99.5
    typ = c2.copy()
    assert N.rule(days, c2, typ, o2).fills.iloc[-1] == 0                    # below the open's band but not below the average price
    typ[16, :10] = 110
    r = N.rule(days, c2, typ, o2)
    assert r.fills.iloc[-1] == 0                                            # 98.4 is above 99 x 0.99 = 98.01
    c2[16, 300:] = 97.0
    r = N.rule(days, c2, typ, o2).iloc[-1]
    assert r.fills > 0 and r.gross == pytest.approx(0.0)                    # short from minute 329 at 97, out at 97


def test_a_short_that_turns_long_pays_four_units_of_fills_and_the_cap_is_four():
    days, c, o = quiet()
    c[1:16, -1] = 100.0
    c[:16, -1] += np.linspace(0, 0.01, 16)
    c[16, :] = 100
    c[16, 20:] = 97
    c[16, 80:] = 105
    r = N.rule(days, c, c, o).iloc[-1]
    assert r["size"] == 4 and r.fills == pytest.approx(16) and r.gross == pytest.approx(4 * (97 - 105) / 100)


def test_the_last_mark_is_thirty_minutes_before_the_end_in_every_session():
    for size in (390, 510, 360):
        days, c, o = quiet(size=size)
        c[16, :] = 100
        c[16, size - 31:] = 104
        r = N.rule(days, c, c, o).iloc[-1]
        assert r.fills > 0
        c[16, size - 31] = 100
        assert N.rule(days, c, c, o).iloc[-1].fills == 0


def make(tmp, pair, tz, day, first, size, drop=(), stamp="2024"):
    N.bars.cache_clear()
    t = pd.date_range(f"{day} {first // 60:02d}:{first % 60:02d}", periods=size, freq="min", tz=tz)
    if int(day[:4]) < 2019:
        t = t.tz_convert("America/New_York").tz_localize(None)
    else:
        t = t.tz_convert("Europe/Athens").tz_localize(None) - pd.Timedelta(hours=7)
    keep = [i for i in range(size) if i not in set(drop)]
    text = "\n".join(f"{t[i]:%Y%m%d %H%M%S};{i + 1}.5;{i + 3};{i + 0.5};{i + 1};0" for i in keep) + "\n"
    with zipfile.ZipFile(tmp / f"{pair}_{stamp}.zip", "w") as z:
        z.writestr("a.csv", text)
        z.writestr("a.txt", "status")


@pytest.mark.parametrize("pair,day", [("SPXUSD", "2024-07-10"), ("SPXUSD", "2024-03-20"), ("SPXUSD", "2018-03-20"), ("SPXUSD", "2019-10-30"), ("GRXEUR", "2024-03-20"),
                                      ("GRXEUR", "2018-03-20"), ("UKXGBP", "2024-12-10"), ("JPXJPY", "2024-07-10")])
def test_bars_reads_the_local_session(tmp_path, pair, day):
    tz, first, size, _ = N.MARKET[pair]
    make(tmp_path, pair, tz, day, first, size, drop=(5, 6), stamp=day[:4])
    days, c, typ, o = N.bars(tmp_path, pair, "2018-01-01", "2025-01-01")
    assert list(days) == [pd.Timestamp(day)] and c.shape == (1, size) and o[0] == 1.5 and c[0, 0] == 1 and c[0, -1] == size
    assert c[0, 6] == c[0, 4] == 5 and typ[0, 6] == 5 and typ[0, 7] == pytest.approx((10 + 7.5 + 8) / 3)


def test_bars_leaves_out_sessions_with_holes(tmp_path):
    for drop, n in ((range(100, 114), 1), (range(100, 115), 0), (range(385, 390), 0), (range(386, 390), 1), (range(0, 5), 1), (range(0, 6), 0)):
        make(tmp_path, "SPXUSD", "America/New_York", "2024-07-10", 570, 390, drop)
        assert len(N.bars(tmp_path, "SPXUSD", "2024-01-01", "2025-01-01")[0]) == n, (drop, n)
    make(tmp_path, "JPXJPY", "Asia/Tokyo", "2024-07-10", 540, 360, range(150, 210))
    assert len(N.bars(tmp_path, "JPXJPY", "2024-01-01", "2025-01-01")[0]) == 1
    make(tmp_path, "JPXJPY", "Asia/Tokyo", "2024-07-10", 540, 360, range(100, 160))
    assert len(N.bars(tmp_path, "JPXJPY", "2024-01-01", "2025-01-01")[0]) == 0


def burst(tmp, year, clock, tz="America/New_York", first=570):
    """A year whose quotes swing more in the minute the exchange opens, stamped by one of the two clocks."""
    rows = []
    for day in (f"{year}-03-20", f"{year}-07-10"):
        t = pd.date_range(f"{day} {first // 60:02d}:{first % 60:02d}", periods=200, freq="min", tz=tz) - pd.Timedelta(minutes=100)
        raw = t.tz_convert("America/New_York").tz_localize(None) if clock == "New York" else t.tz_convert("Europe/Athens").tz_localize(None) - pd.Timedelta(hours=7)
        rows += [f"{x:%Y%m%d %H%M%S};100;{100 * (1.005 if k == 100 else 1.001)};100;100;0" for k, x in enumerate(raw)]
    with zipfile.ZipFile(tmp / f"SPXUSD_{year}.zip", "w") as z:
        z.writestr("a.csv", "\n".join(rows) + "\n")


def test_the_clock_guard_tells_the_two_clocks_apart(tmp_path):
    for year, true in ((2018, "New York"), (2025, "server")):
        burst(tmp_path, year, true)
        right, wrong = N.clock_burst(tmp_path, "SPXUSD", year)
        assert right == pytest.approx(np.log(1.005) / np.log(1.001)) and right > 1.5 * wrong
        burst(tmp_path, year, "server" if true == "New York" else "New York")
        right, wrong = N.clock_burst(tmp_path, "SPXUSD", year)
        assert not right > 1.5 * wrong


def test_the_band_uses_the_last_fourteen_sessions():
    days, c, o = quiet(18)
    c[3, 300] = 100 * (1 + 0.14)                                            # the fourteenth session before the last: sigma there is (13 x 1% + 14%) / 14
    c[17, :] = 100
    c[17, 299:] = 102.5
    c[:17, 299] = c[:17, 300]
    r = N.rule(days, c, c, o)
    assert r.index[0] == days[15] and r.fills.iloc[-1] > 0                  # minute 299: 101 x 1.01929 = 102.9 is not passed; minute 329: 101 x 1.01 is
    c[17, 329:] = 100
    assert N.rule(days, c, c, o).fills.iloc[-1] == 0
    c[3, 299] = 101
    assert N.rule(days, c, c, o).fills.iloc[-1] > 0


def test_bars_skips_weekends(tmp_path):
    make(tmp_path, "SPXUSD", "America/New_York", "2024-07-13", 570, 390)
    assert len(N.bars(tmp_path, "SPXUSD", "2024-01-01", "2025-01-01")[0]) == 0


def test_bars_stops_before_the_end_date(tmp_path):
    make(tmp_path, "SPXUSD", "America/New_York", "2024-07-10", 570, 390)
    assert len(N.bars(tmp_path, "SPXUSD", "2024-01-01", "2024-07-10")[0]) == 0
    assert len(N.bars(tmp_path, "SPXUSD", "2024-07-10", "2024-07-11")[0]) == 1


def test_book_charges_each_fill_and_averages_the_markets_open(monkeypatch):
    ix = pd.to_datetime(["2025-01-31", "2025-02-03", "2025-02-04"])
    t = pd.DataFrame({"gross": [9.0, 0.01, 0.02], "fills": [0.0, 2.0, 4.0], "size": 1.0, "orders": 1}, index=ix)
    asked = []
    monkeypatch.setattr(N, "bars", lambda f, p, a, b: asked.append((a, b)) or (p,))
    monkeypatch.setattr(N, "rule", lambda p, late: t if p == "SPXUSD" else t.iloc[:2] * [2, 1, 1, 1])
    one, nets = N.book("x", N.US, "2025-02-01", "2025-03-01", 1)
    a, b = N.MARKET["SPXUSD"][3], N.MARKET["NSXUSD"][3]
    assert a == pytest.approx(0.41e-4, rel=0.01) and b == pytest.approx(0.318e-4, rel=0.01)
    assert nets[1].mean(axis=1).tolist() == pytest.approx([(0.01 - 2 * a + 0.02 - 2 * b) / 2, 0.02 - 4 * a])
    assert nets[3].SPXUSD.iloc[0] == pytest.approx(0.01 - 6 * a)
    assert set(asked) == {("2024-12-18", "2025-03-01")}
    assert len(N.book("x", N.US, "2025-02-03", "2025-03-01", 1)[1][1]) == 2
    d = N.describe(one, nets)
    assert d["bp_day_1x"] == pytest.approx(1e4 * nets[1].mean(axis=1).mean()) and d["sharpe"] == pytest.approx(nets[1].mean(axis=1).mean() / nets[1].mean(axis=1).std() * np.sqrt(252))
    assert d["markets"]["SPXUSD"]["breakeven_bp_a_fill"] == pytest.approx(1e4 * 0.03 / 6)


def test_by_month_by_hand():
    y = pd.Series([1.0, 1.0, 4.0], index=pd.to_datetime(["2025-01-02", "2025-01-03", "2025-02-03"]))
    t, crit, m = N.by_month(y)
    assert m.tolist() == [2, 4] and t == pytest.approx(3 / np.sqrt(2) * np.sqrt(2)) and crit > 12


def test_words():
    assert [N.word_markets(*a) for a in ((2, 2, 1), (2, 2, 0), (1.9, 2, 1), (-2, 2, -1), (-1.9, 2, -1))] == ["PASS", "NULL", "NULL", "REVERSED", "NULL"]
    d = 0.91 * np.sqrt(1.6)
    up = (np.log(3) + d * d / 2) / d
    assert N.word_time(up + 1e-6, 1.6)[1] == "SUPPORTS" and N.word_time(up - 1e-3, 1.6)[1] == "SILENT"
    dn = (-np.log(3) + d * d / 2) / d
    assert N.word_time(dn - 1e-6, 1.6)[1] == "AGAINST" and N.word_time(dn + 1e-3, 1.6)[1] == "SILENT"


@pytest.mark.parametrize("us,others,words", [(4, 4, ("PASS", "SUPPORTS", True)), (-4, 4, ("PASS", "AGAINST", False)), (4, 0, ("NULL", "SUPPORTS", False)), (4, -4, ("REVERSED", "SUPPORTS", False))])
def test_frozen_decides_on_the_right_books_and_runs_once(tmp_path, monkeypatch, us, others, words):
    import sys
    import types
    monkeypatch.setitem(sys.modules, "lab.prereg", types.SimpleNamespace(verify=lambda p: None))
    (tmp_path / "PREREG.md").write_text("\n".join(N.hashlib.sha256(q.read_bytes()).hexdigest() for q in (Path(N.__file__), N.ROOT / "tests/test_noise_area.py")))
    monkeypatch.setattr(N, "EXP", tmp_path)
    ix = pd.date_range("2024-01-01", "2026-09-30", freq="B")
    g = np.random.default_rng(3)
    calls = []

    def bars(folder, pair, a, b):
        calls.append((pair, a, b))
        return (pair,)

    def rule(pair, late):
        up = {"SPXUSD": us / 1e3, "NSXUSD": us / 1e3, "GRXEUR": others / 1e3, "UKXGBP": others / 1e3, "JPXJPY": -0.05}[pair] * (late == 1)
        return pd.DataFrame({"gross": up + 0.01 * g.standard_normal(len(ix)), "fills": 1.0, "size": 1.0, "orders": 1}, index=ix)

    monkeypatch.setattr(N, "bars", bars)
    monkeypatch.setattr(N, "rule", rule)
    asked, burst_now = [], [1.0, 1.0]
    monkeypatch.setattr(N, "clock_burst", lambda f, p, y: asked.append((p, y)) or burst_now)
    with pytest.raises(AssertionError, match="clock"):
        N.frozen("x")
    assert not (tmp_path / "results").exists()
    burst_now[0] = 1.6
    N.frozen("x")
    assert set(asked) == {(p, y) for p in ("SPXUSD", "NSXUSD", "GRXEUR", "UKXGBP") for y in (2025, 2026)}
    r = N.json.loads((tmp_path / "results/decision.json").read_text())
    assert (r["markets"], r["time"], r["paper_lane"]) == words
    a = r["after the paper, US, 1 min late"]
    shift = 0.91 * np.sqrt(a["sessions"] / 252)
    assert r["time_likelihood_ratio"] == pytest.approx(np.exp(shift * a["t_month"] - shift ** 2 / 2))
    assert r["same_at_half_the_seen_sharpe"][0] == pytest.approx(np.exp(shift / 2 * a["t_month"] - shift ** 2 / 8))
    assert set(r["after the paper, US, 1 min late"]["markets"]) == {"SPXUSD", "NSXUSD"} and set(r["other markets, 1 min late"]["markets"]) == {"GRXEUR", "UKXGBP"}
    assert r["other markets since October 2024, 1 min late"]["months"] == 24 and r["after the paper, US, 1 min late"]["months"] == 20
    assert {b for _, _, b in calls} == {"2026-10-01"}
    with pytest.raises(FileExistsError):
        N.frozen("x")
