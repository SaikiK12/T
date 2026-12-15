import importlib.util
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("rna", Path(__file__).resolve().parent.parent / "scripts" / "run_nq_absorb.py")
rna = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rna)

T0 = pd.Timestamp("2026-12-01 14:00:00", tz="UTC")


def tape(rows):
    """rows: (seconds after T0, side, price, size, bid, ask, bid_sz, ask_sz)."""
    d = pd.DataFrame(rows, columns=["t", "side", "price", "size", "bid_px_00", "ask_px_00", "bid_sz_00", "ask_sz_00"])
    d["ts_event"] = [(T0 + pd.Timedelta(seconds=x)).isoformat() for x in d.t]
    return rna.prep(d.drop(columns="t"))


def absorbed_buyers(ask_sz=2, last_ask=100.00, above=False, q_extra=(), confirm_at=4.1):
    """Buyers lift 100.00 for four seconds (5 lots each, 2 shown each time); the next print opens at `last_ask`."""
    r = [(i + 0.1, "B", 100.00, 5, 99.75, 100.00, 3, ask_sz) for i in range(4)]
    if above:
        r.append((1.5, "B", 100.25, 1, 100.00, 100.25, 3, 1))
    r.append((confirm_at, "A", last_ask - 0.25, 1, last_ask - 0.25, last_ask, 3, 3))
    r += list(q_extra)
    return tape(r)


S = int(T0.value // 10**9)


class Absorption(unittest.TestCase):
    def test_refilled_level_that_holds_is_a_short(self):
        c = rna.candidates(absorbed_buyers(), 10, q=20)
        self.assertEqual(list(zip(c.s, c.tk, c.dirn)), [(S + 3, 400, -1)])
        self.assertEqual(c.next_s.iloc[0], S + 4)
        self.assertEqual((c.vw.iloc[0], c.dw.iloc[0]), (20, 2))

    def test_floor_counts_volume_up_to_the_second(self):
        c = rna.candidates(absorbed_buyers(), 10, q=15)
        self.assertEqual(list(c.s), [S + 2, S + 3])

    def test_confirmation_must_come_within_the_gap(self):
        self.assertEqual(len(rna.candidates(absorbed_buyers(confirm_at=10.1), 10, q=20)), 0)   # 7 s after
        self.assertEqual(len(rna.candidates(absorbed_buyers(confirm_at=8.1), 10, q=20)), 1)    # 5 s after

    def test_level_crossed_next_second_is_not_a_hold(self):
        self.assertEqual(len(rna.candidates(absorbed_buyers(last_ask=100.25), 10, q=20)), 0)

    def test_quote_pulled_away_still_holds(self):
        self.assertEqual(len(rna.candidates(absorbed_buyers(last_ask=99.75), 10, q=20)), 1)

    def test_print_above_the_level_in_the_window_excludes(self):
        self.assertEqual(len(rna.candidates(absorbed_buyers(above=True), 10, q=20)), 0)

    def test_no_refill_when_the_size_was_shown(self):
        self.assertEqual(len(rna.candidates(absorbed_buyers(ask_sz=7), 10, q=20)), 0)   # 20 < 3 x 7
        self.assertEqual(len(rna.candidates(absorbed_buyers(ask_sz=6), 10, q=20)), 1)   # 20 >= 3 x 6

    def test_window_forgets_old_volume(self):
        d = tape([(1.1, "B", 100.00, 10, 99.75, 100.00, 3, 1), (11.1, "B", 100.00, 10, 99.75, 100.00, 3, 1),
                  (12.1, "A", 99.75, 1, 99.75, 100.00, 3, 3)])
        self.assertEqual(len(rna.candidates(d, 10, q=20)), 0)       # 10 s at second 11 is seconds 2..11
        self.assertEqual(len(rna.candidates(d, 11, q=20)), 1)
        self.assertEqual(len(rna.candidates(d, 30, q=20)), 1)

    def test_size_shown_at_another_price_is_not_the_level(self):
        extra = [(2.5, "B", 100.00, 1, 99.75, 99.75, 3, 50)]           # quote at 99.75 with 50 lots: not L's size
        self.assertEqual(len(rna.candidates(absorbed_buyers(q_extra=extra), 10, q=20)), 1)

    def test_absorbed_sellers_are_a_long(self):
        r = [(i + 0.1, "A", 100.00, 5, 100.00, 100.25, 2, 3) for i in range(4)]
        r.append((4.1, "B", 100.25, 1, 100.00, 100.25, 3, 3))
        c = rna.candidates(tape(r), 10, q=20)
        self.assertEqual(list(zip(c.s, c.tk, c.dirn)), [(S + 3, 400, 1)])
        r[-1] = (4.1, "A", 99.75, 1, 99.75, 100.00, 3, 3)                  # bid below L next second: broken
        self.assertEqual(len(rna.candidates(tape(r), 10, q=20)), 0)

    def test_print_below_the_level_excludes_a_long(self):
        r = [(i + 0.1, "A", 100.00, 5, 100.00, 100.25, 2, 3) for i in range(4)]
        r += [(1.5, "A", 99.75, 1, 99.75, 100.00, 1, 3), (4.1, "B", 100.25, 1, 100.00, 100.25, 3, 3)]
        self.assertEqual(len(rna.candidates(tape(r), 10, q=20)), 0)

    def test_before_warmup_is_dropped(self):
        d = absorbed_buyers()
        shift = int((T0 - rna.WARMUP).value) + 10**9 * 3600
        d["ns"] -= shift
        d["s"] = d.ns // 10**9
        self.assertEqual(len(rna.candidates(d, 10, q=20)), 0)


class Cooldown(unittest.TestCase):
    def test_per_side(self):
        c = pd.DataFrame({"s": [0, 100, 900, 1000, 50], "dirn": [-1, -1, -1, -1, 1]}).sort_values("s")
        out = rna.cooldown(c.reset_index(drop=True))
        self.assertEqual(sorted(zip(out.s, out.dirn)), [(0, -1), (50, 1), (900, -1)])


class Trade(unittest.TestCase):
    def setUp(self):
        e = 2.5                                                              # entry print 2.5 s after next_s
        self.d = tape([(e, "B", 100.00, 1, 100.00, 100.25, 1, 1),
                       (e + 60.2, "A", 99.50, 1, 99.50, 99.75, 1, 1),
                       (e + 300.1, "B", 100.50, 1, 100.25, 100.50, 1, 1),
                       (e + 900 + 120, "B", 99.00, 1, 98.75, 99.00, 1, 1)])
        self.ev = pd.DataFrame({"next_s": [S], "dirn": [-1]})

    def test_short_fills_at_the_bid_and_covers_at_the_ask(self):
        t = rna.trade(self.d, self.ev).iloc[0]
        self.assertEqual(t.mid_in, 100.125)
        self.assertAlmostEqual(t.touch_1, 0.25)          # sold 100.00, bought back 99.75
        self.assertAlmostEqual(t.gross_1, 0.5)           # mid 100.125 -> 99.625
        self.assertAlmostEqual(t.touch_5, -0.5)          # bought back 100.50
        self.assertTrue(t.ok_1 and t.ok_5)

    def test_exit_after_a_halt_is_dropped(self):
        self.assertFalse(rna.trade(self.d, self.ev).iloc[0].ok_15)

    def test_entry_waits_for_the_latency(self):
        d = tape([(1.5, "B", 101.00, 1, 101.00, 101.25, 1, 1)] + [tuple(r) for r in []])
        d = pd.concat([d, self.d], ignore_index=True)
        self.assertEqual(rna.trade(d, self.ev).iloc[0].mid_in, 100.125)   # the print at +1.5 s is too early

    def test_missing_quote_drops_the_trade(self):
        d = self.d.copy()
        d.loc[0, "bid_px_00"] = np.nan
        self.assertFalse(rna.trade(d, self.ev).iloc[0].ok)
        d = self.d.copy()
        d.loc[1, "ask_px_00"] = np.nan
        t = rna.trade(d, self.ev).iloc[0]
        self.assertTrue(t.ok and t.ok_5)
        self.assertFalse(t.ok_1)

    def test_long_buys_the_ask(self):
        t = rna.trade(self.d, pd.DataFrame({"next_s": [S], "dirn": [1]})).iloc[0]
        self.assertAlmostEqual(t.touch_1, -0.75)         # bought 100.25, sold 99.50
        self.assertAlmostEqual(t.gross_1, -0.5)


class Cell(unittest.TestCase):
    def test_net_is_touch_less_fee_in_bp_of_entry_mid(self):
        c = rna.cell(self.g(), 1, 0.05)
        self.assertEqual(c["n"], 2)
        self.assertAlmostEqual(c["gross_bp"], (50.0 - 25.0) / 2)
        self.assertAlmostEqual(c["net_bp"], (20.0 - 40.0) / 2)
        self.assertAlmostEqual(c["hit"], 0.5)

    def g(self):
        return pd.DataFrame({"ok_1": [True, True, False], "mid_in": [100.0, 200.0, 100.0], "gross_1": [0.5, -0.5, 9.0],
                             "touch_1": [0.25, -0.75, 9.0], "entry_ns": [0, 86400 * 10**9, 0]})

    def test_double_cost_doubles_spread_and_fee(self):
        c = rna.cell(self.g(), 1, 0.05, k=2)
        self.assertAlmostEqual(c["net_bp"], (-10.0 - 55.0) / 2)    # 0.5 - 2(0.25) - 0.1 at 100; -0.5 - 0.5 - 0.1 at 200
        self.assertAlmostEqual(c["gross_bp"], 12.5)

    def test_day_clustered_se(self):
        self.assertAlmostEqual(rna.day_se([1.0, 3.0, -1.0], ["a", "a", "b"]), np.sqrt(8.0) / 3)

    def test_sign_flip(self):
        self.assertLess(rna.signflip_p([5.0] * 12), 0.002)
        self.assertGreater(rna.signflip_p([1.0, -1.0, 1.0, -1.0]), 0.3)
        self.assertGreater(rna.signflip_p([-2.0] * 12), 0.99)

    def test_fees_from_the_pages(self):
        self.assertAlmostEqual(rna.FEE_PTS["MNQ"], 0.603)
        self.assertAlmostEqual(rna.FEE_PTS["NQ"], 0.2236)


class Decide(unittest.TestCase):
    def test_cases(self):
        ok = {1: (73, 0.6, 2.3, 0.01), 15: (73, -1.0, -0.5, 0.7)}
        self.assertEqual(rna.decide(ok, {1: 3, 15: 0}), "PROMISING")
        self.assertEqual(rna.decide(ok, {1: 2, 15: 5}), "FRAGILE")
        self.assertEqual(rna.decide({1: (73, 0.6, 2.3, 0.02), 15: (73, 0.1, 0.5, 0.3)}, {1: 5, 15: 5}), "WEAK")
        self.assertEqual(rna.decide({1: (73, 0.6, 2.2, 0.001), 15: (73, 0.1, 0.5, 0.3)}, {1: 5, 15: 5}), "WEAK")
        self.assertEqual(rna.decide({1: (73, 0.4, 2.5, 0.001), 15: (73, -0.1, 3.0, 0.9)}, {1: 5, 15: 5}), "WEAK")
        self.assertEqual(rna.decide({1: (19, 0.6, 2.5, 0.001), 15: (19, 0.2, 0.9, 0.2)}, {1: 5, 15: 5}), "WEAK")
        self.assertEqual(rna.decide({1: (73, -0.2, -1.0, 0.8), 15: (73, 0.3, 0.99, 0.2)}, {1: 0, 15: 5}), "NULL")
        self.assertEqual(rna.decide({1: (73, 0.2, float("nan"), 0.5), 15: (73, -1.0, -2.0, 0.9)}, {1: 5, 15: 0}),
                         "NULL")

    def test_band_excludes_the_primary(self):
        rows = [{"win_s": w, "pct": p, "set": "all", "horizon_min": 1, "fees": "MNQ", "cost_x": 1, "net_bp": v}
                for (w, p), v in zip(rna.FAMILY, (9.0, 1.0, 1.0, -1.0, -1.0, -1.0))]
        rows.append({"win_s": 10, "pct": 99.5, "set": "all", "horizon_min": 1, "fees": "MNQ", "cost_x": 2,
                     "net_bp": 5.0})
        rows.append({"win_s": 30, "pct": 99.5, "set": "at_hvn", "horizon_min": 1, "fees": "MNQ", "cost_x": 1,
                     "net_bp": 5.0})
        self.assertEqual(rna.FAMILY[0], rna.PRIMARY)
        self.assertEqual(rna.band_votes(pd.DataFrame(rows), 1), 2)


class Nodes(unittest.TestCase):
    def test_node_within_two_ticks(self):
        rows = [(-3600 + i, "B", (380 + i) * 0.25, 1, 0, 0, 0, 0) for i in range(61)]
        rows.append((-1800, "B", 100.00, 1000, 0, 0, 0, 0))
        d = tape(rows)
        ev = pd.DataFrame({"s": [S, S, S], "tk": [404, 405, 401]})
        at, dist = rna.hvn_flags(d, ev)
        self.assertEqual(list(at), [True, False, True])
        self.assertEqual(list(dist), [2, 3, 0])

    def test_small_bump_below_the_floor_is_not_a_node(self):
        d = tape([(-1800, "B", 100.00, 1000, 0, 0, 0, 0), (-1700, "B", 107.50, 5, 0, 0, 0, 0)])   # ticks 400, 430
        at, dist = rna.hvn_flags(d, pd.DataFrame({"s": [S, S], "tk": [430, 400]}))
        self.assertEqual(list(at), [False, True])

    def test_profile_ignores_the_trigger_second(self):
        d = tape([(0.5, "B", 100.00, 1000, 0, 0, 0, 0)])
        at, dist = rna.hvn_flags(d, pd.DataFrame({"s": [S], "tk": [400]}))
        self.assertEqual((bool(at[0]), int(dist[0])), (False, 10**6))


class Pinned(unittest.TestCase):
    def test_reads_the_hash_cell(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "PREREG.md"
            p.write_text("| `data/databento/nq_tbbo/x.csv.zst` | " + "a" * 64 + " |\n")
            p.write_text(p.read_text() + "| `scripts/run_nq_absorb.py` | " + "b" * 64 + " |\n")
            old, rna.PRE = rna.PRE, p
            try:
                self.assertEqual(rna.pinned(), "a" * 64)
                self.assertEqual(rna.pinned("scripts/run_nq_absorb.py"), "b" * 64)
            finally:
                rna.PRE = old


if __name__ == "__main__":
    unittest.main()
