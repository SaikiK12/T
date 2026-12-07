"""Plumbing of R547's runner on synthetic series only (no reserved or market file is read)."""
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import xfund as v1
from lab import xfund_v2 as v2
from scripts import run_stockperp_gap as R


def daily(nd, price, rate_per_day, seed):
    rng = np.random.default_rng(seed)
    close = price * np.exp(np.cumsum(rng.normal(0, 0.01, nd)))
    return v2.Daily.build(close, np.ones(nd, bool), np.full(nd, rate_per_day), np.full(nd, 24)), close


def universe(nd=200, kr_rate=0.20 / 365, xyz_rate=0.05 / 365, coins=3, ratio=1.0, n_per_day=24):
    series = []
    for c in range(coins):
        a, close = daily(nd, 100.0, kr_rate, c)
        h = v2.Daily.build(close.copy() / ratio, np.ones(nd, bool), np.full(nd, xyz_rate), np.full(nd, n_per_day))
        series.append([a, h])
    return v1.Universe([f"C{c}" for c in range(coins)], ["kraken", "xyz"], series, 0, nd, 30, 0.9, 20)


def fixed(k=3):
    return R.FixedBook([0, 1], R.LOOKBACK, -math.inf, k, long_leg=1)


class FixedBookTest(unittest.TestCase):
    def test_fixed_book_shorts_kraken_and_earns_the_gap(self):
        u = universe()
        rows, tr = R.run_book(u, fixed())
        self.assertTrue((tr["long"] == "xyz").all() and (tr["short"] == "kraken").all())
        net0 = v2.net(rows, 3, 0.0).to_numpy(float)
        held = rows.held.to_numpy() > 0
        # identical prices: per pair the short Kraken leg receives 20%/yr and the long xyz leg pays 5%/yr, each on
        # 1/(2K) of capital; all pairs held -> (0.20 - 0.05)/365/2 a day (fixed quantities drift: within 5%)
        self.assertAlmostEqual(float(net0[held][1:-1].mean()) / (0.15 / 365 / 2), 1.0, delta=0.05)

    def test_fixed_book_keeps_its_side_when_xyz_pays_more(self):
        u = universe(kr_rate=0.0, xyz_rate=0.10 / 365)
        rows, tr = R.run_book(u, fixed())
        self.assertTrue((tr["short"] == "kraken").all())
        self.assertLess(float(v2.net(rows, 3, 0.0).to_numpy(float)[rows.held.to_numpy() > 0].mean()), 0)

    def test_r275_book_takes_the_wide_side(self):
        u = universe(kr_rate=0.20 / 365, xyz_rate=0.0)
        rows, tr = R.run_book(u, v2.Book([0, 1], *R.R275))
        self.assertTrue(len(tr) > 0 and (tr["short"] == "kraken").all())

    def test_cooldown_after_blowout(self):
        u = universe()
        book = fixed()
        rows, tr = R.run_book(u, book)
        d0 = int(rows.day.iloc[5])
        p = book.open[0]
        p.pl_e *= 2.0                       # force a blowout on the next exit check
        out = book.exits(u, d0)
        self.assertEqual(out[0][1], "blowout")
        self.assertNotIn(p.coin, [q.coin for q in book.entries(u, d0)])
        self.assertIn(p.coin, [q.coin for q in book.entries(u, d0 + R.LOOKBACK)])


class StatsTest(unittest.TestCase):
    def test_summarize_and_decide(self):
        u = universe(nd=300)
        rows, tr = R.run_book(u, fixed())
        r = R.summarize(u, rows, tr, 3)
        self.assertGreater(r["n"], R.N_MIN)
        verdict, checks = R.decide(r)
        self.assertEqual(verdict, "PASS")
        self.assertEqual(set(checks), {"p_le_alpha", "mean_2x_pos", "trimmed_pos", "l2co_pos"})
        self.assertEqual(R.decide({"n": 10})[0], "UNREADABLE")
        self.assertEqual(r["round_trips_by_coin"], {"C0": 1, "C1": 1, "C2": 1})
        self.assertEqual(r["short_kraken_trade_share"], 1.0)

    def test_decide_alpha_is_five_percent(self):
        base = {"n": 100, "mean_2x_bp": 1.0, "trimmed_mean_bp": 1.0, "l2co_mean_bp": 1.0}
        self.assertEqual(R.decide({**base, "p_one_sided": 0.049})[0], "PASS")
        self.assertEqual(R.decide({**base, "p_one_sided": 0.051})[0], "FAIL")
        self.assertEqual(R.decide({**base, "p_one_sided": 0.01, "l2co_mean_bp": -0.1})[0], "FAIL")

    def test_trimmed_days_drops_ten_each_side(self):
        x = np.r_[np.full(10, -100.0), np.ones(30), np.full(10, 100.0)]
        self.assertEqual(R.trimmed_days(x), 1.0)
        self.assertTrue(math.isnan(R.trimmed_days(np.ones(20))))

    def test_block_boot_p(self):
        rng = np.random.default_rng(0)
        self.assertLess(R.block_boot_p(rng.normal(0.5, 1.0, 300)), 0.01)
        self.assertGreater(R.block_boot_p(rng.normal(0.0, 1.0, 300)), 0.01)

    def test_funding_gap(self):
        g = R.funding_gap(universe())
        self.assertAlmostEqual(g["C0"]["xyz_pct"], 5.0, places=6)
        self.assertAlmostEqual(g["C0"]["kraken_pct"], 20.0, places=6)
        self.assertAlmostEqual(g["C0"]["gap_pct"], -15.0, places=6)
        self.assertEqual(g["C0"]["kraken_above_share"], 1.0)

    def test_contrast(self):
        gaps = {"A": {"gap_pct": -20.0}, "B": {"gap_pct": -10.0}, "EUR": {"gap_pct": 2.0}}
        self.assertEqual(R.contrast(gaps, ["A", "B"])["contrast"], -17.0)


class ChecksTest(unittest.TestCase):
    def test_level_check_drops_another_instrument(self):
        lv = R.level(universe(ratio=7.0))
        self.assertAlmostEqual(lv["C0"], math.log(7.0), places=9)
        self.assertEqual(R.level_pass(lv), [])
        self.assertEqual(R.level_pass(R.level(universe(ratio=1.01))), ["C0", "C1", "C2"])
        self.assertEqual(R.level_pass({"A": None}), [])

    def test_cadence(self):
        self.assertEqual(set(R.cadence(universe()).values()), {1.0})
        self.assertEqual(R.cadence(universe(n_per_day=3))["C0/xyz"], 0.0)

    def test_read_filters_the_forward_window(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.parquet"
            pd.DataFrame({"t": [R.CUTOFF_MS - 1, R.CUTOFF_MS, R.CUTOFF_MS + 3600_000], "rate": [1.0, 2.0, 3.0]}
                         ).to_parquet(p, index=False)
            self.assertEqual(R.read(p, ["t", "rate"]).rate.tolist(), [1.0])

    def test_t_in_seconds_is_refused(self):
        df = pd.DataFrame({"t": [1_760_000_000], "rate": [0.0]})      # seconds, not ms
        with self.assertRaises(R.Unreadable):
            R.check_t(df, "x")
        R.check_t(pd.DataFrame({"t": [R.CUTOFF_MS - 1]}), "x")

    def test_missing_file_fails_closed(self):
        sym = pd.DataFrame({"key": ["X"], "kraken": ["PF_NOSUCHUSD"], "xyz": ["xyz_NOSUCH"], "set": ["open"]})
        with self.assertRaises(R.Unreadable):
            R.check_files(sym)

    def test_check_hashes_splits_reserved_rows(self):
        import hashlib
        with tempfile.TemporaryDirectory(dir=R.ROOT) as d:
            rel = Path(d).relative_to(R.ROOT)
            (Path(d) / "reserved").mkdir()
            a, b = Path(d) / "a.txt", Path(d) / "reserved" / "b.txt"
            a.write_text("a")
            b.write_text("b")
            h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            pre = Path(d) / "PREREG.md"
            pre.write_text(f"| `{rel}/a.txt` | {h(a)} |\n| `{rel}/reserved/b.txt` | {'0' * 64} |\n")
            self.assertEqual([p for p, _ in R.check_hashes(pre, reserved=False)], [f"{rel}/a.txt"])
            with self.assertRaises(SystemExit):
                R.check_hashes(pre, reserved=True)

    def test_start_read_is_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            res = Path(d) / "results"
            R.start_read(res)
            self.assertTrue((res / ".read_started").exists())
            with self.assertRaises(SystemExit):
                R.start_read(res)

    def test_drop_spikes(self):
        with tempfile.TemporaryDirectory() as d:
            t = R.CUTOFF_MS - np.arange(48, 0, -1) * 3600_000
            pd.DataFrame({"t": t, "close": 100.0, "volume": 1.0}).to_parquet(Path(d) / "p.parquet", index=False)
            rate = np.full(48, 1e-5)
            rate[10] = -1e-2                      # an ex-date: shorts pay longs
            pd.DataFrame({"t": t, "rate": rate}).to_parquet(Path(d) / "f.parquet", index=False)
            t0, nd = int(t[0] // v1.DAY * v1.DAY), 3
            kept = R.load_daily(Path(d) / "p.parquet", Path(d) / "f.parquet", "volume", 1, t0, nd)
            gone = R.load_daily(Path(d) / "p.parquet", Path(d) / "f.parquet", "volume", 1, t0, nd, drop_spikes=True)
            self.assertAlmostEqual(float(kept.cumf[-1] - gone.cumf[-1]), -1e-2, places=12)

    def test_gap_by_month_and_t5(self):
        g = R.gap_by_month(universe())
        self.assertTrue(all(abs(v["mean_gap_pct"] + 15.0) < 1e-6 for v in g.values()))
        self.assertTrue(math.isnan(R.t5(np.ones(9))))
        self.assertGreater(R.t5(np.r_[np.ones(50), np.ones(50) * 1.1]), 10)

    def test_run_refuses_unfrozen_or_second_read(self):
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "PREREG.md").write_text("not frozen\n")
            with self.assertRaises(BaseException):
                R.run(lane)
            self.assertFalse((lane / "results" / ".read_started").exists())


if __name__ == "__main__":
    unittest.main()
