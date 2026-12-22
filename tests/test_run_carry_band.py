"""scripts/run_carry_band.py on small universes whose answers are computed by hand."""
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from lab import xfund as v1
from lab import xfund_v2 as v2
from scripts import run_carry_band as r

ND = 90


def universe(gap, coins=6, seed=0, nd=ND):
    """Two venues, same prices (so the price P&L is zero), venue A pays no funding, venue B pays `gap` (days x coins, bp)."""
    rng = np.random.default_rng(seed)
    series = []
    for c in range(coins):
        px = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, nd)))
        px[:] = px if c else px
        fresh, n = np.ones(nd, bool), np.ones(nd)
        a = v2.Daily.build(px, fresh, np.zeros(nd), n)
        b = v2.Daily.build(px, fresh, gap[:, c] / 1e4, n)
        series.append([a, b])
    return v1.Universe([f"C{c}" for c in range(coins)], ["A", "B"], series, 0, nd, 30, 0.9, 20)


PARAMS = {"lam": 1.0, "rho": 0.5, "beta": 1.0, "h": 0.0, "a": 0.0, "b": 10.0, "held": 0.0}


class Book(unittest.TestCase):
    def setUp(self):
        self.gap = np.full((ND, 6), 1.0)          # below the entry threshold
        self.gap[70:75, 2] = 20.0                 # days 70..74 pay 20 bp on B
        self.gap[75:80, 2] = -4.0                 # day 75 turns the sign: the book leaves at day 75's decision
        self.gap[72:, 3] = -30.0                  # B pays the shorts' side: long B, short A

    def replay(self, **k):
        u = universe(self.gap)
        y = r.gaps(u, [0, 1])
        with mock.patch.object(r.cb, "fit", return_value=dict(PARAMS)):
            b = r.BandBook(u, [0, 1], y, **k)
            return u, b, *v2.replay(u, b, 65)

    def test_gap_is_b_minus_a_in_bp(self):
        u = universe(self.gap)
        y = r.gaps(u, [0, 1])
        self.assertAlmostEqual(y[71, 2], 20.0, places=6)
        self.assertAlmostEqual(y[75, 3], -30.0, places=6)

    def test_trades_by_hand(self):
        _, _, rows, tr = self.replay()
        t = {x["coin"]: x for x in tr}
        self.assertEqual(set(t), {"C2", "C3"})
        # C2: seen at the end of day 70, earns days 71..74 at +20 and day 75 at -4 (the leg's value drifts with price)
        self.assertEqual((t["C2"]["long"], t["C2"]["short"], t["C2"]["entry_day"], t["C2"]["exit_day"], t["C2"]["reason"]),
                         ("A", "B", 70, 75, "spread"))
        # C3: long B, short A, never leaves
        self.assertEqual((t["C3"]["long"], t["C3"]["short"], t["C3"]["entry_day"]), ("B", "A", 72))
        self.assertGreater(t["C3"]["funding_pnl"], 0)
        by = rows.set_index("day")
        self.assertEqual(by.legs[70], 2)
        self.assertEqual(by.legs[75], 2)
        self.assertEqual(by.held[73], 2)

    def test_funding_amount_with_flat_prices(self):
        u = universe(self.gap)
        for s in u.series[2]:
            s.val[:] = 50.0
        with mock.patch.object(r.cb, "fit", return_value=dict(PARAMS)):
            _, tr = v2.replay(u, r.BandBook(u, [0, 1], r.gaps(u, [0, 1])), 65)
        c2 = next(x for x in tr if x["coin"] == "C2")
        self.assertAlmostEqual(c2["funding_pnl"] * 1e4, 4 * 20 - 4, places=6)

    def test_late_book_acts_one_day_after(self):
        _, _, _, tr = self.replay(late=1)
        c2 = next(x for x in tr if x["coin"] == "C2")
        self.assertEqual((c2["entry_day"], c2["exit_day"]), (71, 76))

    def test_slots_take_the_widest(self):
        self.gap[70:, 1] = 12.0                    # C1 and C2 qualify the same day; C2 is wider
        _, _, _, tr = self.replay(slots=1)
        self.assertEqual([(x["coin"], x["entry_day"]) for x in tr], [("C2", 70), ("C3", 75)])   # then C3, wider than C1

    def test_holds_between_the_two_thresholds(self):
        self.gap[75:80, 2] = 3.0                   # above the exit level, below the entry level
        self.gap[80:, 2] = -1.0
        _, _, _, tr = self.replay()
        c2 = next(x for x in tr if x["coin"] == "C2")
        self.assertEqual((c2["entry_day"], c2["exit_day"]), (70, 80))

    def test_a_delisted_leg_leaves_the_next_day(self):
        u = universe(self.gap)
        px, ok = u.series[3][1].val.copy(), np.arange(ND) <= 78
        u.series[3][1] = v2.Daily.build(px, ok, self.gap[:, 3] / 1e4, np.ones(ND))
        with mock.patch.object(r.cb, "fit", return_value=dict(PARAMS)):
            _, tr = v2.replay(u, r.BandBook(u, [0, 1], r.gaps(u, [0, 1])), 65)
        c3 = next(x for x in tr if x["coin"] == "C3")
        self.assertEqual((c3["exit_day"], c3["reason"]), (79, "dead"))

    def test_threshold_edges(self):
        self.gap[:, 2] = 1.0
        self.gap[69, 2] = 9.99                          # just under b: no entry
        self.gap[70, 2], self.gap[71:, 2] = 10.01, -0.01   # just over b enters; just under a leaves
        _, _, _, tr = self.replay()
        c2 = next(x for x in tr if x["coin"] == "C2")
        self.assertEqual((c2["entry_day"], c2["exit_day"]), (70, 71))


class Fit(unittest.TestCase):
    def setUp(self):
        from scipy.signal import lfilter
        rng = np.random.default_rng(3)
        self.gap = lfilter([1.0], [1.0, -0.9], rng.normal(0, 5, (ND + 200, 30)), axis=0)[200:]

    def test_no_look_ahead(self):
        g2 = self.gap.copy()
        g2[76:] += 50.0
        out = []
        for g in (self.gap, g2):
            u = universe(g, coins=30)
            y = r.gaps(u, [0, 1])
            out.append(v2.replay(u, r.BandBook(u, [0, 1], y), 75)[0].set_index("day"))
        a, b = out
        pd.testing.assert_frame_equal(a.loc[:74, ["funding", "legs", "held"]], b.loc[:74, ["funding", "legs", "held"]])
        self.assertEqual(tuple(a.loc[75, ["legs", "held"]]), tuple(b.loc[75, ["legs", "held"]]))   # fitted on day 75
        self.assertGreater(abs(a.funding[85] - b.funding[85]), 0)

    def test_first_fit_needs_the_minimum_history(self):
        u = universe(self.gap, coins=30)
        d0 = r.first_fit_day(u, [0, 1], r.gaps(u, [0, 1]))
        self.assertEqual(d0, 60)                   # gaps exist from day 1, so day 60 holds the 60th

    def test_refits_on_month_starts_only(self):
        gap = np.vstack([self.gap, self.gap])[:130]
        u = universe(gap, coins=30, nd=130)
        b = r.BandBook(u, [0, 1], r.gaps(u, [0, 1]))
        v2.replay(u, b, 60)
        self.assertEqual([f["day"] for f in b.fits], [60, 90, 120])   # 1970-03-02, then 1 April and 1 May

    def test_no_fit_before_the_minimum_history(self):
        u = universe(self.gap, coins=30)
        b = r.BandBook(u, [0, 1], r.gaps(u, [0, 1]))
        b.refit(u, 59)
        self.assertIsNone(b.p)
        b.refit(u, 60)
        self.assertIsNotNone(b.p)


class Decision(unittest.TestCase):
    def tables(self, k, g, end="2026-09-30"):
        rng = np.random.default_rng(5)
        out = {}
        for p, m in [(x, k) for x in r.KRAKEN] + [(x, g) for x in r.GENERAL]:
            d = pd.date_range("2025-01-01", end)
            t = pd.DataFrame({"date": d, "day": np.arange(len(d))})
            for b in ("fixed", "band", "late"):
                for c in ("1x", "2x", "3x"):
                    t[f"{b}_net_{c}"] = 0.0
                for c in ("funding", "gross", "legs", "held"):
                    t[f"{b}_{c}"] = 0.0
            z = pd.Series(rng.normal(0, 1, len(d)), index=d)
            z -= z[z.index > "2026-04-30"].mean() if p in r.KRAKEN else z.mean()     # the noise has no mean of its own
            t["fixed_net_2x"] = 7.0 / 1e4
            t["band_net_2x"] = (7.0 + m + z.to_numpy()) / 1e4
            out["+".join(p)] = t
        return out

    def test_verdicts(self):
        for k, g, v in ((0.02, 2, "PASS"), (-0.02, 2, "NULL"), (2, 0, "NULL"), (2, -2, "HARM"), (0, 0, "NULL")):
            res = r.decide(self.tables(k, g))
            self.assertEqual(res["verdict"], v, (k, g, res))

    def test_kraken_reads_only_after_development(self):
        t = self.tables(0, 1)
        for p in r.KRAKEN:
            x = t["+".join(p)]
            x.loc[x.date <= "2026-04-30", "band_net_2x"] = 1.0
        res = r.decide(t)
        self.assertEqual((res["T1_kraken"]["days"], res["T1_kraken"]["months"]), (153, 5))
        self.assertEqual(res["T2_general"]["months"], 21)
        self.assertLess(abs(res["T1_kraken"]["bp_day"]), 1.0)

    def test_clustered_t_by_hand(self):
        # two months of two days, 1 and 3 then 5 and 7 bp: mean 4, month sums of deviations -4 and +4,
        # var = (16 + 16) / 16 * 2 = 4, t = 4 / 2
        d = pd.Series([1e-4, 3e-4, 5e-4, 7e-4], index=pd.to_datetime(["2026-01-01", "2026-01-02", "2026-02-01", "2026-02-02"]))
        x = r.read(d)
        self.assertAlmostEqual(x["t"], 2.0)
        self.assertAlmostEqual(x["crit"], 12.706, places=3)

    def test_coin_parts_add_up_to_the_contrast(self):
        gap = np.full((ND, 6), 1.0)
        gap[70:80, 2], gap[72:, 3], gap[:, 4] = 20.0, -30.0, 3.0      # C4 only clears the fixed rule
        u = universe(gap)
        with mock.patch.object(r.cb, "fit", return_value=dict(PARAMS)):
            band = r.BandBook(u, [0, 1], r.gaps(u, [0, 1]))
            t, tr = {}, []
            for name, b in (("fixed", v2.Book([0, 1], 14, 0.05, r.SLOTS)), ("band", band)):
                rows, x = v2.replay(u, b, 65)
                t[f"{name}_net_2x"] = v2.net(rows, r.SLOTS, r.COSTS[1])
                tr += [{"pair": "A+B", "book": name, **y} for y in x]
        t = pd.DataFrame(t).assign(day=rows.day, date=pd.date_range("2026-05-01", periods=len(rows)))
        p = r.coin_parts({"A+B": t}, pd.DataFrame(tr), ["A+B"])
        self.assertGreater(len(p), 1)
        self.assertAlmostEqual(p.sum(), (t.band_net_2x - t.fixed_net_2x).mean() * 1e4, places=9)

    def test_group_and_shape(self):
        t = self.tables(1, 1)
        tr = pd.DataFrame(columns=["pair", "book", "coin", "entry_day", "price_pnl", "funding_pnl"])
        tr.loc[0] = ["binance+gate", "band", "X", 5, 0.02, 0.0]
        tr.loc[1] = ["binance+gate", "band", "Y", 6, 0.0156, 0.0]
        g = r.group(t, tr, ["+".join(p) for p in r.GENERAL], None)
        self.assertEqual(g["coins"]["top"]["X"] > g["coins"]["without_top1"] > 0, True)
        self.assertAlmostEqual(g["fixed_2x"]["bp_day"], 7.0)
        self.assertAlmostEqual(r.shape(pd.Series([1e-4, 3e-4], index=pd.to_datetime(["2026-01-01", "2026-02-01"])))["best_month_share"], 0.75)


class Run(unittest.TestCase):
    """The parts around the one run: a failing pair, no pair at all, late rows, a second start."""

    def got(self, g=2):
        cols = ["pair", "book", "coin", "entry_day", "price_pnl", "funding_pnl"]
        out = {}
        for k, t in Decision().tables(1, g).items():
            tr = pd.DataFrame([[k, "band", "X", 5, 0.02, 0.0], [k, "fixed", "Y", 600, 0.01, 0.0]], columns=cols)
            out[k] = (t, tr, pd.DataFrame({"book": ["band"], "a": [1.0]}))
        return out

    def test_a_failed_pair_is_named_and_the_rest_decides(self):
        got = self.got()
        got["deribit+gate"], got["kraken+gate"] = "ValueError: boom", None
        res = r.verdict(got)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(res["left_out"], {"deribit+gate": "ValueError: boom", "kraken+gate": "no fit"})
        self.assertEqual(len(res["general"]["pairs"]), 9)
        self.assertEqual(sorted(res["general_without_binance"]["pairs"]),
                         ["deribit+hyperliquid", "deribit+kucoin", "gate+hyperliquid", "gate+kucoin", "hyperliquid+kucoin"])
        self.assertEqual(res["general_after_development"]["band_minus_fixed_2x"]["days"], 153)
        c = res["general"]
        self.assertAlmostEqual(c["coins"]["sum_bp_day"] + c["coins"]["carried_in_bp_day"], c["band_minus_fixed_2x"]["bp_day"])

    def test_too_few_pairs_is_incomplete(self):
        self.assertEqual(r.verdict({"kraken+binance": None})["verdict"], "INCOMPLETE")
        got = self.got()
        for k in ("kraken+gate", "kraken+kucoin"):
            got[k] = None
        self.assertEqual(r.verdict(got)["verdict"], "INCOMPLETE")

    def test_safe_pair_returns_the_error(self):
        with mock.patch.object(r, "pair", side_effect=ValueError("boom")):
            self.assertEqual(r.safe_pair("a", "b"), "ValueError: boom")

    def test_late_rows_stop_before_the_run_is_spent_and_a_second_start_is_refused(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d, mock.patch.object(r, "LANE", Path(d)):
            row = {"venue": "deribit", "kind": "funding", "symbol": "X", "present": True, "rows": 1, "sha256": "0"}
            with mock.patch.object(r, "inputs", return_value=pd.DataFrame([row | {"last_t": r.END_MS}])):
                self.assertRaises(SystemExit, r.run)
            self.assertFalse((Path(d) / "results").exists())
            (Path(d) / "results").mkdir()
            (Path(d) / "results/.read_started").touch()
            with mock.patch.object(r, "inputs", return_value=pd.DataFrame([row | {"last_t": r.END_MS - 1}])):
                self.assertRaises(SystemExit, r.run)
            self.assertEqual([x.name for x in (Path(d) / "results").iterdir()], [".read_started"])


class NoTrades(unittest.TestCase):
    def test_show_with_an_empty_trade_table(self):
        t = Decision().tables(0, 0)["binance+gate"]
        with mock.patch("builtins.print"):
            r.show("x", t, pd.DataFrame(columns=["book", "funding_pnl", "price_pnl"]),
                   pd.DataFrame({"book": ["band"], "a": [1.0]}))


if __name__ == "__main__":
    unittest.main()
