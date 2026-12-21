import math
import unittest

import numpy as np
import pandas as pd

from scripts import run_a_wfcarry as R

DAY, H = R.DAY, R.H
T0 = int(pd.Timestamp("2024-01-01", tz="UTC").value // 10**6)      # a Monday
ND = 120
END = T0 + (ND - 1) * DAY


def synth(rates, prices=None, interval_h=None, t0=T0, end=END):
    """rates: {(venue, symbol, asset): rate per hour (float or array over hours)}; hourly rows accruing to
    settlements every interval_h[venue] hours (default 1)."""
    interval_h = interval_h or {}
    hours = np.arange(t0, end, H, dtype=np.int64)
    fund, bars = [], []
    days = np.arange(t0, end, DAY, dtype=np.int64)
    for (v, s, a), r in rates.items():
        ih = interval_h.get(v, 1)
        settle = np.where(ih > 1, ((hours - t0 + ih * H - 1) // (ih * H)) * ih * H + t0, hours)
        rr = np.broadcast_to(np.asarray(r, float), hours.shape)
        fund.append(pd.DataFrame({"asset": a, "venue": v, "symbol": s, "hour": hours, "settle_ms": settle,
                                  "rate_per_hour": rr}))
        px = np.full(len(days), 100.0) if prices is None or (v, s, a) not in prices else prices[(v, s, a)]
        bars.append(pd.DataFrame({"asset": a, "venue": v, "symbol": s, "day": days, "close": px, "close_adj": px,
                                  "volume": 1.0}))
    return pd.concat(fund, ignore_index=True), pd.concat(bars, ignore_index=True)


def noisy_prices(n, seed):
    rng = np.random.default_rng(seed)
    return 100.0 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))


def base_panel():
    p1, p2 = noisy_prices(ND - 1, 1), noisy_prices(ND - 1, 2)
    rng = np.random.default_rng(3)
    nh = (END - T0) // H
    rates = {
        ("gate", "AAA_USDT", "AAAUSDT"): 3e-5 + rng.normal(0, 1e-6, nh),
        ("hyperliquid", "AAA", "AAAUSDT"): 1e-6 + rng.normal(0, 1e-6, nh),
        ("gate", "BBB_USDT", "BBBUSDT"): 2e-5 + rng.normal(0, 1e-6, nh),
        ("okx", "BBB-USDT-SWAP", "BBBUSDT"): 0.0 + rng.normal(0, 1e-6, nh),
    }
    prices = {k: (p1 if k[2] == "AAAUSDT" else p2) * (1 + 0.001 * i) for i, k in enumerate(rates)}
    return synth(rates, prices, {"gate": 8})


class TestWfcarry(unittest.TestCase):
    def legs(self, fund, bars):
        return R.build_legs(fund, bars, t0=T0, end=END)

    def test_settlement_at_or_after_decision_never_changes_score(self):
        fund, bars = base_panel()
        legs = self.legs(fund, bars)
        pi, pj = R.all_pairs(legs)
        cost = np.full(len(legs), 5e-4)
        D = 56
        Dms = T0 + D * DAY
        base = R.score_date(legs, pi, pj, cost, D, 14)
        f2 = fund.copy()
        f2.loc[f2.settle_ms >= Dms, "rate_per_hour"] = 0.05          # every settlement at or after D
        legs2 = self.legs(f2, bars)
        pd.testing.assert_frame_equal(base, R.score_date(legs2, pi, pj, cost, D, 14))
        f3 = fund.copy()
        f3.loc[(f3.settle_ms == Dms - 8 * H) & (f3.venue == "gate"), "rate_per_hour"] = 0.05   # one before D
        legs3 = self.legs(f3, bars)
        self.assertFalse(np.allclose(base.gross, R.score_date(legs3, pi, pj, cost, D, 14).gross))

    def test_decisions_at_d_ignore_later_funding(self):
        fund, bars = base_panel()
        legs = self.legs(fund, bars)
        pi, pj = R.all_pairs(legs)
        cost = np.full(len(legs), 5e-4)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        _, tr1, _ = R.run_book(legs, cost, R.build_tables(legs, cost, pi, pj, 14, days), 14, 10)
        D = int(tr1.entry_day.min())                                  # the first decision that trades
        f2 = fund.copy()
        f2.loc[f2.settle_ms >= T0 + D * DAY, "rate_per_hour"] *= -50.0
        legs2 = self.legs(f2, bars)
        _, tr2, _ = R.run_book(legs2, cost, R.build_tables(legs2, cost, pi, pj, 14, days), 14, 10)
        a = tr1[tr1.entry_day == D][["asset", "long", "short", "score_in"]].reset_index(drop=True)
        b = tr2[tr2.entry_day == D][["asset", "long", "short", "score_in"]].reset_index(drop=True)
        self.assertGreater(len(a), 0)
        pd.testing.assert_frame_equal(a, b)

    def test_orientation_and_cost_amortisation(self):
        fund, bars = base_panel()
        legs = self.legs(fund, bars)
        pi, pj = R.all_pairs(legs)
        self.assertEqual(len(pi), 2)                                 # one cross-venue pair per asset
        cost = np.array([4e-4, 6e-4, 5e-4, 7e-4])
        D = 56
        sc = R.score_date(legs, pi, pj, cost, D, 14).set_index("asset")
        names = legs.names
        aaa = sc.loc["AAAUSDT"]
        self.assertEqual(names[int(aaa.hi)], "gate|AAA_USDT")      # short the high-funding leg
        s, _ = legs.window([int(aaa.lo), int(aaa.hi)], D, 14)
        gross = (s[1] - s[0]) / 14
        self.assertAlmostEqual(aaa.gross, gross, places=15)
        rt = 2 * (cost[int(aaa.lo)] + cost[int(aaa.hi)])
        self.assertAlmostEqual(aaa.net, gross - rt / 14.0, places=15)
        self.assertAlmostEqual(aaa.gross * 24, 2.9e-5 * 24 * 24, delta=2e-4)   # about 29e-6 an hour

    def test_coverage_and_freshness_gate_a_leg(self):
        fund, bars = base_panel()
        D = 56
        f2 = fund[~((fund.venue == "okx") & (fund.settle_ms >= T0 + (D - 7) * DAY))]
        legs = self.legs(f2, bars)
        pi, pj = R.all_pairs(legs)
        sc = R.score_date(legs, pi, pj, np.full(len(legs), 5e-4), D, 14)
        self.assertEqual(list(sc.asset), ["AAAUSDT"])                # okx leg covers half the window
        b2 = bars[~((bars.venue == "hyperliquid") & (bars.day == T0 + (D - 1) * DAY))]
        legs = self.legs(fund, b2)
        sc = R.score_date(legs, pi, pj, np.full(len(legs), 5e-4), D, 14)
        self.assertEqual(list(sc.asset), ["BBBUSDT"])                # hyperliquid did not trade into D

    def test_book_earns_funding_minus_costs(self):
        days = np.arange(T0, END, DAY)
        px = noisy_prices(len(days), 5)
        rates = {("gate", "AAA_USDT", "AAAUSDT"): 4e-5, ("hyperliquid", "AAA", "AAAUSDT"): 0.0}
        fund, bars = synth(rates, {k: px for k in rates})
        legs = self.legs(fund, bars)
        pi, pj = R.all_pairs(legs)
        cost = np.array([5e-4, 5e-4])
        rd = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        daily, tr, cb = R.run_book(legs, cost, R.build_tables(legs, cost, pi, pj, 14, rd), 14, 1)
        self.assertEqual(len(tr), 1)
        self.assertEqual(tr.reason.iloc[0], "end")
        e = int(tr.entry_day.iloc[0])
        self.assertEqual(e, 21)                       # the 30-day correlation guard needs 20 daily returns
        held = daily[daily.day >= e]
        val = legs.series[0].val
        want = sum(4e-5 * 24 * val[d] / val[e] for d in range(e, legs.nd - 2))   # the last hour is past END
        want += 4e-5 * 23 * val[legs.nd - 2] / val[e]
        self.assertAlmostEqual(held.gross.sum(), want, places=12)
        self.assertAlmostEqual(held.funding.sum(), held.gross.sum(), places=12)   # same prices: no price P&L
        self.assertAlmostEqual(held.cost1.sum(), 2 * 1e-3, places=12)
        net = R.net_series(daily, 2, 1)
        self.assertAlmostEqual(net.sum(), (held.gross.sum() - 2 * 2e-3) / 2.0, places=12)
        self.assertAlmostEqual(cb.pnl.sum(), daily.gross.sum(), places=12)

    def test_identity_guard_rejects_a_different_asset(self):
        days = np.arange(T0, END, DAY)
        rates = {("gate", "AAA_USDT", "AAAUSDT"): 4e-5, ("hyperliquid", "AAA", "AAAUSDT"): 0.0}
        fund, bars = synth(rates, {rates_k: noisy_prices(len(days), i) for i, rates_k in enumerate(rates)})
        legs = self.legs(fund, bars)
        pi, pj = R.all_pairs(legs)
        cost = np.array([5e-4, 5e-4])
        rd = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        _, tr, _ = R.run_book(legs, cost, R.build_tables(legs, cost, pi, pj, 14, rd), 14, 1)
        self.assertEqual(len(tr), 0)

    def test_placebo_shuffle_preserves_cross_section(self):
        t = pd.DataFrame({"pair": [0, 1, 2, 3], "asset": list("abcd"), "lo": [0, 2, 4, 6], "hi": [1, 3, 5, 7],
                          "gross": [1.0, 2.0, 3.0, 4.0], "net": [0.5, 1.5, 2.5, 3.5]})
        s = R.shuffle_scores(t, np.random.default_rng(0))
        self.assertEqual(sorted(s.gross), sorted(t.gross))
        self.assertEqual(sorted(s.net), sorted(t.net))
        pd.testing.assert_frame_equal(s[["pair", "asset", "lo", "hi"]], t[["pair", "asset", "lo", "hi"]])
        self.assertTrue(((s.gross - s.net) .isin(t.gross - t.net)).all())      # (gross, net) move together

    def test_leave_two_pairs_out(self):
        c = pd.DataFrame({"day": [1, 1, 2, 2, 3, 3], "asset": list("abcabc"), "pnl": [5, 1, -1, 4, 1, -1],
                          "cost1": [0, 0, 0, 1, 0, 0]}).astype({"pnl": float, "cost1": float})
        tb = np.zeros(3)
        m, top = R.leave_two_out(c, [1, 2, 3], 1, 1, tb)
        self.assertEqual(top, ["a", "b"])                           # a: 9, b: 1, c: -2
        self.assertAlmostEqual(m, (-1 - 1 + 0) / 3 / 2.0)

    def test_costs_fee_plus_impact_with_proxy_and_default(self):
        books = pd.DataFrame({"kind": "perp", "venue": ["okx", "gate", "gate", "okx", "gate", "gate"],
                              "symbol": ["AAA-USDT-SWAP", "AAA_USDT", "ZZZ_USDT"] * 2,
                              "asset": ["AAAUSDT", "AAAUSDT", "ZZZUSDT"] * 2,
                              "buy_10k_bp": [2.0, 4.0, np.nan, 2.0, 4.0, np.nan],
                              "sell_10k_bp": [2.0, 6.0, 9.0, 2.0, 6.0, 9.0]})

        class Shim(list):
            pass
        shim = Shim(range(5))
        shim.names = ["binance|AAAUSDT", "okx|AAA-USDT-SWAP", "gate|AAA_USDT", "gate|ZZZ_USDT", "gate|OLD_USDT"]
        shim.venue = np.array(["binance", "okx", "gate", "gate", "gate"], object)
        shim.asset = np.array(["AAAUSDT", "AAAUSDT", "AAAUSDT", "ZZZUSDT", "OLDUSDT"], object)
        c, src = R.leg_costs(shim, books)
        fee = R.taker_fees()
        self.assertAlmostEqual(c[1], fee["okx"] + 2e-4)
        self.assertAlmostEqual(c[2], fee["gate"] + 5e-4)
        self.assertAlmostEqual(c[0], fee["binance"] + 3.5e-4)       # median of OKX 2 and Gate 5
        self.assertTrue(math.isnan(c[3]))                          # book thinner than $10k
        self.assertAlmostEqual(c[4], fee["gate"] + 5e-4)          # Gate's 75th percentile of one measured leg
        self.assertEqual(list(src), ["proxy", "book", "book", "thin", "default"])

    def test_universes(self):
        self.assertTrue(R.in_universe("eea", "kraken", "hyperliquid"))
        self.assertFalse(R.in_universe("eea", "kraken", "binance"))
        self.assertTrue(R.in_universe("new", "okx", "gate"))
        self.assertTrue(R.in_universe("new", "binance", "kucoin"))
        self.assertFalse(R.in_universe("new", "binance", "gate"))
        self.assertFalse(R.in_universe("new", "kraken", "hyperliquid"))

    def test_bootstrap_p_and_trim(self):
        rng = np.random.default_rng(0)
        self.assertLess(R.boot_p(rng.normal(1.0, 1.0, 300), n_boot=2000), 0.01)
        p0 = R.boot_p(rng.normal(0.0, 1.0, 300) - 0.0, n_boot=2000)
        self.assertTrue(0.0 < p0 < 1.0)
        x = np.arange(30.0)
        self.assertAlmostEqual(R.trimmed_mean(x), np.arange(10.0, 20.0).mean())

    def test_lead_cell_and_verdict(self):
        self.assertEqual(R.lead_cell({(7, 10): 1.0, (14, 20): 2.0, (30, 10): 2.0}), (14, 20))
        self.assertEqual(R.verdict({"a": False, "b": True}, -1.0), "PASS")
        self.assertEqual(R.verdict({"a": False}, 0.1), "WEAK")
        self.assertEqual(R.verdict({"a": False}, -0.1), "NULL")

    def test_tbill_lag(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.csv"
            p.write_text("observation_date,DTB3\n2024-01-01,4.0\n2024-01-03,5.0\n2024-01-04,.\n")
            r = R.tbill_daily(p, [2, 3, 4, 5], t0=T0)     # dates 01-03..01-06, value dated 2 days before
            self.assertTrue(np.allclose(r * 365 * 100, [4.0, 4.0, 5.0, 5.0]))


class TestInputs(unittest.TestCase):
    def test_verify_inputs_detects_a_changed_file(self):
        import tempfile
        from pathlib import Path
        from lab import prereg
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "x.csv").write_text("a\n")
            good = R.sha(d / "x.csv")
            (d / "P.md").write_text(f"text\n```inputs\n{good} x.csv\n```\n")
            self.assertEqual(R.verify_inputs(d / "P.md", root=d), 1)
            (d / "x.csv").write_text("b\n")
            with self.assertRaises(prereg.PreregError):
                R.verify_inputs(d / "P.md", root=d)


class TestMainEndToEnd(unittest.TestCase):
    def test_main_on_a_synthetic_panel_writes_every_output_once(self):
        import json
        import tempfile
        from pathlib import Path
        from lab import prereg
        t0, end = R.T0, R.END
        hours = np.arange(t0, end, H, dtype=np.int64)
        days = np.arange(t0, end, DAY, dtype=np.int64)
        rng = np.random.default_rng(7)
        fund, bars, books = [], [], []
        venues = (("gate", "{b}_USDT", 8), ("hyperliquid", "{b}", 1), ("kraken", "PF_{b}USD", 1))
        for i, b in enumerate(("AAA", "BBB", "CCC")):
            px = 50.0 * np.exp(np.cumsum(rng.normal(0, 0.03, len(days))))
            for j, (v, pat, ih) in enumerate(venues):
                sym = pat.format(b=b)
                settle = ((hours - t0 + ih * H - 1) // (ih * H)) * ih * H + t0
                fund.append(pd.DataFrame({"asset": b + "USDT", "venue": v, "symbol": sym, "hour": hours,
                                          "settle_ms": settle, "rate_per_hour": 2e-5 * (2 - j) + rng.normal(
                                              0, 2e-6, len(hours)), "interval_h": float(ih), "settled": True,
                                          "guard": "pass"}))
                bars.append(pd.DataFrame({"asset": b + "USDT", "venue": v, "symbol": sym, "day": days,
                                          "open": px, "high": px, "low": px, "close": px, "volume": 1.0,
                                          "close_adj": px, "multiplier": 1.0, "kind": "perp", "guard": "pass"}))
                books.append({"venue": v, "kind": "perp", "symbol": sym, "asset": b + "USDT", "buy_10k_bp": 2.0,
                              "sell_10k_bp": 2.0})
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "panel").mkdir()
            (d / "books").mkdir()
            (d / "lane" / "inputs").mkdir(parents=True)
            pd.concat(fund).to_parquet(d / "panel" / "panel_funding_hourly.parquet")
            pd.concat(bars).to_parquet(d / "panel" / "panel_bars_daily.parquet")
            pd.DataFrame(books).to_parquet(d / "books" / "1959.parquet")
            (d / "lane" / "inputs" / "t.csv").write_text("observation_date,DTB3\n2020-12-01,4.0\n")
            (d / "lane" / "PREREG.md").write_text("synthetic\n")
            prereg.freeze(d / "lane" / "PREREG.md")
            saved = {k: getattr(R, k) for k in ("PANEL", "BOOKS", "OUT", "PREREG", "TBILL", "LANE", "BOOT_N")}
            try:
                R.BOOT_N = 200
                R.PANEL, R.BOOKS, R.LANE = d / "panel", d / "books", d / "lane"
                R.OUT, R.PREREG, R.TBILL = d / "lane" / "results", d / "lane" / "PREREG.md", d / "lane" / "inputs" / "t.csv"
                R.GUARD_CACHE.clear()
                self.assertEqual(R.main(["--placebo", "2", "--workers", "1"]), 0)
                with self.assertRaises(SystemExit):
                    R.main(["--placebo", "2", "--workers", "1"])          # the sealed window is read once
            finally:
                for k, v in saved.items():
                    setattr(R, k, v)
                R.GUARD_CACHE.clear()
            out = d / "lane" / "results"
            for f in ("daily.csv", "pairs.csv", "by_venue_pair.csv", "cells.csv", "placebo.csv", "report.json"):
                self.assertTrue((out / f).exists(), f)
            rep = json.loads((out / "report.json").read_text())
            self.assertIn(rep["verdict"], ("PASS", "WEAK", "NULL"))
            self.assertEqual(rep["cells"], 6)
            c = pd.read_csv(out / "cells.csv")
            self.assertEqual(set(c.window), {"history", "sealed"})
            self.assertEqual(set(c.cost_x), {1, 2, 3})
            s = c[(c.window == "sealed") & (c.universe == "all")]
            self.assertTrue((s.days == 91).all())                  # 2026-09-01..11-30


if __name__ == "__main__":
    unittest.main()
