"""Known-answer tests of scripts/forward_a_orderly_clamp.py (R620 a_orderly_clamp_fwd, ORDERLYFWD 2026-12-22)."""
import math
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import forward_a_orderly_clamp as fw  # noqa: E402
from lab import power as pw  # noqa: E402

H = 3_600_000


def stamps(day, every_h, rate, offset_ms=0):
    """Settlements of one UTC day: every `every_h` hours after its 00:00, the last at the next day's 00:00."""
    t0 = fw.ms_of(day)
    return [(t0 + k * every_h * H + offset_ms, rate) for k in range(1, int(24 / every_h) + 1)]


def days(n, first=fw.ENTRY_DAY):
    d0 = date.fromisoformat(first)
    return [(d0 + timedelta(days=i)).isoformat() for i in range(n)]


BASKET = [{"key": "AAA", "orderly": "PERP_AAA_USDC", "extended": "AAA-USD", "pacifica": "AAA"},
          {"key": "BBB", "orderly": "PERP_BBB_USDC", "extended": "BBB-USD", "pacifica": ""},
          {"key": "CCC", "orderly": "PERP_CCC_USDC", "extended": "CCC-USD", "pacifica": "CCC"}]


def specs(cap_ir=0.0001, gone=()):
    o = {r["orderly"]: {"status": "ACTIVE", "cap_ir": cap_ir} for r in BASKET if r["orderly"] not in gone}
    e = {r["extended"]: {"status": "ACTIVE"} for r in BASKET if r["extended"] not in gone}
    p = {r["pacifica"]: {"symbol": r["pacifica"]} for r in BASKET if r["pacifica"] and r["pacifica"] not in gone}
    return {"orderly": o, "extended": e, "pacifica": p}


def synthetic_inputs(n_days, long_rates, short_rate, stop=None, cap_ir=0.0001, gone=()):
    """Orderly 8 h settlements at long_rates[coin][i % len], Extended and Pacifica hourly at short_rate; a coin in
    `stop` stops settling on its Orderly leg after that many days."""
    funding = {}
    for r in BASKET:
        lo, ex, pa = [], [], []
        for i, d in enumerate(days(n_days)):
            if stop is None or r["key"] not in stop or i < stop[r["key"]]:
                lo += stamps(d, 8, long_rates[r["key"]][i % len(long_rates[r["key"]])])
            ex += stamps(d, 1, short_rate, offset_ms=600)
            pa += stamps(d, 1, short_rate, offset_ms=1500)
        funding[("orderly", r["orderly"])] = [(t, x) for t, x in lo]
        funding[("extended", r["extended"])] = [(fw._minute(t), x) for t, x in ex]
        if r["pacifica"]:
            funding[("pacifica", r["pacifica"])] = [(fw._minute(t), x) for t, x in pa]
    walks = {(r["key"], v): 1.0 for r in BASKET for v in ("orderly", "extended", "pacifica")}
    return {"specs": specs(cap_ir, gone), "funding": funding, "exit_walks": walks}


ENTRY_WALKS = {(r["key"], v): 2.0 for r in BASKET for v in ("orderly", "extended", "pacifica")}


class Dates(unittest.TestCase):
    def test_look_windows(self):
        self.assertEqual(fw.look_dates(90), ("2027-03-22", "2027-03-23"))
        self.assertEqual(fw.look_dates(180), ("2027-06-20", "2027-06-21"))
        self.assertEqual(len(days(90)), 90)
        self.assertEqual(days(90)[-1], "2027-03-22")

    def test_refuses_before_the_read_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp)
            with self.assertRaises(fw.Refused):
                fw.check_read_allowed(90, "2027-03-22", res)
            with self.assertRaises(fw.Refused):
                fw.check_read_allowed(180, "2027-06-20", res)
            self.assertEqual(fw.check_read_allowed(90, "2027-03-23", res), "2027-03-22")
            with self.assertRaises(fw.Refused):                        # look 180 needs look 90 first
                fw.check_read_allowed(180, "2027-06-21", res)
            (res / "look_90.json").write_text('{"verdict": "NULL"}')
            with self.assertRaises(fw.Refused):                        # once each
                fw.check_read_allowed(90, "2027-04-01", res)
            self.assertEqual(fw.check_read_allowed(180, "2027-06-21", res), "2027-06-20")
            (res / "look_90.json").write_text('{"verdict": "KILLED"}')
            with self.assertRaises(fw.Refused):                        # the kill rule ends the lane
                fw.check_read_allowed(180, "2027-06-21", res)
        with self.assertRaises(fw.Refused):
            fw.look_dates(30)

    def test_read_fetches_nothing_before_its_date(self):
        class NoNetwork:
            def get(self, *a, **k):
                raise AssertionError("no request may be sent before the read date")
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(fw.prereg, "verify", return_value="x"):
            with self.assertRaises(fw.Refused):
                fw.cmd_read(90, today="2027-01-15", http=NoNetwork(), results=Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_day_of_assigns_midnight_to_the_day_before(self):
        self.assertEqual(fw.day_of(fw.ms_of("2026-12-24")), "2026-12-23")
        self.assertEqual(fw.day_of(fw.ms_of("2026-12-24") + 1), "2026-12-24")


class Money(unittest.TestCase):
    def test_hand_computed_basket_day(self):
        d = fw.ENTRY_DAY
        # AAA: Orderly 8 h at -0.01% (3 x -1e-4 = -3e-4), Extended hourly 0.00125% (24 x 1.25e-5 = 3e-4): 6 bp
        # BBB: Orderly 4 h at 0.005% (6 x 5e-5 = 3e-4), Extended 3e-4: 0 bp
        # CCC: Orderly 8 h at 0.01% (3e-4), Extended hourly 0.002% (24 x 2e-5 = 4.8e-4): 1.8 bp
        # basket = (6 + 0 + 1.8) / 3 = 2.6 bp per unit notional of one leg
        legs = {"AAA": (stamps(d, 8, -1e-4), stamps(d, 1, 1.25e-5)), "BBB": (stamps(d, 4, 5e-5), stamps(d, 1, 1.25e-5)),
                "CCC": (stamps(d, 8, 1e-4), stamps(d, 1, 2e-5))}
        prev = [(fw.ms_of(d), -0.05)]                    # the 00:00 settlement of the entry day belongs to the freeze day
        gaps = {c: fw.coin_gaps(fw.daily_funding(prev + lo, d, d), fw.daily_funding(sh, d, d), d)
                for c, (lo, sh) in legs.items()}
        self.assertAlmostEqual(gaps["AAA"][d], 6.0, places=9)
        self.assertAlmostEqual(gaps["BBB"][d], 0.0, places=9)
        self.assertAlmostEqual(gaps["CCC"][d], 1.8, places=9)
        b = fw.basket_daily(gaps)
        self.assertAlmostEqual(b[d][0], 2.6, places=9)
        self.assertEqual(b[d][1], 3)
        self.assertEqual(fw.basket_daily({"AAA": gaps["AAA"], "BBB": gaps["BBB"]}), {})   # fewer than 3 coins

    def test_round_trip_and_net(self):
        # entry: Orderly buy (5 + 2.0) + Extended sell (3.5 + 1.5) = 12; exit: Orderly no book 21 + Extended (3.5 + 1.0)
        entry = fw.leg_side_bp("orderly", 2.0) + fw.leg_side_bp("extended", 1.5)
        exit_ = fw.leg_side_bp("orderly", None) + fw.leg_side_bp("extended", 1.0)
        self.assertAlmostEqual(entry, 12.0)
        self.assertAlmostEqual(exit_, 25.5)
        s = fw.look_stats([2.0, 3.0] * 45, entry + exit_, 90, 1)
        self.assertAlmostEqual(s["gross_bp_day"], 2.5)
        self.assertAlmostEqual(s["cost_bp_day"], 37.5 / 90)
        self.assertAlmostEqual(s["net_bp_day"], 2.5 - 37.5 / 90)
        self.assertAlmostEqual(s["stake_L1_bp_day"], (2.5 - 37.5 / 90) / 2)
        self.assertAlmostEqual(s["stake_L3_bp_day"], (2.5 - 37.5 / 90) * 1.5)
        self.assertAlmostEqual(s["excess_bar_L3_bp_day"], (2.5 - 37.5 / 90) * 1.5 - 1.52)
        self.assertAlmostEqual(fw.look_stats([2.0, 3.0] * 45, 37.5, 90, 3)["net_bp_day"], 2.5 - 3 * 37.5 / 90)
        # lag-1 of an alternating series is negative: floored at 0, so the design effect is 1
        self.assertAlmostEqual(s["design_effect"], 1.0)
        self.assertAlmostEqual(s["se_bp_day"], s["sd_bp_day"] / math.sqrt(90))

    def test_walk_book(self):
        # buy $1,000 into asks 100 x 5 and 101 x 10, mid 99.5: 5 + 500/101 units, average 100.497512, (100.497512 / 99.5 - 1) x 1e4 = 100.2525 bp
        self.assertAlmostEqual(fw.walk_book([(101, 10), (100, 5)], 99.5, "buy"), 100.2525, places=3)
        self.assertTrue(math.isnan(fw.walk_book([(100, 1)], 99.5, "buy")))
        self.assertAlmostEqual(fw.leg_walk([(100.1, 100)], [(99.9, 100)], "sell"), 10.0, places=6)
        self.assertIsNone(fw.leg_walk([], [(99.9, 100)], "sell"))

    def test_design_effect_and_critical_value_match_lab_power(self):
        for phi, n in ((0.587, 90), (0.3, 180), (0.0, 90)):
            self.assertAlmostEqual(fw.ar1_deff(phi, n), pw.ar1_design_effect(phi, n), places=10)
        self.assertAlmostEqual(fw.CRIT, pw.critical(0.05, 1), places=12)


class DelistAndKill(unittest.TestCase):
    rates = {"AAA": [-1e-4, -2e-4], "BBB": [5e-5, 0.0], "CCC": [1e-4, -1e-4]}

    def test_coin_exit(self):
        ds = days(90)
        full = {d: 0.0 for d in ds}
        self.assertEqual(fw.coin_exit(full, full, ds[-1], True, True), (ds[-1], "held"))
        cut = {d: 0.0 for d in ds[:40]}
        self.assertEqual(fw.coin_exit(cut, full, ds[-1], False, True), (ds[39], "delisted: long"))
        self.assertEqual(fw.coin_exit(cut, full, ds[-1], True, True), (ds[39], "delisted: long"))   # stopped settling
        self.assertEqual(fw.coin_exit(full, full, ds[-1], True, False), (ds[-1], "delisted: short"))
        self.assertEqual(fw.coin_exit({}, {}, ds[-1], False, False), (None, "delisted: long+short"))

    def test_evaluate_delisted_coin_exits_and_pays_no_book_cost(self):
        inp = synthetic_inputs(90, self.rates, 1.25e-5, stop={"BBB": 40}, gone=("PERP_BBB_USDC",))
        res = fw.evaluate(90, BASKET, ENTRY_WALKS, inp)
        coins = {c["coin"]: c for c in res["extended"]["per_coin"]}
        self.assertEqual(coins["BBB"]["exit"], "delisted: long")
        self.assertEqual(coins["BBB"]["days"], 40)
        self.assertEqual(coins["BBB"]["last_day"], days(90)[39])
        self.assertEqual(coins["AAA"]["exit"], "held")
        self.assertEqual(coins["AAA"]["days"], 90)
        self.assertAlmostEqual(coins["BBB"]["exit_bp"], 21.0 + 3.5 + 1.0)       # no book on the delisted Orderly leg
        self.assertAlmostEqual(coins["AAA"]["exit_bp"], (5.0 + 1.0) + (3.5 + 1.0))
        self.assertAlmostEqual(coins["AAA"]["entry_bp"], (5.0 + 2.0) + (3.5 + 2.0))
        # days 41..90 hold two coins only: below MIN_COINS, so the basket series stops at day 40
        self.assertEqual(res["extended"]["basket_days"], 40)
        # AAA gap: short 3e-4/day; long 3 x -1e-4 or 3 x -2e-4 -> 6 or 9 bp; BBB 1.5 or 3 bp; CCC 0 or 6 bp
        d0 = res["extended"]["by_cost"]["1x"]["gross_bp_day"]
        self.assertAlmostEqual(d0, ((6 + 1.5 + 0) / 3 + (9 + 3 + 6) / 3) / 2, places=9)

    def test_evaluate_pass_and_stake(self):
        res = fw.evaluate(90, BASKET, ENTRY_WALKS, synthetic_inputs(90, self.rates, 1.25e-5))
        t1 = res["extended"]["by_cost"]["1x"]
        self.assertEqual(res["extended"]["basket_days"], 90)
        self.assertAlmostEqual(t1["gross_bp_day"], 4.25, places=9)
        rt = ((5 + 2) + (3.5 + 2)) + ((5 + 1) + (3.5 + 1))
        self.assertAlmostEqual(res["extended"]["round_trip_bp"], rt)
        self.assertAlmostEqual(t1["net_bp_day"], 4.25 - rt / 90, places=9)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(res["pacifica"]["coins"], 2)      # BBB is not listed on Pacifica
        self.assertEqual(res["pacifica"]["basket_days"], 0)  # two coins: below MIN_COINS, reported as such
        self.assertEqual(res["extended"]["leave_two_out"]["dropped"], ["AAA", "CCC"])

    def test_kill_rule(self):
        basket = [{"key": f"C{i}", "orderly": f"PERP_C{i}_USDC"} for i in range(25)]
        o = {f"PERP_C{i}_USDC": {"status": "ACTIVE", "cap_ir": 0.00025 if i < 12 else 0.0001} for i in range(25)}
        self.assertFalse(fw.kill_check(o, basket)["killed"])                    # 12 of 25 widened: not most
        o["PERP_C12_USDC"]["cap_ir"] = 0.0005
        k = fw.kill_check(o, basket)
        self.assertTrue(k["killed"])                                             # 13 of 25
        self.assertEqual(len(k["wide"]), 13)
        o["PERP_C24_USDC"]["status"] = "DELISTED"
        o["PERP_C23_USDC"] = {"status": "ACTIVE"}                                # no cap_ir field: unknown, not wide
        k = fw.kill_check(o, basket)
        self.assertEqual((k["checked"], k["unknown"]), (24, ["C23"]))
        self.assertTrue(k["killed"])
        o2 = {s: {"status": "ACTIVE", "cap_ir": 0.0002} for s in o}             # UNI's 0.02% is still narrow
        self.assertFalse(fw.kill_check(o2, basket)["killed"])

    def test_kill_overrides_a_pass(self):
        res = fw.evaluate(90, BASKET, ENTRY_WALKS, synthetic_inputs(90, self.rates, 1.25e-5, cap_ir=0.0005))
        self.assertTrue(res["extended"]["by_cost"]["1x"]["pass"])
        self.assertEqual(res["verdict"], "KILLED")
        late = fw.evaluate(180, BASKET, ENTRY_WALKS, synthetic_inputs(180, self.rates, 1.25e-5), {"verdict": "NULL"})
        self.assertTrue(late["verdict"].startswith("NULL STANDS"))
        held = fw.evaluate(180, BASKET, ENTRY_WALKS, synthetic_inputs(180, self.rates, 1.25e-5), {"verdict": "PASS"})
        self.assertEqual(held["verdict"], "HOLDS")


class Parsers(unittest.TestCase):
    def test_venue_payloads(self):
        o = {"data": {"rows": [{"funding_rate_timestamp": 1797984000000, "funding_rate": "-0.0001"}]}}
        self.assertEqual(fw.orderly_parse_funding(o), [(1797984000000, -0.0001)])
        e = {"data": [{"T": 1797984000600, "f": "0.000013"}, {"T": 1797987600900, "f": "0.000013"}]}
        self.assertEqual(fw.extended_parse_funding(e), [(1797984000000, 1.3e-05), (1797987600000, 1.3e-05)])
        p = {"data": [{"created_at": 1797984001500, "funding_rate": "0.0000125", "next_funding_rate": "0.00002"}]}
        self.assertEqual(fw.pacifica_parse_funding(p), [(1797984000000, 1.25e-05)])
        ob = {"data": {"asks": [{"price": "57.0", "quantity": "2"}], "bids": [{"price": "56.9", "quantity": "3"}]}}
        self.assertEqual(fw.orderly_parse_book(ob), ([(57.0, 2.0)], [(56.9, 3.0)]))
        eb = {"data": {"ask": [{"price": "57.0", "qty": "2"}], "bid": [{"price": "56.9", "qty": "3"}]}}
        self.assertEqual(fw.extended_parse_book(eb), ([(57.0, 2.0)], [(56.9, 3.0)]))
        pb = {"data": {"l": [[{"p": "56.9", "a": "3", "n": 1}], [{"p": "57.0", "a": "2", "n": 1}]]}}
        self.assertEqual(fw.pacifica_parse_book(pb), ([(57.0, 2.0)], [(56.9, 3.0)]))
        self.assertTrue(fw.listed("orderly", {"status": "ACTIVE"}))
        self.assertFalse(fw.listed("extended", {"status": "DELISTED"}))
        self.assertFalse(fw.listed("pacifica", None))

    def test_basket_file(self):
        rows = fw.load_basket()
        self.assertEqual(len(rows), 25)
        self.assertEqual(len({r["key"] for r in rows}), 25)
        self.assertTrue(all(float(r["orderly_cap_ir"]) < fw.KILL_CAP_IR for r in rows))
        self.assertTrue(all(r["extended_source"] == "orderbook" for r in rows))


class RadarGuard(unittest.TestCase):
    """The radar's denylist guard refuses the lane's series (R620 rows in research/discovery/radar/denylist.csv)."""

    def test_guard_refuses_the_basket_series(self):
        import radar
        rows = radar.load_denylist()
        basket = fw.load_basket()
        n = 0
        for r in basket:
            for venue in ("orderly", "extended", "pacifica"):
                if not r.get(venue):
                    continue
                for coin in (r["key"], r[venue]):
                    for kind in ("funding", "gap", "pnl", "book"):
                        with self.assertRaises(radar.Reserved) as cm:
                            radar.guard(venue, coin, "2027-03-01", "2027-03-14", kind, rows)
                        self.assertIn("R620", str(cm.exception))
                        n += 1
                lanes = {x["rid"] for x in radar.reserved_rows(venue, r["key"], "2026-12-09", "2026-12-22", "gap", rows)}
                self.assertIn("R620", lanes)                                   # a 14-day window touching the freeze day
                late = {x["rid"] for x in radar.reserved_rows(venue, r["key"], "2027-06-22", "2027-07-05", "gap", rows)}
                self.assertNotIn("R620", late)                                 # free after the 180-day read date
        self.assertEqual(n, (25 + 25 + 23) * 2 * 4)

    def test_guard_leaves_other_coins_and_earlier_history(self):
        import radar
        rows = radar.load_denylist()
        for venue in ("orderly", "extended", "pacifica"):
            self.assertNotIn("R620", {x["rid"] for x in radar.reserved_rows(venue, "BTC", "2027-01-01", "2027-01-14",
                                                                          "gap", rows)})
            self.assertNotIn("R620", {x["rid"] for x in radar.reserved_rows(venue, "ZRO", "2026-06-01", "2026-12-21",
                                                                          "gap", rows)})


if __name__ == "__main__":
    unittest.main()
