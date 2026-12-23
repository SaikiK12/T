"""Known-answer tests for x_thinmm_v1 (lab/thinmm.py): fill rule, inventory, money formula, inference. Hand-computed."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import thinmm as tm  # noqa: E402

M = tm.MIN_MS


def flat(n=200, px=100.0):
    return [px] * n


class TestFillRule(unittest.TestCase):
    def test_bid_fill_netted_then_short_unwound(self):
        # k = 10 bp, W = 100: bid 99.9, ask 100.1, q = 1000.
        # minute 0: taker sell at 99.85 for $600 -> bid fill $600 at 99.9, hedged at W[1] = 100.
        # minute 1: taker buy at 100.2 for $2,000 -> ask fill $1,000 at 100.1: nets the $600 long, opens a $400 short.
        # the $400 short is due at 90 s + 60 min; first taker buy after it: 100.05 at 3,700,000 ms; world W[62] = 100.
        prints = [(30_000, 99.85, 600.0, "S"), (90_000, 100.2, 2000.0, "B"), (3_700_000, 100.05, 10.0, "B")]
        fs = tm.simulate(0, flat(), prints, 10, 1000.0, 60, 100, end_ms=200 * M)
        self.assertEqual(len(fs), 2)
        b, a = fs
        self.assertEqual((b.side, b.price, b.usd, b.hedge_mid), (1, 99.9, 600.0, 100.0))
        self.assertAlmostEqual(b.netted, 600.0)
        self.assertEqual(b.unwinds, [])
        self.assertEqual((a.side, a.usd), (-1, 1000.0))
        self.assertAlmostEqual(a.price, 100.1)
        self.assertAlmostEqual(a.netted, 0.0)
        (u, pk, w, stale, delay), = a.unwinds
        self.assertEqual((u, pk, w, stale), (400.0, 100.05, 100.0, False))
        self.assertEqual(delay, 3_700_000 - (90_000 + 3_600_000))
        c = tm.Costs()
        # bid: 600 x (1e4 x 0.1 / 99.9 - 2 - 4.5 - 3) / 1e4 = 600 x 0.51001001 / 1e4 = 0.030600601
        self.assertAlmostEqual(b.net_usd(c), 600 * (1e3 / 99.9 - 9.5) / 1e4, places=12)
        self.assertAlmostEqual(b.net_usd(c), 0.0306006, places=6)
        # ask: 1000 x (1e4 x 0.1 / 100.1 - 9.5) / 1e4 + 400 x (-1) x 0.05 / 100.1 - 400 x 12.5 / 1e4
        #    = 0.04900100 - 0.19980020 - 0.5 = -0.65079920
        self.assertAlmostEqual(a.net_usd(c), -0.6507992, places=6)
        # 2x costs double every fee and the half-spread proxy, not the prices
        self.assertAlmostEqual(a.net_usd(c.scaled(2)),
                               1000 * (1e3 / 100.1 - 19.0) / 1e4 - 400 * 0.05 / 100.1 - 400 * 25.0 / 1e4, places=12)

    def test_strictly_beyond_and_taker_side(self):
        # a taker sell exactly at the bid does not fill it; a taker buy below the bid voids it (post-only would cross)
        fs = tm.simulate(0, flat(), [(30_000, 99.9, 500.0, "S")], 10, 1000.0, 60, 100, end_ms=200 * M)
        self.assertEqual(fs, [])
        fs = tm.simulate(0, flat(), [(20_000, 99.8, 50.0, "B"), (30_000, 99.7, 500.0, "S")], 10, 1000.0, 60, 100,
                         end_ms=200 * M)
        self.assertEqual(fs, [])
        # the no-cross look-back is 10 minutes: an ask lifted at 99.8 eleven minutes earlier no longer voids the bid
        fs = tm.simulate(0, flat(), [(30_000, 99.8, 50.0, "B"), (11 * M + 30_000, 99.7, 500.0, "S")], 10, 1000.0,
                         60, 100, end_ms=200 * M)
        self.assertEqual([(f.minute, f.usd) for f in fs], [(11, 500.0)])

    def test_size_capped_by_print_quote_and_inventory(self):
        # minute 0: $5,000 printed below the bid -> fill capped at q = $1,000; minute 1: inventory full -> no bid fill
        prints = [(30_000, 99.0, 5000.0, "S"), (90_000, 99.0, 5000.0, "S")]
        fs = tm.simulate(0, flat(), prints, 10, 1000.0, 60, 100, end_ms=200 * M)
        self.assertEqual([(f.minute, f.usd) for f in fs], [(0, 1000.0)])
        # forced unwind with no taker sell after the deadline: stale, priced at the last print in coverage (99.0)
        (u, pk, w, stale, _d), = fs[0].unwinds
        self.assertEqual((u, pk, stale), (1000.0, 99.0, True))

    def test_entry_and_markouts(self):
        w = flat()
        w[1], w[6], w[31] = 100.2, 99.5, 100.4       # hedge minute 1; markouts at 1 + 5 and 1 + 30
        fs = tm.simulate(0, w, [(30_000, 99.85, 100.0, "S")], 10, 1000.0, 60, 100, end_ms=200 * M)
        f, = fs
        self.assertAlmostEqual(f.entry_bp(), 1e4 * (100.2 - 99.9) / 99.9)
        self.assertAlmostEqual(f.markout_bp(5), 1e4 * (99.5 - 99.9) / 99.9)
        self.assertAlmostEqual(f.markout_bp(30), 1e4 * (100.4 - 99.9) / 99.9)


class TestRunnerSmoke(unittest.TestCase):
    def test_run_on_synthetic_coin_days(self):
        """scripts/thinmm.py run end to end on two synthetic coin-days (no market data): it must not crash."""
        import json
        import tempfile
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import thinmm as runner
        rows = [{"key": "AAA", "kraken": "PF_AAAUSD", "binance": "AAAUSDT", "bmult": "1", "group": g,
                 "day": d, "source": "capacity", "capped": "0"} for g, d in (("thin", "2026-03-02"),
                                                                            ("liquid", "2026-03-03"))]
        day0 = {"2026-03-02": 1772409600000, "2026-03-03": 1772496000000}
        world = [100.0] * 1440

        def prints(r):
            t0 = day0[r["day"]]
            out = []
            for m in range(0, 1200, 7):
                out.append((t0 + m * M + 30_000, 99.5 if m % 2 else 100.5, 300.0, "S" if m % 2 else "B"))
            return out
        saved = {n: getattr(runner, n) for n in ("sample", "load_prints", "load_world", "carry_capday", "RES")}
        saved_verify = runner.prereg.verify
        with tempfile.TemporaryDirectory() as tmp:
            try:
                runner.sample = lambda: rows
                runner.load_prints = prints
                runner.load_world = lambda r: list(world)
                runner.carry_capday = lambda rr: {("PF_AAAUSD", "2026-03-02"): 1.0}
                runner.RES = Path(tmp)
                runner.prereg.verify = lambda p: "sha"
                self.assertEqual(runner.run(None), 0)
                s = json.loads((Path(tmp) / "summary.json").read_text())
            finally:
                for n, v in saved.items():
                    setattr(runner, n, v)
                runner.prereg.verify = saved_verify
        self.assertIn(s["verdict"], ("PASS", "NULL", "FAIL"))
        self.assertGreater(s["T1_thin"]["10"]["fills"], 0)


class TestInference(unittest.TestCase):
    def test_clustered_mean(self):
        # x 1,3,5,7 in clusters a,a,b,b: mean 4, scores -4, +4, var = 2/1 x 32 / 16 = 4 -> se 2, t 2
        mu, se, t, g = tm.clustered_mean([1, 3, 5, 7], [1, 1, 1, 1], ["a", "a", "b", "b"])
        self.assertEqual((mu, se, t, g), (4.0, 2.0, 2.0, 2))

    def test_clustered_diff_equals_mean_gap(self):
        b, se, t, g = tm.clustered_diff([1, 3, 5, 9], [1, 1, 1, 1], [0, 0, 1, 1], ["a", "b", "c", "d"])
        self.assertAlmostEqual(b, 5.0)                 # (5 + 9) / 2 - (1 + 3) / 2

    def test_holm(self):
        self.assertEqual(tm.holm([0.01, 0.04, 0.03]), [True, False, False])
        self.assertEqual(tm.holm([0.01, 0.02, 0.04]), [True, True, True])

    def test_costs_scaled(self):
        c = tm.Costs().scaled(3)
        self.assertEqual((c.maker_k, c.taker_k, c.taker_h, c.half_h), (6.0, 15.0, 13.5, 9.0))


if __name__ == "__main__":
    unittest.main()
