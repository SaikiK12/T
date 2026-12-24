"""Known-answer tests for lab/redeem.py (REDEEMDATA): ABI encoding and decoding on hand-built responses, the exact
block search, the pool ranking."""
import unittest

from lab import redeem as R


def w(x: int) -> str:
    return "%064x" % (x % (1 << 256))


class TestAbi(unittest.TestCase):
    def test_selectors(self):
        # well-known 4-byte selectors
        self.assertEqual(R.SEL_AGG3, "0x82ad56cb")
        self.assertTrue(R.enc_get_dy(0, 1, 1).startswith("0x5e0d443f"))
        self.assertTrue(R.enc_get_dy(0, 1, 1, "uint256").startswith("0x556d6e9f"))
        self.assertTrue(R.enc_balance_of("0x01").startswith("0x70a08231"))
        self.assertTrue(R.enc_quote_v2("0x01", "0x02", 5, 100).startswith("0xc6a5026a"))
        self.assertRaises(ValueError, R.enc_get_dy, 0, 1, 1, "int256")

    def test_words(self):
        self.assertEqual(R.word(-1), "f" * 64)
        self.assertEqual(R.addr_word("0xAB"), "0" * 62 + "ab")
        self.assertEqual(R.signed(int("f" * 64, 16)), -1)
        self.assertRaises(ValueError, R.words, "0x1234")

    def test_get_dy_layout(self):
        h = R.enc_get_dy(1, 0, 10**18)
        self.assertEqual(h, "0x5e0d443f" + w(1) + w(0) + w(10**18))

    def test_quote_v2_layout(self):
        a, b = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0"
        h = R.enc_quote_v2(a, b, 10**18, 100)
        self.assertEqual(h, "0xc6a5026a" + "0" * 24 + a[2:].lower() + "0" * 24 + b[2:].lower() + w(10**18) + w(100)
                         + w(0))

    def test_aggregate3_encoding_by_hand(self):
        target = "0x" + "11" * 20
        h = R.enc_aggregate3([(target, "0x12345678")])
        want = ("0x82ad56cb" + w(0x20) + w(1) + w(0x20) + "0" * 24 + "11" * 20 + w(1) + w(0x60) + w(4)
                + "12345678" + "0" * 56)
        self.assertEqual(h, want)

    def test_aggregate3_two_calls_offsets(self):
        h = R.enc_aggregate3([("0x01", "0x" + "ab" * 4), ("0x02", "0x" + "cd" * 36)])
        body = h[10:]
        ws = [int(body[i:i + 64], 16) for i in range(0, 64 * 4, 64)]
        self.assertEqual(ws[:2], [0x20, 2])
        self.assertEqual(ws[2], 0x40)                    # first tuple after two heads
        self.assertEqual(ws[3], 0x40 + 4 * 32 + 32)      # addr, bool, offset, len + 1 padded data word

    def test_aggregate3_decoding_hand_built(self):
        # (bool,bytes)[] = [(true, uint 5), (false, empty)]
        ret = ("0x" + w(0x20) + w(2) + w(0x40) + w(0xC0)
               + w(1) + w(0x40) + w(32) + w(5)
               + w(0) + w(0x40) + w(0))
        self.assertEqual(R.dec_aggregate3(ret), [(True, "0x" + w(5)), (False, "0x")])
        self.assertRaises(ValueError, R.dec_aggregate3, "0x" + w(0x20))

    def test_balancer_deltas_and_pool_tokens(self):
        deltas = "0x" + w(0x20) + w(2) + w(10**18) + w(-990_000_000_000_000_000)
        self.assertEqual(R.dec_int_array(deltas), [10**18, -990_000_000_000_000_000])
        self.assertEqual(R.dec_amount_out("balancer_v2", deltas), 990_000_000_000_000_000)
        bad = "0x" + w(0x20) + w(2) + w(10**18) + w(5)
        self.assertRaises(ValueError, R.dec_amount_out, "balancer_v2", bad)
        pt = ("0x" + w(0x60) + w(0xC0) + w(123) + w(2) + "0" * 24 + "aa" * 20 + "0" * 24 + "bb" * 20
              + w(2) + w(7) + w(9))
        toks, bals = R.dec_pool_tokens(pt)
        self.assertEqual(toks, ["0x" + "aa" * 20, "0x" + "bb" * 20])
        self.assertEqual(bals, [7, 9])
        self.assertEqual(R.dec_amount_out("curve", "0x" + w(42)), 42)
        self.assertEqual(R.dec_amount_out("uniswap_v3", "0x" + w(43) + w(1) + w(2) + w(3)), 43)

    def test_address_array(self):
        h = "0x" + w(0x20) + w(2) + "0" * 24 + "01" * 20 + "0" * 24 + "02" * 20
        self.assertEqual(R.dec_address_array(h), ["0x" + "01" * 20, "0x" + "02" * 20])
        self.assertEqual(R.dec_address("0x" + "0" * 24 + "ff" * 20), "0x" + "ff" * 20)

    def test_balancer_encoding_matches_radar(self):
        from scripts import radar_machinery as rm  # noqa: PLC0415
        pid = "0x596192bb6e41802428ac943d2f1476c1af25cc0e000000000000000000000659"
        a, b = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", "0xbf5495Efe5DB9ce00f80364C8B423567e58d2110"
        self.assertEqual(R.enc_query_batch_swap(pid, a, b, 10**18), rm.enc_query_batch_swap(pid, a, b, 10**18))


class TestMoney(unittest.TestCase):
    def test_sell_amount_and_price(self):
        self.assertEqual(R.sell_amount(1_250_000_000_000_000_000), 8 * 10**18)   # 10 ETH / 1.25 ETH per token
        self.assertEqual(R.sell_amount(None), 10 * 10**18)
        self.assertEqual(R.quote_price(10**18, 998 * 10**15), 0.998)
        self.assertRaises(ValueError, R.quote_price, 0, 1)
        self.assertEqual(R.coverage_share(30, 70), 0.3)
        self.assertIsNone(R.coverage_share(0, 0))


class TestBlockSearch(unittest.TestCase):
    def setUp(self):
        # synthetic chain: 12 s slots with missed slots every 7th and 11th slot
        self.ts = []
        slot, t = 0, 1_000_000
        while len(self.ts) < 5000:
            if slot % 7 != 3 and slot % 11 != 5:
                self.ts.append(t + 12 * slot)
            slot += 1

    def brute(self, t):
        return next(b for b, x in enumerate(self.ts) if x >= t)

    def test_matches_brute_force(self):
        calls = []

        def get_ts(b):
            calls.append(b)
            return self.ts[b]

        for t in range(self.ts[10] - 5, self.ts[4000], 997):
            calls.clear()
            got = R.find_block(t, get_ts, guess=(t - 1_000_000) // 12, bt=12.0, max_block=4999)
            self.assertEqual(got, self.brute(t))
            self.assertGreaterEqual(self.ts[got], t)
            self.assertLess(self.ts[got - 1], t)
            self.assertLessEqual(max(calls), 4999)
            self.assertLess(len(calls), 20)

    def test_exact_timestamp_hit_and_clamp(self):
        t = self.ts[1234]
        self.assertEqual(R.find_block(t, lambda b: self.ts[b], guess=4999, bt=12.0, max_block=4999), 1234)
        seen = []
        R.find_block(self.ts[4990], lambda b: (seen.append(b), self.ts[b])[1], guess=100, bt=1.0, max_block=4995)
        self.assertLessEqual(max(seen), 4995)

    def test_target_after_max_block_raises(self):
        with self.assertRaises(ValueError):
            R.find_block(self.ts[-1] + 100, lambda b: self.ts[b], guess=4990, bt=12.0, max_block=4999)


class TestRanking(unittest.TestCase):
    def test_rank_pools(self):
        bal = {"a": 5, "b": 50, "c": 50, "d": 0, "e": None, "f": 7}
        self.assertEqual(R.rank_pools(bal), ["b", "c", "f"])
        self.assertEqual(R.rank_pools(bal, top=2, min_balance=6), ["b", "c"])
        self.assertEqual(R.rank_pools({"x": 0}), [])

    def test_period_starts(self):
        p = R.period_starts("2022-05-01", "2026-09-30")
        self.assertEqual(p[:3], ["2022-05-01", "2022-07-01", "2022-10-01"])
        self.assertEqual(p[-1], "2026-07-01")
        self.assertEqual(len(p), 18)


if __name__ == "__main__":
    unittest.main()
