"""R700 implementation on hand-built tapes (integer microseconds): fills only on prints strictly through the limit,
no fill before the order is live (latency), queue depletion needs the volume ahead plus the order's own size and
counts only prints against the resting side, the cancel's latency keeps the order exposed, post-only rejection,
markout and exit signs for both sides, fees at 1x/2x/3x, the busy rule, the flow window's edges, the CR1 and
Newey-West t, the null's 57th-of-60 threshold, the discovery selection rule and the archive loaders."""
import gzip
import importlib.util
import io
import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("c_impl_maker_lat_t", ROOT / "scripts" / "c_impl_maker_lat.py")
im = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(im)

from lab import stats as lab_stats  # noqa: E402

S = 1_000_000          # one second in us
STALE = 60 * S
REST = 30 * S


def book(rows):
    """rows: (t_s, bid, bid_qty, ask, ask_qty)."""
    a = np.array(rows, float)
    return (np.round(a[:, 0] * S).astype(np.int64), a[:, 1].copy(), a[:, 2].copy(), a[:, 3].copy(), a[:, 4].copy())


def trades(rows):
    """rows: (t_s, price, qty, sign); sign +1 buyer aggressor, -1 seller aggressor."""
    if not rows:
        return (np.zeros(0, np.int64), np.zeros(0), np.zeros(0), np.zeros(0, np.int8))
    a = np.array(rows, float)
    return (np.round(a[:, 0] * S).astype(np.int64), a[:, 1].copy(), a[:, 2].copy(), a[:, 3].astype(np.int8))


def flat_book(until_s=300, bid=100.0, bq=5.0, ask=100.1, aq=5.0, every_s=1):
    return [(t, bid, bq, ask, aq) for t in range(0, until_s, every_s)]


def entries(bk, tr, t_s, s, L_s, notional=1000.0):
    d = np.array([int(t_s * S)], np.int64)
    return im._entries(*bk, *tr, d, s, int(round(L_s * S)), REST, notional, STALE)


class EntryFills(unittest.TestCase):
    def test_strict_fill_needs_a_print_strictly_through(self):
        bk = book(flat_book())
        tr = trades([(12.0, 100.0, 3.0, -1), (13.0, 99.9, 1.0, -1)])
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(bk, tr, 10, 1, 1.0)
        self.assertEqual(st[0], 2)
        self.assertEqual(P[0], 100.0)
        self.assertAlmostEqual(own[0], 10.0)
        self.assertAlmostEqual(tnot[0], 500.0)                  # touch 5 x 100 USDT < 1,000: capacity flag
        self.assertEqual(tfs[0], 13 * S)                        # the print at P (12 s) is not a fill
        self.assertEqual(ce[0], (10 + 1 + 30 + 1) * S)          # untouched: cancel at t+L+30, effective +L

    def test_no_fill_before_the_order_is_live(self):
        bk = book(flat_book())
        tr = trades([(10.5, 99.9, 1.0, -1), (40.0, 99.9, 1.0, -1)])
        self.assertEqual(entries(bk, tr, 10, 1, 1.0)[5][0], 40 * S)   # 10.5 s is before t + L = 11 s
        self.assertEqual(entries(bk, tr, 10, 1, 0.0)[5][0], int(10.5 * S))  # without latency it would fill

    def test_sell_side_fills_on_prints_above(self):
        bk = book(flat_book())
        tr = trades([(12.0, 100.0, 1.0, -1), (13.0, 100.1, 1.0, 1), (14.0, 100.2, 1.0, 1)])
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(bk, tr, 10, -1, 1.0)
        self.assertEqual(P[0], 100.1)
        self.assertEqual(tfs[0], 14 * S)

    def test_queue_depletion_needs_queue_ahead_plus_own_size(self):
        bk = book(flat_book())                                  # 5 ahead at 100.0, own 10: need 15
        tr = trades([(12.0, 100.0, 6.0, -1), (14.0, 100.0, 8.0, -1), (14.5, 100.0, 100.0, 1),
                     (15.0, 100.0, 1.0, -1)])
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(bk, tr, 10, 1, 1.0)
        self.assertTrue(qdef[0])
        self.assertEqual(tfs[0], -1)                            # never strictly through
        self.assertEqual(tfq[0], 15 * S)                        # 6 + 8 = 14 < 15; the buyer print does not count

    def test_queue_rule_is_strict_when_a_better_level_sits_ahead(self):
        rows = flat_book()
        rows = [r if r[0] < 11 else (r[0], 100.05, 5.0, 100.1, 5.0) for r in rows]
        tr = trades([(11.5, 100.0, 50.0, -1), (11.8, 99.95, 1.0, -1)])
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(book(rows), tr, 10, 1, 1.0)
        self.assertFalse(qdef[0])
        self.assertEqual(ce[0], 12 * S)                         # moved away at t + L = 11 s: effective at 12 s
        self.assertEqual(tfs[0], int(11.8 * S))
        self.assertEqual(tfq[0], tfs[0])

    def test_cancel_latency_keeps_the_order_exposed(self):
        rows = [r if r[0] < 20 else (r[0], 100.05, 5.0, 100.1, 5.0) for r in flat_book()]
        bk = book(rows)
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(bk, trades([(20.5, 99.95, 1.0, -1)]), 10, 1, 1.0)
        self.assertEqual(ce[0], 21 * S)                         # touch away at 20 s, cancel effective 20 + L
        self.assertEqual(tfs[0], int(20.5 * S))                 # filled inside the cancel's latency
        self.assertEqual(entries(bk, trades([(21.0, 99.95, 1.0, -1)]), 10, 1, 1.0)[5][0], -1)  # end exclusive

    def test_post_only_rejected_when_it_would_cross(self):
        rows = [r if r[0] < 10.5 else (r[0], 99.9, 5.0, 100.0, 5.0) for r in flat_book()]
        rows.append((10.5, 99.9, 5.0, 100.0, 5.0))
        rows.sort()
        st, P, own, tnot, ce, tfs, tfq, qdef = entries(book(rows), trades([(12.0, 99.0, 1.0, -1)]), 10, 1, 1.0)
        self.assertEqual(st[0], 1)
        self.assertEqual(tfs[0], -1)
        self.assertEqual(ce[0], 11 * S)

    def test_stale_book_means_no_decision(self):
        bk = book([(0, 100.0, 5.0, 100.1, 5.0)])
        self.assertEqual(entries(bk, trades([]), 61, 1, 1.0)[0][0], 0)
        self.assertEqual(entries(bk, trades([]), 59, 1, 1.0)[0][0], 2)


class ExitsAndMarkouts(unittest.TestCase):
    def test_markout_signs_both_sides(self):
        rows = flat_book(14) + [(t, 100.9, 5.0, 101.1, 5.0) for t in range(14, 300)]
        bk = book(rows)
        hs = np.array([1 * S], np.int64)
        m_buy = im._markouts(bk[0], bk[1], bk[3], 1, np.array([100.0]), np.array([13 * S], np.int64), hs, STALE)
        self.assertAlmostEqual(m_buy[0, 0], 100.0)              # mid 101 vs bought at 100: +100 bp
        m_sell = im._markouts(bk[0], bk[1], bk[3], -1, np.array([100.0]), np.array([13 * S], np.int64), hs, STALE)
        self.assertAlmostEqual(m_sell[0, 0], -100.0)            # sold at 100, mid 101: -100 bp
        dn = book(flat_book(14) + [(t, 99.9, 5.0, 100.1, 5.0) for t in range(14, 300)])
        m_sell = im._markouts(dn[0], dn[1], dn[3], -1, np.array([101.0]), np.array([13 * S], np.int64), hs, STALE)
        self.assertAlmostEqual(m_sell[0, 0], 1e4 / 101)        # sold at 101, mid 100: +99.01 bp

    def _exit(self, rows, tr, s, P, tf_s, L_s, H_s, passive, rule=0):
        bk = book(rows)
        return im._exits(*bk, *trades(tr), s, np.array([P]), np.array([1000.0 / P]),
                         np.array([int(tf_s * S)], np.int64), int(L_s * S), int(H_s * S), passive, rule, STALE)

    def test_taker_exit_long_and_short(self):
        rows = flat_book(18) + [(t, 99.0, 5.0, 99.1, 5.0) for t in range(18, 300)]
        v, g, pas, busy = self._exit(rows, [], 1, 100.0, 13, 1, 5, False)
        self.assertTrue(v[0])
        self.assertAlmostEqual(g[0], -100.0)                    # long closed at the bid 99 of the state at tf+H+L
        self.assertEqual(busy[0], 19 * S)
        v, g, pas, busy = self._exit(rows, [], -1, 100.1, 13, 1, 5, False)
        self.assertAlmostEqual(g[0], -1e4 * (99.1 - 100.1) / 100.1)  # short bought back at the ask 99.1: a gain

    def test_passive_exit_fills_on_a_print_through_its_limit(self):
        rows = flat_book()
        v, g, pas, busy = self._exit(rows, [(14.5, 100.2, 1.0, 1), (16.0, 100.2, 1.0, 1)], 1, 100.0, 13, 1, 30, True)
        self.assertTrue(v[0] and pas[0])
        self.assertAlmostEqual(g[0], 10.0)                      # sold at the ask 100.1 of tf+L: +10 bp
        self.assertEqual(busy[0], 16 * S)                       # 14.5 s is before tf + 2L = 15 s

    def test_passive_exit_falls_back_to_taker(self):
        rows = flat_book()
        v, g, pas, busy = self._exit(rows, [], 1, 100.0, 13, 1, 30, True)
        self.assertTrue(v[0])
        self.assertFalse(pas[0])
        self.assertAlmostEqual(g[0], 0.0)                       # bid 100.0 at tf + H + L
        v, g, pas, busy = self._exit(rows, [(20.0, 100.2, 1.0, 1)], 1, 100.0, 13, 5, 5, True)
        self.assertFalse(pas[0])                                # 2L >= H: the passive step cannot happen

    def test_fees_at_cost_multiples(self):
        cfg = {"cost_multiples": [1, 2, 3], "nw_lags": 5, "markouts_s": [1, 5, 30, 120], "maker_fee_bp": 2.0}
        fl = {"gross": np.array([10.0, -100.0]), "fee": np.array([4.0, 7.0], np.float32),
              "day": np.array([0, 1]), "tf": np.array([1, 2]), "cap": np.array([True, False]),
              "mk": np.zeros((2, 4), np.float32)}
        st = im.cell_stats(fl, cfg)
        self.assertAlmostEqual(st["mean_gross_fee0"], -45.0)
        self.assertAlmostEqual(st["mean_net_1x"], (6.0 - 107.0) / 2)
        self.assertAlmostEqual(st["mean_net_2x"], (2.0 - 114.0) / 2)
        self.assertAlmostEqual(st["mean_net_3x"], (-2.0 - 121.0) / 2)
        self.assertAlmostEqual(st["passive_exit_share"], 0.5)
        self.assertAlmostEqual(st["cap_share"], 0.5)


class SequenceAndFeatures(unittest.TestCase):
    def test_busy_side_skips_decisions(self):
        dts = np.arange(0, 60, 10, dtype=np.int64) * S
        status = np.array([2, 2, 2, 2, 2, 2], np.int8)
        ce = np.array([42, 52, 62, 72, 82, 92], np.int64) * S
        tf = np.full(6, -1, np.int64)
        idx, cnt = im._sequence(dts, np.ones(6, np.bool_), status, ce, tf, np.zeros(6, np.bool_),
                                np.full(6, -1, np.int64))
        self.assertEqual(len(idx), 0)
        self.assertEqual(list(cnt), [6, 4, 2, 0, 2, 0, 0])      # 10/20/30/40 s busy until 42 s; 50 s posts again

    def test_flow_window_edges(self):
        cfg = {"flow_lag_s": 0.1, "flow_window_s": 5.0}
        bk = im._book(*[a for a in book(flat_book())])
        bk = {"ts": bk["ts"], "bid": bk["bid"], "bq": bk["bq"], "ask": bk["ask"], "aq": bk["aq"]}
        t = 100.0
        tr = trades([(t - 5.1, 100.0, 1.0, 1), (t - 5.0, 100.0, 2.0, 1), (t - 0.1, 100.0, 3.0, -1),
                     (t - 0.05, 100.0, 4.0, 1)])
        trd = {"ts": tr[0], "px": tr[1], "qty": tr[2], "sgn": tr[3]}
        ok, qi, F = im.features(bk, trd, np.array([int(t * S)], np.int64), cfg)
        self.assertTrue(ok[0])
        self.assertAlmostEqual(qi[0], 0.5)
        self.assertAlmostEqual(F[0], 200.0 - 300.0)             # (t-5.1, t-0.1]: the 2 and the -3 only

    def test_gates(self):
        ok = np.array([True, True, True])
        qi = np.array([0.8, 0.2, 0.5])
        F = np.array([1.0, -1.0, 1.0])
        self.assertEqual(im.gate_on("qi", 0.75, 1, ok, qi, F).tolist(), [True, False, False])
        self.assertEqual(im.gate_on("qi", 0.75, -1, ok, qi, F).tolist(), [False, True, False])
        self.assertEqual(im.gate_on("qi_flow", 0.6, 1, ok, qi, -F).tolist(), [False, False, False])
        self.assertEqual(im.gate_on("none", None, 1, ok, qi, F).tolist(), [True, True, True])

    def test_grid(self):
        cfg = {"latency_s": [0.25, 1.0, 2.0, 5.0], "decided_latency_s": 2.0,
               "gates": [["none", None], ["qi", 0.6], ["qi", 0.75], ["qi_flow", 0.6], ["qi_flow", 0.75]],
               "exits": ["passive_timeout", "taker"], "hold_s": [5, 30, 120],
               "fill_rules": ["strict_through", "queue_depletion"], "primary_fill_rule": "strict_through",
               "decision_every_s": 10}
        c = im.cells(cfg)
        self.assertEqual(len(c), 240)
        self.assertEqual(sum(x["decided"] for x in c), 30)
        d = im.decision_times("2023-07-13", cfg)
        self.assertEqual(len(d), 8620)
        self.assertEqual(d[-1] - d[0], (86_400 - 210) * S)


class Inference(unittest.TestCase):
    def test_cluster_t_known_answer(self):
        # m = 3; cluster residual sums -3 and 3; V = 2/1 * 18 / 16 = 2.25; t = 3 / 1.5 = 2
        self.assertAlmostEqual(im.cluster_t([1, 2, 3, 6], [0, 0, 1, 1]), 2.0)
        self.assertAlmostEqual(im.cluster_t_sums([2, 2], [3, 9]), 2.0)

    def test_newey_west_parity_with_lab(self):
        x = np.random.default_rng(5).standard_normal(300) + 0.2
        self.assertAlmostEqual(im.newey_west_t(x, 5), lab_stats.newey_west_t(x, 5)[2], places=12)

    def test_null_threshold_is_the_57th_of_60(self):
        cfg = {"null_replicas": 60}
        reps = list(np.arange(60.0)[::-1])
        self.assertEqual(im.null_signal(56.5, reps, cfg), (True, 56.0))
        self.assertFalse(im.null_signal(56.0, reps, cfg)[0])
        self.assertFalse(im.null_signal(100.0, [float("nan")] * 60, cfg)[0])  # empty replicas count against

    def test_selection_rule(self):
        cfg = {"gates_disc": [120, 3.5], "max_selected": 3}
        rows = [{"ci": 0, "decided": True, "fills": 200, "mean_net_1x": 1.0, "t_1x": 4.0},
                {"ci": 1, "decided": True, "fills": 119, "mean_net_1x": 1.0, "t_1x": 9.0},
                {"ci": 2, "decided": False, "fills": 900, "mean_net_1x": 1.0, "t_1x": 9.0},
                {"ci": 3, "decided": True, "fills": 900, "mean_net_1x": -1.0, "t_1x": 9.0},
                {"ci": 4, "decided": True, "fills": 900, "mean_net_1x": 0.5, "t_1x": 3.4},
                {"ci": 5, "decided": True, "fills": 900, "mean_net_1x": 0.5, "t_1x": 5.0}]
        chosen, n = im.select(rows, cfg)
        self.assertEqual(n, 2)
        self.assertEqual([r["ci"] for r in chosen], [5, 0])

    def test_pass_gate_uses_t_at_1x_and_mean_at_2x(self):
        cfg = {"decide_at_cost_multiple": 2}
        r = {"fills": 60, "t_1x": 2.0, "mean_net_2x": 0.1}
        self.assertTrue(im.passes(r, (60, 2.0), cfg))
        self.assertFalse(im.passes({**r, "mean_net_2x": -0.1}, (60, 2.0), cfg))
        self.assertFalse(im.passes({**r, "fills": 59}, (60, 2.0), cfg))


class Loaders(unittest.TestCase):
    def test_binance_zip_with_and_without_header(self):
        body = "1,100.0,5,100.1,6,1689206400000,1689206400001\n2,100.0,4,100.1,6,1689206400010,1689206400012\n"
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("h.zip", ",".join(im.BT_COLS) + "\n" + body), ("n.zip", body)):
                p = Path(d) / name
                with zipfile.ZipFile(p, "w") as z:
                    z.writestr("x.csv", text)
                bk = im.load_binance_book(p)
                self.assertEqual(bk["ts"].tolist(), [1689206400001000, 1689206400012000])   # event_time ms -> us
                self.assertEqual(bk["bq"].tolist(), [5.0, 4.0])
            t = Path(d) / "t.zip"
            with zipfile.ZipFile(t, "w") as z:
                z.writestr("t.csv", ",".join(im.AT_COLS) + "\n1,100.0,2,1,1,1689206400005,true\n"
                                                          "2,100.1,3,2,2,1689206400006,false\n")
            tr = im.load_binance_trades(t)
            self.assertEqual(tr["sgn"].tolist(), [-1, 1])        # buyer is maker -> seller aggressor
            self.assertEqual(tr["ts"].tolist(), [1689206400005000, 1689206400006000])

    def test_tardis_loaders(self):
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / "q.csv.gz"
            with gzip.open(q, "wt") as f:
                f.write("exchange,symbol,timestamp,local_timestamp,ask_amount,ask_price,bid_price,bid_amount\n"
                        "binance-futures,SOLUSDT,1751328000100000,1751328000101000,7,150.01,150.0,9\n")
            bk = im.load_tardis_quotes(q)
            self.assertEqual(bk["ts"].tolist(), [1751328000100000])
            self.assertEqual((bk["bid"][0], bk["bq"][0], bk["ask"][0], bk["aq"][0]), (150.0, 9.0, 150.01, 7.0))
            t = Path(d) / "t.csv.gz"
            with gzip.open(t, "wt") as f:
                f.write("exchange,symbol,timestamp,local_timestamp,id,side,price,amount\n"
                        "binance-futures,SOLUSDT,1751328000200000,1751328000201000,1,sell,150.0,2\n"
                        "binance-futures,SOLUSDT,1751328000300000,1751328000301000,2,buy,150.01,3\n")
            tr = im.load_tardis_trades(t)
            self.assertEqual(tr["sgn"].tolist(), [-1, 1])
            self.assertEqual(tr["qty"].tolist(), [2.0, 3.0])


class SimulateSmoke(unittest.TestCase):
    def test_simulate_runs_on_a_small_day(self):
        sys.modules.pop("c_run_maker_lat", None)
        import c_run_maker_lat as runner
        cfg = runner.CONFIG
        day = "2023-07-13"
        d0 = im.day_start_us(day) // S
        rng = np.random.default_rng(1)
        rows, px = [], 100.0
        for k in range(0, 900):
            px = round(px + 0.1 * rng.choice([-1, 0, 1]), 1)
            rows.append((d0 + k, px, 5.0 + k % 3, round(px + 0.1, 1), 5.0))
        trs = [(d0 + k + 0.5, round(rows[k][1] - 0.1 * (k % 2), 1), 3.0, -1 if k % 2 else 1) for k in range(899)]
        b = book(rows)
        bk = {"ts": b[0], "bid": b[1], "bq": b[2], "ask": b[3], "aq": b[4]}
        t = trades(trs)
        tr = {"ts": t[0], "px": t[1], "qty": t[2], "sgn": t[3]}
        cl = im.cells(cfg)
        pay = im.simulate(bk, tr, day, cfg, cl, {"cells": [3], "deltas_us": [60 * S, 90 * S]})
        self.assertEqual(pay["counts"].shape, (240, 2, 7))
        self.assertEqual(len(pay["gross"]), len(pay["cell"]))
        self.assertEqual(pay["mk"].shape, (len(pay["gross"]), 4))
        self.assertGreater(len(pay["gross"]), 0)
        self.assertEqual(pay["rep"].shape, (1, 3, 3))
        self.assertTrue(np.all(np.isfinite(pay["gross"])))
        # every fill's fee is 4 (passive exit) or 7 bp (taker exit) at 1x
        self.assertTrue(set(np.unique(pay["fee"]).tolist()) <= {4.0, 7.0})


if __name__ == "__main__":
    unittest.main()
