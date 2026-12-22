"""lab/identity_guard: one synthetic case per signal with a control, the point-in-time cut, and the known cases on the
real panel (data/allvenue_funding, rows before 2026-10-01 only; skipped when the panel is absent)."""
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import identity_guard as ig

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "allvenue_funding" / "panel_bars_daily.parquet"
T0 = int(pd.Timestamp("2024-01-01", tz="UTC").value // 10**6)


def series(venue, symbol, asset, px, days=None, vol=None):
    px = np.asarray(px, float)
    days = np.arange(len(px)) if days is None else np.asarray(days)
    vol = np.full(len(px), 1e6) if vol is None else np.asarray(vol, float)
    return pd.DataFrame({"venue": venue, "symbol": symbol, "asset": asset, "day": T0 + days * ig.DAY,
                         "close_adj": px, "volume": vol})


def path(n=200, seed=1, level=10.0):
    rng = np.random.default_rng(seed)
    return level * np.exp(np.cumsum(rng.normal(0, 0.03, n)))


def venues(px, asset="XUSDT", names=("v1", "v2", "v3", "v4"), seed=2, **kw):
    rng = np.random.default_rng(seed)
    return [series(v, f"{v}-X" if asset == "XUSDT" else f"{v}-{asset}", asset, px * np.exp(rng.normal(0, 0.003, len(px))),
                   **kw) for v in names]


def kinds(f, venue=None):
    f = f if venue is None else f[f.venue == venue]
    return sorted(set(f.flag))


class Gap(unittest.TestCase):
    def test_a_ticker_dead_everywhere_that_comes_back_at_another_price_is_a_reuse(self):
        px = path()
        legs = venues(px, names=("v2", "v3"))
        legs = [x[x.day < T0 + 51 * ig.DAY] for x in legs]                 # the others die on day 50
        own = px.copy()
        own[120:] = px[50] * 25 * np.exp(np.cumsum(np.full(80, 0.001)))
        d = np.r_[np.arange(51), np.arange(120, 200)]
        f = ig.flags(pd.concat(legs + [series("v1", "v1-X", "XUSDT", own[d], d)]))
        r = f[(f.venue == "v1") & (f.flag == "reuse")]
        self.assertEqual(len(r), 1)
        self.assertEqual((int(r.gap_days.iat[0]), r.day_to.iat[0]), (69, "2024-04-30"))

    def test_control_a_short_gap_at_the_same_price_is_not_flagged(self):
        px = path()
        legs = venues(px)
        legs[0] = legs[0][(legs[0].day < T0 + 80 * ig.DAY) | (legs[0].day >= T0 + 90 * ig.DAY)]
        self.assertEqual(kinds(ig.flags(pd.concat(legs))), [])

    def test_a_long_gap_with_the_others_continuous_is_a_relist(self):
        px = path()
        legs = venues(px)
        legs[0] = legs[0][(legs[0].day < T0 + 60 * ig.DAY) | (legs[0].day >= T0 + 100 * ig.DAY)]
        self.assertEqual(kinds(ig.flags(pd.concat(legs)), "v1"), ["relist"])


class CrossVenue(unittest.TestCase):
    def test_a_level_step_against_the_other_venues_is_an_identity_break(self):
        px = path()
        legs = venues(px)
        legs[0].loc[legs[0].day >= T0 + 150 * ig.DAY, "close_adj"] *= 2.0
        f = ig.flags(pd.concat(legs))
        r = f[f.venue == "v1"]
        self.assertEqual(list(r.flag), ["xvenue_break"])
        self.assertEqual(r.day_to.iat[0], "2024-05-30")
        self.assertAlmostEqual(r.log_step.iat[0], math.log(2), delta=0.02)

    def test_a_power_of_ten_step_is_a_multiplier_change(self):
        px = path()
        legs = venues(px)
        legs[0].loc[legs[0].day >= T0 + 100 * ig.DAY, "close_adj"] /= 1000.0
        r = ig.flags(pd.concat(legs))
        r = r[r.venue == "v1"]
        self.assertIn("multiplier", set(r.flag))
        self.assertEqual(int(r[r.flag == "multiplier"].pow10.iat[0]), -3)

    def test_a_whole_life_power_of_ten_level_is_a_wrong_multiplier(self):
        px = path()
        legs = venues(px)
        legs[0]["close_adj"] *= 1000.0                    # kPEPE read as one PEPE
        r = ig.flags(pd.concat(legs))
        self.assertEqual(list(r[r.venue == "v1"].flag), ["multiplier"])

    def test_control_a_move_on_every_venue_is_not_flagged(self):
        px = path()
        px[100:] *= 2.0
        self.assertEqual(kinds(ig.flags(pd.concat(venues(px)))), [])


class Volume(unittest.TestCase):
    def test_a_volume_regime_break_on_one_venue(self):
        px = path()
        legs = venues(px)
        legs[0].loc[legs[0].day >= T0 + 100 * ig.DAY, "volume"] *= 1000.0     # contracts of 1/1000 of the coin
        f = ig.flags(pd.concat(legs))
        r = f[f.venue == "v1"]
        self.assertEqual(list(r.flag), ["volume_break"])
        self.assertAlmostEqual(r.vol_step.iat[0], math.log(1000), delta=0.1)

    def test_control_volume_rising_on_every_venue_is_not_flagged(self):
        px = path()
        legs = venues(px)
        for x in legs:
            x.loc[x.day >= T0 + 100 * ig.DAY, "volume"] *= 1000.0
        self.assertEqual(kinds(ig.flags(pd.concat(legs))), [])


class Listing(unittest.TestCase):
    def meta(self, months, listed_ms=math.nan):
        return pd.DataFrame([{"venue": "v1", "symbol": "v1-X", "asset": "XUSDT", "listed_ms": listed_ms,
                              "months": months}])

    def test_archive_months_with_a_long_hole_are_a_relisting_even_after_the_cut(self):
        f = pd.DataFrame(ig.listing_flags(self.meta(["2021-10", "2021-11", "2022-02", "2026-10", "2026-11"]),
                                          {("v1", "v1-X"): 18900}))
        self.assertEqual(list(f.flag), ["relisted"])
        self.assertEqual((f.day_from.iat[0], f.day_to.iat[0], int(f.gap_days.iat[0])), ("2022-02-01", "2026-10-01", 55))
        self.assertIn("after the price cut", f.evidence.iat[0])

    def test_a_listing_date_after_the_first_traded_day_is_a_reused_symbol(self):
        first = 19000
        f = pd.DataFrame(ig.listing_flags(self.meta([], (first + 400) * ig.DAY), {("v1", "v1-X"): first}))
        self.assertEqual(list(f.flag), ["listed_late"])
        self.assertEqual(int(f.gap_days.iat[0]), 400)

    def test_control_continuous_months_and_an_early_listing(self):
        months = [f"{y}-{m:02d}" for y in (2024, 2025) for m in range(1, 13)]
        months.remove("2024-06")
        months.remove("2024-07")                         # two missing months: below LIST_GAP_MONTHS
        f = ig.listing_flags(self.meta(months, 19000 * ig.DAY + 3600_000), {("v1", "v1-X"): 19000})
        self.assertEqual(f, [])


class Handover(unittest.TestCase):
    def test_a_rename_across_asset_keys_on_the_consensus(self):
        px = path(n=300)
        old = venues(px[:200], asset="OLDUSDT", seed=3)
        new = [series(v, f"{v}-N", "NEWUSDT", px[190:] * np.exp(np.random.default_rng(i).normal(0, 0.003, 110)),
                      np.arange(190, 300)) for i, v in enumerate(("v1", "v2", "v3"))]
        filler = venues(path(n=300, seed=9), asset="ZUSDT", seed=4)             # the panel goes on to day 299
        f = ig.flags(pd.concat(old + new + filler))
        r = f[f.flag == "rename"]
        self.assertEqual(list(zip(r.asset, r.match)), [("OLDUSDT", "NEWUSDT")])
        self.assertEqual(int(r.pow10.iat[0]), 0)

    def test_a_redenomination_across_keys(self):
        px = path(n=300)
        old = venues(px[:200], asset="OLDUSDT", seed=3)
        new = [series(v, f"{v}-N", "NEWUSDT", px[190:] / 1000 * np.exp(np.random.default_rng(i).normal(0, 0.003, 110)),
                      np.arange(190, 300)) for i, v in enumerate(("v1", "v2"))]
        filler = venues(path(n=300, seed=9), asset="ZUSDT", seed=4)
        r = ig.flags(pd.concat(old + new + filler))
        r = r[r.flag == "redenom"]
        self.assertEqual((r.asset.iat[0], r.match.iat[0], int(r.pow10.iat[0])), ("OLDUSDT", "NEWUSDT", -3))

    def test_control_an_unrelated_listing_at_the_same_level(self):
        px = path(n=300)
        old = venues(px[:200], asset="OLDUSDT", seed=3)
        other = path(n=110, seed=7) * px[195] / path(n=110, seed=7)[5]        # same level on the overlap, own moves
        new = venues(other, asset="NEWUSDT", seed=5, days=np.arange(190, 300))
        filler = venues(path(n=300, seed=9), asset="ZUSDT", seed=4)
        f = ig.flags(pd.concat(old + new + filler))
        self.assertNotIn("rename", set(f.flag))
        self.assertNotIn("redenom", set(f.flag))


class Orphan(unittest.TestCase):
    def test_a_series_left_trading_after_its_asset_stopped_everywhere(self):
        px = path(n=250)
        legs = venues(px[:150], names=("v2", "v3"))
        legs.append(series("v1", "v1-X", "XUSDT", px))
        f = ig.flags(pd.concat(legs))
        self.assertEqual(list(f[f.flag == "orphan"].venue), ["v1"])


class Cut(unittest.TestCase):
    def test_rows_on_or_after_the_cut_are_never_used(self):
        px = path()
        legs = venues(px, names=("v2", "v3"))
        legs = [x[x.day < T0 + 51 * ig.DAY] for x in legs]
        own = px.copy()
        own[120:] *= 30
        d = np.r_[np.arange(51), np.arange(120, 200)]
        bars = pd.concat(legs + [series("v1", "v1-X", "XUSDT", own[d], d)])
        cut = str(pd.Timestamp(T0 + 120 * ig.DAY, unit="ms").date())
        self.assertIn("reuse", set(ig.flags(bars).flag))
        self.assertNotIn("reuse", set(ig.flags(bars, cut=cut).flag))
        self.assertEqual(ig.CUT, "2026-10-01")


@unittest.skipUnless(PANEL.exists(), "data/allvenue_funding not linked")
class RealPanel(unittest.TestCase):
    """Rows before 2026-10-01 only, read through a pyarrow filter."""

    @classmethod
    def bars(cls, assets, cols=("asset", "venue", "symbol", "day", "close_adj", "volume", "kind")):
        cut = int(pd.Timestamp(ig.CUT, tz="UTC").value // 10**6)
        b = pd.read_parquet(PANEL, columns=list(cols), filters=[("day", "<", cut), ("asset", "in", list(assets))])
        assert int(b.day.max()) < cut
        return b

    def test_nu_is_flagged_from_listing_metadata(self):
        from scripts import run_identity_guard as run
        b = self.bars(["NUUSDT"])
        meta = run.listing_meta(ig.series_table(b))
        f = ig.flags(b, cut=ig.CUT, meta=meta)
        r = f[f.flag == "relisted"].set_index(["venue", "symbol"])
        self.assertEqual(r.loc[("gate", "NU_USDT"), "day_to"], "2026-10-01")
        self.assertEqual(r.loc[("binance", "NUUSDT"), "day_to"], "2026-11-01")
        self.assertGreaterEqual(int(r.loc[("gate", "NU_USDT"), "gap_days"]), 50)

    def test_luna_classic_to_terra_two(self):
        f = ig.flags(self.bars(["LUNAUSDT", "LUNA2USDT", "1000LUNCUSDT"]), cut=ig.CUT)
        got = {(r.venue, r.symbol, r.flag, r.day_to) for r in f.itertuples()}
        self.assertIn(("gate", "LUNA_USDT", "reuse", "2022-05-28"), got)
        self.assertIn(("binance_spot", "LUNAUSDT", "reuse", "2022-05-31"), got)
        lv = f[(f.venue == "kraken_spot") & (f.symbol == "LUNAUSD")]
        self.assertEqual(list(lv.flag), ["level"])                # Kraken spot LUNA is still the classic coin
        self.assertLess(lv.log_step.iat[0], -5)

    def test_matic_to_pol_is_a_rename(self):
        f = ig.flags(self.bars(["MATICUSDT", "POLUSDT"]), cut=ig.CUT)
        r = f[f.flag == "rename"]
        self.assertEqual(list(zip(r.asset, r.match)), [("MATICUSDT", "POLUSDT")])
        self.assertLess(abs(r.log_step.iat[0]), 0.03)

    def test_thousand_x_contracts_flag_on_raw_closes_only(self):
        b = self.bars(["1000PEPEUSDT", "1000SHIBUSDT", "1000BONKUSDT"],
                      cols=("asset", "venue", "symbol", "day", "close", "close_adj", "volume", "multiplier"))
        raw = ig.flags(b.assign(close_adj=b.close), cut=ig.CUT)
        adj = ig.flags(b, cut=ig.CUT)
        for a in ("1000PEPEUSDT", "1000SHIBUSDT", "1000BONKUSDT"):
            m = b[b.asset == a].groupby(["venue", "symbol"]).multiplier.first()
            self.assertEqual(sorted(set(m)), [1.0, 1000.0])          # venues quote 1 coin or 1000 coins
            hit = {(r.venue, r.symbol) for r in raw[raw.asset == a].itertuples()
                   if r.flag == "multiplier" and abs(r.pow10) == 3}
            self.assertTrue(hit, a)                                  # raw closes: the units clash is seen
        self.assertFalse(set(adj.flag) & {"multiplier", "level"})    # the panel's multipliers are right


if __name__ == "__main__":
    unittest.main()
