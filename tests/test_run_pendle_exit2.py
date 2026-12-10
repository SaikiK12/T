"""R554: the second exit price. Offline: a fake chain and fake lists; no test calls `run` on the real lane (L105)."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts import run_pendle_exit2 as x
from scripts import run_pendle_pt as rp

TOK, USDC, JUNK = "0x" + "a1" * 20, "0x" + "c1" * 20, "0x" + "d1" * 20
V3, V2, CRV, V4 = "0x" + "31" * 20, "0x" + "21" * 20, "0x" + "c3" * 20, "0x" + "44" * 32
BLOCK, TS = 23_000_000, 1_760_000_000


def w(v):
    return "0x" + f"{v:064x}"


def aw(a):
    return "0x" + a[2:].rjust(64, "0")


class Fake:
    """Answers eth_call by (to, selector[, args]) and GeckoTerminal / DefiLlama by token."""

    def __init__(self, pools, prices, calls, decimals, gt_status=200):
        self.pools, self.prices, self.calls, self.dec, self.gt_status = pools, prices, calls, decimals, gt_status
        self.asked, self.data = [], []

    def __call__(self, url, data=None, **kw):
        self.asked.append(url)
        self.data.append(data.decode() if isinstance(data, bytes) else (data or ""))
        if url.startswith("https://api.geckoterminal.com"):
            if self.gt_status != 200:
                return self.gt_status, {"errors": []}
            return 200, {"data": [{"attributes": {"address": a}, "relationships": {"dex": {"data": {"id": d}}}}
                                  for a, d in self.pools]}
        if "coins.llama.fi/prices/historical" in url:
            a = url.split("ethereum:")[1].split("?")[0]
            p = self.prices.get(a)
            return 200, {"coins": {} if p is None else {f"ethereum:{a}": {"price": p}}}
        if url == rp.RPC:
            q = json.loads(data)["params"][0]
            to, d = q["to"].lower(), q["data"]
            if d == rp.SEL_DECIMALS and to in self.dec:
                return 200, {"result": w(self.dec[to])}
            for key, val in self.calls.items():
                if key[0] == to and d.startswith(key[1]) and (len(key) < 3 or key[2] in d[10:]):
                    return 200, {"result": val}
            return 200, {"error": {"code": 3, "message": "execution reverted"}}
        return 404, None


def rec(**kw):
    r = {"market": "0xm", "asset": "X", "entry_ts": TS - 90 * 86400, "implied": 0.1, "asset_type": "0",
         "exit_status": "no price", "exit_ts": TS, "block": BLOCK, "index": 1.0, "ratio": 1.0, "units_k": "0",
         "a0": 1.0, "a_exit": None, "v1": 0.0, "v2": 1.0, "expiry_ts": TS - 3600, "p_yield": None}
    r.update(kw)
    return r


def chain(p_v3=0.95, p_v2=0.90, p_crv=0.97, usdc_price=1.0, pools=None):
    """Three pools selling 1,000 TOK (18 decimals) for USDC (6 decimals) at the given prices, plus a v4 pool."""
    amt = 1000 * 10 ** 18
    calls = {
        (V3, x.SEL_TOKEN0): aw(TOK), (V3, x.SEL_TOKEN1): aw(USDC), (V3, x.SEL_FEE): w(500),
        (x.QUOTER_V2, x.SEL_QUOTE_V3): w(int(p_v3 * 1000 * 10 ** 6)),
        (V2, x.SEL_TOKEN0): aw(USDC), (V2, x.SEL_TOKEN1): aw(TOK),
        (V2, x.SEL_RESERVES): "0x" + f"{int(p_v2 * 10 ** 12 * 10 ** 6):064x}" + f"{10 ** 12 * 10 ** 18:064x}" + "0" * 64,
        (CRV, x.SEL_COINS_U, f"{0:064x}"): aw(USDC), (CRV, x.SEL_COINS_U, f"{1:064x}"): aw(TOK),
        (CRV, x.SEL_DY_I): w(int(p_crv * 1000 * 10 ** 6)),
    }
    del amt
    return Fake(pools if pools is not None else [(V3, "uniswap_v3"), (V2, "uniswap_v2"), (CRV, "curve"),
                                                 (V4, "uniswap-v4-ethereum")],
                {USDC: usdc_price}, calls, {TOK: 18, USDC: 6})


class TestQuotes(unittest.TestCase):
    def test_best_pool_wins_and_v4_is_not_quoted(self):
        s = x.second_price(rec(), {"yield_token": TOK}, chain())
        self.assertEqual(s["how"], "dex quote")
        self.assertEqual(s["dex"], "curve")
        self.assertAlmostEqual(s["p_dex"], 0.97, places=6)
        self.assertEqual(s["n_pools"], 4)
        self.assertEqual(s["n_quoted"], 3)

    def test_v2_constant_product_with_fee(self):
        g = chain(pools=[(V2, "uniswap_v2")])
        s = x.second_price(rec(), {"yield_token": TOK}, g)
        self.assertAlmostEqual(s["p_dex"], 0.90 * 0.997, places=5)   # 1,000 into a 10^12 pool: the fee only

    def test_unpriced_out_token_gives_no_quote(self):
        s = x.second_price(rec(), {"yield_token": TOK}, chain(usdc_price=None))
        self.assertIsNone(s["p_dex"])
        self.assertEqual(s["how"], "no quoted pool")

    def test_only_unsupported_pools(self):
        s = x.second_price(rec(), {"yield_token": TOK}, chain(pools=[(V4, "uniswap-v4-ethereum")]))
        self.assertIsNone(s["p_dex"])
        self.assertEqual(s["how"], "no quoted pool")

    def test_no_pool_listed(self):
        s = x.second_price(rec(), {"yield_token": TOK}, chain(pools=[]))
        self.assertEqual(s["how"], "no pool listed")

    def test_size_follows_the_accounting_value_and_unit(self):
        self.assertAlmostEqual(x.size_tokens(rec(index=1.25)), 800.0)
        self.assertAlmostEqual(x.size_tokens(rec(index=1.0e-12, units_k="12")), 1000.0)
        self.assertAlmostEqual(x.size_tokens(rec(index=2.0, ratio=2.0)), 1000.0)

    def test_value_uses_r551_formula_with_k(self):
        r = rec(index=1.02e-12, units_k="12", ratio=1.0)
        self.assertAlmostEqual(x.v_of(r, 1.02), 1.0)

    def test_zero_output_is_no_quote(self):
        g = chain(p_v2=0.0, pools=[(V2, "uniswap_v2")])
        g.calls[(V2, x.SEL_RESERVES)] = "0x" + f"{1:064x}" + f"{10 ** 40:064x}" + "0" * 64
        s = x.second_price(rec(), {"yield_token": TOK}, g)
        self.assertIsNone(s["p_dex"])
        out = x.readings([rec()], {"0xm": s})[0]
        self.assertEqual((out["v1"], out["v2"]), (0.0, 1.0))

    def test_v3_calldata(self):
        g = chain(pools=[(V3, "uniswap_v3")])
        x.second_price(rec(), {"yield_token": TOK}, g)
        q = [json.loads(d)["params"][0]["data"] for d in g.data if x.QUOTER_V2 in d][0]
        self.assertEqual(q[:10], x.SEL_QUOTE_V3)
        self.assertEqual(len(q), 10 + 5 * 64)
        self.assertEqual(q[10:74], TOK[2:].rjust(64, "0"))
        self.assertEqual(q[74:138], USDC[2:].rjust(64, "0"))
        self.assertEqual(int(q[138:202], 16), 1000 * 10 ** 18)
        self.assertEqual(int(q[202:266], 16), 500)

    def test_curve_stops_at_zero_coin(self):
        g = chain(pools=[(CRV, "curve")])
        g.calls[(CRV, x.SEL_COINS_U, f"{2:064x}")] = w(0)
        s = x.second_price(rec(), {"yield_token": TOK}, g)
        self.assertAlmostEqual(s["p_dex"], 0.97, places=6)

    def test_index_only_unit_needs_its_anchor(self):
        s = x.second_price(rec(index=1.0e-12, units_k="12", units_how="index (no price)"), {"yield_token": TOK},
                           chain(p_v3=50.0, pools=[(V3, "uniswap_v3")]))
        self.assertIsNone(s["p_dex"])
        self.assertTrue(s["how"].startswith("unit unresolved"))
        s = x.second_price(rec(units_how="no decimal gap"), {"yield_token": TOK},
                           chain(p_v3=0.05, pools=[(V3, "uniswap_v3")]))
        self.assertAlmostEqual(s["p_dex"], 0.05, places=6)     # a failure on a measured unit counts
        self.assertAlmostEqual(s["anchor"], 0.05, places=6)

    def test_median_is_a_sensitivity(self):
        s = x.second_price(rec(), {"yield_token": TOK}, chain())
        self.assertAlmostEqual(s["p_median"], 0.95, places=5)
        self.assertEqual(sorted(s["dexes"]), sorted(["uniswap_v3", "uniswap_v2", "curve", "uniswap-v4-ethereum"]))


class TestReadings(unittest.TestCase):
    def test_readings_replace_only_unpriced_book_exits(self):
        recs = [rec(market="a"), rec(market="b"), rec(market="c", exit_status="ok", v1=0.99, v2=0.99, p_yield=0.99),
                rec(market="d", entry_ts="")]
        second = {"a": {"p_dex": 0.5, "how": "dex quote"}, "b": {"p_dex": None, "how": "no quoted pool"},
                  "c": {"p_dex": 0.2, "how": "dex quote"}, "d": {"p_dex": 0.1, "how": "dex quote"}}
        out = {r["market"]: r for r in x.readings(recs, second)}
        self.assertEqual((out["a"]["v1"], out["a"]["v2"]), (0.5, 0.5))
        self.assertEqual((out["b"]["v1"], out["b"]["v2"]), (0.0, 1.0))      # R551's reading 2 kept
        self.assertEqual((out["c"]["v1"], out["c"]["v2"]), (0.99, 0.99))    # DefiLlama's price kept
        self.assertEqual(out["d"]["v1"], 0.0)                               # outside the book: untouched

    def test_gates(self):
        good = [("m", 1.0, 1.005, 0.005)] * 10
        why, bad = x.gates([dict(rec(), v_dex=0.99)], good)
        self.assertEqual(why, [])
        why, bad = x.gates([dict(rec(), v_dex=50.0)], good)
        self.assertEqual(len(bad), 1)
        why, _ = x.gates([], [("m", 1.0, 1.05, 0.05)] * 10)
        self.assertTrue(any("median" in y for y in why))
        why, _ = x.gates([], good[:9])
        self.assertTrue(any("calibration needs" in y for y in why))

    def test_r551_totals_reproduce(self):
        recs = x.load_r551()
        out, _ = rp.summarise(recs)
        self.assertAlmostEqual(out["y_book_1x"]["v1"], -14.358867354949322, places=9)
        self.assertAlmostEqual(out["y_book_1x"]["v2"], 0.8382423063487114, places=9)
        self.assertEqual(out["verdict"], "OPEN")

    def test_no_second_price_leaves_r551_exactly(self):
        recs = x.load_r551()
        out, _ = rp.summarise(x.readings(recs, {}))
        self.assertAlmostEqual(out["y_book_1x"]["v2"], 0.8382423063487114, places=9)
        self.assertAlmostEqual(out["y_book_1x"]["v1"], -14.358867354949322, places=9)


class TestStrict(unittest.TestCase):
    def test_rate_limit_stops_and_revert_passes(self):
        def g_limit(url, data=None, **kw):
            return 200, {"error": {"code": -32005, "message": "rate limit exceeded"}}

        def g_revert(url, data=None, **kw):
            return 200, {"error": {"code": 3, "message": "execution reverted"}}
        x.GT_PAUSE, old = 0.0, x.GT_PAUSE
        try:
            with self.assertRaises(SystemExit):
                x.get_paced(g_limit)(rp.RPC, data=b"{}")
            self.assertEqual(x.get_paced(g_revert)(rp.RPC, data=b"{}")[0], 200)
            self.assertEqual(x.get_paced(lambda u, data=None, **k: (404, None))(x.GT.format(a=TOK))[0], 404)
            with self.assertRaises(SystemExit):
                x.get_paced(lambda u, data=None, **k: (429, None))(x.GT.format(a=TOK))
            with self.assertRaises(SystemExit):
                x.get_paced(lambda u, data=None, **k: (200, {"jsonrpc": "2.0"}))(rp.RPC, data=b"{}")
            with self.assertRaises(SystemExit):
                x.get_paced(lambda u, data=None, **k: (500, None))("https://coins.llama.fi/prices/historical/1/x")
        finally:
            x.GT_PAUSE = old

    def test_run_refuses_an_unfrozen_lane(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                x.run(lane=Path(d), get=lambda *a, **k: (500, None))


if __name__ == "__main__":
    unittest.main()
