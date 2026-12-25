"""Known-answer tests of lab/redeemlane.py (R942 x_redeem_v1): hand-computed units and signs."""
import unittest

from lab import redeemlane as rl


class Money(unittest.TestCase):
    def test_allowance_and_gas(self):
        # a = 1e4 x 0.0533 x 0.20 / 365 = 0.292055 bp per day
        self.assertAlmostEqual(rl.allowance_bp_per_day(), 0.2920548, places=6)
        # 10 transactions x 0.0005 ETH over a 10 ETH ticket = 0.005 ETH = 5 bp
        self.assertAlmostEqual(rl.gas_bp(0.0005, 10.0), 5.0)
        self.assertAlmostEqual(rl.gas_bp(0.0005, 1.0), 50.0)

    def test_threshold(self):
        # W 10, g 5, c 2: 1.13 x 15 + 2 x 5 + 0.2920548 x 15 = 16.95 + 10 + 4.380822 = 31.330822
        self.assertAlmostEqual(rl.threshold_bp(10.0, 5.0, 2.0), 31.330822, places=5)
        # W 0 (rETH burn): only the buffer: 1.13 x 5 + 1 x 2 + 0.2920548 x 5
        self.assertAlmostEqual(rl.threshold_bp(0.0, 2.0, 1.0), 5.65 + 2.0 + 1.460274, places=5)

    def test_discounts_sign(self):
        # 10.05 stETH for 10 ETH, each redeems 1 ETH: +50 bp (a buyer's gain)
        self.assertAlmostEqual(rl.discount_bp(10.05, 1.0, 10.0), 50.0, places=9)
        # 8.35 wstETH at 1.2 ETH each for 10 ETH: 10.02 ETH of redemption value, +20 bp
        self.assertAlmostEqual(rl.discount_bp(8.35, 1.2, 10.0), 20.0, places=9)
        # a premium is negative: 9.99 tokens at rate 1 for 10 ETH
        self.assertAlmostEqual(rl.discount_bp(9.99, 1.0, 10.0), -10.0, places=9)
        # sell 10 tokens at rate 1, get 9.98 ETH: the seller gives up 20 bp
        self.assertAlmostEqual(rl.sell_discount_bp(9.98, 10.0, 1.0), 20.0, places=9)

    def test_lido_wait_and_escrow(self):
        self.assertEqual(rl.lido_wait(0.0), 3.0)
        self.assertEqual(rl.lido_wait(10.5), 11.5)
        self.assertEqual(rl.escrow_days(rl.ESCROW_SWITCH_TS - 1), 7.0)
        self.assertEqual(rl.escrow_days(rl.ESCROW_SWITCH_TS), 14.0)

    def test_claim_day_with_pauses(self):
        never = lambda u: False  # noqa: E731
        self.assertEqual(rl.claim_day(0, 3.0, never), 3)
        self.assertEqual(rl.claim_day(0, 0.0, never), 1)           # rETH burn: one grid day
        self.assertEqual(rl.claim_day(0, 2.2, never), 3)           # ceil
        self.assertEqual(rl.claim_day(0, 3.0, lambda u: u == 2), 4)
        # paused on 2 and 4: 3 -> 4 (day 2), then day 4 is paused -> 5
        self.assertEqual(rl.claim_day(0, 3.0, lambda u: u in (2, 4)), 5)
        # a 26-day pause starting on day 1 (rsETH 2026-04-19..05-14 style)
        self.assertEqual(rl.claim_day(0, 7.0, lambda u: 1 <= u <= 26), 33)

    def test_payout_and_excess(self):
        self.assertAlmostEqual(rl.payout_eth(10.0, 1.05, 1.04), 10.4)
        self.assertAlmostEqual(rl.payout_eth(10.0, 1.04, 1.05), 10.4)       # no accrual during the wait
        self.assertAlmostEqual(rl.payout_eth(10.0, 1.04, 1.05, 0.18), 8.528)
        # P 10.05 on 10 ETH = +50 bp; costs 2 x (4 + 1) = 10; cash 1.13 x 7 = 7.91 -> 32.09
        self.assertAlmostEqual(rl.excess_b1_bp(10.05, 10.0, 4.0, 2.0, 7), 32.09, places=9)
        # B2: + funding 10 - 2 x 2 x 4.5 - 0.5 x 1.13 x 7 = 32.09 + 10 - 18 - 3.955 = 20.135
        self.assertAlmostEqual(rl.excess_b2_bp(32.09, 10.0, 2.0, 7), 20.135, places=9)

    def test_added_value_tax_verdict(self):
        # two trades of +100 bp on 10 ETH = 0.2 ETH over a 100 ETH stake in one year = 0.2%/yr
        self.assertAlmostEqual(rl.added_value_pct([100.0, 100.0], 10.0, 1.0), 0.2)
        self.assertAlmostEqual(rl.after_tax(1.0), 0.686)
        self.assertEqual(rl.after_tax(-1.0), -1.0)
        ok = {"n": 10, "mean": 5.0, "lo": 1.0, "hi": 9.0}
        self.assertEqual(rl.verdict(ok, 0.6, 5), "PASS")
        self.assertEqual(rl.verdict(ok, 0.4, 5), "NULL")
        self.assertEqual(rl.verdict(ok, 0.6, 4), "INCONCLUSIVE")
        self.assertEqual(rl.verdict({"n": 0}, 0.0, 0), "NO_EVENT")
        self.assertEqual(rl.verdict({"n": 10, "mean": -5.0, "lo": -9.0, "hi": -1.0}, -1.0, 6), "FAIL")


class Episodes(unittest.TestCase):
    def test_gap_rule(self):
        e = rl.episodes([0, 1, 2, 17, 31, 50])
        # 17 - 2 = 15 (14 days without): new; 31 - 17 = 14 (13 days without): same; 50 - 31 = 19: new
        self.assertEqual([e[d] for d in (0, 1, 2, 17, 31, 50)], [0, 0, 0, 1, 1, 2])

    def test_bootstrap_constant_and_order(self):
        b = rl.cluster_bootstrap([5.0] * 6, [0, 0, 1, 1, 2, 2], draws=200)
        self.assertEqual((b["mean"], b["lo"], b["hi"], b["clusters"]), (5.0, 5.0, 5.0, 3))
        b = rl.cluster_bootstrap([1.0, 2.0, 3.0, 10.0], [0, 1, 2, 3], draws=2000)
        self.assertLessEqual(b["lo"], b["mean"])
        self.assertLessEqual(b["mean"], b["hi"])


class Book(unittest.TestCase):
    def _c(self, day, tok, d=50.0, w=3.0):
        return rl.Candidate(day, tok, d, 10.0, w, 10.05, 1.0, 4.0)

    def test_caps(self):
        cands = {0: [self._c(0, t, d=50.0 + i) for i, t in enumerate("ABCDE")]}
        trades = rl.run_book(cands, 10.0, 1.0, lambda c: rl.claim_day(c.day, c.w, lambda u: False),
                             lambda tok, day: 1.0)
        self.assertEqual(len(trades), 4)
        self.assertNotIn("A", {t.token for t in trades})            # the smallest d - k is left out
        # one token on three days with a long wait: at most 2 open
        cands = {d: [self._c(d, "A", w=30.0)] for d in range(3)}
        trades = rl.run_book(cands, 10.0, 1.0, lambda c: rl.claim_day(c.day, c.w, lambda u: False),
                             lambda tok, day: 1.0)
        self.assertEqual([t.entry for t in trades], [0, 1])

    def test_claims_free_capacity_and_money(self):
        cands = {0: [self._c(0, t) for t in "ABCD"], 3: [self._c(3, "E")]}
        trades = rl.run_book(cands, 10.0, 2.0, lambda c: rl.claim_day(c.day, c.w, lambda u: False),
                             lambda tok, day: 1.0)
        self.assertEqual(len(trades), 5)                             # the day-3 claims free the slots
        x = {t.token: t.x for t in trades}
        self.assertAlmostEqual(x["A"], 50.0 - 2 * 5.0 - 1.13 * 3, places=9)


class Stats(unittest.TestCase):
    def test_dk_exact_line(self):
        x = [float(i % 7) for i in range(60)]
        y = [2.0 + 3.0 * v + (0.01 if i % 2 else -0.01) for i, v in enumerate(x)]
        r = rl.dk_ols(y, [[1.0, v] for v in x], [i // 3 for i in range(60)], lags=4)
        self.assertAlmostEqual(r["b"][0], 2.0, places=2)
        self.assertAlmostEqual(r["b"][1], 3.0, places=3)
        self.assertEqual(r["periods"], 20)


if __name__ == "__main__":
    unittest.main()
