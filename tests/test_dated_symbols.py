"""lab/dated_symbols: Binance dated-futures quote parse (docs/reviews/track_a_carry_campaign_20261221.md section 4)."""
import unittest
from pathlib import Path

import pandas as pd

from lab import dated_symbols as ds

ROOT = Path(__file__).resolve().parent.parent
DATED = ROOT / "data" / "allvenue_funding" / "dated"
CM_PERPS = ["ADAUSD_PERP", "BCHUSD_PERP", "BNBUSD_PERP", "BTCUSD_PERP", "DOTUSD_PERP", "ETHUSD_PERP", "LINKUSD_PERP"]
UM_PERPS = {"BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "1000PEPEUSDT", "BTCUSDC"}


def frozen_rule(pair):
    """scripts/fetch_dated_futures.py line 160-161, as frozen."""
    quote = next(q for q in ("USDT", "BUSD", "USDC", "USD") if pair.endswith(q))
    return pair[: -len(quote)], quote


class Parse(unittest.TestCase):
    def test_the_frozen_rule_reads_bnbusd_as_bn_busd(self):
        self.assertEqual(frozen_rule("BNBUSD"), ("BN", "BUSD"))

    def test_bnbusd_is_bnb_usd(self):
        known = ds.known_bases(CM_PERPS, "cm")
        self.assertIn("BNB", known)
        self.assertEqual(ds.split_dated("BNBUSD_250328", "cm", known), ("BNB", "USD", "250328", True))

    def test_coin_margined_quote_is_usd_even_without_known_bases(self):
        self.assertEqual(ds.split_dated("BNBUSD_250328", "cm"), ("BNB", "USD", "250328", False))

    def test_usd_m_names(self):
        known = ds.known_bases(UM_PERPS, "um")
        self.assertEqual(ds.split_dated("BTCBUSD_210625", "um", known), ("BTC", "BUSD", "210625", True))
        self.assertEqual(ds.split_dated("BTCUSDT_250328", "um", known), ("BTC", "USDT", "250328", True))
        self.assertEqual(ds.split_dated("ETHUSDC_250328", "um", known), ("ETH", "USDC", "250328", True))

    def test_known_base_beats_a_longer_quote(self):
        known = ds.known_bases(CM_PERPS, "cm")
        self.assertEqual(ds.split_pair("BNBUSD", "any", known), ("BNB", "USD", True))
        self.assertEqual(ds.split_pair("BNBUSD", "any"), ("BN", "BUSD", False))     # nothing known: flagged
        self.assertEqual(ds.split_pair("BTCBUSD", "any", {"BTC"}), ("BTC", "BUSD", True))
        self.assertEqual(ds.split_pair("FOOFDUSD", "um", known={"FOO"}), ("FOO", "FDUSD", True))

    def test_bad_names_raise(self):
        with self.assertRaises(ValueError):
            ds.split_dated("BTCUSD_PERP", "cm")
        with self.assertRaises(ValueError):
            ds.split_pair("BTCEUR", "um")

    def test_row_maps_bnb_to_the_bnbusdt_asset(self):
        r = ds.binance_dated_row("BNBUSD_250328", "cm", UM_PERPS, ds.known_bases(CM_PERPS, "cm"), 1743148800000)
        self.assertEqual((r["base"], r["quote"], r["asset"], r["multiplier"], r["margin"], r["known_base"]),
                         ("BNB", "USD", "BNBUSDT", 1.0, "inverse", True))


@unittest.skipUnless((DATED / "binance_cm" / "contracts.csv").exists(), "dated panel not linked")
class FrozenFile(unittest.TestCase):
    def test_only_the_24_bnbusd_rows_change_and_r601_already_used_their_corrected_asset(self):
        from scripts import run_a_cashbasis as cb
        changed = []
        for market in ("cm", "um"):
            c = pd.read_csv(DATED / f"binance_{market}" / "contracts.csv")
            pairs = [s.rpartition("_")[0] for s in c.symbol]
            known = {ds.split_pair(p, market)[0] for p in pairs}          # the file's own bases, corrected
            for row, pair in zip(c.itertuples(index=False), pairs):
                base, quote, _, ok = ds.split_dated(row.symbol, market, known)
                self.assertTrue(ok)
                if (base, quote) != (row.base, row.quote):
                    changed.append(row.symbol)
                    want = base + "USDT"
                    # R601 (scripts/run_a_cashbasis.dated_asset) keyed the row as the corrected parse does
                    self.assertEqual(cb.dated_asset(f"binance_{market}", row.symbol, row.asset), want)
                else:
                    self.assertEqual(cb.dated_asset(f"binance_{market}", row.symbol, row.asset), row.asset)
        self.assertEqual(len(changed), 24)
        self.assertTrue(all(s.startswith("BNBUSD_") for s in changed))


if __name__ == "__main__":
    unittest.main()
