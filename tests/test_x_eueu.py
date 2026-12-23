"""Known-answer tests of x_eueu_v1 (R924): money formulas, the frozen T3 rule, the T2 tail helpers, the fetch bounds
and the forward read on a synthetic root (no network, no venue row)."""
import importlib.util
import json
import math
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from lab import allocator as al
from lab import eueu

ROOT = Path(__file__).resolve().parent.parent


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FlatLadder:
    """Stand-in for lab.eur_base: every euro of cash earns `rate` a year."""

    def __init__(self, rate=0.0):
        self.rate = rate

    def cash_ladder(self, amount, ladder):
        return (self.rate, None)


class TestMoney(unittest.TestCase):
    def test_fees(self):
        self.assertAlmostEqual(eueu.fee_bp("kraken", "bitstamp"), 3.25)      # (5 + 1.5) / 2
        self.assertAlmostEqual(eueu.fee_bp("kraken", "onetrading"), 12.5)    # (5 + 20) / 2
        self.assertAlmostEqual(eueu.fee_bp("kraken", "hyperliquid"), 4.75)   # (5 + 4.5) / 2

    def test_net_bp(self):
        # gross 1% of one slot's notional, 2 legs traded, K 3, 14 bp per leg-side: (0.01 - 0.0028) / 6 = 12 bp/day
        self.assertAlmostEqual(float(eueu.net_bp([0.01], [2.0], 3, 14.0)[0]), 12.0)
        # a loss: gross -0.3%, 4 legs at 7 bp: (-0.003 - 0.0028) / 6 = -9.6667 bp/day
        self.assertAlmostEqual(float(eueu.net_bp([-0.003], [4.0], 3, 7.0)[0]), -58.0 / 6.0)

    def test_excess_t_matches_lab_stats(self):
        from lab.stats import newey_west_t
        x = np.array([3.0, 0.5, 2.0, 1.0, 4.0, -1.0, 2.5, 1.5] * 5)
        n, mu, t = eueu.excess_t(x)
        _, m2, t2 = newey_west_t(x - 1.13, 10)
        self.assertEqual(n, 40)
        self.assertAlmostEqual(mu, float(x.mean()))
        self.assertAlmostEqual(t, t2)
        self.assertAlmostEqual(m2, float(x.mean()) - 1.13)

    def test_share_kept(self):
        self.assertAlmostEqual(eueu.share_kept(1.0, 4.0), 0.25)
        self.assertTrue(math.isnan(eueu.share_kept(1.0, -1.0)))
        self.assertTrue(math.isnan(eueu.share_kept(float("nan"), 2.0)))


class TestRules(unittest.TestCase):
    def test_pick_pair(self):
        self.assertEqual(eueu.pick_pair({"kraken_bitstamp": 1.0, "kraken_onetrading": 2.0}), "kraken_onetrading")
        self.assertEqual(eueu.pick_pair({"kraken_bitstamp": 2.0, "kraken_onetrading": 2.0}), "kraken_bitstamp")
        self.assertEqual(eueu.pick_pair({"kraken_bitstamp": 0.5, "kraken_onetrading": float("nan")}),
                         "kraken_bitstamp")
        self.assertEqual(eueu.pick_pair({"kraken_bitstamp": float("nan"), "kraken_onetrading": -1.0}),
                         "kraken_onetrading")

    def test_decide_t3(self):
        self.assertEqual(eueu.decide_t3(2.5, 2.1, 188), "PASS")
        self.assertEqual(eueu.decide_t3(2.5, 1.99, 188), "FAIL")
        self.assertEqual(eueu.decide_t3(1.10, 3.0, 188), "FAIL")         # not above cash
        self.assertEqual(eueu.decide_t3(3.0, 3.0, 149), "INCONCLUSIVE")
        self.assertEqual(eueu.decide_t3(float("nan"), float("nan"), 188), "FAIL")

    def test_cover_days(self):
        f = np.zeros((2, 10), bool)
        f[0, 3:6] = True
        f[1, 5:9] = True
        # end days w0 + 1 .. nd - 1 = 3 .. 9 with w0 = 2: days 3,4,5,6,7,8 covered
        self.assertEqual(eueu.cover_days(f, 2, 10), 6)


class TestTail(unittest.TestCase):
    def test_quantile_and_weight_at_limit(self):
        # 200 scenarios: 4 at -40%, 196 at +10%; cash earns 0. Loss = -w R0, so the 99% quantile is 0.4 w
        # (np.quantile position 0.99 x 199 = 197.01 falls inside the four 0.4 w values)
        R0 = np.array([-0.40] * 4 + [0.10] * 196)
        eb = FlatLadder(0.0)
        self.assertAlmostEqual(eueu.quantile_loss(R0, 0.5, 10_000, None, eb, 0.99), 0.20)
        self.assertAlmostEqual(eueu.weight_at_limit(R0, 10_000, None, eb, 0.10, 0.99), 0.25, places=3)
        self.assertEqual(eueu.weight_at_limit(R0, 10_000, None, eb, 0.50, 0.99), 1.0)
        # cash at 2%: loss = -(w R0 + (1 - w) 0.02); at w 0.5 the quantile is 0.5 x 0.4 - 0.5 x 0.02 = 0.19
        self.assertAlmostEqual(eueu.quantile_loss(R0, 0.5, 10_000, None, FlatLadder(0.02), 0.99), 0.19)

    def test_eu_shocks(self):
        sev = [0.0, 0.0, 0.95, 1.0]
        shocks = [al.Shock("hyperliquid_failure", 1, 28.14, sev, {"CARRY_KHL": 0.5, "VAULT_HLP": 1.0}),
                  al.Shock("kraken_failure", 0, 51.49, [0, 0, 0, 1.0], {"CARRY_KHL": 0.5})]
        c1 = ((0, 51.49), [0.0, 0.0, 0.0, 1.0])
        new = eueu.eu_shocks(shocks, al.Shock, "CARRY_KHL", c1)
        self.assertEqual([s.name for s in new], ["hyperliquid_failure", "kraken_failure", "eu_leg_failure"])
        self.assertEqual(new[0].hits, {"VAULT_HLP": 1.0})
        self.assertEqual(new[1].hits, {"CARRY_KHL": 0.5})
        self.assertEqual((new[2].events, new[2].exposure_years, new[2].hits), (0, 51.49, {"CARRY_KHL": 0.5}))
        self.assertEqual(shocks[0].hits, {"CARRY_KHL": 0.5, "VAULT_HLP": 1.0})      # input untouched
        dummy = eueu.eu_shocks(shocks, al.Shock, "CARRY_KHL", c1, dummy=True)
        self.assertEqual(dummy[0].hits, {"CARRY_KHL": 0.5, "VAULT_HLP": 1.0})
        self.assertEqual(dummy[2].hits, {})

    def test_same_random_stream(self):
        # appending a shock last leaves every earlier draw of scenario_base unchanged
        b = [al.Book("CARRY_KHL", 1.0, 0.1)]
        sh = [al.Shock("hyperliquid_failure", 1, 28.14, [0.0, 1.0], {"CARRY_KHL": 0.5})]
        crash, basket = {"events": 1, "exposure_years": 3.5}, {"events": 1, "days": 1000, "alpha": 3.0,
                                                               "down": 0.2, "up": 0.2}
        a = al.scenario_base(b, sh, crash, basket, S=500, seed=7)
        c = al.scenario_base(b, eueu.eu_shocks(sh, al.Shock, "CARRY_KHL", ((0, 51.49), [0, 0, 0, 1.0]), dummy=True),
                             crash, basket, S=500, seed=7)
        self.assertTrue(np.array_equal(a["shock"]["hyperliquid_failure"][0], c["shock"]["hyperliquid_failure"][0]))
        self.assertTrue(np.array_equal(a["noise"]["CARRY_KHL"], c["noise"]["CARRY_KHL"]))

    def test_p_loss_event(self):
        # C1b: (0 + 0.5) / 51.485 = 0.0097115 a year, a quarter of the severities > 0 -> 1 - exp(-0.0024279)
        self.assertAlmostEqual(eueu.jeffreys_rate(0, 51.485), 0.5 / 51.485)
        self.assertAlmostEqual(eueu.p_loss_event(0, 51.485, [0, 0, 0, 1.0]), 1 - math.exp(-0.5 / 51.485 / 4))
        # Hyperliquid C3: (1.5 / 28.14) x 2/4 -> 1 - exp(-0.026652)
        self.assertAlmostEqual(eueu.p_loss_event(1, 28.14, [0, 0, 0.95, 1.0]), 1 - math.exp(-1.5 / 28.14 / 2))


class TestFetchBounds(unittest.TestCase):
    def setUp(self):
        self.F = _load("eueu_fetch", "scripts/eueu_fetch.py")

    def test_every_request_bounded(self):
        reqs = self.F.plan("both")
        self.assertTrue(len(reqs) > 40)
        self.assertTrue(all(self.F.bounds_ok(r) for r in reqs))
        e = int(self.F.END.timestamp())
        bs = [r for r in reqs if r[0] == "bs_funding"]
        self.assertEqual(max(r[2]["until_timestamp"] for r in bs), e)      # the 00:00 settlement at END is in

    def test_refuses_before_read_date(self):
        with self.assertRaises(SystemExit):
            self.F.forward(now=datetime(2027, 6, 30, 0, 59, tzinfo=timezone.utc))

    def test_keep_kraken_and_candles(self):
        rows = [{"timestamp": "2027-06-30T00:00:00.000Z", "relativeFundingRate": 1e-5, "fundingRate": 1},
                {"timestamp": "2027-06-30T01:00:00.000Z", "relativeFundingRate": 2e-5, "fundingRate": 2},
                {"timestamp": "2026-10-01T00:00:00.000Z", "relativeFundingRate": 3e-5, "fundingRate": 3}]
        kept = self.F.keep_kraken(rows)
        self.assertEqual([r["relativeFundingRate"] for r in kept], [1e-5])
        end_ms = int(self.F.END.timestamp() * 1000)
        c = [{"time": end_ms - 86_400_000}, {"time": end_ms}]
        self.assertEqual(self.F.keep_candles(c), [{"time": end_ms - 86_400_000}])


class TestForwardRead(unittest.TestCase):
    """The whole T3 read on a synthetic root: BTC and ETH, identical prices on both venues, Kraken funding +1 bp an
    hour (24 bp/day), Bitstamp 0. R275's rule shorts Kraken on both coins from 2026-12-24 (2 of K 3 slots) and earns
    2 x 24 bp of one slot's notional a day: gross 0.0048, 8 legs in all (4 in, 4 out at the end), 188 scored days.
    2x net = (188 x 0.0048 - 0.0014 x 8) / (6 x 188) = 7.9007 bp/day."""

    def setUp(self):
        self.R = _load("run_x_eueu", "scripts/run_x_eueu.py")
        self.tmp = Path(tempfile.mkdtemp())
        raw = self.tmp / "raw"
        DAY, H = 86_400_000, 3_600_000
        t_start, t_end = self.R.FWD_T0 - 30 * DAY, self.R.FWD_END
        days = list(range(t_start, t_end, DAY))                     # bar opens, the last opens END - 1 day
        for coin, sym in (("BTC", "PF_XBTUSD"), ("ETH", "PF_ETHUSD")):
            closes = [100.0 * (1 + 1e-6 * math.sin(i / 3.0)) for i in range(len(days))]   # same path, tiny moves
            (raw / "kraken_bars").mkdir(parents=True, exist_ok=True)
            (raw / "kraken_bars" / f"{sym}.json").write_text(json.dumps(
                {"candles": [{"time": t, "close": str(c), "volume": "5"} for t, c in zip(days, closes)]}))
            (raw / "kraken_funding").mkdir(parents=True, exist_ok=True)
            hours = range(t_start + H, t_end + 1, H)
            (raw / "kraken_funding" / f"{sym}.json").write_text(json.dumps(
                [{"timestamp": datetime.fromtimestamp(h / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                  "relativeFundingRate": 1e-4} for h in hours]))
            (raw / "bs_ohlc").mkdir(parents=True, exist_ok=True)
            (raw / "bs_ohlc" / f"{coin.lower()}usd-perp_1d.json").write_text(json.dumps(
                {"data": {"ohlc": [{"timestamp": str(t // 1000), "close": str(c), "volume": "3"}
                                   for t, c in zip(days, closes)]}}))
            (raw / "bs_frh").mkdir(parents=True, exist_ok=True)
            st = range(t_start + 8 * H, t_end + 1, 8 * H)
            (raw / "bs_frh" / f"{coin.lower()}usd-perp_all.json").write_text(json.dumps(
                {"funding_rate_history": [{"timestamp": str(s // 1000), "funding_rate": "0"} for s in st]}))
        self.out = self.tmp / "results"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_refuses_before_read_date(self):
        with self.assertRaises(SystemExit):
            self.R.mode_read(self.tmp, now=datetime(2027, 6, 29, tzinfo=timezone.utc), out_dir=self.out,
                             pair="kraken_bitstamp", check_prereg=False)

    def test_read_known_answer_and_once(self):
        now = datetime(2027, 7, 2, tzinfo=timezone.utc)
        res = self.R.mode_read(self.tmp, now=now, out_dir=self.out, pair="kraken_bitstamp", check_prereg=False)
        self.assertEqual(res["scored_days"], 188)
        self.assertEqual(res["book"]["trades"], 2)
        self.assertEqual(res["book"]["w0"], "2026-12-24")
        self.assertAlmostEqual(res["net_2x"]["net_bp"], (188 * 0.0048 - 0.0014 * 8) / (6 * 188) * 1e4, places=4)
        self.assertAlmostEqual(res["net_1x"]["net_bp"], (188 * 0.0048 - 0.0007 * 8) / (6 * 188) * 1e4, places=4)
        self.assertEqual(res["cover_days"], 188)
        self.assertEqual(res["verdict"], "PASS")
        with self.assertRaises(SystemExit):
            self.R.mode_read(self.tmp, now=now, out_dir=self.out, pair="kraken_bitstamp", check_prereg=False)

    def test_row_after_window_refused(self):
        p = self.tmp / "raw" / "bs_frh" / "btcusd-perp_late.json"
        p.write_text(json.dumps({"funding_rate_history": [
            {"timestamp": str(self.R.FWD_END // 1000 + 3600), "funding_rate": "0"}]}))
        with self.assertRaises(RuntimeError):
            self.R.mode_read(self.tmp, now=datetime(2027, 7, 2, tzinfo=timezone.utc), out_dir=self.out,
                             pair="kraken_bitstamp", check_prereg=False)


if __name__ == "__main__":
    unittest.main()
