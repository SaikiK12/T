"""R553 runner: fill rules, fair window, daily marks and the decision, on synthetic data only (never the real lane)."""
import math
import unittest

import numpy as np

from scripts import run_lst_discount as r

H, M = r.H, 60_000


def minutes(rows, t0=0):
    """rows: (high, low, close, volume) per minute from t0."""
    a = np.array(rows, dtype=float)
    n = len(a)
    return {"t": np.arange(n, dtype=np.int64) * M + t0, "h": a[:, 0], "l": a[:, 1], "c": a[:, 2], "v": a[:, 3],
            "qv": a[:, 3]}


class Fair(unittest.TestCase):
    def test_window_is_the_168_previous_closes_index_151(self):
        t1 = np.arange(200, dtype=np.int64) * H
        c1 = np.arange(200, dtype=float)
        f = r.fair_by_hour(t1, c1)
        self.assertNotIn(167 * H, f)
        self.assertEqual(f[168 * H], 151.0)          # sorted(0..167)[151]
        self.assertEqual(f[199 * H], 31 + 151.0)     # window 31..198

    def test_gap_refused(self):
        with self.assertRaises(SystemExit):
            r.fair_by_hour(np.array([0, H, 3 * H]), np.ones(3))


class Fills(unittest.TestCase):
    def setUp(self):
        self.fair = {0: 1.0, H: 1.0}
        self.E, self.X = -30.0, 0.0
        self.bid = math.exp(-30 / 1e4)

    def test_strictly_through_and_volume(self):
        rows = [(1.0, 1.0, 1.0, 1)] * 2                       # minute 0 traded: last trade known
        rows += [(self.bid, self.bid, self.bid, 1)]          # touches the bid: no fill
        rows += [(1.0, self.bid - 1e-4, 1.0, 0)]             # through but no volume: no fill
        rows += [(1.0, self.bid - 1e-4, 0.999, 1)]           # strictly through: fill at the bid
        rows += [(1.0, 0.999, 1.0, 1)]                       # ask = max(1.0, 0.999*1.0001)=1.0; high 1.0 not above
        rows += [(1.001, 0.999, 1.0, 1)]                     # exit at 1.0
        m = minutes(rows)
        # the first minute has no last trade yet: no quote until the next hour open
        trips = r.simulate(m, {0: 1.0}, self.E, self.X)
        self.assertEqual(trips, [])                          # no last trade at the hour open: no quote this hour
        m2 = minutes([(1.0, 1.0, 1.0, 1)] * 60 + rows[2:], t0=-60 * M)
        # hour -1 (no fair) gives the last trade; the quote goes live at the open of hour 0
        trips = r.simulate(m2, {0: 1.0}, self.E, self.X)
        self.assertEqual(len(trips), 1)
        tr = trips[0]
        self.assertAlmostEqual(tr["entry_px"], self.bid)
        self.assertEqual(tr["entry_ms"], 2 * M)
        self.assertAlmostEqual(tr["exit_px"], 1.0)
        self.assertEqual(tr["exit_ms"], 4 * M)
        self.assertAlmostEqual(tr["gross_bp"], 30.0, places=6)

    def test_post_only_guard_and_next_minute(self):
        # last trade already below the level: the bid goes 1 bp under it
        m = minutes([(0.99, 0.99, 0.99, 1)] * 60 + [(0.99, 0.98, 0.99, 1), (1.01, 0.99, 1.0, 1)], t0=-60 * M)
        trips = r.simulate(m, {0: 1.0}, self.E, self.X)
        self.assertAlmostEqual(trips[0]["entry_px"], 0.99 * (1 - 1e-4))
        # the fill minute's high (1.01) did not exit; the ask is live from the next minute
        self.assertEqual(trips[0]["exit_ms"], 1 * M)
        self.assertAlmostEqual(trips[0]["exit_px"], 1.0)

    def test_open_at_end_marked(self):
        m = minutes([(1.0, 1.0, 1.0, 1)] * 60 + [(1.0, 0.99, 0.995, 1)], t0=-60 * M)
        trips = r.simulate(m, {0: 1.0}, self.E, self.X)
        self.assertEqual(trips[0]["open_at_end"], 1)
        self.assertAlmostEqual(trips[0]["exit_px"], 0.995)


class Daily(unittest.TestCase):
    def test_marks_sum_to_trip_net(self):
        D = r.D
        tr = {"entry_ms": 10 * M, "entry_px": 0.99, "exit_ms": 2 * D + 5 * M, "exit_px": 1.0}
        closes = {0: 0.985, D: 0.995, 2 * D: 1.0}
        pnl, held = r.daily_pnl([tr], closes, 7.5, [0, D, 2 * D])
        self.assertAlmostEqual(sum(pnl.values()), math.log(1.0 / 0.99) * 1e4 - 15, places=9)
        self.assertEqual(held, {0: 1, D: 1, 2 * D: 1})


class Decision(unittest.TestCase):
    def stats(self, net, years):
        ydays = {y: 365 for y in set(years)}
        return r.row_stats(net, years, ydays, 365 * len(ydays), {0: 1.0}, {"m": 1.0})

    def test_pass_needs_bar_t_and_spread(self):
        net = [15.0, 14.0, 16.0] * 10
        years = [0] * 10 + [1] * 10 + [2] * 10
        s = self.stats(net, years)
        self.assertGreaterEqual(s["bp_day"], r.BAR)
        self.assertEqual(r.decide([s]), "PASS")
        s2 = self.stats(net, [0] * 25 + [1] * 5)          # one year carries 83%
        self.assertEqual(r.decide([s2]), "FAIL")
        s3 = self.stats([5.0, 6.0, 4.0] * 10, years)       # under the bar
        self.assertEqual(r.decide([s3]), "FAIL")
        s4 = self.stats([15.0] * 5, [0, 1, 2, 0, 1])       # too few trips
        self.assertEqual(r.decide([s4]), "FAIL")

    def test_power_runs_without_data(self):
        self.assertGreater(r.power(30, 15, 13, nsim=200), 0.3)
        self.assertEqual(r.power(30, 0, 13, nsim=200), 0.0)


class Loader(unittest.TestCase):
    def test_sealed_names(self):
        self.assertFalse(r.sealed("WBETHETH-1h-2026-11-17.zip"))
        self.assertTrue(r.sealed("WBETHETH-1h-2026-11-18.zip"))
        self.assertTrue(r.sealed("raw/BNSOLSOL-1m-2026-11.zip"))      # a month that holds sealed days
        self.assertFalse(r.sealed("BNSOLSOL-1m-2026-10.zip"))
        self.assertFalse(r.sealed("WBETHETH-1h-2023-05.zip"))

    def test_microseconds(self):
        self.assertEqual(list(r._ms([1793491200000000, 1700000000000])), [1793491200000, 1700000000000])

    def test_check_data_never_reads_a_sealed_file(self):
        import hashlib, json, tempfile
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d) / "raw"
            raw.mkdir()
            (raw / "X-1h-2026-11-17.zip").write_bytes(b"a")
            (raw / "X-1h-2026-11-18.zip").write_bytes(b"b")
            prov = Path(d).parent / (Path(d).name + "_p.json")
            prov.write_text(json.dumps({"file_hashes": [
                {"path": "raw/X-1h-2026-11-17.zip", "sha256": hashlib.sha256(b"a").hexdigest()},
                {"path": "raw/X-1h-2026-11-18.zip", "sha256": "0" * 64}]}))
            real = Path.read_bytes
            def guard(self):
                if r.sealed(self.name):
                    raise AssertionError("sealed file read")
                return real(self)
            with mock.patch.object(Path, "read_bytes", guard):
                r.check_data(Path(d), prov)
            (raw / "X-1h-2026-11-17.zip").write_bytes(b"changed")
            try:
                with self.assertRaises(SystemExit):
                    r.check_data(Path(d), prov)
            finally:
                prov.unlink()


class Constants(unittest.TestCase):
    def test_window_end_and_tail(self):
        self.assertEqual(str(np.datetime64(r.END_MS, "ms")), "2026-11-18T00:00:00.000")
        self.assertEqual(str(np.datetime64(r.TAIL[0], "ms"))[:10], "2025-10-09")
        self.assertEqual(str(np.datetime64(r.TAIL[1], "ms"))[:10], "2025-10-17")


if __name__ == "__main__":
    unittest.main()
