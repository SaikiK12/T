"""R751 runner: instrument parsing, strike band, expiry filter, weighted IV, premium formula, entry and expiry prices,
event-window boundaries, matched controls, spread from signed trades, fee cap, delivery fee, trial P&L and the
verdict rule, on synthetic data only (never the lane's data)."""
import math
import unittest
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd

from scripts import run_d_event_vol as r

H = r.H
D0 = date(2025, 3, 12)                      # a Wednesday; D+1 is Thursday (daily expiry)


def ms(iso):
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def trade(ts, name="BTC-13MAR25-80000-C", iv=50.0, index=80000.0, amount=1.0, direction="buy", price=0.01,
          mark=0.01, block=None, combo=None, liq=None):
    return {"timestamp": ms(ts), "instrument_name": name, "iv": iv, "index_price": index, "amount": amount,
            "direction": direction, "price": price, "mark_price": mark, "block_trade_id": block, "combo_id": combo,
            "liquidation": liq}


def frame(rows):
    df = pd.DataFrame(rows)
    for c in ("block_trade_id", "combo_id", "liquidation"):
        df[c] = df[c].astype("object")
    return df


class Instrument(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(r.parse_instrument("BTC-13MAR25-80000-C"), (ms("2025-03-13T08:00:00Z"), 80000.0, "C"))
        self.assertEqual(r.parse_instrument("ETH-1DEC26-3100-P"), (ms("2026-12-01T08:00:00Z"), 3100.0, "P"))

    def test_non_options_are_none(self):
        for n in ("BTC-PERPETUAL", "BTC-13MAR25", "BTC-CS-13MAR25-80000_82000", "BTC-13XYZ25-80000-C"):
            self.assertIsNone(r.parse_instrument(n))


class Select(unittest.TestCase):
    def test_hours_08_to_10_only(self):
        s = r.select(frame([trade("2025-03-12T07:59:59Z"), trade("2025-03-12T08:00:00Z"),
                            trade("2025-03-12T09:59:59Z"), trade("2025-03-12T10:00:00Z")]))
        self.assertEqual(sorted(s["timestamp"].tolist()), [ms("2025-03-12T08:00:00Z"), ms("2025-03-12T09:59:59Z")])
        self.assertEqual(set(s["D"]), {D0})

    def test_expiry_d_plus_1_only(self):
        s = r.select(frame([trade("2025-03-12T08:30:00Z", name="BTC-12MAR25-80000-C"),
                            trade("2025-03-12T08:30:00Z", name="BTC-14MAR25-80000-C"),
                            trade("2025-03-12T08:30:00Z", name="BTC-13MAR25-80000-P")]))
        self.assertEqual(s["instrument_name"].tolist(), ["BTC-13MAR25-80000-P"])

    def test_strike_band_two_percent_of_the_trade_index(self):
        rows = [trade("2025-03-12T08:30:00Z", name=f"BTC-13MAR25-{k}-C", index=80000.0)
                for k in (78400, 78399, 81600, 81601)]
        s = r.select(frame(rows))
        self.assertEqual(sorted(s["strike"].tolist()), [78400.0, 81600.0])

    def test_iv_and_amount_must_be_positive(self):
        s = r.select(frame([trade("2025-03-12T08:30:00Z", iv=0.0), trade("2025-03-12T08:30:00Z", amount=0.0),
                            trade("2025-03-12T08:30:00Z")]))
        self.assertEqual(len(s), 1)


class Implied(unittest.TestCase):
    def test_amount_weighted_iv_and_minimum(self):
        s = r.select(frame([trade("2025-03-12T08:10:00Z", iv=40.0, amount=3.0),
                            trade("2025-03-12T09:10:00Z", iv=60.0, amount=1.0)]))
        self.assertAlmostEqual(r.implied_by_day(s, 4.0)[D0]["iv"], 45.0)
        self.assertEqual(r.implied_by_day(s, 4.0)[D0]["amount"], 4.0)
        self.assertEqual(r.implied_by_day(s, 4.01), {})

    def test_premium_formula(self):
        self.assertAlmostEqual(r.straddle_bp(50.0), 0.7979 * 0.5 * math.sqrt(22 / 8760) * 1e4)
        self.assertAlmostEqual(r.straddle_bp(50.0, 23), 0.7979 * 0.5 * math.sqrt(23 / 8760) * 1e4)
        self.assertAlmostEqual(r.straddle_bp(50.0), 199.93, places=1)


class Prices(unittest.TestCase):
    def test_entry_is_close_of_bar_opening_09_and_expiry_of_bar_opening_07(self):
        t9, t7 = ms("2025-03-12T09:00:00Z"), ms("2025-03-13T07:00:00Z")
        closes = {t9 - H: 1.0, t9: 100.0, t9 + H: 2.0, t7 - H: 3.0, t7: 101.0, t7 + H: 4.0}
        p0, p1, mv, pay = r.move_of(closes, D0)
        self.assertEqual((p0, p1), (100.0, 101.0))
        self.assertAlmostEqual(mv, abs(math.log(1.01)) * 1e4)
        self.assertAlmostEqual(pay, 100.0)

    def test_missing_bar(self):
        self.assertIsNone(r.move_of({ms("2025-03-12T09:00:00Z"): 100.0}, D0))


class Events(unittest.TestCase):
    def test_window_boundaries(self):
        rel = [(ms("2025-03-12T10:00:00Z"), "CPI")]                # exactly at entry: excluded
        self.assertEqual(r.event_types(D0, rel), [])
        rel = [(ms("2025-03-12T10:00:00Z") + 1, "CPI")]
        self.assertEqual(r.event_types(D0, rel), ["CPI"])
        rel = [(ms("2025-03-13T08:00:00Z"), "FOMC")]               # exactly at expiry: included
        self.assertEqual(r.event_types(D0, rel), ["FOMC"])
        rel = [(ms("2025-03-13T08:00:00Z") + 1, "FOMC")]
        self.assertEqual(r.event_types(D0, rel), [])

    def test_types_merge(self):
        rel = [(ms("2025-03-12T12:30:00Z"), "NFP"), (ms("2025-03-12T12:30:00Z"), "CPI"),
               (ms("2025-03-12T18:00:00Z"), "CPI")]
        self.assertEqual(r.event_types(D0, rel), ["CPI", "NFP"])

    def test_load_releases_skips_unscheduled_and_requires_a_clock(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "rel.csv"
            p.write_text("event_type,reference_period,release_ts_utc,release_local,source_url,source_detail\n"
                         "CPI,2025-02,2025-03-12T12:30:00Z,x,u,s\nFOMC_UNSCHEDULED,,,2020-03-15,u,s\n")
            self.assertEqual(r.load_releases(p), [(ms("2025-03-12T12:30:00Z"), "CPI")])
            p.write_text("event_type,reference_period,release_ts_utc,release_local,source_url,source_detail\n"
                         "NFP,2025-02,,x,u,s\n")
            with self.assertRaises(SystemExit):
                r.load_releases(p)

    def test_controls_same_weekday_non_event_qualifying_in_window(self):
        from datetime import timedelta
        ok = {D0 + timedelta(days=7 * w) for w in (-3, -2, 1, 2, 3)}       # -1 week does not qualify
        ev = {D0, D0 + timedelta(days=14)}                                 # +2 weeks is an event day
        got = r.controls(D0, ev, ok)
        self.assertEqual(got, [D0 - timedelta(days=21), D0 - timedelta(days=14), D0 + timedelta(days=7),
                               D0 + timedelta(days=21)])
        self.assertTrue(all(c.weekday() == D0.weekday() for c in got))
        self.assertEqual(r.controls(r.FIRST_D, set(), {r.FIRST_D - timedelta(days=7), r.FIRST_D + timedelta(days=7)}),
                         [r.FIRST_D + timedelta(days=7)])


class Costs(unittest.TestCase):
    def test_spread_from_signed_screen_trades(self):
        rows = [trade("2025-03-12T08:10:00Z", iv=52.0, amount=1.0, direction="buy"),
                trade("2025-03-12T08:20:00Z", iv=56.0, amount=1.0, direction="buy"),
                trade("2025-03-12T08:30:00Z", iv=50.0, amount=2.0, direction="sell"),
                trade("2025-03-12T08:40:00Z", iv=10.0, amount=50.0, direction="sell", block="B1"),
                trade("2025-03-12T08:45:00Z", iv=10.0, amount=50.0, direction="sell", combo="C1"),
                trade("2025-03-12T08:50:00Z", iv=10.0, amount=50.0, direction="sell", liq="T"),
                trade("2025-03-13T08:10:00Z", name="BTC-14MAR25-80000-C", iv=60.0, direction="buy"),
                trade("2025-03-13T08:20:00Z", name="BTC-14MAR25-80000-C", iv=59.0, direction="sell"),
                trade("2025-03-14T08:20:00Z", name="BTC-15MAR25-80000-C", iv=59.0, direction="sell")]  # one side
        sp = r.spread_by_year(r.select(frame(rows)))
        # day 1: buys 54, sells 50 -> 4; day 2: 1; mean 2.5, halved 1.25; day 3 has no buy
        self.assertEqual(sp[2025]["days"], 2)
        self.assertAlmostEqual(sp[2025]["half_iv"], 1.25)

    def test_mark_spread(self):
        rows = [trade("2025-03-12T08:10:00Z", direction="buy", price=0.0102, mark=0.0100, amount=1.0),
                trade("2025-03-12T08:20:00Z", direction="sell", price=0.0099, mark=0.0100, amount=3.0)]
        self.assertAlmostEqual(r.mark_spread_by_year(r.select(frame(rows)))[2025], (2.0 + 3 * 1.0) / 4)

    def test_fee_cap_at_12_5_percent_of_the_leg(self):
        self.assertEqual(r.fee_leg_bp(100.0), 3.0)
        self.assertAlmostEqual(r.fee_leg_bp(16.0), 2.0)
        self.assertAlmostEqual(r.fee_leg_bp(24.0), 3.0)

    def test_delivery_fee_friday_expiry_only(self):
        thu, wed = date(2025, 3, 13), D0
        self.assertEqual(r.delivery_bp(wed, 200.0), 0.0)
        self.assertEqual(r.delivery_bp(thu, 200.0), 1.5)
        self.assertAlmostEqual(r.delivery_bp(thu, 8.0), 1.0)
        self.assertEqual(r.delivery_bp(thu, 0.0), 0.0)

    def test_cost_parts(self):
        prem = r.straddle_bp(50.0)
        hs, fee, dl, tot = r.cost_bp(D0, prem, 1.0, 100.0)
        self.assertAlmostEqual(hs, r.straddle_bp(1.0))
        self.assertEqual(fee, 6.0)
        self.assertEqual(dl, 0.0)
        self.assertAlmostEqual(tot, hs + 6.0)
        self.assertEqual(r.cost_bp(D0, prem, -1.0, 100.0)[0], 0.0)          # floored at 0
        self.assertAlmostEqual(r.cost_bp(D0, 20.0, 0.0, 100.0)[1], 2 * 0.125 * 10.0)

    def test_trial_pnl_and_cost_multiple(self):
        self.assertEqual(r.net("T1", 200.0, 150.0, 10.0, 1), 40.0)
        self.assertEqual(r.net("T2", 200.0, 150.0, 10.0, 1), -60.0)
        self.assertEqual(r.net("T1", 200.0, 150.0, 10.0, 3), 20.0)
        self.assertEqual(r.net("T2", 200.0, 260.0, 10.0, 2), 40.0)
        self.assertEqual(r.net("T2", 200.0, 260.0, 10.0, 0), 60.0)


class Verdict(unittest.TestCase):
    BASE = {"net2_mean": 10.0, "net2_t": 2.1, "net2_boot_t": 2.05, "contrast_t": 1.6, "net1_without_largest": 3.0,
            "gross_t": 2.5}

    def test_pass(self):
        self.assertEqual(r.decide(self.BASE), "PASS")

    def test_each_condition(self):
        for k, v in (("net2_mean", -1.0), ("net2_t", 1.99), ("net2_boot_t", 1.9), ("contrast_t", 1.49),
                     ("net1_without_largest", 0.0)):
            self.assertEqual(r.decide({**self.BASE, k: v}), "PARTIAL", k)

    def test_null_and_nan(self):
        self.assertEqual(r.decide({**self.BASE, "net2_t": 0.5, "gross_t": 0.99}), "NULL")
        self.assertEqual(r.decide({**self.BASE, "net2_t": 0.5, "gross_t": -0.99}), "NULL")
        self.assertEqual(r.decide({**self.BASE, "net2_t": 0.5, "gross_t": -1.0}), "PARTIAL")
        self.assertEqual(r.decide({**self.BASE, "net2_t": float("nan"), "gross_t": float("nan")}), "NULL")


def synthetic(n_weeks=12, event_extra=60.0, seed=1):
    """Days for both coins over n_weeks: premium 200 bp, move 200 + noise, event days (one a week, Wednesdays) get
    `event_extra` more move. Costs fixed at 10 bp."""
    from datetime import timedelta
    rng = np.random.default_rng(seed)
    days = {c: {} for c in r.COINS}
    for i in range(7 * n_weeks):
        D = r.FIRST_D + timedelta(days=i)
        is_ev = D.weekday() == 2 and i % 14 < 7
        for c in r.COINS:
            mv = 200.0 + rng.normal(0, 5) + (event_extra if is_ev else 0.0)
            days[c][D] = {"coin": c, "D": D, "iv": 50.0, "amount": 10.0, "trades": 5, "premium": 200.0, "move": mv,
                          "p0": 1.0, "p1": 1.0, "half_spread": 4.0, "fee": 6.0, "delivery": 0.0, "cost1": 10.0,
                          "types": ["CPI"] if is_ev else []}
    return days


class EndToEnd(unittest.TestCase):
    def test_long_wins_when_events_move_more(self):
        evs = r.event_list(synthetic())
        self.assertGreater(len(evs), 3)
        s2, s1 = r.trial_stats(evs, "T2", 84), r.trial_stats(evs, "T1", 84)
        self.assertAlmostEqual(s2["net0_mean_bp"], 60.0, delta=5)
        self.assertAlmostEqual(s2["net1_mean_bp"], s2["net0_mean_bp"] - 10.0, places=2)
        self.assertAlmostEqual(s2["net2_mean_bp"], s2["net0_mean_bp"] - 20.0, places=2)
        self.assertAlmostEqual(s1["net0_mean_bp"], -s2["net0_mean_bp"], places=2)
        self.assertAlmostEqual(s2["contrast_mean_bp"], 60.0, delta=5)
        self.assertAlmostEqual(s1["contrast_mean_bp"], -s2["contrast_mean_bp"], places=6)
        self.assertEqual(s2["verdict"], "PASS")
        self.assertEqual(s1["verdict"], "PARTIAL")
        self.assertAlmostEqual(s2["bp_day_net1"], s2["net1_sum_bp"] / 84, places=2)

    def test_no_effect_is_null_or_not_pass(self):
        evs = r.event_list(synthetic(event_extra=0.0))
        s2 = r.trial_stats(evs, "T2", 84)
        self.assertNotEqual(s2["verdict"], "PASS")

    def test_controls_exclude_event_days(self):
        evs = r.event_list(synthetic())
        for e in evs:
            for rows in e["controls"].values():
                self.assertTrue(all(not x["types"] for x in rows))
                self.assertTrue(all(x["D"].weekday() == e["D"].weekday() for x in rows))

    def test_build_days_uses_entry_and_year_spread(self):
        D = date(2025, 3, 12)
        t9, t7 = ms("2025-03-12T09:00:00Z"), ms("2025-03-13T07:00:00Z")
        closes = {c: {t9: 100.0, t7: 102.0} for c in r.COINS}
        implied = {c: {D: {"iv": 50.0, "amount": 10.0, "trades": 3}} for c in r.COINS}
        spreads = {c: {2025: {"half_iv": 1.0, "days": 1}} for c in r.COINS}
        rel = [(ms("2025-03-12T18:00:00Z"), "FOMC")]
        days = r.build_days(implied, closes, spreads, rel)
        x = days["BTC"][D]
        self.assertAlmostEqual(x["premium"], r.straddle_bp(50.0))
        self.assertAlmostEqual(x["move"], math.log(1.02) * 1e4)
        self.assertAlmostEqual(x["cost1"], r.straddle_bp(1.0) + 6.0)
        self.assertEqual(x["types"], ["FOMC"])
        spreads = {c: {2026: {"half_iv": 1.0, "days": 1}} for c in r.COINS}
        self.assertEqual(r.build_days(implied, closes, spreads, rel)["BTC"], {})


class Power(unittest.TestCase):
    def test_o3b_sd_from_published_rows(self):
        sd = r.o3b_sd()
        self.assertAlmostEqual(sd["BTC"], np.mean([11.52 * math.sqrt(248) / 0.94, 18.77 * math.sqrt(248) / 1.73,
                                                   15.48 * math.sqrt(247) / 1.32, 7.13 * math.sqrt(247) / 0.59,
                                                   23.97 * math.sqrt(247) / 2.17]))
        self.assertTrue(150 < sd["BTC"] < 220 and 200 < sd["ETH"] < 280)


if __name__ == "__main__":
    unittest.main()
