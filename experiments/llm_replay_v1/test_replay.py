"""Hand-computed checks of R563's engine (python -m unittest test_replay.py, from this folder)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402

H = R.H_MS
D = 1_700_000_000_000 // H * H


def mk(rows):
    """rows: (o, h, l, c) per hour from D."""
    a = np.array(rows, float)
    t = D + np.arange(len(a), dtype=np.int64) * H
    return (t, a[:, 0], a[:, 1], a[:, 2], a[:, 3])


NOFUND = pd.DataFrame({"t": np.array([], np.int64), "rate": np.array([], float)})


def sp(**kw):
    base = {"dir": 1, "D": D, "ref": 100.0, "a": 0.01, "entry": {"type": "MKT"}, "stop_atr": 2.0,
            "target_atr": None, "trail_atr": None, "max_h": 120, "slip": 0.0005}
    return base | kw


def run(s, B, acts=(), until=None, gross=True, F=NOFUND, k=1.0):
    return R.sim_trade(s, "X", list(acts), until if until is not None else B[0][-1] + H, gross=gross, k=k, B=B, F=F)


FLAT = [(100, 100.5, 99.5, 100)] * 30


class Exits(unittest.TestCase):
    def test_target_long(self):
        B = mk([(100, 101, 99.5, 100.5), (100.5, 103.5, 100, 103)] + FLAT)
        r = run(sp(target_atr=3.0), B)
        self.assertEqual((r["status"], r["kind"]), ("closed", "T"))
        self.assertAlmostEqual(r["pnl"], 100 * math.exp(0.03) / 100 - 1)
        self.assertAlmostEqual(r["pnl"] / R.risk_frac(sp()), (math.exp(0.03) - 1) / (1 - math.exp(-0.02)))

    def test_both_in_one_bar_is_the_stop(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 104, 97, 100)] + FLAT)
        r = run(sp(target_atr=3.0), B)
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"] / R.risk_frac(sp()), -1.0)

    def test_net_costs_long_stop(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100, 97, 98)] + FLAT)
        r = run(sp(), B, gross=False)
        eff = 100 * 1.0005
        out = 100 * math.exp(-0.02) * (1 - 1.5 * 0.0005)
        self.assertAlmostEqual(r["pnl"], (out / eff - 1) - 0.0005 - 0.0005)

    def test_cost_multiple(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100, 97, 98)] + FLAT)
        r = run(sp(), B, gross=False, k=2.0)
        eff = 100 * 1.001
        out = 100 * math.exp(-0.02) * (1 - 1.5 * 0.001)
        self.assertAlmostEqual(r["pnl"], (out / eff - 1) - 0.001 - 0.001)

    def test_short_target_mirror(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100.2, 96.5, 97)] + FLAT)
        r = run(sp(dir=-1, target_atr=3.0), B)
        self.assertEqual(r["kind"], "T")
        self.assertAlmostEqual(r["pnl"], -(math.exp(-0.03) - 1))

    def test_trailing(self):
        B = mk([(100, 101, 99.9, 101), (101, 105.2, 101, 105), (105, 105.1, 103.9, 104)] + FLAT)
        r = run(sp(trail_atr=1.0, stop_atr=3.0), B)
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"], 105 * math.exp(-0.01) / 100 - 1)

    def test_time_cap_at_the_open(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100), (101, 101.5, 100.5, 101)]
               + FLAT)
        r = run(sp(max_h=3), B)
        self.assertEqual((r["kind"], r["exit_t"]), ("H", D + 3 * H))
        self.assertAlmostEqual(r["pnl"], 0.01)

    def test_gap_through_stop_fills_at_open(self):
        B = mk([(100, 100.5, 99.5, 100), (97, 97.5, 96, 97)] + FLAT)
        r = run(sp(), B)
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"], -0.03)

    def test_open_marks(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 101.5, 99.9, 101)] + FLAT)
        r = run(sp(), B, until=D + 2 * H)
        self.assertEqual(r["status"], "open")
        self.assertAlmostEqual(r["mark"], 101)
        self.assertAlmostEqual(r["unreal"], 0.01)

    def test_data_end_haircut(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100.5, 99.5, 100)])
        r = run(sp(), B, until=D + 10 * H)
        self.assertEqual(r["kind"], "D")
        self.assertAlmostEqual(r["pnl"], 0.9 - 1)


class Entries(unittest.TestCase):
    def test_limit_strict_fill(self):
        P = 100 * math.exp(-0.01)
        B = mk([(100, 100.5, P, 100), (100, 100.2, P - 0.01, 99.5), (99.5, 99.9, 99.4, 99.8)] + FLAT)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B)
        self.assertEqual(r["fill_t"], D + H)              # a touch at P is not a fill; a trade through it is
        self.assertAlmostEqual(r["raw_in"], P)
        self.assertEqual(r["status"], "open")

    def test_limit_fee_is_maker(self):
        P = 100 * math.exp(-0.01)
        B = mk([(100, 100.5, 99.5, 100), (100, 100.2, 98.9, 99.5)] + FLAT)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B, gross=False, until=D + 3 * H)
        self.assertAlmostEqual(r["pnl"], -R.FEE_MAKER)
        self.assertAlmostEqual(r["eff_in"], P)

    def test_limit_expires(self):
        B = mk([(100, 100.5, 99.5, 100)] * 40)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B)
        self.assertEqual(r["status"], "cancelled")

    def test_no_entry_is_pending_at_the_next_step(self):
        B = mk([(100, 100.5, 99.5, 100)] * 40)                 # the time to live equals the spacing of steps
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B, until=D + R.ENTRY_TTL_H * H)
        self.assertEqual(r["status"], "cancelled")

    def test_limit_pending_before_expiry(self):
        B = mk([(100, 100.5, 99.5, 100)] * 40)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B, until=D + 5 * H)
        self.assertEqual(r["status"], "pending")

    def test_stop_entry_gap_fills_at_open(self):
        B = mk([(100, 100.8, 99.5, 100.5), (101.5, 102, 101.2, 101.8)] + FLAT)
        r = run(sp(entry={"type": "STOP", "atr": 1.0}), B)
        self.assertAlmostEqual(r["raw_in"], 101.5)
        self.assertEqual(r["fill_t"], D + H)

    def test_stop_entry_intrabar_stop_checked(self):
        P = 100 * math.exp(0.01)
        stop = P * math.exp(-0.005)
        B = mk([(100, 101.2, 100.4, 100.6)] + FLAT)      # fills at P, and the bar's low is under the stop
        r = run(sp(entry={"type": "STOP", "atr": 1.0}, stop_atr=0.5), B)
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"], stop / P - 1)

    def test_mkt_without_a_bar_at_D_is_cancelled(self):
        B = mk([(100, 100.5, 99.5, 100)] * 5)
        r = R.sim_trade(sp(D=D - H // 2), "X", [], D + 4 * H, gross=True, B=B, F=NOFUND)
        self.assertEqual(r["status"], "cancelled")


class Funding(unittest.TestCase):
    def test_long_pays_positive_rate(self):
        F = pd.DataFrame({"t": np.array([D + 8 * H], np.int64), "rate": [0.0001]})
        B = mk([(100, 100.5, 99.5, 100)] * 12)
        r = run(sp(max_h=10), B, gross=False, F=F)
        self.assertAlmostEqual(r["pnl"], (100 * (1 - 0.0005) / (100 * 1.0005) - 1) - 0.001 - 0.0001)

    def test_short_receives(self):
        F = pd.DataFrame({"t": np.array([D + 8 * H], np.int64), "rate": [0.0001]})
        B = mk([(100, 100.5, 99.5, 100)] * 12)
        r = run(sp(dir=-1, max_h=10), B, gross=False, F=F)
        self.assertAlmostEqual(r["pnl"], -(100 * (1 + 0.0005) / (100 * (1 - 0.0005)) - 1) - 0.001 + 0.0001)

    def test_exit_at_the_settlement_open_does_not_pay(self):
        F = pd.DataFrame({"t": np.array([D + 8 * H], np.int64), "rate": [0.0001]})
        B = mk([(100, 100.5, 99.5, 100)] * 12)
        r = run(sp(max_h=8), B, gross=False, F=F)
        self.assertAlmostEqual(r["pnl"], (100 * (1 - 0.0005) / (100 * 1.0005) - 1) - 0.001)

    def test_mkt_entry_pays_the_settlement_at_D(self):
        F = pd.DataFrame({"t": np.array([D], np.int64), "rate": [0.0002]})
        B = mk([(100, 100.5, 99.5, 100)] * 12)
        r = run(sp(max_h=4), B, gross=False, F=F)
        self.assertAlmostEqual(r["pnl"], (100 * (1 - 0.0005) / (100 * 1.0005) - 1) - 0.001 - 0.0002)


class Management(unittest.TestCase):
    def test_close_at_open(self):
        B = mk([(100, 100.5, 99.5, 100)] * 3 + [(102, 102.5, 101.5, 102)] + FLAT)
        r = run(sp(), B, acts=[(D + 3 * H, "CLOSE", None)])
        self.assertEqual((r["kind"], r["exit_t"]), ("C", D + 3 * H))
        self.assertAlmostEqual(r["pnl"], 0.02)

    def test_stop_to_breakeven(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 103, 100, 103), (103, 103, 99.8, 100)] + FLAT)
        r = run(sp(), B, acts=[(D + 2 * H, "STOP", 0.0)])
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"], 0.0)

    def test_stop_never_moves_against(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100.5, 98.5, 99), (99, 99.2, 97.0, 97.5)] + FLAT)
        r = run(sp(), B, acts=[(D + H, "STOP", -4.0)])
        self.assertAlmostEqual(r["pnl"], math.exp(-0.02) - 1)

    def test_half(self):
        B = mk([(100, 100.5, 99.5, 100), (102, 102.5, 101.5, 102), (102, 102.5, 101.5, 102),
                (104, 104.5, 103.5, 104)] + FLAT)
        r = run(sp(), B, acts=[(D + H, "HALF", None), (D + 3 * H, "CLOSE", None)])
        self.assertAlmostEqual(r["pnl"], 0.5 * 0.02 + 0.5 * 0.04)

    def test_close_cancels_a_pending_entry(self):
        B = mk([(100, 100.5, 99.5, 100)] * 30)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B, acts=[(D + 5 * H, "CLOSE", None)])
        self.assertEqual(r["status"], "cancelled")


class Stats(unittest.TestCase):
    def test_flip_exact(self):
        up, low = R.flip_p([1.0, 0.5, 1.5], [0, 1, 1])     # week sums 1, 2: flip totals 3, 1, -1, -3
        self.assertAlmostEqual(up, 0.25)
        self.assertAlmostEqual(low, 1.0)

    def test_flip_negative(self):
        up, low = R.flip_p([-1.0, -2.0], [0, 1])
        self.assertAlmostEqual(up, 1.0)
        self.assertAlmostEqual(low, 0.25)

    def test_week_t(self):
        m, se, t, p = R.week_t([1.0, 3.0, 2.0, 6.0], [0, 0, 1, 1])  # mean 3; week resid sums -2, +2; se sqrt(8)/4
        self.assertAlmostEqual(m, 3.0)
        self.assertAlmostEqual(se, math.sqrt(8) / 4)
        self.assertAlmostEqual(t, 3.0 / (math.sqrt(8) / 4))

    def test_holm(self):
        self.assertTrue(np.allclose(R.holm([0.01, 0.04, 0.03, 0.5]), [0.04, 0.09, 0.09, 0.5]))

    def base(self, **kw):
        return {"p1": 0.001, "p2": 0.001, "p3": 0.5, "p2_low": 0.99, "mean_net": 0.2, "mean_x": 0.3,
                "net_day_2x": 1.0, "x_wo_best_week": 0.2, "best_share": 0.1} | kw

    def test_decide(self):
        self.assertEqual(R.decide(self.base()), "PASS")
        self.assertEqual(R.decide(self.base(p1=0.03)), "LEAN")          # Holm: 3 x 0.001, then 2 x 0.03 > 0.05
        self.assertEqual(R.decide(self.base(p1=0.024)), "PASS")         # 2 x 0.024 = 0.048
        self.assertEqual(R.decide(self.base(net_day_2x=-0.1)), "LEAN")
        self.assertEqual(R.decide(self.base(best_share=0.3)), "LEAN")
        self.assertEqual(R.decide(self.base(x_wo_best_week=-0.01)), "LEAN")
        self.assertEqual(R.decide(self.base(p1=0.6, p2=0.08, mean_net=-0.1)), "COST-DEAD")
        self.assertEqual(R.decide(self.base(p1=0.6, p2=0.97, p2_low=0.03, mean_net=-0.3, mean_x=-0.3)), "HARM")
        self.assertEqual(R.decide(self.base(p1=0.6, p2=0.3, mean_net=0.1)), "NULL")

    def test_chain_hash_depends_on_all_parts(self):
        h = R.chain_hash("0" * 64, 0, {"a": 1})
        self.assertNotEqual(h, R.chain_hash("0" * 64, 1, {"a": 1}))
        self.assertNotEqual(h, R.chain_hash("1" * 64, 0, {"a": 1}))
        self.assertNotEqual(h, R.chain_hash("0" * 64, 0, {"a": 2}))


class MutantKillers(unittest.TestCase):
    def test_short_stop_is_minus_one_R(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 103, 99.8, 102)] + FLAT)
        s = sp(dir=-1)
        r = run(s, B)
        self.assertAlmostEqual(r["pnl"] / R.risk_frac(s), -1.0)

    def test_half_fees_are_per_half(self):
        B = mk([(100, 100.5, 99.5, 100), (102, 102.5, 101.5, 102), (102, 102.5, 101.5, 102),
                (104, 104.5, 103.5, 104)] + FLAT)
        r = run(sp(), B, acts=[(D + H, "HALF", None), (D + 3 * H, "CLOSE", None)], gross=False)
        eff = 100 * 1.0005
        x = -0.0005 + 0.5 * (102 * 0.9995 / eff - 1) - 0.5 * 0.0005 + 0.5 * (104 * 0.9995 / eff - 1) - 0.5 * 0.0005
        self.assertAlmostEqual(r["pnl"], x)

    def test_short_stop_moves_to_locked_profit(self):
        B = mk([(100, 100.5, 99.5, 100), (100, 100, 97, 97), (97, 100, 96.9, 99.8)] + FLAT)
        r = run(sp(dir=-1), B, acts=[(D + 2 * H, "STOP", 0.5)])
        self.assertEqual(r["kind"], "S")
        self.assertAlmostEqual(r["pnl"], -(math.exp(-0.005) - 1))

    def test_low_exactly_at_the_stop_hits(self):
        stop = 100 * math.exp(-0.02)
        B = mk([(100, 100.5, 99.5, 100), (100, 100.2, stop, 99)] + FLAT)
        r = run(sp(), B)
        self.assertEqual((r["kind"], r["exit_t"]), ("S", D + H))

    def test_no_target_on_an_intrabar_fill_bar(self):
        P = 100 * math.exp(0.01)
        B = mk([(100, 104, 100.4, 103)] + FLAT)        # STOP entry fills at P inside the bar; the high passes target
        r = run(sp(entry={"type": "STOP", "atr": 1.0}, target_atr=1.0), B, until=D + 2 * H)
        self.assertEqual(r["status"], "open")
        self.assertAlmostEqual(r["raw_in"], P)

    def test_limit_fill_bar_settlement_not_paid(self):
        F = pd.DataFrame({"t": np.array([D + 8 * H], np.int64), "rate": [0.0001]})
        P = 100 * math.exp(-0.01)
        rows = [(100, 100.5, 99.5, 100)] * 8 + [(100, 100.2, 98.9, 99.5)] + [(99.5, 99.9, 99.4, 99.5)] * 3
        B = mk(rows)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}, max_h=2), B, gross=False, F=F)
        self.assertEqual(r["fill_t"], D + 8 * H)
        self.assertAlmostEqual(r["pnl"], -R.FEE_MAKER + (99.5 * 0.9995 / P - 1) - 0.0005)

    def test_close_before_fill_cancels(self):
        rows = [(100, 100.5, 99.5, 100)] * 10 + [(100, 100.2, 98.9, 99.5)] + [(99.5, 99.9, 99.4, 99.5)] * 20
        B = mk(rows)
        r = run(sp(entry={"type": "LIMIT", "atr": 1.0}), B, acts=[(D + 5 * H, "CLOSE", None)])
        self.assertEqual(r["status"], "cancelled")

    def test_calls_verdict(self):
        self.assertEqual(R.calls_verdict(0.05, 0.99), "PREDICTS")
        self.assertEqual(R.calls_verdict(0.051, 0.05), "ANTI")
        self.assertEqual(R.calls_verdict(0.2, 0.06), "none")

    def test_harm_needs_the_lower_tail(self):
        h = Stats.base(Stats(), p1=0.6, p2=0.7, p2_low=0.3, mean_net=-0.1, mean_x=-0.1)
        self.assertEqual(R.decide(h), "NULL")

    def test_gap_through_target_fills_at_target(self):
        B = mk([(100, 100.5, 99.5, 100), (104, 104.5, 103.5, 104)] + FLAT)
        r = run(sp(target_atr=3.0), B)
        self.assertEqual(r["kind"], "T")
        self.assertAlmostEqual(r["pnl"], math.exp(0.03) - 1)


if __name__ == "__main__":
    unittest.main()
