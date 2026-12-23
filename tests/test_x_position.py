"""Known-answer tests for scripts/run_x_position.py (R926 x_position_v1): positioning transform and trailing z, the
disagreement rule, the entry-window and whole-trade money formulas, the fixed-effect slope, T3's decision rule, the
skip / flip books on a synthetic universe, and the forward read end to end on a synthetic root."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_position as x  # noqa: E402

DAY, H = x.DAY, x.H


class TestPure(unittest.TestCase):
    def test_lsr_and_z_by_hand(self):
        self.assertAlmostEqual(float(x.lsr_counts(3, 1)), math.log(3.5 / 1.5))
        self.assertAlmostEqual(float(x.lsr_counts(0, 0)), 0.0)
        # norm 3: the value 10 against [1, 2, 3] (mean 2, sd 1) -> z 8; earlier values have no full norm
        z = x.zscore([1, 2, 3, 10], norm=3, min_n=3)
        self.assertTrue(np.isnan(z[:3]).all())
        self.assertAlmostEqual(z[3], 8.0)
        # a flat norm has sd 0: no z
        self.assertTrue(np.isnan(x.zscore([5, 5, 5, 6], norm=3, min_n=3)[3]))

    def test_disagreement_rule(self):
        # side +1 = short Kraken (Kraken's trailing funding higher): more long accounts than normal (z >= 1) disagrees
        self.assertTrue(x.disagrees(1, 1.0))
        self.assertFalse(x.disagrees(1, 0.99))
        self.assertFalse(x.disagrees(1, -3.0))
        # side -1 = long Kraken: more short accounts than normal (z <= -1) disagrees
        self.assertTrue(x.disagrees(-1, -1.2))
        self.assertFalse(x.disagrees(-1, 1.5))
        self.assertFalse(x.disagrees(1, None))
        self.assertFalse(x.disagrees(1, float("nan")))
        self.assertTrue(x.disagrees(1, 0.5, zth=0.5))

    def test_money_formulas_units_and_signs(self):
        # 10 bp/day of one leg's notional for 10 days, 14 bp per leg-side, pair capital = 2 legs
        g = [10e-4] * 10
        self.assertAlmostEqual(x.entry_net_bp(g, 0, 10, 14e-4), (70 - 28) / 2)        # 21 bp: exit after day 7
        self.assertAlmostEqual(x.trade_net_bp(g, 14e-4), (100 - 56) / 2)              # 22 bp
        # a trade that closes after 5 days pays its exit legs inside the entry window
        self.assertAlmostEqual(x.entry_net_bp([10e-4] * 5, 0, 5, 14e-4), (50 - 56) / 2)
        # a flipped trade pays the gap: -10 bp/day for 7 days, closed at day 7
        self.assertAlmostEqual(x.entry_net_bp([-10e-4] * 7, 3, 10, 14e-4), (-70 - 56) / 2)

    def test_fe_slope_exact(self):
        rng = np.random.default_rng(0)
        rows = []
        for c in range(6):
            a = rng.normal() * 5
            for w in range(10):
                xv, cv = rng.normal(), rng.normal()
                rows.append({"coin": c, "week": w, "x": xv, "c14": cv, "y": a + 0.7 * w - 0.5 * xv + 0.3 * cv})
        df = pd.DataFrame(rows)
        coef, n, G = x.fe_ols(df, "y", ["x", "c14"], fe=("coin", "week"))
        self.assertAlmostEqual(coef["x"][0], -0.5, places=6)
        self.assertAlmostEqual(coef["c14"][0], 0.3, places=6)
        self.assertEqual((n, G), (60, 10))

    def test_t3_rule(self):
        self.assertEqual(x.t3_decide(0.5, 2.0, 0.1), "PASS")
        self.assertEqual(x.t3_decide(0.5, 1.99, 0.1), "FAIL")
        self.assertEqual(x.t3_decide(0.5, 3.0, -0.1), "FAIL")
        self.assertEqual(x.t3_decide(-0.5, 3.0, 1.0), "FAIL")


def _write(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def _synthetic(tmp, warm, end, rates, layout_sub=("prices", "funding")):
    """Identical random daily closes on both venues (price part 0), hourly constant funding; HL pays 0."""
    days = np.arange(warm, end, DAY)
    hours = np.arange(warm, end + H, H)
    rng = np.random.default_rng(1)
    table = pd.DataFrame({"key": list(rates), "kraken": [f"PF_{k}USD" for k in rates], "hyperliquid": list(rates)})
    for _, r in table.iterrows():
        close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, len(days))))
        bars = pd.DataFrame({"t": days, "close": close, "volume": 1.0})
        for v, sym, rate in (("kraken", r["kraken"], rates[r["key"]]), ("hyperliquid", r["hyperliquid"], 0.0)):
            _write(Path(tmp) / v / layout_sub[0] / f"{sym}.parquet", bars)
            _write(Path(tmp) / v / layout_sub[1] / f"{sym}.parquet", pd.DataFrame({"t": hours, "rate": rate}))
    return table


def _positioning(folder, sym, start_s, n, longs, shorts):
    p = Path(folder) / "daily" / "long-short-info" / f"{sym}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"symbol": sym, "type": "long-short-info", "interval": 86400,
                             "timestamp": [start_s + i * 86400 for i in range(n)],
                             "data": {"longCount": list(longs), "shortCount": list(shorts)}}))


class TestBooks(unittest.TestCase):
    """One coin, Kraken pays 2e-5/h (4.8 bp/day), HL 0: R275 shorts Kraken (side +1). z is +5 every day."""

    def test_skip_flip_r275(self):
        with tempfile.TemporaryDirectory() as tmp:
            warm, end = x.ms("2026-11-01"), x.ms("2026-12-31")
            table = _synthetic(tmp, warm, end, {"A": 2e-5})
            prices, funding = x.ss.read_root(tmp, "carrylane", {v: table[v].tolist() for v in x.VENUES}, warm, end, end)
            nd = (end - warm) // DAY + 1
            u = x.ss.build_universe(table, prices, funding, warm, nd)
            w0 = (x.ms("2026-12-10") - warm) // DAY
            zmap = {"A": np.full(nd, 5.0)}
            r0, t0, _ = x.run_variant(u, zmap, "r275", w0, k=1)
            rs, ts, fs = x.run_variant(u, zmap, "skip1", w0, k=1)
            rf, tf, _ = x.run_variant(u, zmap, "flip1", w0, k=1)
            n = len(r0)
            # R275: one trade from w0 to the end, +4.8 bp/day of leg notional
            self.assertEqual(len(t0), 1)
            self.assertAlmostEqual(float(r0["gross"].sum()), n * 4.8e-4, places=12)
            self.assertAlmostEqual(x.entry_net_bp(t0[0]["gross"], t0[0]["entry_day"], t0[0]["exit_day"], 14e-4),
                                   (7 * 4.8 - 28) / 2, places=9)
            # skip: never enters, every slot decision flagged
            self.assertEqual(len(ts), 0)
            self.assertAlmostEqual(float(rs["gross"].abs().sum()), 0.0)
            self.assertTrue(all(f[4] for f in fs))
            # flip: long Kraken / short HL for 7 days, then closed and re-entered: pays 4.8 bp/day
            self.assertEqual((tf[0]["long"], tf[0]["short"]), ("kraken", "hyperliquid"))
            self.assertEqual(tf[0]["exit_day"] - tf[0]["entry_day"], 7)
            self.assertAlmostEqual(x.entry_net_bp(tf[0]["gross"], tf[0]["entry_day"], tf[0]["exit_day"], 14e-4),
                                   (-7 * 4.8 - 56) / 2, places=9)
            self.assertAlmostEqual(float(rf["gross"].sum()), -n * 4.8e-4, places=12)


class TestForwardRead(unittest.TestCase):
    """Two coins: Kraken pays 2e-5/h on A (4.8 bp/day), 1e-5/h on B (2.4), HL 0; K = 2; days 2026-12-24..2027-01-22
    (30 intervals), 14 bp per leg. A's long accounts triple from the first decision day (z >= 1 for 30 days: with
    k of the 90 norm values high, z = sqrt((90 - k) / k) >= 1.45), B's counts are flat (no z).
    - R275: A and B: (30 x 7.2 - 8 x 14) / 4 / 30 = 0.866667 bp/day
    - skip (z >= 1): B only: (30 x 2.4 - 4 x 14) / 4 / 30 = 0.133333 bp/day; difference -0.733333 -> FAIL"""

    def test_known_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, pos, out = Path(tmp) / "fwd", Path(tmp) / "pos", Path(tmp) / "out"
            warm, first, last = x.ms("2026-11-01"), "2026-12-24", "2027-01-23"
            end = x.ms(last)
            table = _synthetic(root, warm, end, {"A": 2e-5, "B": 1e-5})
            s0 = x.ms("2026-09-01") // 1000
            n = (end // 1000 - s0) // 86400
            jump = (x.ms(first) - DAY) // 1000                # bucket known at the first decision instant
            ts = [s0 + i * 86400 for i in range(n)]
            _positioning(pos, "PF_AUSD", s0, n, [150 if t >= jump else (50 if i % 2 else 52) for i, t in enumerate(ts)],
                         [50] * n)
            _positioning(pos, "PF_BUSD", s0, n, [50] * n, [50] * n)
            kw = dict(table=table, first=first, last_day=last, warm=warm, k=2, check_prereg=False)
            with self.assertRaises(SystemExit):        # refuses before the read date
                x.forward(root, pos, now_ms=end, out_dir=out, **kw)
            res = x.forward(root, pos, now_ms=end + H, out_dir=out / "2", **kw)
            self.assertEqual(res["days"], 30)
            self.assertEqual((res["first_day"], res["last_day"]), ("2026-12-24", "2027-01-22"))
            c0, c1 = res["cells"]["r275"]["2x"], res["cells"]["skip1"]["2x"]
            self.assertAlmostEqual(c0["net"][0], (30 * 7.2 - 8 * 14) / 4 / 30, places=9)
            self.assertAlmostEqual(c1["net"][0], (30 * 2.4 - 4 * 14) / 4 / 30, places=9)
            self.assertAlmostEqual(c1["diff"][0], (30 * 2.4 - 56) / 120 - (30 * 7.2 - 112) / 120, places=9)
            self.assertEqual(res["T3"], "FAIL")
            with self.assertRaises(SystemExit):        # read once
                x.forward(root, pos, now_ms=end + H, out_dir=out / "2", **kw)

    def test_fetch_refuses_and_cuts(self):
        with tempfile.TemporaryDirectory() as tmp:
            end = x.ms("2027-06-30")
            with self.assertRaises(SystemExit):
                x.forward_fetch(tmp, now_ms=end, syms=["PF_AUSD"], fetch=lambda url: None)
            ts = [end // 1000 - 2 * 86400, end // 1000 - 86400, end // 1000]
            body = json.dumps({"result": {"timestamp": ts, "data": {"longCount": [1, 2, 3], "shortCount": [1, 1, 1]},
                                          "more": False}}).encode()
            seen = []
            x.forward_fetch(tmp, now_ms=end + H, syms=["PF_AUSD"], fetch=lambda url: seen.append(url) or body)
            self.assertIn(f"to={end // 1000 - 1}", seen[0])
            d = json.loads((Path(tmp) / "daily" / "long-short-info" / "PF_AUSD.json").read_text())
            self.assertEqual(d["timestamp"], ts[:2])         # the bucket ending after 06-30 00:00 is dropped


if __name__ == "__main__":
    unittest.main()
