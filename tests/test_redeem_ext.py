"""Known-answer tests for lab/redeem_ext.py (REDEEMEXT): ABI encoding of the three quoters, log decoding on
hand-built logs, v4 hook flags and token amounts, the cross-venue pool ranking."""
import unittest

from lab import redeem as R
from lab import redeem_ext as X
from lab.waitprice import selector


def w(x: int) -> str:
    return "%064x" % (x % (1 << 256))


def a(x: str) -> str:
    return "0" * 24 + x.lower().replace("0x", "")


WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
WSTETH = "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0"
POOL = "0x" + "ab" * 20


class TestQuoterEncoding(unittest.TestCase):
    def test_v4_quote_layout(self):
        h = X.enc_v4_quote(X.NATIVE_V4, WSTETH, 100, 1, X.NATIVE_V4, False, 10**18)
        sel = selector("quoteExactInputSingle(((address,address,uint24,int24,address),bool,uint128,bytes))")
        self.assertEqual(h, sel + w(0x20) + a(X.NATIVE_V4) + a(WSTETH) + w(100) + w(1) + a(X.NATIVE_V4) + w(0)
                         + w(10**18) + w(0x100) + w(0))
        self.assertEqual(sel, "0xaa9d21cb")
        self.assertRaises(ValueError, X.enc_v4_quote, X.NATIVE_V4, WSTETH, 100, 1, X.NATIVE_V4, True, 1 << 128)
        self.assertEqual(X.dec_v4_quote("0x" + w(807098474854813279) + w(123456)), 807098474854813279)

    def test_v4_negative_spacing_word(self):
        self.assertEqual(X.enc_v4_tick_liquidity("0x" + "11" * 32, -10)[-64:], "f" * 63 + "6")

    def test_bal3_query_layout(self):
        h = X.enc_bal3_query_exact_in(POOL, WETH, WSTETH, 10**18)
        sel = selector("querySwapSingleTokenExactIn(address,address,address,uint256,address,bytes)")
        self.assertEqual(h, sel + a(POOL) + a(WETH) + a(WSTETH) + w(10**18) + a(X.NATIVE_V4) + w(0xC0) + w(0))
        h5 = X.enc_bal3_query_exact_in(POOL, WETH, WSTETH, 10**18, with_sender=False)
        self.assertEqual(h5[10:], a(POOL) + a(WETH) + a(WSTETH) + w(10**18) + w(0xA0) + w(0))

    def test_fluid_encodings(self):
        dex = "0x0B1a513ee24972DAEf112bC777a5610d4325C9e7"
        self.assertEqual(X.enc_fluid_estimate(dex, False, 10**18),
                         selector("estimateSwapIn(address,bool,uint256,uint256)") + a(dex) + w(0) + w(10**18) + w(0))
        self.assertEqual(X.enc_fluid_swap_in_dead(True, 5),
                         selector("swapIn(bool,uint256,uint256,address)") + w(1) + w(5) + w(0) + a(X.ADDRESS_DEAD))
        # revert data seen on 2026-12-24 at block 24,500,000 (ETH -> wstETH, 1 ETH in)
        self.assertEqual(X.SEL_FLUID_SWAP_RESULT, "0xb3bfda99")
        self.assertEqual(X.dec_fluid_swap_result("0xb3bfda99" + w(0x0b51c892c1bdeb00)), 815653540172000000)
        self.assertRaises(ValueError, X.dec_fluid_swap_result, "0x4bdace13" + w(1))


class TestLogs(unittest.TestCase):
    def test_v4_initialize(self):
        pid = "0x" + "12" * 32
        lg = {"topics": [X.T_V4_INIT, pid, "0x" + a(X.NATIVE_V4), "0x" + a(WSTETH)],
              "data": "0x" + w(100) + w(1) + a("0x" + "00" * 18 + "00c0") + w(1 << 96) + w(-5), "blockNumber": "0x10"}
        d = X.dec_v4_initialize(lg)
        self.assertEqual((d["pool_id"], d["currency0"], d["currency1"], d["fee"], d["tick_spacing"], d["tick"],
                          d["block"]), (pid, X.NATIVE_V4, WSTETH.lower(), 100, 1, -5, 16))
        self.assertEqual(d["hooks"], "0x" + "00" * 18 + "00c0")
        self.assertEqual(X.T_V4_INIT, "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438")

    def test_bal3_pool_registered(self):
        # head: offset, swapFee, pauseWindowEnd, 3 role accounts, 10 hook bools + hooksContract, 4 bools = 21 words
        hooks = "0x" + "77" * 20
        head = [21 * 32, 10**14, 123, 0, 0, 0] + [1, 0, 0, 0, 1, 0, 0, 0, 0, 0] + [int(hooks, 16)] + [0, 0, 0, 0]
        toks = [2] + [int(WETH, 16), 0, 0, 0] + [int(WSTETH, 16), 1, int("0x" + "99" * 20, 16), 1]
        lg = {"topics": [X.T_BAL3_REG, "0x" + a(POOL), "0x" + a("0x" + "fa" * 20)],
              "data": "0x" + "".join(w(x) for x in head + toks), "blockNumber": "0x1"}
        d = X.dec_bal3_pool_registered(lg)
        self.assertEqual(d["pool"], POOL)
        self.assertEqual([t["token"] for t in d["tokens"]], [WETH.lower(), WSTETH.lower()])
        self.assertEqual(d["tokens"][1]["token_type"], 1)
        self.assertTrue(d["tokens"][1]["pays_yield_fees"])
        self.assertEqual(d["hooks_contract"], hooks)
        self.assertEqual(d["hook_flags"][:5], [True, False, False, False, True])
        self.assertEqual(X.T_BAL3_REG, "0xbc1561eeab9f40962e2fb827a7ff9c7cdb47a9d7c84caeefa4ed90e043842dad")

    def test_fluid_deployed(self):
        # the factory log of DEX 1 at block 21,016,132 (topics as returned by the RPC on 2026-12-24)
        lg = {"topics": ["0x3fecd5f7aca6136a20a999e7d11ff5dcea4bd675cb125f93ccd7d53f98ec57e4",
                         "0x" + a("0x0b1a513ee24972daef112bc777a5610d4325c9e7"), "0x" + a(WSTETH),
                         "0x" + a(X.NATIVE_FLUID)], "data": "0x" + w(1), "blockNumber": hex(21016132)}
        d = X.dec_fluid_dex_deployed(lg)
        self.assertEqual((d["dex"], d["dex_id"], d["token0"], d["token1"], d["block"]),
                         ("0x0b1a513ee24972daef112bc777a5610d4325c9e7", 1, WSTETH.lower(), X.NATIVE_FLUID, 21016132))
        self.assertRaises(ValueError, X.dec_fluid_dex_deployed, {**lg, "topics": [X.T_V4_INIT] + lg["topics"][1:]})


class TestV4State(unittest.TestCase):
    def test_hook_flags(self):
        self.assertTrue(X.v4_swap_pricing_unchanged(X.NATIVE_V4, 100))
        self.assertFalse(X.v4_swap_pricing_unchanged(X.NATIVE_V4, X.DYNAMIC_FEE))
        before_swap = "0x" + "%040x" % (1 << 7)
        self.assertFalse(X.v4_swap_pricing_unchanged(before_swap, 100))
        liq_only = "0x" + "%040x" % ((1 << 11) | (1 << 13))         # beforeAddLiquidity + beforeInitialize
        self.assertTrue(X.v4_swap_pricing_unchanged(liq_only, 100))
        self.assertTrue(X.v4_hook_flags(liq_only)["before_initialize"])

    def test_pool_id_and_bitmap(self):
        pid = X.v4_pool_id(X.NATIVE_V4, WSTETH, 100, 1, X.NATIVE_V4)
        self.assertEqual(len(pid), 66)
        self.assertEqual(X.v4_ticks_from_bitmap(-1, (1 << 255) | 1, 10), [-2560, -10])
        self.assertEqual(X.v4_word_range(1), (-3466, 3465))

    def test_amounts_full_range(self):
        # one position over [-100, 100] with L = 1e18 at price 1 (tick 0): token0 = L(1 - 1/s(100)), token1 = same
        L = 10**18
        a0, a1 = X.v4_amounts(1 << 96, 0, L, {-100: L, 100: -L})
        s = 1.0001 ** 50
        self.assertAlmostEqual(a0 / L, 1 - 1 / s, places=12)
        self.assertAlmostEqual(a1 / L, 1 - 1 / s, places=12)


class TestRanking(unittest.TestCase):
    def test_cross_venue_top3(self):
        bal = {"x:uniswap_v3:0x1": 50, "x:balancer_v3:0x2": 500, "x:uniswap_v4:0x3": 300, "x:curve:0x4": 400,
               "x:fluid:0x5": 0}
        self.assertEqual(R.rank_pools(bal, 3), ["x:balancer_v3:0x2", "x:curve:0x4", "x:uniswap_v4:0x3"])
        self.assertEqual(R.rank_pools(bal, 3, min_balance=450), ["x:balancer_v3:0x2"])

    def test_bal3_token_info(self):
        # tokens [WETH, wstETH], tokenInfo 2 x 3 words, balancesRaw [7, 9], lastLive [1, 2]
        head = [0x80, 0x100, 0x1C0, 0x240]
        body = [2, int(WETH, 16), int(WSTETH, 16), 2, 0, 0, 0, 0, 0, 0, 2, 7, 9, 2, 1, 2]
        toks, bals = X.dec_bal3_pool_token_info("0x" + "".join(w(x) for x in head + body))
        self.assertEqual(toks, [WETH.lower(), WSTETH.lower()])
        self.assertEqual(bals, [7, 9])

    def test_quarter(self):
        self.assertEqual(X.quarter("2026-04-18"), "2026Q2")


if __name__ == "__main__":
    unittest.main()
