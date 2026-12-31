"""Hand cases for R1454: clocks by exchange, holidays, distance, costs, size."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_asia_weekend as r  # noqa: E402

SAT = pd.Timestamp("2026-07-11")


def tape(moves, coin="SKHX", first="2026-07-03", last="2026-07-13 05:00"):
    d = pd.date_range(first, last, freq="min")
    x = pd.DataFrame(dict(coin=coin, d=d, open=100., high=100., low=100., close=100., volume=1e3))
    for at, (low, high, close) in moves.items():
        x.loc[x.d == pd.Timestamp(at), ["low", "high", "close"]] = low, high, close
        x.loc[x.d > pd.Timestamp(at), ["low", "high", "close"]] = close
    return x


class Rule(unittest.TestCase):
    def fills(self, moves, coin="SKHX", sat=SAT, **kw):
        keep = {k: kw.pop(k) for k in ("first", "last") if k in kw}
        q = r.play(tape(moves, coin, **keep), r.HOME, **kw)
        return q[q.s == sat].reset_index(drop=True)

    def test_clocks(self):
        for home, hour in (("KRX", "01"), ("TSE", "01"), ("HKEX", "03"), ("SSE", "03")):
            self.assertEqual([str(v) for v in r.shut(home)(SAT)], ["2026-07-11 00:00:00", "2026-07-12 23:00:00", f"2026-07-13 {hour}:00:00"])
        self.assertEqual([str(v) for v in r.awake("KRX")(SAT)], ["2026-07-10 01:00:00", "2026-07-10 09:00:00", "2026-07-10 11:00:00"])

    def test_two_per_cent_and_the_exit_of_each_exchange(self):
        m = {"2026-07-11 06:10": (97.8, 100., 98.2), "2026-07-13 00:59": (99., 99., 99.), "2026-07-13 02:59": (101., 101., 101.), "2026-07-13 03:00": (1., 1., 1.)}
        self.assertAlmostEqual(self.fills(m).gross[0], (99. / 98. - 1) * 1e4)
        self.assertAlmostEqual(self.fills(m, "ZHIPU").gross[0], (101. / 98. - 1) * 1e4)
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (97.96, 100., 100.)})), 0)               # 98 x 0.9995 = 97.951
        self.assertEqual(self.fills({"2026-07-11 06:10": (100., 102.1, 100.)}).side[0], -1)

    def test_the_control_is_friday(self):
        m = {"2026-07-10 03:00": (97.8, 100., 98.2), "2026-07-10 10:59": (99., 99., 99.), "2026-07-11 06:10": (90., 99., 99.)}
        self.assertAlmostEqual(self.fills(m, window=r.awake).gross[0], (99. / 98. - 1) * 1e4)

    def test_orders_stop_on_sunday_evening(self):
        self.assertEqual(len(self.fills({"2026-07-12 22:59": (97.8, 100., 100.)})), 1)
        self.assertEqual(len(self.fills({"2026-07-12 23:00": (97.8, 100., 100.)})), 0)

    def test_a_monday_holiday_at_home_is_left_out(self):
        sat, m = pd.Timestamp("2026-07-18"), {"2026-07-18 06:10": (97.8, 100., 100.)}                    # Monday 20 July 2026 is Marine Day in Tokyo
        self.assertEqual(len(self.fills(m, "KIOXIA", sat, last="2026-07-20 05:00")), 0)
        self.assertEqual(len(self.fills(m, "SKHX", sat, last="2026-07-20 05:00")), 1)


class Account(unittest.TestCase):
    def test_costs_and_size(self):
        sats = [SAT, SAT + pd.Timedelta(days=7)]
        q = pd.DataFrame(dict(s=SAT, coin=["SKHX", "SOFTBANK"], side=1, gross=[102.8, 129.5], t=[1, 2]))
        self.assertEqual([round(v, 9) for v in r.book(q, sats)[0]], [60., 0.])
        self.assertAlmostEqual(r.book(q, sats, 2.)[0].iloc[0], .3 * (97.2 + 70.5))
        q = pd.DataFrame(dict(s=SAT, coin=["SKHX"] * 8 + ["GIGADEV"], side=1, gross=[2.8] * 8 + [999.], t=range(9)))
        self.assertAlmostEqual(r.book(q.sample(frac=1, random_state=2), sats)[0].iloc[0], 0.)

    def test_nothing_after_the_ninth_of_november(self):
        self.assertEqual((r.FIRST, r.LAST), ("2025-11-21", "2026-11-09"))
        self.assertEqual(set(r.COST), set(r.HOME) | set(r.BESIDE))
        self.assertEqual(r.COST["SKHX"], 2.8)

    def test_read_once(self):
        import runpy
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "results").mkdir()
            (Path(t) / "results/read.txt").write_text("x")
            src = (ROOT / "scripts/run_resting_asia_weekend.py").read_text().replace('LANE, DATA = ROOT / "experiments/resting_asia_weekend_v1"', f'LANE, DATA = Path("{t}")')
            p = Path(t) / "copy.py"
            p.write_text(src.replace("Path(__file__).resolve().parent.parent", f'Path("{ROOT}")'))
            with mock.patch.object(sys, "argv", ["x", "read"]), self.assertRaisesRegex(AssertionError, "once"):
                runpy.run_path(str(p), run_name="__main__")


if __name__ == "__main__":
    unittest.main()
