import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import run_pendle_pt as rp
from scripts import run_pendle_pt_fix as fix
from tests.test_run_pendle_pt import E18, Chain, market

ENTRY = "2025-03-01T00:00:00.000Z"          # 106 days before the fake expiry (1_750_000_000, 2025-06-15)
ENTRY_TS = rp.iso_ts(ENTRY)
HIST = {"0xm": [{"timestamp": ENTRY, "impliedApy": 0.12, "tvl": 5e6}]}


class Chain2(Chain):
    """R549's fake chain plus DefiLlama's block endpoint, which R551 uses for the entry block."""
    lag = 0

    def __call__(self, url, data=None, **kw):
        if "coins.llama.fi/block/" in url:
            self.calls += 1
            ts = int(url.rsplit("/", 1)[1])
            return 200, {"height": ts // 12, "timestamp": ts - ts % 12 - self.lag}
        return super().__call__(url, data=data, **kw)


def chain_units(er_raw, price, sy_dec=18, tok_dec=18, ratio=1.0, after=None, pt_dec=None, paused=None):
    """A fake chain whose SY index reads `er_raw` (the on-chain integer), the same at entry and exit.

    `price` is the yield token's USD price (a number or a function of time); `after` replaces it after the entry.
    `pt_dec` None makes PT.decimals() revert.
    """
    p = price if after is None else (lambda ts: price if ts <= ENTRY_TS + 86400 else after)
    return Chain2({("0xsy", rp.SEL_DECIMALS): sy_dec, ("0xpt", rp.SEL_DECIMALS): pt_dec,
                   ("0xtok", rp.SEL_DECIMALS): tok_dec,
                   ("0xsy", rp.SEL_EXCHANGE_RATE): er_raw, ("0xyt", rp.SEL_PY_STORED): er_raw,
                   ("0xsy", rp.SEL_PREVIEW_REDEEM): int(ratio * 10 ** tok_dec), ("0xsy", rp.SEL_PAUSED): paused},
                  prices={"0xtok": p, "0xusdc": 1.0}, hist=HIST)


def no_entry_price(v):
    return lambda ts: None if ts <= ENTRY_TS + 86400 else v


class ChooseK(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(fix.choose_k(None, 0.0, 1.0)[3], "units unread (decimals)")
        self.assertEqual(fix.choose_k(0, 5.0, 1e-9)[:1], (0,))                 # no gap: 0 whatever the reads say
        self.assertEqual(fix.choose_k(12, 11.9, 1.1e-12)[0], 12)              # standard SY
        self.assertEqual(fix.choose_k(12, 0.01, 1.2)[0], 0)                   # normalised SY
        self.assertEqual(fix.choose_k(12, None, 1.2)[:2], (0, None))          # index only
        self.assertEqual(fix.choose_k(2, None, 2.357e-4)[0], 2)               # Flux fUSDC: 0.0236 USDC a share
        self.assertIsNone(fix.choose_k(12, 12.0, 1.2)[0])                     # value and index disagree: bound
        self.assertEqual(fix.choose_k(12, 11.5, None)[0], 12)                 # a price 3x off cannot flip it
        self.assertEqual(fix.choose_k(2, 1.0, 1.0)[:2], (None, "tie"))        # midway: ambiguous, the bound


class FixTests(unittest.TestCase):
    def test_base_unit_index_is_rescaled(self):
        # Midas-like: SY 18, PT 6, index 1.084e6 raw (1.084 USDC a share in base units): k = 12
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084, pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_how"]), (12, "value and index"))
        self.assertAlmostEqual(rec["v1"], 1.0)
        self.assertGreater(rp.exit_value(market(), get=chain_units(1_084_000, price=1.084, pt_dec=6))["v1"], 1e11)

    def test_normalised_index_with_a_decimal_gap_is_left_alone(self):
        # RLP-like: SY 18, PT 6, index normalised to 1e18: k = 0 by the value and by the index
        rec = fix.market_record(market(), chain_units(int(1.2 * E18), price=1.2, pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_kdec"], rec["units_how"]), (0, 12, "value and index"))
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_normalised_index_with_no_price_at_entry_takes_the_index(self):
        # the case the decimals fallback of draft 3 valued at 1e-12 (critic a2): the index gives 0
        rec = fix.market_record(market(), chain_units(int(1.2 * E18), price=no_entry_price(1.2), pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_how"]), (0, "index (no yield-token price at entry)"))
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_base_unit_index_with_no_price_at_entry_takes_the_index(self):
        rec = fix.market_record(market(), chain_units(1_084_000, price=no_entry_price(1.084), pt_dec=6))
        self.assertEqual(rec["units_k"], 12)
        self.assertAlmostEqual(rec["v1"], 1.0)

    def test_previewredeem_reverting_at_entry_takes_the_index(self):
        def get(url, data=None, **kw):
            c = chain_units(1_084_000, price=1.084, pt_dec=6)
            if data and rp.SEL_PREVIEW_REDEEM[2:] in data.decode() and hex(ENTRY_TS // 12) in data.decode():
                return 200, {"error": {"code": 3, "message": "execution reverted"}}
            return c(url, data=data, **kw)
        rec = fix.market_record(market(), get)
        self.assertEqual(rec["units_k"], 12)
        self.assertTrue(rec["units_how"].startswith("index (previewRedeem reverts at entry)"))

    def test_value_and_index_disagree_takes_the_bound(self):
        # index normalised (1.2) but the yield token priced 1e12 times its asset at entry: ambiguous, bound
        c = chain_units(int(1.2 * E18), price=lambda ts: 1.2e12 if ts <= ENTRY_TS + 86400 else 1.2, pt_dec=6)
        rec = fix.market_record(market(), c)
        self.assertEqual(rec["units_k"], "")
        self.assertTrue(rec["units_how"].startswith("ambiguous"))
        self.assertEqual((rec["exit_status"], rec["v1"]), ("units unread", 0.0))
        self.assertAlmostEqual(rec["v2"], 1.0)

    def test_a_failure_after_entry_is_kept(self):
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084, after=1.084 * 0.3, pt_dec=6))
        self.assertEqual(rec["units_k"], 12)
        self.assertAlmostEqual(rec["v1"], 0.3)
        self.assertNotEqual(rec["p_yield_7d"], "")               # R549's hit test ran

    def test_ok_after_a_pause_is_rescaled_without_the_hit_check(self):
        # paused at +1 h, open at +7 d: "ok at +168h", rescaled; R549 ran the stale-mark check on "ok" only
        exp = 1_750_000_000
        c = chain_units(1_084_000, price=1.084, after=1.084 * 0.3, pt_dec=6, paused=lambda b: 1 if b and b * 12 < exp + 2 * 86400 else 0)
        rec = fix.market_record(market(), c)
        self.assertTrue(str(rec["exit_status"]).startswith("ok at"))
        self.assertAlmostEqual(rec["v1"], 0.3)
        self.assertEqual(rec["p_yield_7d"], "")

    def test_decimals_unread_takes_the_bound(self):
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084))      # PT.decimals() reverts
        self.assertEqual((rec["units_how"], rec["exit_status"], rec["v1"]), ("units unread (decimals)", "units unread", 0.0))

    def test_a_unit_sized_exit_is_listed(self):
        # equal decimals but a ray-scaled index (1e27): k = 0 by rule, E near 1e-9, listed as suspect
        rec = fix.market_record(market(), chain_units(int(1.2e27), price=1.2, pt_dec=18))
        self.assertEqual(rec["units_k"], 0)
        sus = fix.units_summary([rec])["units_suspect_book"]
        self.assertEqual(len(sus), 1)
        self.assertLess(sus[0][-1], 1e-6)

    def test_a_dead_token_whose_unit_was_confirmed_at_entry_is_a_loss_not_a_unit(self):
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084, after=1e-9, pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_how"]), (12, "value and index"))
        u = fix.units_summary([rec])
        self.assertEqual((u["units_suspect_book"], u["n_dead_anchored_book"]), ([], 1))

    def test_a_small_gap_is_flipped_for_the_sensitivity_verdict(self):
        # a Compound-style share (SY 8, PT 6, 0.0215 asset a share): k 2, which the E gate could not check
        rec = fix.market_record(market(), chain_units(int(2.15e14), price=0.0215, sy_dec=8, tok_dec=8, pt_dec=6))
        self.assertEqual((rec["units_k"], rec["units_how"]), (2, "value and index"))
        self.assertAlmostEqual(rec["v1"], 1.0)
        alt, flipped = fix.flip_small_gaps([rec])
        self.assertEqual(flipped, [("0xm", rec["asset"], 2, 0)])
        self.assertAlmostEqual(alt[0]["v1"], 100.0)
        self.assertAlmostEqual(rec["v1"], 1.0)                     # the records themselves are not touched
        big = fix.market_record(market(), chain_units(1_084_000, price=1.084, pt_dec=6))   # gap 12: the gate's
        self.assertEqual(fix.flip_small_gaps([big])[1], [])

    def test_no_entry_uses_the_exit_index(self):
        c = chain_units(1_084_000, price=1.084, pt_dec=6)
        c.hist = {"0xm": [{"timestamp": ENTRY, "impliedApy": 0.01, "tvl": 5e6}]}
        rec = fix.market_record(market(), c)
        self.assertEqual((rec["entry_ts"], rec["units_k"], rec["units_how"]), ("", 12, "no entry; index"))
        self.assertFalse(rp.in_book(rec))

    def test_a_failed_entry_block_stops_the_run(self):
        c = chain_units(1_084_000, price=1.084, pt_dec=6)

        def limited(url, data=None, **kw):
            return (429, None) if "coins.llama.fi/block/" in url else c(url, data=data, **kw)
        with self.assertRaises(SystemExit):
            fix.market_record(market(), limited)

    def test_a_failed_asset_price_at_entry_stops_the_run(self):
        c = chain_units(1_084_000, price=1.084, pt_dec=6)

        def limited(url, data=None, **kw):
            if "prices/historical" in url and "0xusdc" in url and f"/{ENTRY_TS}/" in url:
                return 429, None
            return c(url, data=data, **kw)
        with self.assertRaises(SystemExit):
            fix.market_record(market(), limited)

    def test_a_late_defillama_block_is_refused(self):
        c = chain_units(1_084_000, price=1.084, pt_dec=6)
        c.lag = 120
        self.assertIsNone(fix.block_at(ENTRY_TS, c))

    def test_diff_against_r549(self):
        rec = fix.market_record(market(), chain_units(1_084_000, price=1.084, pt_dec=6))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.csv"
            with open(p, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["market", "hist_status", "entry_ts", "entry_how", "exit_status",
                                                  "asset_type"], lineterminator="\n")
                w.writeheader()
                w.writerow({"market": "0xm", "hist_status": 200, "entry_ts": ENTRY_TS, "entry_how": "filter",
                            "exit_status": "ok", "asset_type": "0"})
            self.assertEqual(fix.diff_vs_r549([rec], p), [])
            rec2 = dict(rec, entry_ts=ENTRY_TS + 86400)
            self.assertEqual(fix.diff_vs_r549([rec2], p)[0][1], "entry_ts")
            self.assertEqual(fix.r549_book(p), {"0xm"})
            # a unit unread is compared by the status R549's code gave, so it is no difference (critic 2, item 2)
            unread = fix.market_record(market(), chain_units(1_084_000, price=1.084))
            self.assertEqual((unread["exit_status"], unread["exit_status_r549"]), ("units unread", "ok"))
            self.assertEqual(fix.diff_vs_r549([unread], p), [])
            self.assertEqual(fix.diff_vs_r549([dict(unread, exit_status_r549="ok at +168h")], p)[0][1], "exit_status")

    def test_the_command_itself_runs(self):
        r = subprocess.run([sys.executable, "scripts/run_pendle_pt_fix.py", "run"], cwd=fix.ROOT,
                           capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertIn("not frozen", r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main()
