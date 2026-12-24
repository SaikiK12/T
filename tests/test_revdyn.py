"""Known-answer tests for lab/revdyn.py and scripts/rev3_fwd.py (R933): Fixed-Share rates and updates, strategy
momentum, style weights, switching costs, Newey-West t, the forward verdict and selection rule, the forward grid,
the clock and one-shot guards, the Binance parsers and a synthetic forward window through decide()."""
import io
import math
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from lab import revdyn as rd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rev3_fwd as fw  # noqa: E402


class FixedShareTest(unittest.TestCase):
    def test_theory_rates(self):
        eta, alpha = rd.fixed_share_params(12, 4)
        a = 4 / 51
        h = -a * math.log(a) - (1 - a) * math.log(1 - a)
        self.assertAlmostEqual(alpha, a)
        self.assertAlmostEqual(eta, math.sqrt(8 * (5 * math.log(12) + 51 * h) / 52), places=12)
        self.assertAlmostEqual(eta, 2.01706, places=4)
        self.assertAlmostEqual(rd.fixed_share_params(12, 13)[0], 3.13146, places=4)

    def test_one_update_by_hand(self):
        G = np.array([[0.10, -0.10], [0.0, 0.0]])
        W = rd.fs_weights(G, math.log(2), 0.1)
        np.testing.assert_allclose(W[0], [0.5, 0.5])
        # losses 0 and 1: v = [0.5, 0.25] -> [2/3, 1/3]; mixed: 0.9 x v + 0.05
        np.testing.assert_allclose(W[1], [0.65, 0.35])


class MomentumAndStyleTest(unittest.TestCase):
    def test_strategy_momentum_top3_ties_by_order(self):
        G = np.array([[0.01, 0.03, 0.00, 0.02], [0.01, -0.01, 0.00, 0.00], [0.0, 0.0, 0.0, 0.0]])
        W = rd.sm_weights(G, 2, k=3)
        self.assertTrue(np.isnan(W[:2]).all())
        # sums over weeks 0..1: [0.02, 0.02, 0.00, 0.02]: the first three by order
        np.testing.assert_allclose(W[2], [1 / 3, 1 / 3, 0.0, 1 / 3])

    def test_style_weights_recover_a_simplex_mix(self):
        rng = np.random.default_rng(3)
        F = rng.normal(0, 0.02, (20, 3))
        b = np.array([0.7, 0.3, 0.0])
        w = rd.style_weights(F @ b, F)
        np.testing.assert_allclose(w, b, atol=1e-4)
        self.assertAlmostEqual(w.sum(), 1.0)

    def test_tid_falls_back_to_cash_without_cohort_weeks(self):
        F = np.zeros((6, len(rd.EXPERTS)))
        W = rd.tid_weights({4: np.array([np.nan, np.nan, 0.01, np.nan])}, F, 4)
        self.assertEqual(W[4, rd.CASH], 1.0)
        self.assertTrue(np.isnan(W[5]).all())

    def test_cohort_returns(self):
        ret = np.array([[0.5, 2.0, np.nan], [0.1, -0.3, 0.2]])
        r = rd.cohort_returns({1: np.array([0, 1])}, ret, [2], L_max=3)[2]
        # weeks -1 (off grid), 0, 1: cohort at week 1; week 1 clips 2.0 to 1.0: (1.0 - 0.3) / 2
        self.assertTrue(np.isnan(r[0]))
        np.testing.assert_allclose(r[1:], [0.3, 0.35])


class CostsAndStatsTest(unittest.TestCase):
    def test_switching_cost(self):
        n = len(rd.EXPERTS)
        W = np.zeros((4, n))
        W[0, rd.CASH] = 1.0
        W[1, 0] = 1.0                       # cash -> expert 0: one side
        W[2, 1] = 1.0                       # expert 0 -> expert 1: two sides
        W[3] = np.nan                       # undefined -> cash: one side
        G = np.zeros((4, n))
        G[:, 0] = 0.01
        r, sw = rd.meta_returns(W, G, 2)
        np.testing.assert_allclose(sw, [0.0, 9e-4, 1.8e-3, 9e-4])
        np.testing.assert_allclose(r, [0.0, 0.01 - 9e-4, -1.8e-3, -9e-4])

    def test_nw_t_by_hand(self):
        m, t = rd.nw_t([1.0, 2.0, 3.0, 4.0], lag=1)
        self.assertEqual(m, 2.5)
        self.assertAlmostEqual(t, 2.5 / 0.625, places=12)

    def test_verdict_and_selection(self):
        rng = np.random.default_rng(5)
        cash = np.full(39, 1.13e-4 * 7)
        best = rng.normal(0, 0.02, 39)
        self.assertEqual(rd.tfwd_verdict(best + 0.02 + rng.normal(0, 0.002, 39), best, cash)[0], "PASS")
        self.assertEqual(rd.tfwd_verdict(best + 0.0005, best, cash)[0], "NULL")         # zero-variance diff: t 0
        self.assertEqual(rd.tfwd_verdict(best - 0.02 + rng.normal(0, 0.002, 39), best, cash)[0], "REVERSAL")
        self.assertEqual(rd.select_variant({"FS_Q": 1.0, "SM13": 1.0, "TID26": 0.5}), "SM13")
        self.assertEqual(rd.select_variant({"FS_Q": 1.0 + 1e-6, "SM13": 1.0}), "FS_Q")
        self.assertAlmostEqual(rd.after_tax_year(0.001), 0.052 * 0.686)
        self.assertAlmostEqual(rd.after_tax_year(-0.001), -0.052)


class ForwardGuardTest(unittest.TestCase):
    def test_forward_grid(self):
        w = rd.forward_weeks()
        self.assertEqual(len(w), 39)
        self.assertEqual(w[0], (1790812800, 1790812800 + 7 * 86400))      # 2026-10-01T00:00Z
        self.assertEqual(w[-1], (1813795200, 1814313600))                  # 2027-06-24 .. 2027-06-30, 6 days
        self.assertEqual(rd.READ_FROM_S, 1814313600 + 3600)               # 2027-06-30T01:00Z

    def test_clock_and_one_shot(self):
        with self.assertRaises(rd.TooEarly):
            rd.refuse_before(rd.READ_FROM_S - 1)
        rd.refuse_before(rd.READ_FROM_S)
        with tempfile.TemporaryDirectory() as d:
            m = os.path.join(d, "results", ".fwd_read_started")
            rd.claim_once(m)
            with self.assertRaises(rd.AlreadyRead):
                rd.claim_once(m)

    def test_scripts_refuse_before_the_date_and_write_nothing(self):
        existed = fw.FWD.exists(), fw.MARKER.exists()
        for cmd in ("fetch", "read"):
            self.assertEqual(fw.main([cmd], now_s=rd.READ_FROM_S - 60), 1)
        self.assertEqual((fw.FWD.exists(), fw.MARKER.exists()), existed)

    def test_read_refuses_a_second_run(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / ".fwd_read_started"
            m.write_text("")
            with self.assertRaises(rd.AlreadyRead):
                fw.read(now_s=rd.READ_FROM_S + 1, marker=m)

    def test_check_pins(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.txt").write_bytes(b"abc")
            sha = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
            (Path(d) / "P.md").write_text(f"| a.txt (note) | {sha} |\n| b.txt | {'0' * 64} |\n")
            self.assertEqual(fw.check_pins(Path(d) / "P.md", d), ["b.txt"])


def _zip(text):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", text)
    return b.getvalue()


class ParserTest(unittest.TestCase):
    def test_klines_ms_and_us(self):
        row = "{t},1,3,0.5,2,10,{c},100,5,4,40\n"
        a = fw.parse_klines(fw._csv_of_zip(_zip(row.format(t=1790812800000, c=1790816399999))))
        self.assertEqual((int(a.t[0]), a.close[0], a.high[0], a.low[0], a.qv[0], a.tbq[0]),
                         (1790812800, 2.0, 3.0, 0.5, 100.0, 40.0))
        hdr = ("open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,"
               "taker_buy_quote_volume,ignore\n")
        b = fw.parse_klines(hdr + row.format(t=1790812800000000, c=1790816399999999).rstrip("\n") + ",0\n")
        self.assertEqual(int(b.t[0]), 1790812800)

    def test_funding_to_hours(self):
        f = fw.parse_funding("calc_time,funding_interval_hours,last_funding_rate\n1790841600005,8,0.00008\n")
        self.assertEqual((int(f.settle[0]), int(f.interval[0]), f.rate[0]), (1790841600, 8, 8e-5))
        opens = np.arange(1790812800, 1790812800 + 10 * 3600, 3600)
        rate, settle = fw.hourly_funding(f, opens)
        np.testing.assert_allclose(rate[:8], 1e-5)         # 2026-10-01 00:00..07:00, settled at 08:00
        self.assertTrue(np.isnan(rate[8:]).all())
        self.assertEqual(settle[0], 1790841600.0)
        self.assertEqual(settle[9], np.inf)

    def test_weekly_sums(self):
        opens = np.arange(0, 10) * 3600
        self.assertEqual(list(fw.weekly_sums(np.ones(10), opens, [(0, 3 * 3600), (3 * 3600, 99999)])), [3.0, 7.0])


FRAME_FIELDS = ("realizedPnl", "realizedFees", "realizedSwapFees", "realizedPriceImpact", "realizedSwapImpact",
                "positiveFundingFeesUsd", "startUnrealizedPnl", "startUnrealizedFees", "volume", "closedCount", "wins",
                "losses", "maxCapital", "netCapital", "sumMaxSize")


def frow(account, frm, **kw):
    r = {"account": account, "from": frm}
    r.update({k: 0.0 for k in FRAME_FIELDS})
    r.update(kw)
    return r


class ForwardCohortTest(unittest.TestCase):
    def test_forward_panel_ranking_and_cohort(self):
        D = 86400
        weeks = [(0, 7 * D), (7 * D, 14 * D)]
        fr = pd.DataFrame([frow("A", 0, realizedPnl=100.0, volume=20000.0, maxCapital=1000.0),
                           frow("A", 7 * D, realizedPnl=50.0, volume=1.0, maxCapital=500.0),
                           frow("B", 0, realizedPnl=900.0, volume=5000.0, maxCapital=1000.0),
                           frow("A", 14 * D, startUnrealizedPnl=10.0)])       # end-state window: start fields only
        held = pd.DataFrame({"account": ["C"], "week": [3], "mtm_pnl": [1.0], "volume": [1.0], "max_capital": [1.0],
                             "active": [True], "ret_on_max_capital": [0.5]})
        mem = pd.DataFrame({"account": ["C"], "week": [3]})
        members, ret, accounts = fw.cohort_inputs_from(held, mem, fr, 13, weeks)
        a = list(accounts).index("A")
        # mtm week 13 = 100 + U(start of week 14) 0 - 0; week 14 = 50 + 10 (end state) - 0
        self.assertAlmostEqual(ret[a, 13], 0.1)
        self.assertAlmostEqual(ret[a, 14], 60 / 500)
        # B has 5,000 USD of volume: outside the 10,000 USD universe, so A alone is the week-13 top 1%
        self.assertEqual([accounts[i] for i in members[13]], ["A"])
        self.assertEqual([accounts[i] for i in members[3]], ["C"])
        coh = rd.cohort_returns(members, ret, [14], L_max=2)[14]
        self.assertTrue(np.isnan(coh[0]))                  # week 12: A has no row
        self.assertAlmostEqual(coh[1], 0.1)

    @unittest.skipUnless((fw.HELD / "experts" / "weekly_expert_returns.parquet").exists(), "held data absent")
    def test_forward_builder_reproduces_the_held_expert_file(self):
        import pyarrow.parquet as pq
        from lab import rev3data as r3
        st = pq.read_table(fw.HELD / "market" / "state_hourly.parquet",
                           filters=[("bar_open", "<", rd.CUT_S)]).to_pandas()
        g = r3.week_grid()
        net, _ = fw.expert_weeks(st, list(zip(g["from"].astype(int), g["to"].astype(int))))
        ex = pq.read_table(fw.HELD / "experts" / "weekly_expert_returns.parquet",
                           filters=[("cost_mult", "=", 2)]).to_pandas()
        ref = ex.pivot(index="week", columns="expert", values="net").reindex(columns=list(rd.EXPERTS)).values
        self.assertLess(float(np.nanmax(np.abs(ref - net[2]))), 1e-12)


class SyntheticWindowTest(unittest.TestCase):
    def test_decide_on_a_synthetic_window(self):
        rng = np.random.default_rng(11)
        n_gate, n_fwd, n = 60, 39, len(rd.EXPERTS)
        G = rng.normal(0, 0.02, (n_gate + n_fwd, n))
        G[:, rd.CASH] = 1.13e-4 * 7
        G[:, 0] += 0.02                                    # TSMOM_1d: the best static expert by construction
        F = G.copy()
        coh = {t: rng.normal(0, 0.02, 26) for t in range(1, n_gate + n_fwd)}
        res = rd.decide(G, F, coh, n_gate, n_fwd)
        gate = list(range(rd.SCORE_FROM, n_gate))
        runs = rd.run_variants(G, F, coh, 2)
        scores = {v: rd.sharpe(runs[v][1][gate]) for v in rd.VARIANTS}
        self.assertEqual(res["selected"], max(rd.VARIANTS, key=lambda v: (scores[v], -rd.VARIANTS.index(v))))
        self.assertEqual(res["best_static"], "TSMOM_1d")
        meta = runs[res["selected"]][1][n_gate:]
        v, cells = rd.tfwd_verdict(meta, G[n_gate:, 0], G[n_gate:, rd.CASH])
        self.assertEqual((res["verdict"], res["vs_best_static"]), (v, cells["vs_best_static"]))
        self.assertEqual(len(res["meta_forward_2x"]), 39)


if __name__ == "__main__":
    unittest.main()
