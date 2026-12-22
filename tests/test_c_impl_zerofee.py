"""R702 implementation on hand-built tapes (integer nanoseconds of receive time): fills only on trades strictly through
the limit and only while the order is live (post latency, Lighter's 0.25 + 0.3 s cancel exposure), post-only
rejection, the busy rule, the unhedged markout and the Binance hedge with basis_ref for both sides (with a control
that fails under a flipped sign), the 0.5 bp friction term at 1x/2x/3x, the CR1 hour-clustered t, the coverage
exclusion, the Lighter book rebuild (deletes, nonce break, crossed) and the frozen selection and verdict words."""
import gzip
import importlib.util
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("c_impl_zerofee_t", ROOT / "scripts" / "c_impl_zerofee.py")
iz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(iz)

import c_run_zerofee as runner  # noqa: E402

NS = 1_000_000_000
T0 = 1_797_890_400 * NS          # 2026-12-21T22:00:00Z, a multiple of 10 s
CFG = runner.CONFIG


def book(rows):
    """rows: (t_s, bid, ask[, flag]) -> a book dict with unit sizes."""
    r = np.array([T0 + int(round(x[0] * NS)) for x in rows], np.int64)
    bid = np.array([x[1] for x in rows], float)
    ask = np.array([x[2] for x in rows], float)
    flag = np.array([x[3] if len(x) > 3 else 0 for x in rows], np.int8)
    return {"r": r, "bid": bid, "ask": ask, "bsz": np.ones(len(rows)), "asz": np.ones(len(rows)), "flag": flag}


def trades(rows):
    return {"r": np.array([T0 + int(round(t * NS)) for t, _ in rows], np.int64), "px": np.array([p for _, p in rows])}


def at(t_s):
    return T0 + int(round(t_s * NS))


class FillRule(unittest.TestCase):
    def setUp(self):
        # bid 100 / ask 100.1 from t=0 to t=200 s, refreshed every second
        self.bk = book([(t, 100.0, 100.1) for t in range(0, 200)])
        self.dts = np.array([at(60)], np.int64)

    def one(self, tr, side=1, venue="mexc", bk=None):
        e = iz.entries(bk or self.bk, trades(tr), self.dts, side, CFG, venue)
        return {k: v[0] for k, v in e.items()}

    def test_trade_at_limit_does_not_fill_trade_through_does(self):
        e = self.one([(61.0, 100.0), (62.5, 99.9)])
        self.assertEqual(e["status"], 2)
        self.assertEqual(e["P"], 100.0)
        self.assertEqual(e["tf"], at(62.5))      # the print at exactly P is not through; the one below is

    def test_sell_side_through_is_above(self):
        e = self.one([(61.0, 100.0), (61.5, 100.1), (63.0, 100.2)], side=-1)
        self.assertEqual(e["P"], 100.1)
        self.assertEqual(e["tf"], at(63.0))

    def test_no_fill_before_live_start(self):
        e = self.one([(60.1, 99.0)])             # live from 60.25 s
        self.assertEqual(e["tf"], -1)
        e = self.one([(60.25, 99.0)])
        self.assertEqual(e["tf"], at(60.25))

    def test_no_fill_after_rest_and_cancel(self):
        # never moves away: cancel at 60.25 + 30 s, effective + 0.25 s (MEXC delay 0) = 90.5 s
        e = self.one([(90.6, 99.0)])
        self.assertEqual(e["tf"], -1)
        self.assertEqual(e["ce"], at(90.5))
        e = self.one([(90.4, 99.0)])
        self.assertEqual(e["tf"], at(90.4))

    def test_lighter_cancel_delay_keeps_order_exposed(self):
        # the bid moves to 100.05 at t = 70 s (touch moved away): Lighter cancel effective 70 + 0.25 + 0.3 = 70.55
        rows = [(t, 100.0, 100.1) for t in range(0, 70)] + [(t, 100.05, 100.1) for t in range(70, 200)]
        bk = book(rows)
        e = self.one([(70.5, 99.9)], venue="lighter", bk=bk)
        self.assertEqual(e["ce"], at(70.55))
        self.assertEqual(e["tf"], at(70.5))
        e = self.one([(70.6, 99.9)], venue="lighter", bk=bk)
        self.assertEqual(e["tf"], -1)
        e = self.one([(70.5, 99.9)], venue="mexc", bk=bk)   # MEXC: effective at 70.25, so 70.5 is too late
        self.assertEqual(e["ce"], at(70.25))
        self.assertEqual(e["tf"], -1)

    def test_post_only_rejection(self):
        # the ask drops to 100.0 by the live start: a buy at 100.0 would cross
        rows = [(t, 100.0, 100.1) for t in range(0, 61)] + [(60.2, 99.9, 100.0)] + \
               [(t, 99.9, 100.0) for t in range(61, 200)]
        e = self.one([(61.0, 99.0)], bk=book(rows))
        self.assertEqual(e["status"], 1)
        self.assertEqual(e["tf"], -1)

    def test_stale_or_crossed_book_is_no_decision(self):
        bk = book([(0, 100.0, 100.1), (49, 100.0, 100.1)])      # 11 s old at tau = 60
        self.assertEqual(self.one([(61, 99.0)], bk=bk)["status"], 0)
        bk = book([(t, 100.0, 100.1, 1 if t == 60 else 0) for t in range(0, 200)])   # crossed at the last state
        self.assertEqual(self.one([(61, 99.0)], bk=bk)["status"], 0)


class BusyRule(unittest.TestCase):
    def test_position_blocks_until_tf_plus_h(self):
        dts = np.array([at(x) for x in (60, 70, 80, 90, 100)], np.int64)
        status = np.array([2, 2, 2, 2, 2], np.int8)
        ce = np.array([at(90.5), at(100.5), at(110.5), at(120.5), at(130.5)], np.int64)
        tf = np.array([at(61), -1, -1, at(95), -1], np.int64)
        acted = iz.busy_pass(dts, status, ce, tf, 30 * NS)     # filled at 61 -> busy to 91
        self.assertEqual(list(acted), [0, 4])                   # 70, 80, 90 skipped; 100 acts (91 <= 100)
        acted = iz.busy_pass(dts, status, ce, tf, 5 * NS)      # busy to 66 -> 70 acts, unfilled to 100.5
        self.assertEqual(list(acted), [0, 1])


class Outcomes(unittest.TestCase):
    def test_unhedged_markout_signs(self):
        self.assertAlmostEqual(iz.unhedged_gross(1, 100.0, 100.01), 1.0)
        self.assertAlmostEqual(iz.unhedged_gross(-1, 100.0, 100.01), -1.0)

    def test_hedge_and_basis_signs(self):
        # venue buy at 100, Binance bid at t_f + L 100.02, venue trades 0.01 below Binance (basis -0.01):
        # edge = 1e4 * ((100.02 - 0.01) - 100) / 100 = +1 bp
        self.assertAlmostEqual(iz.hedged_gross(1, 100.0, 100.02, -0.01), 1.0)
        # venue sell at 100, Binance ask 99.97, basis +0.01: edge = -1e4 * (99.98 - 100) / 100 = +2 bp
        self.assertAlmostEqual(iz.hedged_gross(-1, 100.0, 99.97, 0.01), 2.0)

    def test_sign_flip_control(self):
        """Fails if the hedge or basis sign is flipped: a buy whose Binance exit is above its basis-adjusted cost
        must earn, a sell must lose there."""
        g_buy = iz.hedged_gross(1, 100.0, 100.05, 0.0)
        g_sell = iz.hedged_gross(-1, 100.0, 100.05, 0.0)
        self.assertGreater(g_buy, 0)
        self.assertLess(g_sell, 0)
        self.assertAlmostEqual(g_buy, 5.0)
        # basis enters with a plus sign: a venue premium of +0.05 over Binance makes the same Binance bid worth more
        self.assertAlmostEqual(iz.hedged_gross(1, 100.0, 100.0, 0.05), 5.0)
        self.assertAlmostEqual(iz.hedged_gross(1, 100.0, 100.0, -0.05), -5.0)

    def test_hedge_price_side_and_basis_ref(self):
        bb = book([(t, 99.98, 100.02) for t in range(0, 200)])              # Binance mid 100.00
        vb = book([(t, 100.04, 100.06) for t in range(0, 200)])             # venue mid 100.05
        tf = np.array([at(100.5)], np.int64)
        self.assertAlmostEqual(iz.basis_ref(vb, bb, tf, 1.0)[0], 0.05)
        self.assertAlmostEqual(iz.hedge_price(bb, tf + NS, np.array([1]), 1.0)[0], 99.98)    # buy hedged at bid
        self.assertAlmostEqual(iz.hedge_price(bb, tf + NS, np.array([-1]), 1.0)[0], 100.02)  # sell hedged at ask
        # unit scale: a Binance 1000x quote is divided by 1000
        self.assertAlmostEqual(iz.hedge_price(bb, tf + NS, np.array([1]), 1000.0)[0], 0.09998)
        # under 30 grid points with both mids defined: undefined
        bb_late = book([(t, 99.98, 100.02) for t in range(75, 200)])        # Binance only from t_f - 25.5 s
        self.assertTrue(math.isnan(iz.basis_ref(vb, bb_late, tf, 1.0)[0]))
        bb_mid = book([(t, 99.98, 100.02) for t in range(60, 200)])         # from t_f - 40.5 s: 40 points
        self.assertAlmostEqual(iz.basis_ref(vb, bb_mid, tf, 1.0)[0], 0.05)

    def test_friction_term_and_fees(self):
        # MEXC hedged: fee 6 + 5 = 11; gross 3 -> 1x -8, 2x 3 - 22 - 0.5 = -19.5, 3x 3 - 33 - 1.0 = -31
        f = iz.cell_fee("mexc", "hedged", CFG)
        self.assertEqual(f, 11.0)
        self.assertAlmostEqual(iz.net_bp(3.0, f, 1, 0.5), -8.0)
        self.assertAlmostEqual(iz.net_bp(3.0, f, 2, 0.5), -19.5)
        self.assertAlmostEqual(iz.net_bp(3.0, f, 3, 0.5), -31.0)
        # Lighter unhedged: fee 0, so only the friction term grows with k
        f = iz.cell_fee("lighter", "unhedged", CFG)
        self.assertEqual(f, 0.0)
        self.assertEqual([iz.net_bp(1.0, f, k, 0.5) for k in (1, 2, 3)], [1.0, 0.5, 0.0])
        # MEXC fee-0 diagnostic keeps the Binance taker fee in a hedged cell
        self.assertEqual(iz.cell_fee("mexc", "hedged", CFG, 0.0), 5.0)
        self.assertEqual(iz.cell_fee("lighter", "hedged", CFG), 5.0)


class ClusterT(unittest.TestCase):
    def test_cr1_hand_case(self):
        # x = [1, 2, 3, 6] in hours [0, 0, 1, 1]: m = 3; cluster residual sums -3, +3; V = 2/1 * 18 / 16 = 2.25
        self.assertAlmostEqual(iz.cluster_t([1, 2, 3, 6], [0, 0, 1, 1]), 3 / 1.5)

    def test_cr1_single_cluster_undefined(self):
        self.assertTrue(math.isnan(iz.cluster_t([1, 2, 3], [5, 5, 5])))

    def test_hours_from_tf(self):
        self.assertEqual(list(iz.hours(np.array([T0, T0 + 3599 * NS, T0 + 3600 * NS]))), [499414, 499414, 499415])


class Simulation(unittest.TestCase):
    """End to end on one MEXC symbol: one decision fills, the hedged and unhedged cells score it by hand."""

    def test_simulate_hand_case(self):
        cfg = dict(CFG, maker_venues={"mexc": CFG["maker_venues"]["mexc"]})
        vb = book([(t, 100.0, 100.1) for t in range(0, 60)] + [(60.0, 100.0, 100.1)] +
                  [(t, 100.0, 100.1) for t in range(61, 400)])
        bb = book([(t, 99.95, 100.0) for t in range(0, 400)])               # Binance mid 99.975
        data = {"binance": {"SOLUSDT": {"book": bb}},
                "mexc": {"SOL_USDT": {"book": vb, "trades": trades([(62.0, 99.9)])}}}
        ivs = {"mexc": [(at(0), at(300))]}
        fills, counts, nodec, decay, cap = iz.simulate(data, ivs, cfg, "discovery", {"SOL_USDT": 0.1})
        h = fills["mexc_hedged_L1"]
        self.assertEqual(len(h["gross"]), 1)                 # the buy filled at 62 s; sells never filled
        # basis = 100.05 - 99.975 = 0.075; hedge sells at the Binance bid 99.95: 1e4 * (99.95 + 0.075 - 100) / 100
        self.assertAlmostEqual(h["gross"][0], 2.5)
        self.assertAlmostEqual(h["inst"][0] + h["drift"][0] + h["half_spread"][0], 2.5)
        u = fills["mexc_unhedged_H30"]
        self.assertAlmostEqual(u["gross"][0], 1e4 * (100.05 - 100.0) / 100.0)   # mid 100.05 at t_f + 30
        self.assertAlmostEqual(u["gross_taker"][0], 0.0)                          # sells at the bid 100.0
        self.assertEqual(counts["mexc_hedged_L1"]["filled"], 1)

    def test_venues_do_not_mix(self):
        """A fill on MEXC scores only MEXC cells (the plumbing run found Lighter cells counting MEXC fills)."""
        vb = book([(t, 100.0, 100.1) for t in range(0, 400)])
        bb = book([(t, 99.95, 100.0) for t in range(0, 400)])
        data = {"binance": {"SOLUSDT": {"book": bb}},
                "mexc": {"SOL_USDT": {"book": vb, "trades": trades([(62.0, 99.9)])}},
                "lighter": {"SOL": {"book": vb, "trades": trades([])}}}
        ivs = {"mexc": [(at(0), at(300))], "lighter": [(at(0), at(300))]}
        fills, counts, *_ = iz.simulate(data, ivs, CFG, "discovery", {})
        self.assertEqual(len(fills["mexc_hedged_L1"]["gross"]), 1)
        self.assertEqual(len(fills["lighter_hedged_L1"]["gross"]), 0)
        self.assertEqual(counts["lighter_hedged_L1"]["filled"], 0)

    def test_coverage_excludes_window_past_interval(self):
        cfg = dict(CFG, maker_venues={"mexc": CFG["maker_venues"]["mexc"]})
        vb = book([(t, 100.0, 100.1) for t in range(0, 400)])
        bb = book([(t, 99.95, 100.0) for t in range(0, 400)])
        data = {"binance": {"SOLUSDT": {"book": bb}},
                "mexc": {"SOL_USDT": {"book": vb, "trades": trades([(62.0, 99.9)])}}}
        ivs = {"mexc": [(at(0), at(100))]}                    # interval ends at 100 s
        fills, counts, *_ = iz.simulate(data, ivs, cfg, "discovery", {})
        self.assertEqual(len(fills["mexc_hedged_L5"]["gross"]), 1)       # 62 + 5 + 1 <= 100
        self.assertEqual(len(fills["mexc_unhedged_H120"]["gross"]), 0)   # 62 + 120 + 1 > 100: excluded
        self.assertEqual(counts["mexc_unhedged_H120"]["excl_coverage"], 1)


class LighterRebuild(unittest.TestCase):
    def test_snapshot_updates_delete_and_nonce_break(self):
        b = iz.LighterBook({"bids": [{"price": "10.0", "size": "1"}, {"price": "9.9", "size": "2"}],
                            "asks": [{"price": "10.1", "size": "1"}], "nonce": 5})
        self.assertEqual((b.bb, b.ba, b.flag()), (10.0, 10.1, iz.FLAG_OK))
        self.assertTrue(b.update({"begin_nonce": 5, "nonce": 7, "bids": [{"price": "10.0", "size": "0"}], "asks": []}))
        self.assertEqual(b.bb, 9.9)                          # best bid deleted -> next level
        self.assertTrue(b.update({"begin_nonce": 7, "nonce": 8, "bids": [{"price": "10.2", "size": "1"}], "asks": []}))
        self.assertEqual(b.flag(), iz.FLAG_CROSSED)          # bid 10.2 >= ask 10.1
        self.assertFalse(b.update({"begin_nonce": 9, "nonce": 10, "bids": [], "asks": []}))
        self.assertEqual(b.flag(), iz.FLAG_DESYNC)           # chain broken: undefined until the next snapshot

    def test_parse_lighter_file(self):
        msgs = [
            {"type": "connected"},
            {"channel": "ticker:2", "type": "subscribed/ticker", "nonce": 1,
             "ticker": {"s": "SOL", "a": {"price": "10.1"}, "b": {"price": "10.0"}}},
            {"channel": "order_book:2", "type": "subscribed/order_book",
             "order_book": {"bids": [{"price": "10.0", "size": "1"}], "asks": [{"price": "10.1", "size": "1"}],
                            "nonce": 5}},
            {"channel": "trade:2", "type": "subscribed/trade", "trades": [{"trade_id": 1, "price": "9.0"}]},
            {"channel": "order_book:2", "type": "update/order_book",
             "order_book": {"bids": [{"price": "10.05", "size": "2"}], "asks": [], "nonce": 6, "begin_nonce": 5}},
            {"channel": "trade:2", "type": "update/trade", "trades": [{"trade_id": 2, "price": "10.1"}],
             "liquidation_trades": [{"trade_id": 2, "price": "10.1"}]},
        ]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "20-1.jsonl.gz"
            with gzip.open(p, "wt") as f:
                for i, m in enumerate(msgs):
                    f.write(json.dumps({"r": T0 + i * NS, "e": None, "m": m}) + "\n")
                f.write('{"r": 1, "e": nu')                   # a cut last line is skipped
            out, q = iz.parse_lighter([str(p)])
        self.assertEqual(list(out["SOL"]["book"]["bid"]), [10.0, 10.05])
        self.assertEqual(list(out["SOL"]["trades"]["px"]), [10.1])   # subscribe history dropped, duplicate removed
        self.assertEqual((q["nonce_breaks"], q["dup_trades"], q["snapshots"]), (0, 1, 1))


class SelectionVerdict(unittest.TestCase):
    def rows(self):
        return [{"name": "a", "venue": "lighter", "fills": 50, "mean_net_1x": 0.5, "t_1x": 1.0, "mean_net_2x": 0.1},
                {"name": "b", "venue": "mexc", "fills": 39, "mean_net_1x": 2.0, "t_1x": 5.0, "mean_net_2x": 1.0},
                {"name": "c", "venue": "mexc", "fills": 80, "mean_net_1x": -0.1, "t_1x": -1.0, "mean_net_2x": -1},
                {"name": "d", "venue": "lighter", "fills": 40, "mean_net_1x": 0.2, "t_1x": 3.0, "mean_net_2x": 0.0},
                {"name": "e", "venue": "mexc", "fills": 45, "mean_net_1x": 0.1, "t_1x": 2.0, "mean_net_2x": -0.4},
                {"name": "f", "venue": "lighter", "fills": 41, "mean_net_1x": 0.3, "t_1x": 0.5, "mean_net_2x": -0.2}]

    def test_select_top3_by_t(self):
        chosen, n = iz.select(self.rows(), CFG)
        self.assertEqual(n, 4)                               # b (39 fills) and c (net < 0) are not eligible
        self.assertEqual([r["name"] for r in chosen], ["d", "e", "a"])

    def test_verdict_words(self):
        sel = [{"name": "d"}, {"name": "e"}]
        hold = [{"name": "d", "venue": "lighter", "fills": 40, "t_1x": 2.0, "mean_net_2x": 0.01},
                {"name": "e", "venue": "mexc", "fills": 60, "t_1x": -1.0, "mean_net_2x": -5,
                 "mean_fee0_1x": 1.0, "t_fee0_1x": 2.5}]
        self.assertEqual(iz.verdict_of(sel, hold, 4.05, True, CFG), "PASS")
        hold[0]["mean_net_2x"] = 0.0                         # 2x must be > 0
        self.assertEqual(iz.verdict_of(sel, hold, 4.05, True, CFG), "BELOW_MAKER_COST")
        hold[1]["t_fee0_1x"] = 1.9
        self.assertEqual(iz.verdict_of(sel, hold, 4.05, True, CFG), "NULL")
        self.assertEqual(iz.verdict_of(sel, hold, 3.9, True, CFG), "INSUFFICIENT")
        self.assertEqual(iz.verdict_of([], [], 4.05, False, CFG), "INSUFFICIENT")
        self.assertEqual(iz.verdict_of([], [], 4.05, True, CFG), "NULL")


class Names(unittest.TestCase):
    def test_units(self):
        vs = iz.venue_symbols(["1000PEPEUSDT", "SOLUSDT"])
        self.assertEqual(vs["mexc"]["PEPE_USDT"], ("1000PEPEUSDT", 1000.0))
        self.assertEqual(vs["lighter"]["1000PEPE"], ("1000PEPEUSDT", 1.0))
        self.assertEqual(vs["mexc"]["SOL_USDT"], ("SOLUSDT", 1.0))

    def test_cells_are_the_12_trials(self):
        self.assertEqual(len(iz.cells(CFG)), runner.TRIALS)
        self.assertEqual(runner.TRIALS, 12)


if __name__ == "__main__":
    unittest.main()
