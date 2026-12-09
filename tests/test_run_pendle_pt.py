import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts import run_pendle_pt as rp

E18 = 10 ** 18


def word(x):
    return "0x" + f"{int(x):064x}"


class Chain:
    """A fake of the four keyless sources. `state[(to, selector)]` is a value or a function of the block."""

    def __init__(self, state=None, prices=None, hist=None):
        self.state, self.prices, self.hist, self.calls = state or {}, prices or {}, hist or {}, 0

    def __call__(self, url, data=None, **kw):
        self.calls += 1
        if "getblocknobytime" in url:
            ts = int(url.split("timestamp=")[1].split("&")[0])
            return 200, {"message": "OK", "result": {"blockNumber": str(ts // 12)}, "status": "1"}
        if "coins.llama.fi" in url:
            key = "ethereum:" + url.split("ethereum:")[1].split("?")[0]
            ts = int(url.split("historical/")[1].split("/")[0])
            p = self.prices.get(key.split(":")[1])
            p = p(ts) if callable(p) else p
            return 200, {"coins": {key: {"price": p, "timestamp": ts}} if p is not None else {}}
        if "historical-data" in url:
            m = url.split("markets/")[1].split("/")[0]
            if m not in self.hist:
                return 404, {"message": "market is unsafe", "statusCode": 404}
            rows = self.hist[m]
            return 200, {"total": len(rows), "results": rows}
        if url == rp.RPC:
            call = json.loads(data)
            to, d, tag = call["params"][0]["to"], call["params"][0]["data"], call["params"][1]
            v = self.state.get((to, d[:10]))
            if v is None:
                return 200, {"error": {"code": 3, "message": "execution reverted"}}
            v = v(int(tag, 16) if tag != "latest" else None) if callable(v) else v
            return (200, {"result": word(v)}) if v is not None else (200, {"error": {"message": "reverted"}})
        return 500, None


def market(**kw):
    u = {"market": "0xm", "issuer": "a", "asset": "usdx-test", "known_failure": 0, "listed": "active=true",
         "flagged": 0, "asset_type": "0", "sy": "0xsy", "pt": "0xpt", "yt": "0xyt", "asset_addr": "0xusdc",
         "yield_token": "0xtok", "expiry_ts": 1_750_000_000, "expiry_utc": "2025-06-15",
         "created_utc": "2025-01-01T00:00:00Z"}
    u.update(kw)
    return u


def chain_for(er, stored, price, ratio=1.0, paused=None):
    return Chain({("0xsy", rp.SEL_DECIMALS): 18, ("0xtok", rp.SEL_DECIMALS): 18,
                  ("0xsy", rp.SEL_EXCHANGE_RATE): int(er * E18), ("0xyt", rp.SEL_PY_STORED): int(stored * E18),
                  ("0xsy", rp.SEL_PREVIEW_REDEEM): int(ratio * E18) if ratio is not None else None,
                  ("0xsy", rp.SEL_PAUSED): paused},
                 prices={"0xtok": price, "0xusdc": 1.0})


class FetchTests(unittest.TestCase):
    def test_fetch_layer(self):
        c = Chain({("0xsy", rp.SEL_EXCHANGE_RATE): int(1.26609e18), ("0xpt", rp.SEL_EXPIRY): 1758758400},
                  prices={"0xabc": 0.0511}, hist={"0xgood": [{"timestamp": "2025-01-01T00:00:00.000Z"}]})
        self.assertEqual(rp.block_at(1730332800, get=c), 1730332800 // 12)
        self.assertAlmostEqual(rp.exchange_rate_at("0xsy", 5, get=c), 1.26609)
        self.assertEqual(rp.pt_expiry("0xpt", get=c), 1758758400)
        self.assertAlmostEqual(rp.price_at("0xAbC", 1, get=c), 0.0511)
        self.assertIsNone(rp.price_at("0xdead", 1, get=c))
        self.assertEqual(rp.history("0xbad", get=c), (404, "market is unsafe", [], 0))
        self.assertEqual(rp.history("0xgood", get=c)[3], 1)

    def test_cache_reads_once(self):
        c = Chain(prices={"0xabc": 2.0})
        with tempfile.TemporaryDirectory() as d:
            g = rp.cached(c, Path(d))
            self.assertEqual(rp.price_at("0xabc", 7, get=g), 2.0)
            self.assertEqual(rp.price_at("0xabc", 7, get=g), 2.0)
            self.assertEqual(c.calls, 1)

    def test_cache_keeps_only_200(self):
        c = Chain()
        with tempfile.TemporaryDirectory() as d:
            g = rp.cached(c, Path(d))
            self.assertEqual(rp.history("0xgone", get=g)[0], 404)
            self.assertEqual(rp.history("0xgone", get=g)[0], 404)
            self.assertEqual(c.calls, 2)                          # a 404 is asked again on resume

    def test_run_refuses_before_the_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "DRAFT.md").write_text("draft")
            with self.assertRaises(SystemExit) as e:
                rp.run(lane)
            self.assertIn("not frozen", str(e.exception))
            self.assertFalse((lane / "results").exists())


class ExitTests(unittest.TestCase):
    def test_index_never_falls_so_a_falling_rate_is_a_loss(self):
        out = rp.exit_value(market(), get=chain_for(er=0.8, stored=1.1, price=1.0))
        self.assertAlmostEqual(out["index"], 1.1)
        self.assertAlmostEqual(out["v1"], 1 / 1.1)     # 1/exchangeRate alone would show 1.25 and hide the loss
        self.assertEqual(out["exit_status"], "ok")

    def test_index_needs_both_reads(self):
        c = chain_for(er=0.8, stored=1.2, price=1.0)
        del c.state[("0xyt", rp.SEL_PY_STORED)]                # pyIndexStored reverts
        out = rp.exit_value(market(), get=c)
        self.assertEqual((out["exit_status"], out["v1"]), ("no index", 0.0))   # not 1/0.8 = 1.25 above par
        self.assertAlmostEqual(out["v2"], 1.0)                 # generous: I = exchangeRate

    def test_frozen_rate_failure_is_seen_through_the_price(self):
        out = rp.exit_value(market(), get=chain_for(er=1.266, stored=1.266, price=0.05))
        self.assertAlmostEqual(out["v1"], 0.05 / 1.266)
        self.assertAlmostEqual(out["v2"], out["v1"])

    def test_missing_price_two_readings(self):
        out = rp.exit_value(market(), get=chain_for(er=1.0, stored=1.0, price=None))
        self.assertEqual((out["v1"], out["exit_status"]), (0.0, "no price"))
        self.assertAlmostEqual(out["v2"], 1.0)          # the accounting value, A x er / I

    def test_rebasing_yield_token_uses_preview_redeem(self):
        out = rp.exit_value(market(), get=chain_for(er=1.05, stored=1.05, price=1.0, ratio=1.05))
        self.assertAlmostEqual(out["v1"], 1.0)

    def test_paused_then_redeemable(self):
        exp = market()["expiry_ts"]
        paused = lambda b: 1 if b * 12 < exp + 86400 else 0   # noqa: E731
        out = rp.exit_value(market(), get=chain_for(er=1.0, stored=1.0, price=1.0, paused=paused))
        self.assertEqual(out["exit_status"], "ok at +168h")
        always = rp.exit_value(market(), get=chain_for(er=1.0, stored=1.0, price=1.0, paused=1))
        self.assertEqual((always["exit_status"], always["v1"]), ("paused 30 days", 0.0))
        self.assertAlmostEqual(always["v2"], 1.0)


class RuleTests(unittest.TestCase):
    def test_entry_first_day_the_filter_holds(self):
        exp = 1_750_000_000
        day = lambda k: __import__("datetime").datetime.fromtimestamp(exp - k * 86400,  # noqa: E731
                                                                       rp.timezone.utc).isoformat()
        rows = [{"timestamp": day(100), "impliedApy": 0.20, "tvl": 1e6},
                {"timestamp": day(99), "impliedApy": 0.12, "tvl": 3e6},
                {"timestamp": day(98), "impliedApy": 0.15, "tvl": 5e6},
                {"timestamp": day(20), "impliedApy": 0.30, "tvl": 9e6}]
        e = rp.book_entry(market(expiry_ts=exp), rows)
        self.assertEqual((round((exp - e[0]) / 86400), e[1], e[3]), (99, 0.12, "filter"))
        self.assertIsNone(rp.book_entry(market(expiry_ts=exp), rows[3:]))
        f = rp.book_entry(market(expiry_ts=exp, flagged=1, created_utc="2020-01-01T00:00:00Z"), [])
        self.assertEqual((round((exp - f[0]) / 86400), f[1], f[3]), (90, 0.08, "flag bound"))
        g = rp.book_entry(market(expiry_ts=exp, created_utc="2020-01-01T00:00:00Z"), rows, unread=True)
        self.assertEqual((round((exp - g[0]) / 86400), g[1], g[3]), (90, 0.08, "bound (history unread)"))

    def test_history_that_errors_keeps_the_market_in_the_book(self):
        exp = 1_750_000_000
        c = chain_for(er=1.0, stored=1.0, price=0.1)
        rec = rp.market_record(market(expiry_ts=exp, created_utc="2020-01-01T00:00:00Z"), c)   # history 404
        self.assertEqual((rec["entry_how"], rec["implied"]), ("bound (history unread)", 0.08))
        self.assertNotEqual(rec["p_yield_7d"], "")             # a hit: the +7 d mark is read
        day = lambda k: __import__("datetime").datetime.fromtimestamp(exp - k * 86400,  # noqa: E731
                                                                       rp.timezone.utc).isoformat()
        c.hist["0xm"] = [{"timestamp": day(99), "impliedApy": 0.12, "tvl": 3e6}]
        short = lambda url, data=None, **kw: ((200, {"total": 5, "results": c.hist["0xm"]})  # noqa: E731
                                              if "historical-data" in url else c(url, data=data))
        rec = rp.market_record(market(expiry_ts=exp, created_utc="2020-01-01T00:00:00Z"), short)
        self.assertEqual(rec["entry_how"], "bound (history unread)")   # 1 row of 5

    def test_decomposition_is_exact(self):
        ps = [dict(rp.position(market(), (1_750_000_000 - 200 * 86400, 0.12), 1.0, v), issuer="a")
              for v in (1.0, 0.98, 0.3)]
        self.assertAlmostEqual(rp.y_bp(ps), rp.y_bp(ps, "r0") - rp.y_bp(ps, "loss"))
        self.assertAlmostEqual(ps[0]["loss"], 0.0)

    def test_truth_table(self):
        null = [1.0 + i / 100 for i in range(101)]          # q05 1.05, q95 1.95
        self.assertEqual(rp.decide(3.0, null, 3.0, null, 3.0, 3.0, 4.0)[0], "PROMISING")
        self.assertEqual(rp.decide(0.5, null, 0.6, null, 0.5, 0.5, 3.0)[0], "CLOSED")
        self.assertEqual(rp.decide(1.5, null, 1.5, null, 1.5, 1.5, 3.0)[0], "OPEN")
        self.assertEqual(rp.decide(3.0, null, 3.0, null, 1.0, 3.0, 4.0)[0], "OPEN")      # carried by its winners
        self.assertEqual(rp.decide(3.0, null, 3.0, null, 3.0, 1.0, 4.0)[0], "OPEN")      # carried by two issuers
        self.assertTrue(rp.decide(1.0, None, 1.0, None, 1.0, 1.0, 1.4)[0].startswith("CLOSED (promised"))
        self.assertEqual(rp.decide(1.0, None, 1.0, None, 1.0, 1.0, 2.0)[0], "OPEN")      # no null, promise above

    def test_null_is_centred_on_the_bar(self):
        exp = 1_750_000_000
        ps = [dict(rp.position(market(), (exp - 150 * 86400, 0.12), 1.0, 1.0), issuer=f"i{k % 30}")
              for k in range(120)]
        draws, q0, m = rp.null_draws(ps, b=4000)
        self.assertTrue(0 < q0 < 1)
        self.assertEqual((m["failed_issuers"], m["s"]), (0, 0.5))
        self.assertAlmostEqual(sum(draws) / len(draws), rp.BAR, delta=0.15)
        self.assertGreater(rp.quantile(draws, 0.95), rp.BAR)
        low = [dict(rp.position(market(), (exp - 150 * 86400, 0.02), 1.0, 1.0), issuer="a")]
        self.assertIsNone(rp.null_draws(low)[0])            # promised below the bar: no null to build

    def test_sparse_hits_widen_the_null(self):
        exp = 1_750_000_000
        ps = [dict(rp.position(market(), (exp - 150 * 86400, 0.12), 1.0, 0.3 if k == 0 else 1.0),
                   issuer="big" if k < 60 else f"i{k}") for k in range(120)]   # one hit among 60 positions
        draws, q0, m = rp.null_draws(ps, b=4000)
        self.assertAlmostEqual(m["s"], 1 / 60)
        self.assertEqual(m["s_null"], 1.0)                     # s = 1/60 could not reach the bar: q0 would be > 1
        self.assertTrue(0 < q0 <= 1)
        self.assertAlmostEqual(sum(draws) / len(draws), rp.BAR, delta=0.2)

    def test_bootstrap_is_paired_and_fixed(self):
        ps = [dict(rp.position(market(), (1_750_000_000 - 100 * 86400, 0.1), 1.0, v), issuer=i)
              for i, v in (("a", 1.0), ("b", 1.0), ("c", 0.2))]
        self.assertEqual(rp.boot(ps, b=50), rp.boot(ps, b=50))


class SummaryTests(unittest.TestCase):
    def test_summary_end_to_end(self):
        exp = 1_750_000_000
        recs = []
        for k in range(40):
            v = 0.05 if k in (3, 4) else 1.0                  # issuer i3 fails on two positions
            recs.append({"market": f"0x{k}", "issuer": f"i{k // 2}", "asset": "a", "known_failure": "1" if k == 3
                         else "0", "listed": "active=true", "flagged": "0", "asset_type": "0",
                         "expiry_utc": "2025-06-15", "expiry_ts": str(exp), "entry_how": "filter",
                         "entry_ts": exp - 120 * 86400, "implied": 0.12, "a0": None, "v1": v,
                         "v2": v if k != 5 else 1.0})
        recs[5]["v1"] = 0.0                                   # a missing price: 0 in reading 1, par in reading 2
        recs.append(dict(recs[0], market="0xlp", issuer="lp", asset_type="1", v1=0.0, v2=0.0))   # LP: out
        out, rows = rp.summarise(recs)
        self.assertEqual(out["n_positions"], 40)
        self.assertEqual(out["n_lp_or_untyped_with_entry"], 1)
        self.assertEqual(out["positions_readings_differ"], 1)
        self.assertAlmostEqual(out["y_book_1x"]["v1"], out["y_promised_1x"] - out["y_loss_1x_v1"])
        self.assertGreater(out["y_without_known_v1"], out["y_book_1x"]["v1"])   # one known failure removed
        self.assertEqual(out["null_v1"]["failed_issuers"], 2)                    # i1 (missing price), i2
        self.assertIn(out["verdict"].split()[0], ("PROMISING", "CLOSED", "OPEN"))
        self.assertEqual([r["year"] for r in rows], ["2025"])


class UniverseTests(unittest.TestCase):
    def test_labels_sharing_a_token_or_asset_merge(self):
        keep = [{"issuer": "maple", "asset": "syrupUSDC", "yield_token": "0x1", "issuer_source": "list protocol"},
                {"issuer": "maple", "asset": "syrupUSDC", "yield_token": "0x1", "issuer_source": "list protocol"},
                {"issuer": "syrup.fi", "asset": "syrupUSDC", "yield_token": "0x2", "issuer_source": "list protocol"},
                {"issuer": "fluid", "asset": "fGHO", "yield_token": "0x3", "issuer_source": "list protocol"},
                {"issuer": "flux", "asset": "fUSDC", "yield_token": "0x4", "issuer_source": "list protocol"},
                {"issuer": "fluid", "asset": "fUSDC2", "yield_token": "0x4", "issuer_source": "list protocol"},
                {"issuer": "solo", "asset": "x", "yield_token": "", "issuer_source": "yield token"}]
        got = [k["issuer"] for k in rp.merge_shared(keep)]
        self.assertEqual(got, ["maple", "maple", "maple", "fluid", "fluid", "fluid", "solo"])
        self.assertTrue(keep[2]["issuer_source"].endswith("(merged: shared token or asset)"))

    def test_universe_rule(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            cols = ["market", "factory", "pt", "created_block", "created_utc", "tx", "listed", "list_name",
                    "list_expiry", "pt_name", "pt_symbol", "hist_status", "hist_message", "hist_days", "hist_start",
                    "hist_end"]
            rows = [("0xa", "active=true", "", "200", ""), ("0xb", "active=true", "", "200", ""),
                    ("0xc", "no", "", "404", "market is unsafe"), ("0xd", "no", "PT-TESTUSD-1JAN2025", "404", "x"),
                    ("0xe", "no", "PT-sUSDe-1JAN2027", "404", "market is unsafe"),
                    ("0xf", "no", "PT-sUSDe-1JAN2025", "404", "market is unsafe")]
            with open(d / "c.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols)
                w.writeheader()
                for m, listed, sym, st, msg in rows:
                    w.writerow({"market": m, "pt": "0xpt" + m[-1], "created_utc": "2024-06-01T00:00:00Z",
                                "listed": listed, "pt_symbol": sym, "hist_status": st, "hist_message": msg})
            lists = {"true": [{"address": "0xa", "name": "sUSDe", "categoryIds": ["stables"], "protocol": "Ethena"},
                              {"address": "0xb", "name": "weETH", "categoryIds": ["eth"], "protocol": "EtherFi"}],
                     "false": []}
            (d / "l.json").write_text(json.dumps(lists))
            acols = ["market", "sy", "pt", "yt", "asset_type", "asset", "asset_symbol", "yield_token", "yield_symbol"]
            with open(d / "a.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=acols)
                w.writeheader()
                for m in "abcdef":
                    w.writerow({"market": "0x" + m, "pt": "0xpt" + m, "sy": "0xsy" + m, "yt": "0xyt" + m,
                                "asset_type": "0", "asset_symbol": "USDC" if m == "c" else "x",
                                "yield_symbol": "aUSDC" if m == "c" else "x"})
            exp = {"0xpt" + m: 1_750_000_000 for m in "abcdf"}
            exp["0xpte"] = 1_800_000_000    # 2027: outside the window
            c = Chain({(k, rp.SEL_EXPIRY): v for k, v in exp.items()})
            u = rp.build_universe(d / "c.csv", d / "l.json", d / "a.csv", d / "u.csv", get=c)
            got = {x["market"]: x for x in u}
            self.assertEqual(sorted(got), ["0xa", "0xc", "0xf"])
            self.assertEqual(got["0xc"]["class_source"], "accounting symbols")
            self.assertEqual(got["0xf"]["issuer"], "ethena")       # the listed market of the same asset
            self.assertEqual(got["0xa"]["issuer_source"], "list protocol")
            self.assertEqual(int(got["0xf"]["flagged"]), 1)


if __name__ == "__main__":
    unittest.main()
