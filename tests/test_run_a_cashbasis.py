import math
import unittest

import numpy as np
import pandas as pd

from scripts import run_a_cashbasis as C
from scripts import run_a_wfcarry as R
from tests.test_run_a_wfcarry import END, ND, T0, base_panel, noisy_prices, synth

DAY, H = R.DAY, R.H
EXP_DAY = 100
EXPIRY = T0 + EXP_DAY * DAY + 8 * H                 # 08:00 UTC on day 100


def spot_frame(asset, venue, symbol, px):
    days = np.arange(T0, END, DAY, dtype=np.int64)[: len(px)]
    return pd.DataFrame({"asset": asset, "venue": venue, "symbol": symbol, "day": days, "close": px,
                         "close_adj": px, "volume": 1.0})


def a_panel(rate=4e-5):
    px = noisy_prices(ND - 1, 5)
    rates = {("gate", "AAA_USDT", "AAAUSDT"): rate}
    fund, bars = synth(rates, {k: px for k in rates})
    perps = R.build_legs(fund, bars, t0=T0, end=END)
    spot = C.spot_legs(spot_frame("AAAUSDT", "kraken_spot", "AAAUSD", px * 1.001), t0=T0, end=END)
    return C.merge_legs(perps, [spot]), fund, bars, px


def b_panel(basis=0.15, perp_rate=0.0, last_day=EXP_DAY):
    px = noisy_prices(ND - 1, 7)
    rates = {("deribit", "AAA_USDC-PERPETUAL", "AAAUSDT"): perp_rate}
    fund, bars = synth(rates, {k: px for k in rates})
    perps = R.build_legs(fund, bars, t0=T0, end=END)
    t = np.arange(T0, END, DAY, dtype=np.int64)[: ND - 1]
    close_at = t + DAY                                # a daily bar's close is at the next 00:00
    tau = (EXPIRY - close_at) / DAY
    dpx = px * np.exp(basis * np.clip(tau, 0, None) / 365.0)
    k = pd.DataFrame({"t": t, "open": dpx, "high": dpx * 1.01, "low": dpx * 0.99, "close": dpx, "volume": 1.0})
    k = k[t + DAY <= T0 + last_day * DAY]
    contracts = pd.DataFrame({"venue": ["deribit"], "symbol": ["AAA-TEST"], "asset": ["AAAUSDT"],
                              "margin": ["inverse"], "expiry_ms": [EXPIRY], "status": ["expired"], "path": ["x"]})
    dn, dv, da, ds, dadj, contracts = C.dated_legs(contracts, t0=T0, end=END, frames={"x": k})
    legs = C.merge_legs(perps, [(dn, dv, da, ds, dadj)])
    di = np.arange(len(perps), len(legs))
    db = C.Dated(legs, di, C.hedge_index(legs, contracts, di), contracts)
    return legs, db, px


class TestBookA(unittest.TestCase):
    def test_spot_leg_is_never_paid_funding_and_unlevered(self):
        legs, _, _, px = a_panel()
        s, h = legs.names.index("kraken_spot|AAAUSD"), legs.names.index("gate|AAA_USDT")
        self.assertTrue(np.all(legs.series[s].cumf == 0))
        cost = np.array([5e-4, 5e-4])
        si, pj = C.pairs_a(legs)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        daily, tr, _ = R.run_book(legs, cost, C.tables_a(legs, cost, si, pj, 14, days), 14, 1)
        self.assertEqual(len(tr), 1)
        self.assertEqual(tr.long.iloc[0], "kraken_spot|AAAUSD")      # long spot
        self.assertEqual(tr.short.iloc[0], "gate|AAA_USDT")          # short perp
        e = int(tr.entry_day.iloc[0])
        val = legs.series[h].val
        want = sum(4e-5 * 24 * val[d] / val[e] for d in range(e, legs.nd - 2)) + 4e-5 * 23 * val[legs.nd - 2] / val[e]
        self.assertAlmostEqual(tr.funding_pnl.iloc[0], want, places=12)   # only the perp's funding
        # net on stake divides by 2 K: the spot is fully paid plus a 1x perp margin
        net = R.net_series(daily, 2, 1)
        self.assertTrue(np.allclose(net, (daily.gross - 2 * daily.cost1) / 2.0))

    def test_only_the_positive_funding_direction_enters(self):
        legs, _, _, _ = a_panel(rate=-4e-5)
        cost = np.array([5e-4, 5e-4])
        si, pj = C.pairs_a(legs)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        tables = C.tables_a(legs, cost, si, pj, 14, days)
        self.assertTrue(all(t.empty for t in tables.values()))
        _, tr, _ = R.run_book(legs, cost, tables, 14, 1)
        self.assertEqual(len(tr), 0)
        legs, _, _, _ = a_panel(rate=4e-5)
        sc = C.score_a(legs, si, pj, cost, 56, 14)
        self.assertEqual(len(sc), 1)
        self.assertEqual(legs.venue[int(sc.lo.iloc[0])], "kraken_spot")
        self.assertAlmostEqual(sc.gross.iloc[0], 4e-5 * 24, places=12)
        self.assertAlmostEqual(sc.net.iloc[0], 4e-5 * 24 - 2 * 1e-3 / 14, places=12)

    def test_no_look_ahead(self):
        legs, fund, bars, px = a_panel()
        cost = np.array([5e-4, 5e-4])
        si, pj = C.pairs_a(legs)
        D = 56
        base = C.score_a(legs, si, pj, cost, D, 14)
        f2 = fund.copy()
        f2.loc[f2.settle_ms >= T0 + D * DAY, "rate_per_hour"] = -0.05      # every settlement at or after D
        perps = R.build_legs(f2, bars, t0=T0, end=END)
        px2 = px * 1.001
        px2[D:] *= 3.0                                                     # spot bars closing after D
        legs2 = C.merge_legs(perps, [C.spot_legs(spot_frame("AAAUSDT", "kraken_spot", "AAAUSD", px2), T0, END)])
        pd.testing.assert_frame_equal(base, C.score_a(legs2, si, pj, cost, D, 14))

    def test_replay_reproduces_run_book(self):
        fund, bars = base_panel()
        legs = R.build_legs(fund, bars, t0=T0, end=END)
        pi, pj = R.all_pairs(legs)
        cost = np.array([4e-4, 6e-4, 5e-4, 7e-4])
        days = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        tables = R.build_tables(legs, cost, pi, pj, 14, days)
        d1, t1, c1 = R.run_book(legs, cost, tables, 14, 10)
        d2, t2, c2 = C.replay(legs, cost, days, 10, *C.r600_hooks(legs, tables, 14))
        self.assertGreater(len(t1), 0)
        cols = ["day", "gross", "funding", "cost1", "held", "unobserved"]
        pd.testing.assert_frame_equal(d1[cols], d2[cols])
        tc = ["asset", "long", "short", "entry_day", "exit_day", "reason", "price_pnl", "funding_pnl", "cost1"]
        pd.testing.assert_frame_equal(t1[tc], t2[tc])
        pd.testing.assert_frame_equal(c1, c2)


class TestBookB(unittest.TestCase):
    def test_orientation_and_basis(self):
        legs, db, _ = b_panel(basis=0.15)
        cost = np.full(len(legs), 5e-4)
        D = 56
        g = C.gaps_b(db, cost, np.arange(len(db)), D, 7)
        self.assertEqual(len(g), 1)
        self.assertAlmostEqual(g.basis.iloc[0], 0.15, places=6)
        self.assertAlmostEqual(g.tau.iloc[0], EXP_DAY - D + 1 / 3, places=9)
        c = C.pick_b(g, cost)
        self.assertEqual(legs.names[int(c.hi.iloc[0])], "deribit|AAA-TEST")        # rich future: short it
        self.assertAlmostEqual(c.net.iloc[0], 0.15 / 365 - 2 * 1e-3 / 28, places=9)
        legs, db, _ = b_panel(basis=-0.15)
        c = C.pick_b(C.gaps_b(db, cost, np.arange(len(db)), D, 7), cost)
        self.assertEqual(legs.names[int(c.lo.iloc[0])], "deribit|AAA-TEST")        # cheap future: long it
        legs, db, _ = b_panel(basis=0.0, perp_rate=2e-5)                            # funding 17.5%/yr, basis 0
        c = C.pick_b(C.gaps_b(db, cost, np.arange(len(db)), D, 7), cost)
        self.assertEqual(legs.names[int(c.lo.iloc[0])], "deribit|AAA-TEST")        # long dated, short perp
        self.assertAlmostEqual(c.gap.iloc[0], -2e-5 * 24 * 365, places=9)

    def test_tau_window(self):
        legs, db, _ = b_panel()
        cost = np.full(len(legs), 5e-4)
        for D, ok in ((EXP_DAY - 13, False), (EXP_DAY - 14, True)):
            g = C.gaps_b(db, cost, np.arange(len(db)), D, 7)
            self.assertEqual(bool(g.eligible.iloc[0]), ok)
            self.assertEqual(len(C.pick_b(g, cost)), int(ok))

    def test_expiry_exit(self):
        legs, db, _ = b_panel()
        cost = np.full(len(legs), 5e-4)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=7)
        daily, tr, _ = C.run_b(db, cost, np.arange(len(db)), days, 7)
        self.assertEqual(len(tr), 1)
        self.assertEqual(tr.reason.iloc[0], "expiry")
        self.assertEqual(int(tr.exit_day.iloc[0]), EXP_DAY - 1)        # first instant with tau <= 2 days
        self.assertGreater(db.tau(0, int(tr.exit_day.iloc[0]) - 1), C.TAU_EXIT)
        self.assertGreater(tr.price_pnl.iloc[0], 0)                    # the premium converged
        self.assertEqual(int(daily[daily.day >= EXP_DAY - 1].held.max()), 0)

    def test_dead_contract_exits(self):
        legs, db, _ = b_panel(last_day=80)                            # bars stop before expiry
        cost = np.full(len(legs), 5e-4)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=7)
        _, tr, _ = C.run_b(db, cost, np.arange(len(db)), days, 7)
        self.assertEqual(tr.reason.iloc[0], "dead")
        self.assertEqual(int(tr.exit_day.iloc[0]), 81)

    def test_no_look_ahead(self):
        legs, db, px = b_panel()
        cost = np.full(len(legs), 5e-4)
        D = 56
        base = C.gaps_b(db, cost, np.arange(len(db)), D, 7)
        db.legs.val[db.di[0], D + 1:] *= 5.0                            # closes after D's instant
        db.legs.cs[db.hp[0], D + 1:] += 1.0                             # funding settled at or after D
        pd.testing.assert_frame_equal(base, C.gaps_b(db, cost, np.arange(len(db)), D, 7))
        db.legs.val[db.di[0], D] *= 1.01                                # the close at D's instant does count
        self.assertNotAlmostEqual(base.basis.iloc[0], C.gaps_b(db, cost, np.arange(len(db)), D, 7).basis.iloc[0])


class TestCosts(unittest.TestCase):
    def books(self):
        rows = []
        for ts in (1, 2):
            for v, s, a, b10 in (("okx", "AAA-USDT-SWAP", "AAAUSDT", 2.0), ("gate", "AAA_USDT", "AAAUSDT", 4.0),
                                 ("gate", "BBB_USDT", "BBBUSDT", np.nan), ("kraken_spot", "AAAUSD", "AAAUSDT", 9.0)):
                rows.append({"ts": ts, "venue": v, "kind": "spot" if v.endswith("_spot") else "perp", "symbol": s,
                             "asset": a, "buy_10k_bp": b10 + ts, "sell_10k_bp": b10 - ts, "buy_50k_bp": b10 * 2,
                             "sell_50k_bp": b10 * 2, "buy_250k_bp": b10 * 5, "sell_250k_bp": b10 * 5})
        return pd.DataFrame(rows)

    def test_perp_costs_match_r600_and_stakes(self):
        px = noisy_prices(ND - 1, 1)
        rates = {("okx", "AAA-USDT-SWAP", "AAAUSDT"): 1e-5, ("gate", "AAA_USDT", "AAAUSDT"): 1e-5,
                 ("binance", "AAAUSDT", "AAAUSDT"): 1e-5, ("gate", "BBB_USDT", "BBBUSDT"): 1e-5,
                 ("hyperliquid", "AAA", "AAAUSDT"): 1e-5}
        fund, bars = synth(rates, {k: px for k in rates})
        legs = R.build_legs(fund, bars, t0=T0, end=END)
        books = self.books()
        want, wsrc = R.leg_costs(legs, books)
        got, imp, src = C.perp_costs(legs, books, "10k")
        np.testing.assert_array_equal(want, got)
        self.assertEqual(list(wsrc), list(src))
        b = legs.names.index("binance|AAAUSDT")
        self.assertAlmostEqual(imp[b], 3e-4)                             # median of OKX 2 bp and Gate 4 bp
        c1m, i1m, _ = C.perp_costs(legs, books, "1m")
        c250, i250, _ = C.perp_costs(legs, books, "250k")
        o = legs.names.index("okx|AAA-USDT-SWAP")
        self.assertAlmostEqual(i1m[o], 2 * i250[o])
        self.assertAlmostEqual(c1m[o], 5e-4 + 2 * i250[o])
        self.assertTrue(math.isnan(got[legs.names.index("gate|BBB_USDT")]))   # thinner than the stake

    def test_spot_and_dated_costs(self):
        legs, _, _, _ = a_panel()
        c, src = C.spot_costs(legs, self.books())
        s = legs.names.index("kraken_spot|AAAUSD")
        self.assertAlmostEqual(c[s], 40e-4 + 9e-4)
        self.assertEqual(src[s], "book")
        dc = C.dated_costs(np.array([7e-4]), np.array([2e-4]), np.array([0]), np.array(["deribit"]))
        self.assertAlmostEqual(dc[0], 3.5e-4 + 4e-4)

    def test_dated_asset_key(self):
        self.assertEqual(C.dated_asset("binance_cm", "BNBUSD_210326", "X:BN"), "BNBUSDT")
        self.assertEqual(C.dated_asset("binance_um", "BTCUSDT_210326", "BTCUSDT"), "BTCUSDT")
        self.assertEqual(C.dated_asset("deribit", "BTC-1JAN21", "BTCUSDT"), "BTCUSDT")


if __name__ == "__main__":
    unittest.main()
