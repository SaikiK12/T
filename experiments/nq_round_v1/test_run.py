"""Hand-computed checks of R562's runner (python -m unittest experiments/nq_round_v1/test_run.py)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as R  # noqa: E402

S = 10**9


def frame(px, bid=None, ask=None, t=None, inst=None, side=None, size=None):
    n = len(px)
    px = np.asarray(px, float)
    return pd.DataFrame({"ns": np.asarray(t if t is not None else np.arange(n) * S, dtype="int64"),
                         "instrument_id": inst if inst is not None else [1] * n, "price": px,
                         "bid_px_00": bid if bid is not None else px - 0.25, "ask_px_00": ask if ask is not None else px,
                         "side": side if side is not None else ["B"] * n, "size": size if size is not None else [1] * n})


class Touches(unittest.TestCase):
    def test_fresh_needs_far_print(self):
        # 1000 -> 1030 (far from 1050? no: 20 away) ... prices around L=1050
        px = np.array([1030, 1031, 1049, 1050, 1049, 1050, 1025, 1051])   # 1030 is exactly D_AWAY from 1050
        t = R.fresh_touches(px.astype(float), np.ones(8), 0.0)
        got = [(i, L, d) for i, L, d in t if L == 1050]
        # touch at index 3 (first print at 1050; 1030 is exactly 20 away, which counts) -> fresh, from below
        # index 5 again at 1050 without a far print between -> not fresh; index 7 crosses 1050 from 1025 (25 away) -> fresh
        self.assertEqual(got, [(3, 1050.0, 1), (7, 1050.0, 1)])

    def test_first_touch_without_far_print_is_dropped(self):
        px = np.array([1045, 1049, 1050, 1060.0])
        self.assertEqual([x for x in R.fresh_touches(px, np.ones(4), 0.0) if x[1] == 1050], [])

    def test_cross_from_above_and_instrument_change(self):
        px = np.array([1080, 1060, 1040.0, 1080, 1040])
        inst = np.array([1, 1, 1, 2, 2])
        got = [x for x in R.fresh_touches(px, inst, 0.0) if x[1] == 1050]
        # 1060 -> 1040 crosses 1050 from above (index 2, far print 1080 before); 1040(inst1)->1080(inst2) is a roll, not a
        # cross; 1080 -> 1040 (index 4) crosses again after a far print -> fresh
        self.assertEqual(got, [(2, 1050.0, -1), (4, 1050.0, -1)])

    def test_placebo_offset(self):
        px = np.array([1000, 1013.0, 1040])
        got = [x for x in R.fresh_touches(px, np.ones(3), 13.0) if x[1] == 1013]
        self.assertEqual(got, [])                      # 1000 is only 13 away: no far print before
        px = np.array([990, 1013.0, 1040])
        self.assertEqual([x for x in R.fresh_touches(px, np.ones(3), 13.0) if x[1] == 1013], [(1, 1013.0, 1)])


class Breaks(unittest.TestCase):
    def test_break_before_retreat(self):
        px = np.array([1020, 1050, 1054, 1055, 1040.0])      # 1055 is BREAK_C = 5 beyond 1050
        ns = np.arange(5) * S
        self.assertEqual(R.break_events(px, ns, [(1, 1050.0, 1)]), [(3, 1050.0, 1)])

    def test_retreat_first_kills_break(self):
        px = np.array([1020, 1050, 1030, 1055.0])
        ns = np.arange(4) * S
        self.assertEqual(R.break_events(px, ns, [(1, 1050.0, 1)]), [])


class Passage(unittest.TestCase):
    def test_short_hits_target(self):
        # short at bid 1049.75 (row 0); exit when ask <= 1030 (target) before ask >= 1070 (stop)
        ask = [1050, 1045, 1031, 1030, 1070]
        d = frame(ask, bid=[a - 0.25 for a in ask], ask=ask)
        ok, kind, p_in, p_out, mid, gap = R.first_passage(d, 0, 1050.0, -1, 1070.0, 1030.0)
        self.assertEqual((ok, kind, p_in, p_out), (True, "T", 1049.75, 1030.0))

    def test_long_hits_stop_on_jump(self):
        bid = [1050, 1052, 1030]                       # stop at 1040 is jumped: exit at 1030
        d = frame(bid, bid=bid, ask=[b + 0.25 for b in bid])
        ok, kind, p_in, p_out, mid, gap = R.first_passage(d, 0, 1050.0, 1, 1040.0, 1070.0)
        self.assertEqual((ok, kind, p_in, p_out), (True, "S", 1050.25, 1030.0))

    def test_time_cap(self):
        t = [k * 60 * S for k in range(62)]          # one print a minute
        bid = [1050.0] + [1055.0] * 59 + [1060.0, 1075.0]
        d = frame(bid, bid=bid, ask=[b + 0.25 for b in bid], t=t)
        ok, kind, p_in, p_out, mid, gap = R.first_passage(d, 0, 1050.0, 1, 1040.0, 1070.0)
        self.assertEqual((ok, kind, p_out), (True, "H", 1060.0))   # row 60 is at entry + 60 min; 1075 comes after

    def test_data_ends_before_cap_without_hit(self):
        bid = [1050.0, 1055.0, 1060.0]
        d = frame(bid, bid=bid, ask=[b + 0.25 for b in bid])
        self.assertFalse(R.first_passage(d, 0, 1050.0, 1, 1040.0, 1070.0)[0])

    def test_halt_gap_is_kept_and_flagged(self):
        t = [0, 400 * S, 401 * S, 3700 * S]
        bid = [1050, 1055, 1071, 1071]
        d = frame(bid, bid=bid, ask=[b + 0.25 for b in bid], t=t)
        ok, kind, p_in, p_out, mid, gap = R.first_passage(d, 0, 1050.0, 1, 1040.0, 1070.0)
        self.assertEqual((ok, kind, p_out, gap), (True, "T", 1071, True))   # no selection on the path after entry

class Decision(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(R.decide({"net1_bp": 0.4, "net1_t": 2.5, "diff_bp": 0.3, "diff_t": 2.0}), "PROMISING")
        self.assertEqual(R.decide({"net1_bp": 0.4, "net1_t": 2.2, "diff_bp": 0.3, "diff_t": 2.0}), "MECHANISM")
        self.assertEqual(R.decide({"net1_bp": -0.1, "net1_t": -1, "diff_bp": 0.1, "diff_t": 0.5}), "NULL")
        self.assertEqual(R.decide({"net1_bp": 0.2, "net1_t": 1.5, "diff_bp": 0.1, "diff_t": 0.5}), "WEAK")
        self.assertEqual(R.decide({"net1_bp": 0.5, "net1_t": 3.0, "diff_bp": -0.3, "diff_t": -2.5}), "WEAK")

    def test_diff_t_by_day(self):
        r = pd.DataFrame({"day": [1, 1, 2, 3], "gross_bp": [2.0, 4.0, 1.0, 2.0]})
        p = pd.DataFrame({"day": [1, 2, 3, 3], "gross_bp": [1.0, 0.0, 1.0, 3.0]})
        m, se, t, n = R.diff_t(r, p)                 # day diffs: 3-1=2, 1-0=1, 2-2=0 -> mean 1, sd 1, se 1/sqrt(3)
        self.assertAlmostEqual(m, 1.0)
        self.assertAlmostEqual(se, 1 / np.sqrt(3))
        self.assertEqual(n, 3)

    def test_one_sided_p_student(self):
        # df 2: F(t) = 1/2 + t / (2 sqrt(2 + t^2)), so sf(2) = 1/2 - 1/sqrt(6)
        self.assertAlmostEqual(R.one_sided_p(2.0, 3), 0.5 - 1 / np.sqrt(6))
        self.assertTrue(np.isnan(R.one_sided_p(2.0, 1)))
        self.assertTrue(np.isnan(R.one_sided_p(np.nan, 30)))

    def test_day_t(self):
        m, se, t = R.day_t([1.0, 3.0, 2.0], [1, 1, 2])   # resid -1, 1 (day 1 sum 0), 0 -> se 0 -> t nan
        self.assertAlmostEqual(m, 2.0)
        self.assertEqual(se, 0.0)


class MoreTouches(unittest.TestCase):
    def test_new_instrument_first_print_at_level_is_not_a_touch(self):
        px = np.array([1080, 1060, 1050.0, 1049])
        inst = np.array([1, 1, 2, 2])
        self.assertEqual([x for x in R.fresh_touches(px, inst, 0.0) if x[1] == 1050], [])

    def test_partial_retreat_does_not_kill_break(self):
        px = np.array([1020, 1050, 1035, 1055.0])          # back 15 points (< 20), then the cross
        self.assertEqual(R.break_events(px, np.arange(4) * S, [(1, 1050.0, 1)]), [(3, 1050.0, 1)])

    def test_touch_print_itself_does_not_make_fresh(self):
        px = np.array([1045, 1049, 1075.0])      # the crossing print is 25 away, but nothing before it is
        self.assertEqual([x for x in R.fresh_touches(px, np.ones(3), 0.0) if x[1] == 1050], [])

    def test_long_stop_at_exact_price(self):
        bid = [1050.0, 1040.0, 1075.0]
        d = frame(bid, bid=bid, ask=[b + 0.25 for b in bid])
        self.assertEqual(R.first_passage(d, 0, 1050.0, 1, 1040.0, 1070.0)[1], "S")

    def test_day_t_value(self):
        m, se, t = R.day_t([1.0, 3.0, 2.0, 6.0], [1, 1, 2, 2])   # resid -2, 0 | -1, 3 -> sums -2, 2 -> se sqrt(8)/4
        self.assertAlmostEqual(se, np.sqrt(8) / 4)
        self.assertAlmostEqual(t, 3 / (np.sqrt(8) / 4))


class Legs(unittest.TestCase):
    def rows(self, px, t):
        d = frame(px, t=t)
        ev, _ = R.trades_for_week(d, "w")
        return pd.DataFrame(ev)

    def test_fade_round_short_hits_target(self):
        px = [1020.0, 1035, 1050, 1050, 1040, 1030, 1030]
        t = [0, 1 * S, 2 * S, 3 * S, 4 * S, 5 * S, 4000 * S]
        e = self.rows(px, t)
        r = e[(e.grid == "round") & (e.cell == "fade_20_20") & (e.L == 1050)].iloc[0]
        self.assertEqual((r.trade_dir, r.kind, r.px_in, r.px_out), (-1, "T", 1049.75, 1030.0))

    def test_cross_stop_seven_points_behind_entry_level(self):
        px = [1020.0, 1050, 1055, 1056, 1048, 1072.5, 1073]
        t = [0, 1 * S, 2 * S, 3 * S, 4 * S, 5 * S, 4000 * S]
        e = self.rows(px, t)
        r = e[(e.grid == "round") & (e.cell == "cross_7_17") & (e.L == 1050)].iloc[0]
        # cross print 1055 (row 2); long at the ask 1056 (row 3, the first trade >= 1 s later); stop at L - 2 = 1048:
        # bid 1047.75 at row 4 -> stop (a mutant with the stop lower would ride on to the target 1072)
        self.assertEqual((r.trade_dir, r.kind, r.px_in, r.px_out), (1, "S", 1056.0, 1047.75))

    def test_cross_target_seventeen_beyond_cross_level(self):
        px = [1020.0, 1050, 1055, 1056, 1060, 1072.25, 1073]
        t = [0, 1 * S, 2 * S, 3 * S, 4 * S, 5 * S, 4000 * S]
        e = self.rows(px, t)
        r = e[(e.grid == "round") & (e.cell == "cross_7_17") & (e.L == 1050)].iloc[0]
        self.assertEqual((r.kind, r.px_out), ("T", 1072.0))         # bid 1072.0 >= L + 22

    def test_cross_target_not_met_at_seventeen_from_level(self):
        px = [1020.0, 1050, 1055, 1056, 1068.25, 1047, 1047]
        t = [0, 1 * S, 2 * S, 3 * S, 4 * S, 5 * S, 4000 * S]
        e = self.rows(px, t)
        r = e[(e.grid == "round") & (e.cell == "cross_7_17") & (e.L == 1050)].iloc[0]
        self.assertEqual((r.kind, r.px_out), ("S", 1046.75))        # bid 1068 is short of L + 22 = 1072

    def test_returns_sign(self):
        ev = pd.DataFrame({"ok": [True], "trade_dir": [-1], "px_in": [100.0], "px_out": [99.0], "mid_in": [100.0],
                           "entry_ns": [0]})
        out = R.add_returns(ev)
        self.assertAlmostEqual(out.gross_bp.iloc[0], 100.0)
        self.assertAlmostEqual(out.fee_bp.iloc[0], R.FEE_PTS * 100)

    def test_control_grids_per_cell(self):
        rows = []
        for g, v in (("round", 2.0), ("half", 1.0), ("p12", -9.0)):
            for day in (1, 2):
                rows.append({"cell": "fade_20_20", "grid": g, "day": day, "gross_bp": v, "fee_bp": 0.1, "kind": "T",
                             "gap": False, "spread_in": 0.25, "mid_in": 25000.0})
        st = R.cell_stats(pd.DataFrame(rows), "fade_20_20")
        self.assertEqual((st["n_placebo"], st["placebo_gross_bp"]), (2, 1.0))   # p12 is not fade_20_20's control

    def test_absorb_threshold_inclusive(self):
        ev = pd.DataFrame({"cell": ["absorb_10_10"] * 4, "grid": ["round", "round", "round", "p13"], "week": ["w"] * 4,
                           "vol": [1.0, 2.0, 3.0, 2.0]})
        out = R.absorb_filter(ev)
        self.assertEqual(sorted(out.vol.tolist()), [2.0, 2.0, 3.0])

    def test_absorb_beyond_is_one_sided(self):
        px = [1050.0, 1047.0, 1050.0]                # rising approach (dirn +1): a dip below L is not beyond
        d = frame(px, side=["B", "A", "B"], size=[5, 7, 3])
        rows = R.absorb_stats(d, [(0, 1050.0, 1)])
        self.assertEqual(rows[0][4:], (8, False))    # buyers at L: 5 + 3


if __name__ == "__main__":
    unittest.main()
