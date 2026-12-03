import unittest

import numpy as np
import pandas as pd

from scripts import run_carry_reselect as R


def frame(cols, start="2022-01-01", end="2026-10-01"):
    idx = pd.date_range(start, end, freq="D").strftime("%Y-%m-%d")
    return pd.DataFrame({c: f(len(idx)) for c, f in cols.items()}, index=idx)


def books(seed, n=12, mu=2e-4):
    rng = np.random.default_rng(seed)
    return frame({f"b{i:02d}": (lambda k, i=i: rng.normal(mu * (1 + i / n), 1e-3, k)) for i in range(n)})


class TestReselect(unittest.TestCase):
    def test_trailing_t_needs_history_and_variance(self):
        self.assertTrue(np.isnan(R.trailing_t(np.ones(500))))
        self.assertTrue(np.isnan(R.trailing_t(np.random.default_rng(0).normal(size=100))))
        x = np.random.default_rng(1).normal(0.1, 1.0, 400)
        self.assertAlmostEqual(R.trailing_t(x, kind="iid"), x.mean() / (x.std(ddof=1) / 20.0), places=10)
        self.assertAlmostEqual(R.trailing_t(x), R.nw(x)[2], places=10)

    def test_no_look_ahead_at_any_decision(self):
        net = books(2)
        base_recs, base_s = R.walk_forward(net)
        for k, D in enumerate(R.DATES):
            shifted = net.copy()
            shifted.loc[shifted.index > D, "b00"] += 0.05     # a huge gain for one book after D only
            recs, s = R.walk_forward(shifted)
            for j in range(k + 1):                           # every decision up to D is unchanged
                self.assertEqual(recs[j]["pick1"], base_recs[j]["pick1"])
                self.assertEqual(recs[j]["top10"], base_recs[j]["top10"])
                self.assertEqual(recs[j]["eligible"], base_recs[j]["eligible"])
                self.assertAlmostEqual(recs[j]["eb_pred_ann_pick1_pct"], base_recs[j]["eb_pred_ann_pick1_pct"])
            # the hold series before D are unchanged (ew included)
            k_before = np.asarray(s["date"]) <= D
            for c in ("pick1", "top10", "ew"):
                np.testing.assert_allclose(s[c][k_before], base_s[c][k_before])

    def test_eligibility_requires_min_history(self):
        rng = np.random.default_rng(3)
        net = frame({"old": lambda n: rng.normal(1e-4, 1e-3, n), "new": lambda n: rng.normal(9e-4, 1e-3, n)})
        net.loc[net.index <= "2022-11-01", "new"] = np.nan   # 61 days of history at 2023-01-01
        recs, _ = R.walk_forward(net)
        self.assertEqual(recs[0]["eligible"], 1)
        self.assertEqual(recs[0]["pick1"], "old")
        self.assertEqual(recs[1]["eligible"], 2)
        self.assertEqual(recs[1]["pick1"], "new")

    def test_check_window(self):
        net = books(4, n=3)
        net.loc[net.index <= "2022-03-01", "b01"] = np.nan   # before its window: allowed
        R.check_window(net)
        net.loc["2024-05-05", "b02"] = np.nan                # inside its window: refused
        with self.assertRaises(ValueError):
            R.check_window(net)

    def test_pooled_series_cover_hold_years_once(self):
        net = books(5)
        recs, s = R.walk_forward(net)
        self.assertEqual(len(s["pick1"]), sum(r["hold_days"] for r in recs))
        self.assertEqual(len(set(s["date"])), len(s["date"]))
        self.assertEqual(min(s["date"]), "2023-01-02")
        self.assertEqual(max(s["date"]), "2026-10-01")
        w = R.window(s, R.SEL_FROM)
        self.assertEqual(min(w["date"]), "2024-01-02")

    def test_eval_matrix_keeps_picks(self):
        net = books(6)
        recs2, _ = R.walk_forward(net)
        recs3, s3 = R.walk_forward(net, net_eval=net - 1e-4)
        self.assertEqual([r["pick1"] for r in recs2], [r["pick1"] for r in recs3])
        self.assertAlmostEqual(recs3[0]["oos_ann_pick1_pct"], recs2[0]["oos_ann_pick1_pct"] - 1e-4 * 365 * 100)

    def test_random_placebo_shapes(self):
        net = books(7)
        _, s = R.walk_forward(net, rng=np.random.default_rng(0), n_random=20)
        self.assertEqual(s["random"].shape, (20, len(s["pick1"])))
        p = R.placebo(s)
        self.assertTrue(0.0 <= p["all_years"]["share_random_ge_pick1"] <= 1.0)

    def test_decide(self):
        rng = np.random.default_rng(5)
        idx = pd.date_range("2023-01-02", "2026-10-01", freq="D").strftime("%Y-%m-%d").values
        n = len(idx)
        ew = rng.normal(1e-4, 1e-3, n)
        s = {"pick1": ew + 4e-4 + rng.normal(0, 3e-4, n), "top10": ew + rng.normal(0, 3e-4, n), "ew": ew, "date": idx}
        self.assertEqual(R.decide(s)[:2], ("PICK_PAYS", "SELECTION_ADDS"))
        s = {"pick1": ew - 4e-4 + rng.normal(0, 3e-4, n), "top10": ew + rng.normal(0, 3e-4, n), "ew": ew + 2e-3,
             "date": idx}
        self.assertEqual(R.decide(s)[1], "SELECTION_HURTS")   # HURTS is read whatever T1 says
        s = {"pick1": rng.normal(0, 1e-3, n), "top10": ew, "ew": ew, "date": idx}
        self.assertEqual(R.decide(s)[0], "PICK_FAILS")
        s = {"pick1": ew + 4e-4 + rng.normal(0, 3e-4, n), "top10": ew - 4e-4 + rng.normal(0, 3e-4, n), "ew": ew,
             "date": idx}
        self.assertEqual(R.decide(s)[1], "SELECTION_MIXED")

    def test_realized_shrink(self):
        recs = [{"hold_days": 100, "oos_ann_pick1_pct": 5.0, "is_ann_pick1_pct": 10.0},
                {"hold_days": 300, "oos_ann_pick1_pct": 3.0, "is_ann_pick1_pct": 6.0}]
        self.assertAlmostEqual(R.realized_shrink(recs), (500 + 900) / (1000 + 1800))

    def test_reproduce(self):
        old = pd.DataFrame({"label": ["x", "y", "z"], "set": ["binance+gate", "gate+hyperliquid", "gate+mexc"],
                            "ann_1x_pct": [1.0, 2.0, 5.0], "t_1x": [3.0, 4.0, 1.0], "pass": [True, False, False]})
        for c in R.REPRO_TOL:
            if c not in old:
                old[c] = 1.0
        self.assertTrue(R.reproduce(old.copy(), old)[0])
        flag = old.copy()
        flag.loc[0, "pass"] = False                 # a flag flip alone (family-wide p_rc) is reported, not fatal
        ok, _, mis = R.reproduce(flag, old)
        self.assertTrue(ok)
        self.assertEqual(mis, 1)
        bad = old.copy()
        bad.loc[1, "t_1x"] = 4.5
        self.assertFalse(R.reproduce(bad, old)[0])
        mexc_moved = old.copy()
        mexc_moved.loc[2, "ann_1x_pct"] = 9.0      # a MEXC set may differ: it is not part of the test
        self.assertTrue(R.reproduce(mexc_moved, old)[0])


if __name__ == "__main__":
    unittest.main()
