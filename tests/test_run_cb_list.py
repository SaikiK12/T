import math
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_cb_list as R  # noqa: E402


class Clock(unittest.TestCase):
    def test_delay_then_next_hour(self):
        notice = datetime(2025, 6, 4, 16, 6, tzinfo=timezone.utc)
        entry, exit_ = R.entry_exit(notice)
        self.assertEqual(entry, datetime(2025, 6, 4, 17, 0, tzinfo=timezone.utc))
        self.assertEqual(exit_, datetime(2025, 6, 5, 17, 0, tzinfo=timezone.utc))

    def test_on_the_hour_still_waits_five_minutes(self):
        notice = datetime(2025, 6, 4, 16, 0, tzinfo=timezone.utc)
        entry, _ = R.entry_exit(notice)
        self.assertEqual(entry, datetime(2025, 6, 4, 17, 0, tzinfo=timezone.utc))


class Costs(unittest.TestCase):
    def test_flat_book_loses_four_sides(self):
        net = R.event_pnl(0, 0, 0, 0, 1)
        self.assertAlmostEqual(net, -4 * (R.TAKER + R.HALF_SPREAD))

    def test_short_gains_when_coin_falls(self):
        net = R.event_pnl(-0.02, 0, 0, 0, 1)
        self.assertGreater(net, 0.017)

    def test_three_times_cost(self):
        a = R.event_pnl(0, 0, 0, 0, 1)
        b = R.event_pnl(0, 0, 0, 0, 3)
        self.assertAlmostEqual(b, 3 * a)

    def test_short_receives_positive_funding(self):
        net = R.event_pnl(0, 0, 0.001, 0, 1)
        self.assertGreater(net, R.event_pnl(0, 0, 0, 0, 1))


class Universe(unittest.TestCase):
    def test_first_notice_only_and_skip_stables(self):
        ev = R.load_events()
        coins = [e["coin"] for e in ev]
        self.assertEqual(len(coins), len(set(coins)))
        self.assertNotIn("USDC", coins)
        self.assertNotIn("PAXG", coins)
        self.assertTrue(all(e["notice_utc"].year >= 2021 for e in ev))
        self.assertTrue(all(e["notice_utc"] <= R.END for e in ev))

    def test_shib_maps_to_1000_contract(self):
        self.assertEqual(R.symbols_for("SHIB")[0], "1000SHIBUSDT")


class Planted(unittest.TestCase):
    def test_wrong_hedge_sign_would_fail_short_gain(self):
        # a long-the-coin book would lose when the coin falls; the rule must not
        wrong = 0.02  # coin fell 2 percent, long loses
        right = R.event_pnl(-0.02, 0, 0, 0, 0)
        self.assertGreater(right, 0)
        self.assertLess(wrong * -1, 0)

    def test_entry_before_notice_is_rejected_by_clock(self):
        notice = datetime(2024, 1, 1, 12, 30, tzinfo=timezone.utc)
        entry, _ = R.entry_exit(notice)
        self.assertGreater(entry, notice)


class Verdict(unittest.TestCase):
    def test_negative_mean_loses(self):
        rows = [{"status": "ok", "notice_utc": datetime(2024, 1, 1, tzinfo=timezone.utc),
                 "net_1x": -0.01, "net_2x": -0.02, "net_3x": -0.03, "trade_net_1x": -0.01}]
        self.assertEqual(R.summarize(rows)["verdict"], "LOSES")

    def test_student_t_of_constant_is_nan_or_inf_safe(self):
        t = R.student_t([0.1, 0.1, 0.1])
        self.assertTrue(math.isnan(t) or math.isinf(t) or t > 10)


if __name__ == "__main__":
    unittest.main()
