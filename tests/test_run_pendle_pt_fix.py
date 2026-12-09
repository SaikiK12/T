import subprocess
import sys
import unittest

from scripts import run_pendle_pt as rp
from scripts import run_pendle_pt_fix as fix
from tests.test_run_pendle_pt import E18, Chain, market

ENTRY = "2025-03-01T00:00:00.000Z"          # 106 days before the fake expiry (1_750_000_000, 2025-06-15)
ENTRY_TS = rp.iso_ts(ENTRY)
HIST = {"0xm": [{"timestamp": ENTRY, "impliedApy": 0.12, "tvl": 5e6}]}


class Chain2(Chain):
    """R549's fake chain plus DefiLlama's block endpoint, which R551 uses for the entry block."""

    def __call__(self, url, data=None, **kw):
        if "coins.llama.fi/block/" in url:
            self.calls += 1
            ts = int(url.rsplit("/", 1)[1])
            return 200, {"height": ts // 12, "timestamp": ts - ts % 12}
        return super().__call__(url, data=data, **kw)


def chain_units(er_raw, price, sy_dec=18, tok_dec=18, ratio=1.0, after=None, pt_dec=None):
    """A fake chain whose SY index reads `er_raw` (the on-chain integer), the same at entry and exit.

    `price` is the yield token's USD price; `after` (a price) replaces it after the entry, for a failure.
    """
    p = price if after is None else (lambda ts: price if ts <= ENTRY_TS + 86400 else after)
    return Chain2({("0xsy", rp.SEL_DECIMALS): sy_dec, ("0xpt", rp.SEL_DECIMALS): pt_dec, ("0xtok", rp.SEL_DECIMALS): tok_dec,
                  ("0xsy", rp.SEL_EXCHANGE_RATE): er_raw, ("0xyt", rp.SEL_PY_STORED): er_raw,
                  ("0xsy", rp.SEL_PREVIEW_REDEEM): int(ratio * 10 ** tok_dec), ("0xsy", rp.SEL_PAUSED): None},
                 prices={"0xtok": p, "0xusdc": 1.0}, hist=HIST)


class FixTests(unittest.TestCase):
    def test_base_unit_index_is_rescaled(self):
        # Midas-like: an 18-decimal SY over USDC whose index reads 1.084e6 raw (1.084 USDC a share, in base units)
        c = chain_units(1_084_000, price=1.084)
        rec = fix.market_record(market(), c)
        self.assertEqual((rec["units_k"], rec["units_how"]), (12, "measured"))
        self.assertAlmostEqual(rec["v1"], 1.0)
        self.assertGreater(rp.exit_value(market(), get=chain_units(1_084_000, price=1.084))["v1"], 1e11)  # R549

    def test_normalised_index_is_left_alone(self):
        # RLP- or xSolvBTC-like: the index is normalised although the PT declares fewer decimals: k = 0
        rec = fix.market_record(market(), chain_units(int(1.2 * E18), price=1.2, tok_dec=18))
        self.assertEqual(rec["units_k"], 0)
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_a_failure_after_entry_is_kept(self):
        # the unit is set at the entry, so a 70% loss at the exit stays a 70% loss (no rounding at the exit)
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084, after=1.084 * 0.3))
        self.assertEqual(rec["units_k"], 12)
        self.assertAlmostEqual(rec["v1"], 0.3)
        self.assertNotEqual(rec["p_yield_7d"], "")               # a hit: the stale-mark check ran

    def test_unread_unit_falls_back_to_the_decimals(self):
        # no yield-token price at the entry, an 18-decimal SY over a 6-decimal PT: k = 12 from the decimals
        c = chain_units(1_084_000, price=lambda ts: None if ts <= ENTRY_TS + 86400 else 1.084, pt_dec=6)
        rec = fix.market_record(market(), c)
        self.assertEqual((rec["units_k"], rec["units_kdec"]), (12, 12))
        self.assertEqual(rec["units_how"], "decimals (no yield-token price at entry)")
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_unit_unread_and_no_decimals_takes_the_bound(self):
        # no price at the entry and no PT decimals: reading 1 is 0, reading 2 the unitless A x exchangeRate / I
        c = chain_units(1_084_000, price=lambda ts: None if ts <= ENTRY_TS + 86400 else 1.084)
        rec = fix.market_record(market(), c)
        self.assertEqual(rec["units_k"], "")
        self.assertTrue(rec["units_how"].startswith("units unread"))
        self.assertEqual((rec["exit_status"], rec["v1"]), ("units unread", 0.0))
        self.assertAlmostEqual(rec["v2"], 1.0)

    def test_measured_unit_wins_over_the_decimals(self):
        # RLP-like: SY 18, PT 6, but the index is normalised: measured k = 0 although the decimals say 12
        rec = fix.market_record(market(), chain_units(int(1.2 * E18), price=1.2, pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_kdec"], rec["units_how"]), (0, 12, "measured"))
        self.assertAlmostEqual(rec["v1"], 1.0)
        self.assertEqual(fix.units_summary([rec])["n_measured_differs_from_decimals_book"], 1)

    def test_a_unit_sized_exit_is_listed(self):
        # an RLP-like contract left to the decimals (no price at entry) reads E near 1e-12: listed as suspect
        c = chain_units(int(1.2 * E18), price=lambda ts: None if ts <= ENTRY_TS + 86400 else 1.2, pt_dec=6)
        rec = fix.market_record(market(), c)
        self.assertEqual(rec["units_k"], 12)
        sus = fix.units_summary([rec])["units_suspect_book"]
        self.assertEqual(len(sus), 1)
        self.assertLess(sus[0][-1], 1e-6)

    def test_factor_two_is_reported_ambiguous(self):
        rec = fix.market_record(market(), chain_units(int(1.0 * E18), price=2.5))
        self.assertEqual((rec["units_k"], rec["units_how"]), (0, "ambiguous"))

    def test_no_entry_leaves_the_book(self):
        c = chain_units(int(1.0 * E18), price=1.0)
        c.hist = {"0xm": [{"timestamp": ENTRY, "impliedApy": 0.01, "tvl": 5e6}]}
        rec = fix.market_record(market(), c)
        self.assertEqual((rec["entry_ts"], rec["units_how"]), ("", "no entry; units unread"))
        self.assertFalse(rp.in_book(rec))

    def test_no_entry_takes_the_decimals_for_the_universe_context(self):
        c = chain_units(1_084_000, price=1.084, pt_dec=6)
        c.hist = {"0xm": [{"timestamp": ENTRY, "impliedApy": 0.01, "tvl": 5e6}]}
        rec = fix.market_record(market(), c)
        self.assertEqual((rec["units_k"], rec["units_how"]), (12, "no entry; decimals"))
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_a_failed_entry_read_stops_the_run(self):
        c = chain_units(1_084_000, price=1.084)

        def limited(url, data=None, **kw):
            if "coins.llama.fi/block/" in url:
                return 429, None
            return c(url, data=data, **kw)
        with self.assertRaises(SystemExit):
            fix.market_record(market(), limited)

    def test_the_command_itself_runs(self):
        r = subprocess.run([sys.executable, "scripts/run_pendle_pt_fix.py", "run"], cwd=fix.ROOT,
                           capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertIn("not frozen", r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main()
