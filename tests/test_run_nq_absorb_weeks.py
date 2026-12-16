import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location(
    "rnw", Path(__file__).resolve().parent.parent / "scripts" / "run_nq_absorb_weeks.py")
rnw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rnw)

T0 = pd.Timestamp("2026-03-02 00:00:00", tz="UTC")


def iso9(ts):
    """Databento's format: nine fractional digits and a Z (2026-11-30T00:00:00.026691375Z)."""
    return ts.strftime("%Y-%m-%dT%H:%M:%S.") + f"{ts.value % 10**9:09d}Z"


def raw(rows):
    """rows: (seconds after T0, instrument, side, price, size, bid, ask, bid_sz, ask_sz)."""
    d = pd.DataFrame(rows, columns=["t", "instrument_id", "side", "price", "size", "bid_px_00", "ask_px_00",
                                    "bid_sz_00", "ask_sz_00"])
    d["ts_event"] = [iso9(T0 + pd.Timedelta(seconds=x)) for x in d.t]
    return d.drop(columns="t")


class Segments(unittest.TestCase):
    def test_split_by_instrument_in_time_order(self):
        old, rnw.MIN_SEG_TRADES = rnw.MIN_SEG_TRADES, 2
        try:
            r = raw([(100 + i, 7, "B", 100.0, 1, 99.75, 100.0, 1, 1) for i in range(3)]
                    + [(i, 5, "B", 90.0, 1, 89.75, 90.0, 1, 1) for i in range(3)]
                    + [(50, 9, "B", 80.0, 1, 79.75, 80.0, 1, 1)])                 # one stray print: dropped
            segs = rnw.segments(r)
        finally:
            rnw.MIN_SEG_TRADES = old
        self.assertEqual([i for i, _ in segs], [5, 7])
        self.assertEqual([len(d) for _, d in segs], [3, 3])
        self.assertNotIn("instrument_id", segs[0][1].columns)
        self.assertIn("tk", segs[0][1].columns)

    def test_a_timestamp_unit_other_than_ns_is_refused(self):
        old_min, rnw.MIN_SEG_TRADES = rnw.MIN_SEG_TRADES, 2
        old_prep = rnw.rna.prep
        rnw.rna.prep = lambda g: old_prep(g).assign(ns=lambda d: d.ns // 1000)     # as if parsed in microseconds
        try:
            with self.assertRaises(SystemExit):
                rnw.segments(raw([(i, 5, "B", 90.0, 1, 89.75, 90.0, 1, 1) for i in range(3)]))
        finally:
            rnw.MIN_SEG_TRADES, rnw.rna.prep = old_min, old_prep

    def test_a_segment_emptied_by_prep_is_dropped(self):
        old_min, rnw.MIN_SEG_TRADES = rnw.MIN_SEG_TRADES, 2
        try:
            segs = rnw.segments(raw([(i, 5, "N", 90.0, 1, 89.75, 90.0, 1, 1) for i in range(3)]
                                    + [(i, 7, "B", 80.0, 1, 79.75, 80.0, 1, 1) for i in range(3)]))
        finally:
            rnw.MIN_SEG_TRADES = old_min
        self.assertEqual([i for i, _ in segs], [7])

    def test_week_file_name(self):
        self.assertTrue(str(rnw.week_file("2026-03-02")).endswith(
            "GLBX.MDP3_NQ.v.0_tbbo_2026-03-02T000000Z_2026-03-07T000000Z.csv.zst"))


class Warmup(unittest.TestCase):
    def tape(self, start):
        r = [(start + i + 0.1, "B", 100.00, 5, 99.75, 100.00, 3, 2) for i in range(4)]
        r.append((start + 4.1, "A", 99.75, 1, 99.75, 100.00, 3, 3))
        d = pd.DataFrame(r, columns=["t", "side", "price", "size", "bid_px_00", "ask_px_00", "bid_sz_00", "ask_sz_00"])
        d["ts_event"] = [iso9(T0 + pd.Timedelta(seconds=x)) for x in d.t]
        return rnw.rna.prep(d.drop(columns="t"))

    def test_warmup_is_twelve_hours_after_the_segment_start(self):
        first = self.tape(0)
        late = pd.concat([first, self.tape(13 * 3600)], ignore_index=True)
        old = rnw.rna.floor_q
        rnw.rna.floor_q = lambda d, win, pct: 20.0
        try:
            self.assertEqual(len(rnw.segment_events(first, 10, 99.0, with_trades=False)), 0)   # inside the warm-up
            ev = rnw.segment_events(late, 10, 99.0, with_trades=False)
        finally:
            rnw.rna.floor_q = old
        self.assertEqual(len(ev), 1)
        self.assertEqual(int(ev.s.iloc[0]), int(T0.value // 10**9) + 13 * 3600 + 3)
        self.assertEqual(rnw.rna.WARMUP, T0 + pd.Timedelta(hours=12, seconds=0.1))


class DayFlip(unittest.TestCase):
    def test_whole_days_flip_together(self):
        x = np.array([5.0, -1.0, 5.0, -1.0] * 3)          # every day has mean +2, mixed signs inside
        day = np.repeat(["d1", "d2", "d3", "d4", "d5", "d6"], 2)
        p = rnw.day_flip_p(x, day, flips=20000)
        self.assertAlmostEqual(p, 1 / 64, delta=0.004)      # only the all-plus pattern reaches the mean (1/2^6)
        self.assertAlmostEqual(rnw.day_flip_p(x, day, two_sided=True, flips=20000), 2 / 64, delta=0.006)

    def test_one_big_day_is_not_significant(self):
        x = np.array([10.0] * 10 + [0.1, -0.1] * 5)       # one big day, ten small days of mixed sign
        day = ["big"] * 10 + [f"d{i}" for i in range(10)]
        self.assertAlmostEqual(rnw.day_flip_p(x, day), 0.5 * 638 / 1024, delta=0.02)   # big + and >= 5 small +


class FlipFloor(unittest.TestCase):
    def test_a_permutation_p_is_never_zero(self):
        # one day, one draw: the observed sign counts as one of the flips, so p is 1/2 or 1, never 0
        ps = {rnw.day_flip_p([1.0, 1.0], ["d", "d"], flips=1, seed=s) for s in range(12)}
        self.assertEqual(ps, {0.5, 1.0})


class Decide(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(rnw.decide((300, 0.6, 2.3, 0.01, 0.01), 3), "PROMISING")
        self.assertEqual(rnw.decide((300, 0.6, 2.3, 0.01, 0.01), 2), "FRAGILE")
        self.assertEqual(rnw.decide((300, 0.6, 2.3, 0.02, 0.01), 5), "WEAK")
        self.assertEqual(rnw.decide((300, 0.6, 2.2, 0.001, 0.01), 5), "WEAK")
        self.assertEqual(rnw.decide((300, 0.4, 2.5, 0.001, 0.01), 5), "WEAK")
        self.assertEqual(rnw.decide((19, 0.6, 2.5, 0.001, 0.01), 5), "WEAK")
        self.assertEqual(rnw.decide((300, -0.1, 2.5, 0.001, 0.01), 5), "NULL")
        self.assertEqual(rnw.decide((300, 0.3, 0.99, 0.3, 0.01), 5), "NULL")

    def test_boundaries_pass(self):
        # every bar is inclusive: n 20, net 0.5, t 2.24, p 0.0125 and 3 votes pass
        self.assertEqual(rnw.decide((20, 0.5, 2.24, 0.0125, 0.01), 3), "PROMISING")
        self.assertEqual(rnw.decide((20, 0.5, 2.24, 0.0125, 0.01), 2), "FRAGILE")
        self.assertEqual(rnw.decide((300, 0.6, 2.3, 0.0126, 0.01), 5), "WEAK")
        self.assertEqual(rnw.decide((300, 0.0, 1.5, 0.5, 0.01), 5), "NULL")       # net exactly 0 is NULL
        self.assertEqual(rnw.decide((20, 0.5, 2.24, 0.0125, 0.05), 3), "PROMISING")    # week p 0.05 passes
        self.assertEqual(rnw.decide((300, 3.0, 4.0, 0.001, 0.0508), 5), "WEAK")        # one week short of it
        self.assertEqual(rnw.decide((300, 3.0, 4.0, 0.001, float("nan")), 5), "WEAK")
        self.assertEqual(rnw.decide((300, 0.01, 1.0, 0.5, 0.01), 5), "WEAK")      # t exactly 1 is not NULL


class Select(unittest.TestCase):
    def test_largest_t_among_enough_events(self):
        rows = [{"n": 25, "net_t_day": 1.0, "id": "a"}, {"n": 19, "net_t_day": 9.0, "id": "b"},
                {"n": 40, "net_t_day": 2.0, "id": "c"}, {"n": 40, "net_t_day": 2.0, "id": "d"},
                {"n": 40, "net_t_day": float("nan"), "id": "e"}]
        self.assertEqual(rnw.select(rows)["id"], "c")
        self.assertIsNone(rnw.select([{"n": 5, "net_t_day": 3.0}]))

    def test_validates(self):
        self.assertTrue(rnw.validates({"n": 20, "net_bp": 0.5, "net_t_day": 1.96, "day_flip_p": 0.025}))
        self.assertFalse(rnw.validates({"n": 20, "net_bp": 0.5, "net_t_day": 1.95, "day_flip_p": 0.01}))
        self.assertFalse(rnw.validates({"n": 20, "net_bp": 0.49, "net_t_day": 3.0, "day_flip_p": 0.01}))
        self.assertFalse(rnw.validates({"n": 20, "net_bp": 1.0, "net_t_day": 3.0, "day_flip_p": 0.03}))
        self.assertFalse(rnw.validates({"n": 19, "net_bp": 1.0, "net_t_day": 3.0, "day_flip_p": 0.01}))


class Measure(unittest.TestCase):
    def test_side_and_cost(self):
        ev = pd.DataFrame({"dirn": [1, -1, 1], "ok_15": [True, True, True], "mid_in": [100.0, 100.0, 100.0],
                           "gross_15": [1.0, 0.5, -0.5], "touch_15": [0.75, 0.25, -0.75],
                           "entry_ns": [0, 86400 * 10**9, 2 * 86400 * 10**9]})
        fee = rnw.rna.FEE_PTS["MNQ"]
        c = rnw.measure(ev, 15, "long")
        self.assertEqual(c["n"], 2)
        self.assertAlmostEqual(c["net_bp"], ((0.75 - fee) + (-0.75 - fee)) / 2 * 100)
        c2 = rnw.measure(ev, 15, "short", k=2)
        self.assertAlmostEqual(c2["net_bp"], (0.5 - 2 * 0.25 - 2 * fee) * 100)
        self.assertEqual(rnw.measure(ev, 15)["days"], 3)

    def test_flip_gate_reads_the_net(self):
        # four days, each with a positive gross smaller than its cost: the gross flip is small, the net flip is not
        d = np.arange(8) // 2
        ev = pd.DataFrame({"dirn": [1] * 8, "ok_15": [True] * 8, "mid_in": [100.0] * 8, "gross_15": [0.3] * 8,
                           "touch_15": [0.05] * 8, "entry_ns": d * 86400 * 10**9, "week": [f"w{i}" for i in d]})
        c = rnw.measure(ev, 15)
        self.assertLess(c["day_flip_p_gross"], 0.08)
        self.assertGreater(c["day_flip_p"], 0.9)
        self.assertEqual(c["week_flip_p"], 1.0)              # every weekly net is negative: all 16 patterns reach it
        self.assertEqual(c["weeks"], 4)
        net = (0.05 - rnw.rna.FEE_PTS["MNQ"]) * 100 * np.ones(8)
        self.assertTrue(np.isnan(c["net_t_day"]) or c["net_t_day"] < 0)
        self.assertAlmostEqual(c["net_bp"], net.mean())

    def test_day_t_matches_the_runner(self):
        rng = np.random.default_rng(1)
        n = 60
        g = rng.normal(0.5, 2.0, n)
        spread = rng.uniform(0.0, 3.0, n)            # the spread paid varies, so net and gross differ beyond a shift
        ev = pd.DataFrame({"dirn": [1] * n, "ok_15": [True] * n, "mid_in": [100.0] * n, "gross_15": g,
                           "touch_15": g - spread, "entry_ns": (np.arange(n) // 6) * 86400 * 10**9})
        c = rnw.measure(ev, 15)
        net = (g - spread - rnw.rna.FEE_PTS["MNQ"]) * 100
        day = pd.to_datetime(ev.entry_ns.values, utc=True).date
        self.assertAlmostEqual(c["net_t_day"], net.mean() / rnw.rna.day_se(net, day))
        self.assertEqual(c["days"], 10)
        # at 3x cost the spread paid (0.25 points) and the fee are both tripled in the day t and the flip
        c3 = rnw.measure(ev, 15, k=3)
        net3 = (g - 3 * spread - 3 * rnw.rna.FEE_PTS["MNQ"]) * 100
        self.assertAlmostEqual(c3["net_t_day"], net3.mean() / rnw.rna.day_se(net3, day))
        self.assertAlmostEqual(c3["day_flip_p"], rnw.day_flip_p(net3, day))


def synthetic_events(seed=3):
    """Twelve events a day, two days a week, on every week and cell. Cell means are set per (cell, horizon, side, part)
    so the verdict and the walk-forward choice are known by construction."""
    rng = np.random.default_rng(seed)
    rows = []
    for wi, w in enumerate(rnw.WEEKS):
        train = w in rnw.TRAIN
        for di in range(2):
            day0 = (pd.Timestamp(w, tz="UTC") + pd.Timedelta(days=di + 1)).value
            for win, pct in rnw.rna.FAMILY:
                for j in range(12):
                    dirn = 1 if j % 2 == 0 else -1
                    r = {"week": w, "win_s": win, "pct": pct, "dirn": dirn, "mid_in": 100.0,
                         "entry_ns": day0 + j * 60 * 10**9, "at_hvn": j < 3}
                    for h in rnw.rna.HORIZONS:
                        mu = -0.2                                            # every other cell loses
                        if (win, pct) == rnw.rna.PRIMARY and h == 15:
                            mu = 1.2                                         # primary: net about +55 bp
                        if (win, pct) in ((10, 99.5), (30, 99.0)) and h == 15:
                            mu = 1.0                                         # two band cells positive
                        if (win, pct) == (60, 99.5) and h == 5 and dirn == 1:
                            mu = 3.0 if train else -1.0                      # wins in training, loses after
                        gross = mu + rng.normal(0, 0.05)
                        r.update({f"ok_{h}": True, f"gross_{h}": gross, f"touch_{h}": gross - 0.05})
                    rows.append(r)
    return pd.DataFrame(rows)


class Verdicts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = rnw.summarise(synthetic_events())
        cls.v, cls.votes, cls.pr, cls.best, cls.va = rnw.verdicts(cls.s)

    def test_primary_and_band(self):
        fee = rnw.rna.FEE_PTS["MNQ"]
        self.assertEqual((int(self.pr.win_s), float(self.pr.pct), int(self.pr.horizon_min)), (10, 99.0, 15))
        self.assertEqual(int(self.pr.n), 12 * 2 * len(rnw.WEEKS))
        self.assertAlmostEqual(self.pr.net_bp, (1.2 - 0.05 - fee) * 100, delta=1.0)
        self.assertEqual(self.votes, 2)                    # the primary is not counted; two of the other five
        self.assertEqual(self.v, "FRAGILE")

    def test_walk_forward_picks_the_training_winner_and_reads_it_after(self):
        self.assertEqual((self.best["win_s"], self.best["pct"], self.best["horizon_min"], self.best["side"]),
                         (60, 99.5, 5, "long"))
        self.assertEqual(self.va.part, "validate")
        self.assertEqual((int(self.va.win_s), float(self.va.pct), int(self.va.horizon_min), self.va.side),
                         (60, 99.5, 5, "long"))
        self.assertLess(self.va.net_bp, 0)
        self.assertFalse(rnw.validates(self.va))
        n_val = 6 * 2 * (len(rnw.WEEKS) - len(rnw.TRAIN))
        self.assertEqual(int(self.va.n), n_val)

    def test_costs_and_nodes(self):
        s = self.s
        p = s[(s.win_s == 10) & (s.pct == 99.0) & (s.part == "all_weeks") & (s.horizon_min == 15) & (s.side == "all")]
        self.assertEqual(sorted(p.cost_x.tolist()), [1, 2, 3])
        n1, n2 = (p[p.cost_x == k].net_bp.iloc[0] for k in (1, 2))
        self.assertAlmostEqual(n1 - n2, (0.05 + rnw.rna.FEE_PTS["MNQ"]) * 100, delta=1e-6)
        self.assertEqual(set(s[s.part != "all_weeks"].cost_x), {1})
        at = s[s.side == "at_hvn"].iloc[0]
        self.assertEqual(int(at.n), 3 * 2 * len(rnw.WEEKS))


class HandVerdicts(unittest.TestCase):
    """verdicts() on a hand-built summary: the gate reads the day-clustered t, the band counts 1x rows only."""

    def frame(self, t_day, t_iid, band_net_2x):
        rows = []
        for win, pct in rnw.rna.FAMILY:
            prim = (win, pct) == rnw.rna.PRIMARY
            for k in (1, 2, 3):
                net = (2.0 if prim else (1.0 if (win, pct) == (10, 99.5) else -1.0)) if k == 1 else band_net_2x
                rows.append({"win_s": win, "pct": pct, "part": "all_weeks", "horizon_min": 15, "side": "all",
                             "cost_x": k, "n": 600, "net_bp": net, "net_t": t_iid if prim else 1.0,
                             "net_t_day": t_day if prim else 1.0, "day_flip_p": 0.001, "week_flip_p": 0.01})
        return pd.DataFrame(rows)

    def test_gate_reads_the_day_t(self):
        v, votes, pr, best, va = rnw.verdicts(self.frame(t_day=2.0, t_iid=3.0, band_net_2x=-1.0))
        self.assertEqual(v, "WEAK")
        self.assertIsNone(best)
        v, *_ = rnw.verdicts(self.frame(t_day=2.5, t_iid=1.5, band_net_2x=-1.0))
        self.assertEqual(v, "FRAGILE")

    def test_band_counts_only_1x(self):
        v, votes, *_ = rnw.verdicts(self.frame(t_day=2.5, t_iid=2.5, band_net_2x=5.0))
        self.assertEqual(votes, 1)
        self.assertEqual(v, "FRAGILE")


class Constants(unittest.TestCase):
    def test_the_prereg_weeks_and_bars(self):
        self.assertEqual(rnw.WEEKS, ("2026-01-05", "2026-02-02", "2026-03-02", "2026-04-13", "2026-05-11",
                                     "2026-06-22", "2026-07-20", "2026-08-17", "2026-09-28"))
        self.assertEqual(rnw.TRAIN, ("2026-01-05", "2026-02-02", "2026-03-02", "2026-04-13", "2026-05-11"))
        self.assertEqual((rnw.H, rnw.BAR_NET_BP, rnw.T_MIN, rnw.P_DAY, rnw.N_MIN, rnw.ROBUST_MIN),
                         (15, 0.5, 2.24, 0.0125, 20, 3))
        self.assertEqual((rnw.VAL_T, rnw.VAL_P, rnw.FLIPS, rnw.SEED), (1.96, 0.025, 20000, 559))
        self.assertEqual(rnw.rna.PRIMARY, (10, 99.0))


class WeekFlip(unittest.TestCase):
    def test_exact_patterns(self):
        # weeks summing to 1, 1, 1: only the observed pattern reaches 3 of 8
        self.assertAlmostEqual(rnw.week_flip_p([0.5, 0.5, 1.0, 1.0], ["a", "a", "b", "c"]), 1 / 8)
        # weeks summing to 3 and -1: (+,+) = 2 and (+,-) = 4 reach the observed 2, of 4 patterns
        self.assertAlmostEqual(rnw.week_flip_p([3.0, -1.0], ["a", "b"]), 0.5)
        self.assertTrue(np.isnan(rnw.week_flip_p([1.0], ["a"])))

    def test_one_strong_week_does_not_pass(self):
        x = [20.0] * 10 + [0.5, -0.5] * 40                  # one week of +20, eight weeks of mixed small trades
        wk = ["w0"] * 10 + [f"w{1 + i // 10}" for i in range(80)]
        self.assertGreater(rnw.week_flip_p(x, wk), 0.3)


class Breakdown(unittest.TestCase):
    def test_shares_and_leave_best_week_out(self):
        fee = rnw.rna.FEE_PTS["MNQ"]
        rows = []
        for w, nets in (("2026-01-05", [10.0, 10.0]), ("2026-02-02", [2.0, -2.0, 4.0]), ("2026-03-02", [-0.5])):
            for j, net in enumerate(nets):
                day0 = pd.Timestamp(w, tz="UTC") + pd.Timedelta(days=1 + j % 2)
                rows.append({"week": w, "win_s": 10, "pct": 99.0, "dirn": 1, "ok_15": True, "mid_in": 1e4,
                             "touch_15": net + fee, "gross_15": net + fee + 0.25, "entry_ns": day0.value})
        rows.append(dict(rows[0], win_s=30, touch_15=-50.0))           # another cell: ignored
        by_week, by_day, info = rnw.breakdown(pd.DataFrame(rows))
        self.assertEqual(by_week.n.tolist(), [2, 3, 1])
        self.assertAlmostEqual(info["total_net_sum"], 23.5)
        self.assertEqual(info["best_week"], "2026-01-05")
        self.assertAlmostEqual(info["best_week_share"], 20.0 / 23.5)
        self.assertEqual(info["best_day"], "2026-01-06")
        self.assertAlmostEqual(info["best_day_share"], 10.0 / 23.5)
        self.assertEqual(info["weeks_positive"], 2)                # the third week's mean is -0.5
        self.assertEqual(info["without_best_week_n"], 4)
        self.assertAlmostEqual(info["without_best_week_net_bp"], 3.5 / 4)
        self.assertEqual(len(by_day), 5)

    def test_no_events(self):
        ev = pd.DataFrame({"week": [], "win_s": [], "pct": [], "ok_15": [], "touch_15": [], "gross_15": [],
                           "mid_in": [], "entry_ns": [], "dirn": []})
        by_week, by_day, info = rnw.breakdown(ev)
        self.assertTrue(by_week.empty and np.isnan(info["best_week_share"]))


class RealPrereg(unittest.TestCase):
    def test_the_needed_files(self):
        self.assertEqual(rnw.needed()[:3], ["scripts/run_nq_absorb_weeks.py", "scripts/run_nq_absorb.py",
                                            "tests/test_run_nq_absorb_weeks.py"])
        self.assertEqual(len(rnw.needed()), 3 + 9)
        self.assertTrue(all(k.startswith("data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_") for k in rnw.needed()[3:]))

    def test_every_needed_file_is_pinned_in_the_prereg(self):
        pins = rnw.pinned()
        self.assertEqual([k for k in rnw.needed() if k not in pins], [])


class Pins(unittest.TestCase):
    def test_reads_hash_rows(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "PREREG.md"
            p.write_text("| `scripts/a.py` | " + "a" * 64 + " |\n| x | not a hash |\n| `data/b.csv.zst` | 12.3 | "
                         + "b" * 64 + " |\n| `c` | " + "g" * 64 + " |\n| `d` | abc123 |\n| `e` | " + "a" * 65 + " |\n")
            old, rnw.PRE = rnw.PRE, p
            try:
                self.assertEqual(rnw.pinned(), {"scripts/a.py": "a" * 64, "data/b.csv.zst": "b" * 64})
            finally:
                rnw.PRE = old


if __name__ == "__main__":
    unittest.main()
