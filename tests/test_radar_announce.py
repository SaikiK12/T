"""Known-answer tests for scripts/radar_announce.py: classifier, dates and notice, page hashes, formula predictions,
R620's kill rule and the alarm schema (ANNOUNCE unit, 2026-12-22). No network."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import radar_announce as ra  # noqa: E402
from lab import funding_math as fm  # noqa: E402

UTC = timezone.utc


class Classifier(unittest.TestCase):
    CASES = {
        "funding": (["Bitget to adjust funding rate interval for MIRAUSDT perpetual futures",
                     "Important Updates on Funding Rate Calculation of TradFi Perpetual Contracts During Off-Hours",
                     "Orderly will widen cap_ir on most perpetual markets",
                     "KuCoin Futures to Adjust the Base Interest Rate for Stock-Index Perpetual Contracts",
                     "Kraken Derivatives: changes to the premium index of PF_ perpetuals"],
                    ["Funding your derivatives account", "Bitcoin (BTC) Funding Maintenance",
                     "Binance Margin Will Adjust Interest Rates for Borrowing", "Arcus Foundation Funding round"]),
        "fees": (["Update to the futures trading fee schedule", "Maker rebates for VIP tiers on perpetual futures",
                  "Hyperliquid fee tiers change for perps"],
                 ["Adjustment of withdrawal fees for ETH on Ethereum",
                  "Binance Adds New JPY Spot Trading Pairs and Launches Zero Maker Fee Promotion",
                  "Africa Exclusive: Enjoy Zero Fees on Eligible USDC Trading Pairs on Binance P2P"]),
        "margin": (["Update on the Margin Tiers of USDⓈ-M Perpetual Contracts (2026-12-26)",
                    "Binance Will Add 3 bStocks Tokenized Securities as Collateral Assets - 2026-12-23",
                    "KuCoin Futures Will Adjust the Maximum Leverage and Risk Limit of Multiple Perpetual Contracts",
                    "Portfolio margin is now live for all accounts"],
                   ["New margin pairs and higher leverage for xStocks on Kraken Pro",
                    "Binance Margin Will Delist BTC/ABC Cross Margin Pairs", "WTIC is available for trading!"]),
        "listing": (["KuCoin Futures Will Delist 5 Perpetual Contracts and Related Services (2026-12-25)",
                     "Binance Futures Will Launch USDⓈ-Margined ZAMAUSDT Perpetual Contract",
                     "dYdX proposal 410: Wind down LDO-USD, PEPE-USD and SUI-USD markets", "New Perp Listing",
                     "Market Delisting"],
                    ["OKX to delist ACE spot trading pairs",
                     "Transition the dYdX Grants Program to the Foundation and Wind Down dYdX Grants Ltd.",
                     "WTIC is available for trading!", "Earn up to 3.5% APY on your idle assets with the EURC Vault"]),
    }

    def test_positive_and_negative_per_category(self):
        for cat, (pos, neg) in self.CASES.items():
            for t in pos:
                self.assertIn(cat, ra.classify_item(t), t)
            for t in neg:
                self.assertNotIn(cat, ra.classify_item(t), t)

    def test_title_decides_over_a_listing_notice_spec_table(self):
        body = "Funding fee settlement interval: 4 hours. Capped funding rate +2.00%. Leverage and margin tiers apply."
        self.assertEqual(ra.classify_item("Binance Futures Will Launch USDⓈ-Margined XYZUSDT Perpetual Contract", body),
                         ["listing"])
        self.assertEqual(ra.classify_item("Notice", body), ["funding", "margin"])     # body only when the title is mute

    def test_spot_only_title_stays_out(self):
        self.assertEqual(ra.classify_item("OKX to delist ACE spot trading pairs", "funding rate cap 2%"), [])


class Dates(unittest.TestCase):
    def test_cued_body_date_with_time(self):
        pub = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
        body = ("Binance constantly reviews its products. Effective from 2026-12-03 03:30 (UTC), Binance Futures will "
                "make adjustments to the Premium Index component of the funding rate calculation.")
        eff = ra.effective_date("Important Updates on Funding Rate Calculation (2026-12-01)", body, pub)
        self.assertEqual(eff, datetime(2026, 12, 3, 3, 30, tzinfo=UTC))
        self.assertEqual(ra.notice_days(pub, eff), 1.7)          # 41.5 h

    def test_title_date_and_month_names(self):
        pub = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
        self.assertEqual(ra.effective_date("KuCoin Futures Will Delist 5 Perpetual Contracts (2026-12-25)", "", pub),
                         datetime(2026, 12, 25, tzinfo=UTC))
        self.assertEqual(ra.effective_date("x", "The new rule goes live on Dec 28, 2026 at 08:00 UTC.", pub),
                         datetime(2026, 12, 28, 8, 0, tzinfo=UTC))
        self.assertEqual(ra.effective_date("x", "Starting 29 December 2026, funding settles hourly.", pub),
                         datetime(2026, 12, 29, tzinfo=UTC))

    def test_utc_offset_and_past_dates(self):
        pub = datetime(2026, 12, 20, tzinfo=UTC)
        self.assertEqual(ra.effective_date("x", "takes effect at 2026-12-25 16:00 (UTC+8)", pub),
                         datetime(2026, 12, 25, 8, 0, tzinfo=UTC))
        body = "After the update of 2026-06-01, the next change will take effect on 2026-12-28."
        self.assertEqual(ra.effective_date("x", body, pub), datetime(2026, 12, 28, tzinfo=UTC))

    def test_notice(self):
        self.assertIsNone(ra.notice_days(None, datetime(2026, 12, 1, tzinfo=UTC)))
        self.assertEqual(ra.notice_days(datetime(2026, 12, 1, 12, tzinfo=UTC), datetime(2026, 12, 1, tzinfo=UTC)), 0.0)
        self.assertEqual(ra.notice_days(datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 8, 12, tzinfo=UTC)), 7.5)

    def test_contracts(self):
        names, coins = ra.contracts("Delist PF_XBTUSD, PERP_SOL_USDC, MIRAUSDT, XBTUSDTM, LDO-USD and ETH-PERP")
        self.assertEqual(coins, ["BTC", "ETH", "LDO", "MIRA", "SOL"])
        self.assertIn("PF_XBTUSD", names)


class Pages(unittest.TestCase):
    def test_html_and_markdown_normalisation(self):
        a = "<html><head><title>t</title></head><body><script>var build='1';</script><p>Funding  rate</p></body></html>"
        b = "<html><head><title>u</title></head><body><script>var build='2';</script><p>Funding rate</p></body></html>"
        self.assertEqual(ra.page_text(a), "Funding rate")
        self.assertEqual(ra.sha(ra.page_text(a)), ra.sha(ra.page_text(b)))
        self.assertEqual(ra.page_text("# Funding\n\n  rate  \n"), "# Funding rate")

    def test_ld_json_article(self):
        h = ('<!DOCTYPE html><html><head><script type="application/ld+json">{"@context":"x","@graph":[{"@type":'
             '"Article","headline":"Fees","datePublished":"2026-12-18","articleBody":"Fee details"}]}</script>'
             '</head><body>menu</body></html>')
        self.assertEqual(ra.page_text(h), "Fees 2026-12-18 Fee details")

    def test_diff_new_since_last_state(self):
        h1, h2 = ra.sha("one"), ra.sha("two")
        self.assertEqual(ra.page_diff(None, h1), "baseline")
        self.assertEqual(ra.page_diff({"sha256": h1}, h1), "same")
        self.assertEqual(ra.page_diff({"sha256": h1}, h2), "changed")
        items = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        self.assertEqual([x["id"] for x in ra.new_items(items, ["a", "c"])], ["b"])
        self.assertEqual(len(ra.new_items(items, None)), 3)


class Predictions(unittest.TestCase):
    def test_defaults_equal_funding_math(self):
        for v in ("kraken", "hyperliquid", "orderly", "extended", "pacifica", "binance", "okx", "dydx", "deribit"):
            for p in (-0.0004, -0.0002, 0.0, 0.0001, 0.0008):
                self.assertAlmostEqual(ra.venue_daily(v, p), fm.daily_rate(v, p), places=12, msg=(v, p))

    def test_kraken_adds_interest_term_closes_carry_khl(self):
        # Kraken adds 0.01%/8h: at a zero premium the Kraken long pays 24 x 0.0001/8 = 3 bp/day, as much as the
        # Hyperliquid short collects, so CARRY_KHL's structural part goes from 3.0 to 0.
        r = {x["pair"]: x for x in ra.predict("kraken", {"interest_8h": 0.0001})}["CARRY_KHL"]
        self.assertAlmostEqual(r["structural"]["before"], 3.0, places=9)
        self.assertAlmostEqual(r["structural"]["after"], 0.0, places=9)
        self.assertTrue(r["closes"])
        self.assertEqual(r["structural"]["realised_range"], [-2.22, -3.12])       # 0.74 and 1.04 x -3.0
        self.assertAlmostEqual(r["ref"]["delta"], -3.0, places=9)                 # 9 -> 6 bp/day at -0.02%/8h

    def test_orderly_cap_ir_to_005_closes_r620(self):
        # p = -0.02%/8h: Orderly long now pays p + 0.01% = -0.01% (-3 bp/day), Extended short collects 0.01% (+3):
        # gap 6 bp/day. With cap_ir 0.05% the Orderly long pays the full 0.01% floor: gap 0.
        r = {x["pair"]: x for x in ra.predict("orderly", {"band": 0.0005})}
        self.assertAlmostEqual(r["ORDERLY_CLAMP"]["ref"]["before"], 6.0, places=9)
        self.assertAlmostEqual(r["ORDERLY_CLAMP"]["ref"]["after"], 0.0, places=9)
        self.assertTrue(r["ORDERLY_CLAMP"]["closes"])
        self.assertTrue(r["class clamp gap: orderly > pacifica"]["closes"])
        self.assertNotIn("CARRY_KHL", r)

    def test_parameters_and_end_to_end(self):
        self.assertEqual(ra.parameters("Orderly will widen cap_ir to 0.05% on all markets")["band"], 0.0005)
        self.assertEqual(ra.parameters("the interest rate will be set to 0.01% per 8 hours")["interest_8h"], 0.0001)
        p = ra.parameters("The funding rate settlement interval will change from 8 hours to 4 hours.")
        self.assertEqual((p["interval_from_h"], p["interval_h"]), (8.0, 4.0))
        it = ra.enrich({"venue": "kraken", "source": "rss", "id": "x", "url": "", "published": "2027-01-05T00:00:00Z",
                        "title": "Kraken Derivatives adds an interest rate to the funding rate formula",
                        "body": "The interest rate will be set to 0.01% per 8 hours, effective from 2027-01-15 08:00 UTC.",
                        "tags": ""})
        self.assertEqual(it["categories"], ["funding"])
        self.assertEqual(it["funding_math"]["function"], "kraken_rate")
        self.assertEqual((it["effective"], it["notice_days"]), ("2027-01-15T08:00Z", 10.3))
        pr = {x["pair"]: x for x in it["predicted"]}
        self.assertTrue(pr["CARRY_KHL"]["closes"])

    def test_a_venue_dropping_its_interest_opens_a_design_gap(self):
        r = {x["pair"]: x for x in ra.predict("bitget", {"interest_8h": 0.0})}
        o = r["opportunity: long bitget / short hyperliquid"]
        self.assertEqual((o["structural"]["before"], o["structural"]["after"], o["opens"]), (0.0, 3.0, True))
        self.assertFalse(r["opportunity: long hyperliquid / short bitget"]["closes"])
        al = ra.alarms([{"venue": "bitget", "title": "t", "url": "u", "effective": None, "notice_days": None,
                         "categories": ["funding"], "predicted": list(r.values())}], [], None, None, "now")
        self.assertEqual([o["pair"] for o in al["opportunities"]], ["opportunity: long bitget / short hyperliquid"])

    def test_interval_change_on_a_scaled_venue_moves_nothing_at_the_floor(self):
        self.assertAlmostEqual(ra.venue_daily("okx", 0.0, {"interval_h": 4.0}), ra.venue_daily("okx", 0.0), places=12)


class KillAndAlarms(unittest.TestCase):
    BASKET = [f"PERP_C{i}_USDC" for i in range(25)]

    def rows(self, n_wide, cap=0.0005, missing=0):
        out = []
        for i, s in enumerate(self.BASKET):
            r = {"symbol": s, "status": "ACTIVE", "cap_ir": cap if i < n_wide else 0.0001}
            if i >= 25 - missing:
                r.pop("cap_ir")
            out.append(r)
        return out

    def test_kill_rule(self):
        self.assertFalse(ra.kill_rule(self.rows(0), self.BASKET)["met"])
        self.assertFalse(ra.kill_rule(self.rows(12), self.BASKET)["met"])               # 12 of 25: not most
        self.assertTrue(ra.kill_rule(self.rows(13), self.BASKET)["met"])
        self.assertTrue(ra.kill_rule(self.rows(13, cap=0.00025), self.BASKET)["met"])   # at the threshold
        self.assertFalse(ra.kill_rule(self.rows(13, cap=0.0002), self.BASKET)["met"])
        k = ra.kill_rule(self.rows(0, missing=3), self.BASKET)
        self.assertEqual((len(k["unknown"]), k["widened"], k["met"]), (3, [], False))
        delisted = [dict(r, status="DELISTED") if i < 20 else r for i, r in enumerate(self.rows(25))]
        k = ra.kill_rule(delisted, self.BASKET)
        self.assertEqual((k["listed"], len(k["widened"]), k["met"]), (5, 5, True))

    def test_orderly_docs_table_second_source(self):
        md = ("| Perp Market | Interval | Cap Funding | Floor Funding | Interest Rate | Cap IR | Floor IR |\n| - | - |\n"
              "| AAVE | 8 hours | 0.7500% | -0.7500% | 0.01000% | 0.01% | -0.01% |\n"
              "| UNI | 8 hours | 2.00% | -2.00% | 0.01000% | 0.02% | -0.02% |\n")
        docs = ra.orderly_docs_cap_ir(ra.page_text(md))
        self.assertEqual(docs, {"AAVE": 0.0001, "UNI": 0.0002})
        rows = [{"symbol": "PERP_AAVE_USDC", "cap_ir": 0.0001}, {"symbol": "PERP_UNI_USDC", "cap_ir": 0.0005}]
        self.assertEqual(ra.docs_check(rows, ["PERP_AAVE_USDC", "PERP_UNI_USDC", "PERP_XYZ_USDC"], docs),
                         {"compared": 2, "agree": 1, "disagree": [["UNI", 0.0005, 0.0002]]})

    def check_schema(self, al):
        self.assertEqual(al["schema"], ra.SCHEMA)
        self.assertEqual(set(al["levels"]), {"KILL", "ALARM", "REVIEW", "OK"})
        self.assertIsInstance(al["opportunities"], list)
        self.assertEqual([e["id"] for e in al["strategies"]], ["CARRY_KHL", "ORDERLY_CLAMP"])
        for e in al["strategies"]:
            self.assertTrue({"id", "lanes", "legs", "mechanism", "gap_now_bp_day", "premium_8h", "level", "reasons",
                             "touching", "kill_rule"} <= set(e))
            self.assertIn(e["level"], al["levels"])
            self.assertEqual({x["side"] for x in e["legs"]}, {"long", "short"})
        json.loads(json.dumps(al))

    def test_alarm_schema_and_levels(self):
        kraken_item = ra.enrich({"venue": "kraken", "source": "rss", "id": "k", "url": "u",
                                 "published": "2027-01-05T00:00:00Z", "tags": "",
                                 "title": "Kraken Derivatives adds an interest rate to the funding rate formula",
                                 "body": "The interest rate will be set to 0.01% per 8 hours from 2027-01-15."})
        al = ra.alarms([kraken_item], [], ra.kill_rule(self.rows(20), self.BASKET), {"interest_fields": []}, "now")
        self.check_schema(al)
        lv = {e["id"]: e for e in al["strategies"]}
        self.assertEqual(lv["CARRY_KHL"]["level"], "ALARM")
        self.assertEqual(lv["CARRY_KHL"]["gap_now_bp_day"], 3.0)
        self.assertTrue(lv["CARRY_KHL"]["touching"][0]["predicted"]["closes"])
        self.assertEqual(lv["ORDERLY_CLAMP"]["level"], "KILL")
        al = ra.alarms([], [], ra.kill_rule(self.rows(0), self.BASKET), {"interest_fields": []}, "now")
        self.assertEqual([e["level"] for e in al["strategies"]], ["OK", "OK"])
        page = {"venue": "hyperliquid", "url": "u", "category": "funding", "status": "changed",
                "asserts_failed": ["interest 0.01% per 8 h"]}
        al = ra.alarms([], [page], None, None, "now")
        self.assertEqual([e["level"] for e in al["strategies"]], ["ALARM", "OK"])

    def test_committed_alarms_file(self):
        if not ra.ALARMS.exists():
            self.skipTest("no alarms.json yet")
        self.check_schema(json.loads(ra.ALARMS.read_text()))


class ReportSection(unittest.TestCase):
    def test_section_is_appended_once_after_the_weekly_report(self):
        import tempfile
        old = ra.OUT
        with tempfile.TemporaryDirectory() as d:
            ra.OUT = Path(d)
            try:
                day = ra.OUT / "2027-01-04.md"
                day.write_text("# Radar 2027-01-04\n\nweekly report lines\n")
                sec = ["## Annonces des venues (radar announce, 2027-01-04T06:40:00Z)", "", "- first"]
                ra.write_section(sec, "2027-01-04")
                ra.write_section(sec[:2] + ["- second"], "2027-01-04")          # a rerun replaces the section
                txt = day.read_text()
                self.assertTrue(txt.startswith("# Radar 2027-01-04\n\nweekly report lines\n\n## Annonces"))
                self.assertEqual(txt.count("## Annonces des venues"), 1)
                self.assertIn("- second", txt)
                self.assertNotIn("- first", txt)
                ra.write_section(sec, "2027-01-05")                              # no weekly report: starts the file
                self.assertTrue((ra.OUT / "2027-01-05.md").read_text().startswith("# Radar 2027-01-05: announcements"))
            finally:
                ra.OUT = old

    def test_section_fits_80_lines_with_french_summary_first(self):
        items = [ra.enrich({"venue": "binance", "source": "cms", "id": str(i), "url": "u", "tags": "",
                            "published": f"2026-12-{1 + i % 20:02d}T00:00:00Z", "body": "",
                            "title": f"Update on the Margin Tiers of USDⓈ-M Perpetual Contracts (2026-12-{2 + i % 20:02d})"})
                 for i in range(150)]
        rec = {"run_utc": "2026-12-23T00:00:00Z", "baseline": True, "items": items, "pages": [], "kill_rule": None,
               "kraken_specs": None, "status": {"binance": {"status": "OK", "errors": []}}}
        lines = ra.section(rec, ra.alarms(items, [], None, None, "now"))
        self.assertLessEqual(len(lines), ra.MAX_LINES)
        self.assertEqual(lines[2], "### Résumé (FR)")


class Parsers(unittest.TestCase):
    def test_dydx_gov_effective_is_voting_end(self):
        d = {"proposals": [{"id": "410", "title": "Wind down LDO-USD and SUI-USD markets", "summary": "s",
                            "status": "PROPOSAL_STATUS_PASSED", "submit_time": "2026-12-15T16:52:18.170322512Z",
                            "voting_end_time": "2026-12-18T16:52:18.170322512Z",
                            "messages": [{"@type": "/dydxprotocol.clob.MsgUpdateClobPair"}]}]}
        it = ra.enrich(ra.parse_dydx_gov("dydx", d)[0])
        self.assertEqual((it["categories"], it["effective"], it["notice_days"]), (["listing"], "2026-12-18T16:52Z", 3.0))
        self.assertEqual(it["coins"], ["LDO", "SUI"])

    def test_kucoin_and_statuspage(self):
        d = {"data": {"items": [{"annId": 1, "annTitle": "KuCoin Futures Will Delist 5 Perpetual Contracts (2026-12-25)",
                                 "annType": ["delistings"], "annDesc": "same", "annUrl": "u", "cTime": 1797930360000}]}}
        it = ra.parse_kucoin("kucoin", d)[0]
        self.assertEqual((it["id"], it["published"]), ("1", "2026-12-22T09:06:00Z"))
        s = {"scheduled_maintenances": [{"id": "m1", "name": "Derivatives Platform Maintenance", "shortlink": "l",
                                         "created_at": "2026-12-02T09:00:00.000Z", "scheduled_for": "2026-12-03T08:00Z",
                                         "incident_updates": [{"body": "Cancel-only"}]}]}
        self.assertEqual(ra.parse_statuspage("kraken", s)[0]["body"], "Scheduled for 2026-12-03T08:00Z. Cancel-only")


if __name__ == "__main__":
    unittest.main()
