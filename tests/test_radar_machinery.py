"""Known-answer tests of scripts/radar_machinery.py (RADAR2): diffing, classification, the new-instance flag, the
redeemable-asset discount d/W with units and signs, ABI encoding and decoding, the dYdX wind-down watcher, malformed
sources, and the alarms.json merge that must leave the allocator's 'strategies' untouched. No network."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import radar_machinery as rm  # noqa: E402
from lab import allocator  # noqa: E402

NOW = datetime(2026, 12, 28, 6, 23, tzinfo=timezone.utc)


class Diffing(unittest.TestCase):
    def test_page_status_baseline_same_changed_error(self):
        a = rm.page_entry(200, b"<html><body><p>Cooldown 7 days</p></body></html>", "t0")
        b = rm.page_entry(200, b"<html><body><script>x=1</script><p>Cooldown   7 days</p></body></html>", "t1")
        c = rm.page_entry(200, b"<html><body><p>Cooldown 3 days</p></body></html>", "t1")
        bad = rm.page_entry(403, b"", "t1")
        self.assertEqual(rm.page_status(None, a), "baseline")
        self.assertEqual(rm.page_status(a, b), "same")            # scripts and whitespace do not count
        self.assertEqual(rm.page_status(a, c), "changed")
        self.assertEqual(rm.page_status(a, bad), "error")
        self.assertNotEqual(a["sha256"], b["sha256"])             # the raw hash still records the bytes read

    def test_json_key_order_is_not_a_change(self):
        a = rm.page_entry(200, b'{"a": 1, "b": [1, 2]}', "t0")
        b = rm.page_entry(200, b'{"b": [1, 2], "a": 1}', "t1")
        self.assertEqual(a["kind"], "json")
        self.assertEqual(rm.page_status(a, b), "same")

    def test_failed_week_keeps_last_hashes(self):
        a = rm.page_entry(200, b"v1", "t0")
        kept = rm.carry_page(a, rm.page_entry("URLError", b"", "t1"))
        self.assertEqual(kept["text_sha256"], a["text_sha256"])
        self.assertEqual(kept["last_error"], "URLError")
        self.assertEqual(rm.page_status(kept, rm.page_entry(200, b"v1", "t2")), "same")

    def test_new_items_with_and_without_state(self):
        items = [{"id": "a", "date_dt": NOW - timedelta(days=2)}, {"id": "b", "date_dt": NOW - timedelta(days=30)},
                 {"id": "c", "date_dt": None}]
        self.assertEqual([x["id"] for x in rm.new_items(None, items, NOW)], ["a"])      # first run: dated this week
        self.assertEqual([x["id"] for x in rm.new_items(["a", "b"], items, NOW)], ["c"])  # then: not seen last week
        # an old topic bumped back into 'latest' (created before the previous run less a day) is not new
        last_run = NOW - timedelta(days=7)
        self.assertEqual([x["id"] for x in rm.new_items([], items, NOW, since=last_run)], ["a", "c"])

    def test_kraken_lists_perps_only(self):
        body = json.dumps({"instruments": [{"symbol": "PF_FOOUSD", "tradeable": True, "type": "flexible_futures"},
                                           {"symbol": "FF_XBTUSD_270129", "tradeable": True},
                                           {"symbol": "PF_BARUSD", "tradeable": False}]}).encode()
        self.assertEqual([x["id"] for x in rm.parse_kraken(body)], ["PF_FOOUSD"])

    def test_forum_topic_without_ticker_is_covered_by_its_protocol(self):
        body = json.dumps({"topic_list": {"topics": [
            {"id": 7, "slug": "caps", "title": "Risk Stewards: Supply and Borrow Cap Changes on Aave V3",
             "created_at": "2026-12-27T10:00:00Z"},
            {"id": 8, "slug": "onboard", "title": "[ARFC] Onboard fooETH to Aave V3 Core", "created_at": None}]}}).encode()
        t = rm.parse_discourse("aave", body)
        self.assertEqual([x["keys"] for x in t], [["Aave"], ["fooETH"]])       # ARFC is a governance tag
        x = rm.assess(t[0], {"financing": (15, 55, 15 / 55)}, [("M752", "Aave stablecoin lending supply rate")])
        self.assertEqual((x["mechanism"], x["location"], x["covered_by"]), ("financing", "lending", ["M752"]))
        self.assertFalse(x["new_instance"])


class Classification(unittest.TestCase):
    def test_changelog_row_uses_its_own_mechanism(self):
        row = {"mechanism": "liquidity-for-time; forced flow", "venue": "Ethereum / Lido", "category": "lst_lrt",
               "change": "Validator exit queue reaches 744k ETH; stETH trades 30-60 bp below par"}
        mech, loc, rule = rm.changelog_cell(row)
        self.assertEqual((mech, loc), ("time", "lst"))
        self.assertTrue(rule.startswith("changelog:liquidity-for-time"))

    def test_every_changelog_term_maps_to_an_edge_table_row(self):
        import edge_table
        import market_changelog
        self.assertEqual(set(rm.TAX2MECH), set(market_changelog.TAXONOMY))
        self.assertTrue(set(rm.TAX2MECH.values()) <= set(edge_table.MECHS))

    def test_feed_item_uses_mendeleev_rules(self):
        it = rm.parse_protocols(json.dumps([
            {"name": "Foo Restake", "slug": "foo-restake", "category": "Liquid Restaking", "chains": ["Ethereum"],
             "listedAt": int((NOW - timedelta(days=1)).timestamp()), "description": "Restaked ETH token", "tvl": 5e6},
            {"name": "Tiny Restake", "slug": "tiny", "category": "Liquid Restaking", "tvl": 2e5, "listedAt": 1},
            {"name": "Bar Swap", "slug": "bar-swap", "category": "Dexs", "chains": ["Base"], "listedAt": 1,
             "tvl": 9e9}]).encode())
        self.assertEqual([x["id"] for x in it], ["foo-restake"])   # Dexs not watched; under 1 M USD TVL skipped
        x = rm.assess(it[0], {"protocol": (2, 5, 0.4)}, [])
        self.assertEqual((x["mechanism"], x["location"]), ("protocol", "lst"))


class NewInstanceFlag(unittest.TestCase):
    RATES = {"protocol": (2, 5, 0.4), "forced": (5, 37, 5 / 37), "collateral": (0, 0, None)}
    METHODS = [("M1241", "stETH exit-queue discount bought on a DEX and redeemed via Lido"),
               ("M9", "Kraken carry on XBT")]

    def item(self, **kw):
        base = {"mechanism": "protocol", "location": "lst", "keys": ["Foo Restake"], "reach": "both"}
        base.update(kw)
        return rm.assess(base, self.RATES, self.METHODS)

    def test_flag_needs_all_three_conditions(self):
        self.assertTrue(self.item()["new_instance"])
        self.assertEqual(self.item()["row_pass"], "2/5")
        self.assertFalse(self.item(mechanism="forced")["new_instance"])          # 14% < 20%
        self.assertFalse(self.item(mechanism="collateral")["new_instance"])      # no decided round
        self.assertFalse(self.item(keys=["stETH"])["new_instance"])              # M1241 names it
        self.assertFalse(self.item(reach="check")["new_instance"])
        self.assertIn("covered by M1241", self.item(keys=["stETH"])["why_not"])

    def test_cover_match_is_whole_word(self):
        self.assertEqual(rm.covered_by(["XBT"], self.METHODS), ["M9"])
        self.assertEqual(rm.covered_by(["XB"], self.METHODS), [])                # under 3 characters: ignored
        self.assertEqual(rm.covered_by(["ETH"], self.METHODS), [])               # 'stETH' is not the word 'ETH'

    def test_edge_rounds_rates(self):
        rows = [{"cells": "time|lst", "outcome": "PASS"}, {"cells": "time|lst time|dex_spot", "outcome": "FAIL"},
                {"cells": "time|lst", "outcome": "PARTIAL"}, {"cells": "time|lst", "outcome": "OPEN"}]
        k, n, r = rm.row_rates(rows)["time"]
        self.assertEqual((k, n), (1, 3))                                          # PARTIAL is a non-pass, OPEN out
        self.assertAlmostEqual(r, 1 / 3)


class Discount(unittest.TestCase):
    def test_threshold_by_hand(self):
        # hurdle 0.679 x k 1.5 = 1.0185; + cost 17 / W 7 = 2.428571; - f 0; + h 0.593 -> 4.040071 bp per day of wait
        self.assertAlmostEqual(rm.threshold_bp_day(7.0, 17.0), 4.040071, places=5)
        # funding received by the short lowers the bar one for one: f = 1 bp/day -> 3.040071
        self.assertAlmostEqual(rm.threshold_bp_day(7.0, 17.0, 1.0), 3.040071, places=5)

    def test_d_over_w_units_and_signs(self):
        # 1 ETH buys 1.002 stETH, each redeems 1 ETH: d = 1e4 x (1.002 x 1 - 1) = +20 bp; W 10 d -> 2 bp/day
        c = rm.discount_check(1.002, 1.0, 10.0, 12.0)
        self.assertAlmostEqual(c["d_bp"], 20.0, places=6)
        self.assertAlmostEqual(c["d_over_W"], 2.0, places=6)
        self.assertAlmostEqual(c["threshold_bp_day"], 1.0185 + 1.2 + 0.593, places=3)   # 2.8115
        self.assertEqual(c["level"], "OK")
        self.assertEqual(rm.discount_check(1.004, 1.0, 10.0, 12.0)["level"], "ALARM")      # 4.0 > 2.8115
        prem = rm.discount_check(0.998, 1.0, 10.0, 12.0)                                  # a premium: never fires
        self.assertAlmostEqual(prem["d_bp"], -20.0, places=6)
        self.assertEqual(prem["level"], "OK")

    def test_rate_enters_the_discount(self):
        # weETH: 0.9 weETH per ETH at a rate of 1.1112 ETH per weETH -> 1e4 x (0.9 x 1.1112 - 1) = +0.8 bp
        self.assertAlmostEqual(rm.discount_check(0.9, 1.1112, 7.0, 12.0)["d_bp"], 0.8, places=6)

    def test_gas_in_bp(self):
        self.assertAlmostEqual(rm.gas_cost_bp(0.5), 5.0)        # 10 tx x 0.5 USD over 10,000 USD = 5 bp

    def test_lido_wait_and_queue_model(self):
        body = json.dumps({"requestInfo": {"finalizationAt": "2027-01-07T06:23:00.000Z"}}).encode()
        self.assertAlmostEqual(rm.lido_wait_days(body, NOW), 10.0, places=6)
        q = json.dumps([{"date": "2026-10-24", "exit_wait": 0.5}, {"date": "2026-10-25", "exit_wait": 6.33}]).encode()
        self.assertEqual(rm.queue_model_wait(q), ("2026-10-25", 6.33 + 1.0))           # max(6.33, 2) + 1
        q2 = json.dumps([{"date": "2026-10-25", "exit_wait": 0.5}]).encode()
        self.assertEqual(rm.queue_model_wait(q2)[1], 3.0)                               # floor 2 + lag 1


class Abi(unittest.TestCase):
    def test_selectors(self):
        self.assertTrue(rm.enc_get_dy(0, 1, 10 ** 18).startswith("0x5e0d443f"))
        self.assertTrue(rm.enc_query_batch_swap("0x" + "11" * 32, rm.WETH, rm.TOKENS["ezETH"], 1).startswith("0xf84d066e"))

    def test_query_batch_swap_layout(self):
        h = rm.enc_query_batch_swap("0x" + "ab" * 32, rm.WETH, rm.TOKENS["rsETH"], 10 ** 18)[10:]
        w = [h[i:i + 64] for i in range(0, len(h), 64)]
        self.assertEqual(len(w), 7 + 8 + 3)
        self.assertEqual(int(w[1], 16), 0xE0)                    # swaps after the 7-word head
        self.assertEqual(int(w[2], 16), 0x1E0)                   # assets after the 8-word swaps block
        self.assertEqual(w[9], "ab" * 32)                        # poolId
        self.assertEqual(int(w[12], 16), 10 ** 18)               # amount
        self.assertEqual(int(w[13], 16), 0xA0)                   # userData offset inside the step
        self.assertEqual(w[16][-40:], rm.WETH.lower()[2:])

    def test_decoders(self):
        word = lambda x: "%064x" % (x % (1 << 256))
        res = "0x" + word(0x20) + word(2) + word(10 ** 18) + word(-998 * 10 ** 15)
        self.assertEqual(rm.dec_int_array(res), [10 ** 18, -998 * 10 ** 15])
        toks = ["0x" + "1" * 40, "0x" + "2" * 40]
        res = ("0x" + word(0x60) + word(0xC0) + word(7) + word(2) + word(int(toks[0], 16)) + word(int(toks[1], 16))
               + word(2) + word(5 * 10 ** 18) + word(0))
        self.assertEqual(rm.dec_pool_tokens(res), (toks, [5 * 10 ** 18, 0]))
        with self.assertRaises(ValueError):
            rm.dec_uint("0x")                                     # a revert's empty result is not a zero quote


class Malformed(unittest.TestCase):
    def test_list_parsers_reject_wrong_bodies(self):
        for parser in (rm.parse_protocols, rm.parse_pools, rm.parse_gecko, rm.parse_kraken,
                       lambda b: rm.parse_discourse("aave", b)):
            for body in (b"", b"<html>Access Denied</html>", b'{"unexpected": true}'):
                with self.assertRaises(ValueError):
                    parser(body)

    def test_bad_list_week_keeps_state_and_flags_nothing(self):
        orig = (rm.mc.read_rows, rm.get_source, rm.http, rm.LISTS)
        try:
            rm.mc.read_rows = lambda: [{"cid": "C16", "source_url": "https://example.org/ethena", "mechanism":
                                        "liquidity-for-time", "venue": "Ethena", "category": "yield_dollar",
                                        "change": "sUSDe cooldown change", "lab_coverage": "M1191", "candidate": "M1243",
                                        "coverage_status": "new", "owner_reach": "both through DeFi"}]
            rm.get_source = lambda url: (200, b"<html><body>cooldown 1 day</body></html>", url)
            rm.http = lambda url, payload=None: (200, b"<html>Access Denied</html>")
            rm.LISTS = {"coingecko_derivatives": ("https://example.org/list", rm.parse_gecko)}
            prev = {"pages": {"https://example.org/ethena": rm.page_entry(200, b"<html><body>cooldown 7 days</body></html>", "t0")},
                    "lists": {"coingecko_derivatives": {"ids": ["okx"], "sha256": "x"}}}
            state, rec = rm.run_machinery(prev, NOW, {"time": (1, 3, 1 / 3)}, [])
        finally:
            rm.mc.read_rows, rm.get_source, rm.http, rm.LISTS = orig
        self.assertEqual(rec["pages"]["changed"], 1)
        ch = rec["changed"][0]
        self.assertEqual((ch["mechanism"], ch["location"]), ("time", "stable"))
        self.assertEqual(ch["covered_by"], ["M1191", "M1243"])                  # a known instance: not flagged
        self.assertFalse(ch["new_instance"])
        self.assertEqual(state["lists"]["coingecko_derivatives"]["ids"], ["okx"])   # last week's ids kept
        self.assertEqual(rec["new"], [])
        self.assertTrue(any("JSON" in e["error"] or "Expecting" in e["error"] for e in rec["errors"]))


class WindDown(unittest.TestCase):
    def test_final_settlement_markets(self):
        props = [
            {"id": "411", "title": "Wind down FOO-USD and BAR-USD", "status": "PROPOSAL_STATUS_VOTING_PERIOD",
             "voting_end_time": "2026-12-30T12:00:00Z", "summary": "",
             "messages": [{"@type": "/dydxprotocol.clob.MsgUpdateClobPair", "clob_pair": {"id": 90, "status": "STATUS_FINAL_SETTLEMENT"}},
                          {"@type": "/dydxprotocol.clob.MsgUpdateClobPair", "clob_pair": {"id": 91, "status": "STATUS_FINAL_SETTLEMENT"}},
                          {"@type": "/slinky.marketmap.v1.MsgUpdateMarkets", "update_markets": [
                              {"ticker": {"currency_pair": {"Base": "FOO,RAYDIUM,abc", "Quote": "USD"}}},
                              {"ticker": {"currency_pair": {"Base": "BAR", "Quote": "USD"}}}]}]},
            {"id": "412", "title": "Community pool spend", "status": "PROPOSAL_STATUS_VOTING_PERIOD",
             "messages": [{"@type": "/cosmos.distribution.v1beta1.MsgCommunityPoolSpend"}]},
            {"id": "413", "title": "Delist and final settlement of BAZ-USD", "status": "PROPOSAL_STATUS_VOTING_PERIOD",
             "summary": "BAZ-USD", "messages": []}]
        out = rm.winddown_watch(props)
        self.assertEqual([p["id"] for p in out], ["411", "413"])
        self.assertEqual(out[0]["markets"], ["FOO-USD", "BAR-USD"])
        self.assertEqual(out[0]["clob_pairs_final_settlement"], 2)
        self.assertEqual(out[1]["markets"], ["BAZ-USD"])                         # title rule, no message


class AlarmsMerge(unittest.TestCase):
    def test_strategies_and_radar_caps_unchanged(self):
        al = {"schema": "radar-alarms/1", "generated_utc": "2026-12-28T06:30:00Z",
              "strategies": [{"id": "CARRY_KHL", "level": "ALARM"}, {"id": "ORDERLY_CLAMP", "level": "OK"}]}
        now = datetime(2026, 12, 28, 7, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "alarms.json"
            p.write_text(json.dumps(al))
            before = allocator.radar_caps(json.loads(p.read_text()), now)
            mach = {"new_instances": [], "pages": {}, "changed": [], "new": [], "errors": []}
            self.assertTrue(rm.merge_alarms(p, mach, {"level": "OK", "markets": []}, {"level": "OK", "proposals": []}))
            after = json.loads(p.read_text())
        self.assertEqual(after["strategies"], al["strategies"])
        self.assertEqual(after["generated_utc"], al["generated_utc"])
        self.assertEqual(allocator.radar_caps(after, now), before)
        self.assertEqual(before, {"CARRY_KHL": 0.0})
        self.assertEqual(after["machinery"]["level"], "OK")
        self.assertIn("redeemable", after)

    def test_wrong_schema_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "alarms.json"
            p.write_text(json.dumps({"schema": "other"}))
            self.assertFalse(rm.merge_alarms(p, None, {"level": "OK"}, None))
            self.assertEqual(json.loads(p.read_text()), {"schema": "other"})


if __name__ == "__main__":
    unittest.main()
