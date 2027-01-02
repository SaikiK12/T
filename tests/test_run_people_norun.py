"""R1438's program on small made-up days whose answers are worked out by hand."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_norun as n  # noqa: E402

FLAT, MARK = np.full(86_400, 100.0), np.full(1440, 100.0)


def tape(rows): return pd.DataFrame([(str(i), s, side, kind, p, u / p, u) for i, (s, side, kind, p, u) in enumerate(rows)], columns="id s side kind price q usd".split())


# a man sells 1,000 $ at 99.7 (30 bp under 100); our buy waits at 99.8; three thousand dollars of later sales print at 99.9
SELL = [(5000.0, "SELL", "RPI", 99.7, 1000.0), (5006.0, "SELL", "FILL", 99.9, 3000.0)]


class Norun(unittest.TestCase):
    def test_a_flat_market_serves_the_order_and_the_resale_is_counted(self):
        q = n.lots(tape(SELL), FLAT, MARK); self.assertEqual(len(q), 1); self.assertAlmostEqual(q.net[0], 1e4 * (99.9 / 99.8 - 1) - 0.5, 6); self.assertAlmostEqual(q.usd[0], 1000.0)

    def test_the_mirror_for_a_sale(self):
        q = n.lots(tape([(5000.0, "BUY", "RPI", 100.3, 1000.0), (5006.0, "BUY", "FILL", 100.1, 3000.0)]), FLAT, MARK); self.assertAlmostEqual(q.net[0], -1e4 * (100.1 / 100.2 - 1) - 0.5, 6)

    def test_the_run_is_measured_toward_the_order(self):
        b = FLAT.copy(); b[4900:] = 99.7; s = np.array([5000])                     # Binance fell 30 bp in the five minutes before second 4998
        self.assertAlmostEqual(n.toward(b, s, 1)[0], 30.0, 6); self.assertAlmostEqual(n.toward(b, s, -1)[0], -30.0, 6)

    def test_no_buy_while_the_market_falls_and_the_sale_stays(self):
        b = FLAT.copy(); b[4900:] = 99.7; m = np.where(np.arange(1440) * 60 > 4900, 99.7, 100.0); low = [(s, a, k, p * .997, u) for s, a, k, p, u in SELL]
        self.assertEqual(len(n.lots(tape(low), b, m)), 0); self.assertEqual(len(n.lots(tape(low), b, m, run=None)), 1)
        up = [(5000.0, "BUY", "RPI", 100.3 * .997, 1000.0), (5006.0, "BUY", "FILL", 100.1 * .997, 3000.0)]; self.assertEqual(len(n.lots(tape(up), b, m)), 1)

    def test_a_run_of_twenty_or_less_and_an_old_run_do_not_count(self):
        for price, since, want in ((99.81, 4900, 1), (99.79, 4900, 0), (99.7, 4600, 1)):
            b = FLAT.copy(); b[since:] = price; m = np.full(1440, price); low = [(s, a, k, p * price / 100, u) for s, a, k, p, u in SELL]
            with self.subTest(price=price, since=since): self.assertEqual(len(n.lots(tape(low), b, b[np.maximum(np.arange(1440) * 60 - 1, 0)])), want)

    def test_only_what_people_send_serves_us_and_the_hours_are_kept(self):
        self.assertEqual(len(n.lots(tape([(5000.0, "SELL", "FILL", 99.7, 1000.0), SELL[1]]), FLAT, MARK)), 0)
        for at, want in ((599.0, 0), (600.0, 1), (83_999.0, 1), (84_000.0, 0)):
            with self.subTest(at=at): self.assertEqual(len(n.lots(tape([(at, *SELL[0][1:]), (at + 6, *SELL[1][1:])]), FLAT, MARK)), want)

    def test_the_run_starts_and_ends_two_seconds_before(self):
        s = np.array([5000])
        for since, want in ((4998, 30.0), (4999, 0.0), (4698, 0.0), (4699, 30.0)):   # the fall is seen from second 4998 on, and forgotten when both ends are after it
            b = FLAT.copy(); b[since:] = 99.7
            with self.subTest(since=since): self.assertAlmostEqual(n.toward(b, s, 1)[0], want, 6)

    def test_the_resale_covers_three_times_and_the_side_waits_for_its_end(self):
        x = [SELL[0], (5002.0, "SELL", "RPI", 99.7, 500.0), (5006.0, "SELL", "FILL", 99.9, 1000.0), (5007.0, "SELL", "FILL", 99.6, 2000.0), (5008.0, "SELL", "RPI", 99.7, 100.0), (5020.0, "SELL", "FILL", 99.9, 900.0)]
        q = n.lots(tape(x), FLAT, MARK); self.assertEqual(list(q.s), [5000.0, 5008.0]); self.assertAlmostEqual(q.net[0], 1e4 * ((99.9 + 2 * 99.6) / 3 / 99.8 - 1) - 0.5, 6)

    def test_only_prints_beyond_our_price_and_within_the_second_serve_us(self):
        self.assertEqual(len(n.lots(tape([(5000.0, "SELL", "RPI", 99.8, 1000.0), SELL[1]]), FLAT, MARK)), 0); self.assertEqual(len(n.lots(tape([(5000.0, "SELL", "RPI", 99.85, 1000.0), SELL[1]]), FLAT, MARK)), 0)
        q = n.lots(tape([SELL[0], (5001.0, "SELL", "RPI", 99.7, 200.0), (5001.5, "SELL", "RPI", 99.7, 400.0), SELL[1]]), FLAT, MARK); self.assertAlmostEqual(q.usd[0], 1200.0)

    def test_the_count_by_day_holds_the_empty_days(self):
        q = pd.DataFrame(dict(day=["a", "a", "c"], gain=[1.0, 2.0, 3.0])); y, mean, t = n.count(q, ["a", "b", "c", "d"]); self.assertEqual(list(y), [3.0, 0.0, 3.0, 0.0]); self.assertAlmostEqual(mean, 1.5); self.assertAlmostEqual(t, 1.5 / (3 ** .5 / 2))

    def test_the_days_are_every_third_and_hold_the_crash(self):
        self.assertEqual((len(n.DAYS), n.DAYS[0], n.DAYS[-1]), (61, "2025-10-01", "2026-03-30")); self.assertIn("2025-10-10", n.DAYS)


if __name__ == "__main__": unittest.main()
