"""R549 bitstamp_gap_v1: scripts/run_bitstamp_gap.py and scripts/fetch_hl_funding_bitstamp.py, synthetic only.

Nothing here reads data/ or writes under the repository: fixtures live in temporary directories and the fetch script
is driven through a stub for its HTTP function (no network).
"""
import contextlib
import importlib.util
import io
import json
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rg = _load("run_bitstamp_gap", "scripts/run_bitstamp_gap.py")
fh = _load("fetch_hl_funding_bitstamp", "scripts/fetch_hl_funding_bitstamp.py")
quiet = lambda: contextlib.redirect_stdout(io.StringIO())  # noqa: E731


class SelftestTests(unittest.TestCase):
    def test_selftest_passes_and_leaves_repository_alone(self):
        before = rg._dir_snapshot(ROOT / "data" / "bitstamp_gap")
        with quiet(), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(rg.main(["--selftest"]), 0)
        self.assertEqual(rg._dir_snapshot(ROOT / "data" / "bitstamp_gap"), before)


class RuleTests(unittest.TestCase):
    def test_signal_threshold_minimum_days_and_sign(self):
        self.assertEqual(rg.signal_from([0.001] * 10 + [math.nan] * 4)[0], 1)
        self.assertEqual(rg.signal_from([0.001] * 9 + [math.nan] * 5)[0], 0)
        self.assertEqual(rg.signal_from([-0.001] * 14)[0], -1)
        g = 0.05 / 365
        self.assertEqual(rg.signal_from([g * 1.001] * 14)[0], 1)
        self.assertEqual(rg.signal_from([g * 0.999] * 14)[0], 0)

    def test_decision_boundaries(self):
        self.assertEqual(rg.decide(0.1, 0.05, 2.0, 0.01, 0.01), "DATA_PASS")
        self.assertEqual(rg.decide(0.1, 0.05, 1.99, 0.01, 0.01), "PARTIAL")
        self.assertEqual(rg.decide(0.1, 0.0, 5.0, 0.01, 0.01), "PARTIAL")
        self.assertEqual(rg.decide(0.1, 0.05, 5.0, 0.01, -0.01), "PARTIAL")
        self.assertEqual(rg.decide(0.0, -0.05, 5.0, 0.01, 0.01), "NULL")
        self.assertEqual(rg.decide(0.1, 0.05, math.nan, 0.01, 0.01), "PARTIAL")

    def test_turnover_charges_entry_exit_and_flip(self):
        P = np.array([[0.0, 1.0, 1.0, -1.0, 0.0]])
        T = rg.turnover(P, np.ones((1, 5), dtype=bool), [4])
        self.assertEqual(list(T), [0.0, 1.0, 0.0, 2.0, 1.0])
        self.assertAlmostEqual(2 * rg.cost_unit(1), 13e-4)       # a round trip is 13 bp at 1x
        self.assertAlmostEqual(rg.cost_unit(3), 3 * rg.cost_unit(1))

    def test_clock_attribution_and_rounding(self):
        mid = rg.day_num(date(2026, 1, 10)) * rg.DAY_S
        self.assertEqual(rg.day_of(mid), rg.day_num(date(2026, 1, 10)))
        self.assertEqual(rg.day_of(mid + rg.HOUR_S), rg.day_num(date(2026, 1, 10)) + 1)
        self.assertEqual(rg.round_hour_s(mid + 1), mid)
        self.assertEqual(rg.round_hour_s(mid - 1), mid)
        self.assertEqual(rg.round_hour_s(mid + 1800), mid + rg.HOUR_S)

    def test_blocks_report_all_three_cost_levels(self):
        start = rg.day_num(date(2026, 3, 1))
        days = range(-14, 20)
        ser = rg._series_from({start + j: 0.0008 for j in days}, {start + j: 0.0 for j in days})
        res, daily, _ = rg.evaluate(ser, ["AAA"], date(2026, 3, 1), date(2026, 3, 10))
        self.assertEqual(sorted(res["portfolio"]["costs"]), ["1x", "2x", "3x"])
        nets = [res["portfolio"]["costs"][k]["net_ann"] for k in ("1x", "2x", "3x")]
        self.assertGreater(nets[0], nets[1])
        self.assertGreater(nets[1], nets[2])
        self.assertAlmostEqual(nets[0] - nets[1], nets[1] - nets[2], places=9)


class FrozenInputTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="bitstamp_gap_test_")
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def run_quiet(self, lay, **kw):
        with quiet():
            return rg.run_pipeline(lay, **kw)

    def test_clean_run_writes_three_files_and_skips_absent_coins(self):
        lay = rg._make_root(self.tmp / "a", ["BTC", "ETH"])
        summary = self.run_quiet(lay)
        self.assertEqual(sorted(p.name for p in lay.results.iterdir()),
                         ["coin_days.csv", "portfolio_daily.csv", "summary.json"])
        self.assertEqual(summary["coins_used"], ["BTC", "ETH"])
        self.assertEqual(summary["trials"], 1)
        self.assertIn(summary["decision"]["outcome"], ("DATA_PASS", "PARTIAL", "NULL"))
        on_disk = json.loads((lay.results / "summary.json").read_text())
        self.assertEqual(on_disk["registry_id"], "R549")

    def test_edit_between_measurement_and_second_check_writes_nothing(self):
        lay = rg._make_root(self.tmp / "b", ["BTC"])
        target = lay.root / rg.bs_rel("DOGE")

        def edit(stage):
            target.write_bytes(target.read_bytes() + b"x,1,,0\n")

        with self.assertRaises(rg.GapError):
            self.run_quiet(lay, hook=edit)
        self.assertFalse(lay.results.exists())
        self.assertEqual(list(lay.lane.glob("results.tmp.*")), [])

    def test_hash_covers_the_bytes_that_are_parsed(self):
        lay = rg._make_root(self.tmp / "c", ["BTC"])
        victim = lay.root / rg.hl_rel("BTC")
        original = victim.read_bytes()
        victim.write_bytes(original.replace(b"1.6666", b"1.6667", 1))
        self.assertNotEqual(original, victim.read_bytes())
        with self.assertRaises(rg.GapError):
            self.run_quiet(lay)
        self.assertFalse(lay.results.exists())

    def test_symlink_and_missing_input_are_refused(self):
        lay = rg._make_root(self.tmp / "d", ["BTC"])
        p = lay.root / rg.bs_rel("ETH")
        other = self.tmp / "copy.csv"
        other.write_bytes(p.read_bytes())
        p.unlink()
        p.symlink_to(other)
        with self.assertRaisesRegex(rg.GapError, "symlink"):
            self.run_quiet(lay)
        p.unlink()
        with self.assertRaisesRegex(rg.GapError, "missing"):
            self.run_quiet(lay)

    def test_second_run_does_not_replace_results(self):
        lay = rg._make_root(self.tmp / "e", ["BTC"])
        self.run_quiet(lay)
        keep = (lay.results / "summary.json").read_bytes()
        with self.assertRaises(rg.GapError):
            self.run_quiet(lay)
        self.assertEqual((lay.results / "summary.json").read_bytes(), keep)

    def test_cli_has_no_data_or_out_override(self):
        for flag in ("--data", "--out"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                rg._parse_args([flag, "/tmp/x"])

    def test_inputs_block_parser_is_strict(self):
        h = "0" * 64
        self.assertEqual(rg.parse_block(f"```inputs\n{h}  a/b.csv\n```"), {"a/b.csv": h})
        for bad in (f"{h} a", f"{h}  /abs", f"{h}  ../up", "zz  a", f"{h}  a\n{h}  a"):
            with self.subTest(bad=bad), self.assertRaises(rg.GapError):
                rg.parse_block(f"```inputs\n{bad}\n```")

    def test_prereg_pins_the_current_code_when_it_exists(self):
        path = ROOT / "experiments" / "bitstamp_gap_v1" / "PREREG.md"
        self.assertTrue(path.exists())
        block = rg.parse_block(path.read_text())
        for rel in ("scripts/run_bitstamp_gap.py", "scripts/fetch_hl_funding_bitstamp.py",
                    "lab/stats.py", "lab/prereg.py"):
            self.assertEqual(block[rel], rg.sha256_file(ROOT / rel), rel)
        for c in rg.COINS:
            self.assertIn(rg.bs_rel(c), block)


class FetchTests(unittest.TestCase):
    """The fetch script against a stubbed HTTP function. No network, nothing written outside a temp directory."""

    START = "2025-01-01T00:00:00Z"
    END = "2025-02-01T00:00:00Z"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="bitstamp_gap_fetch_")
        self.out = Path(self._tmp.name) / "hl"
        self.addCleanup(self._tmp.cleanup)
        self.t0 = fh.epoch_ms(self.START)
        self.hours = 31 * 24

    def stub(self, rows_by_coin, fail=()):
        calls = []

        def http(body, tries=6):
            calls.append(body)
            coin = body["coin"]
            if coin in fail:
                raise RuntimeError("boom")
            rows = sorted((r for r in rows_by_coin.get(coin, []) if body["startTime"] <= r["time"] < body["endTime"]),
                          key=lambda r: r["time"])
            return json.dumps(rows[:500]).encode()

        return http, calls

    def rows(self, n, drop=(), jitter=12):
        return [{"coin": "X", "fundingRate": "0.0000125", "premium": "-0.0001", "time": self.t0 + k * fh.HOUR_MS + jitter}
                for k in range(n) if k not in drop]

    def run_fetch(self, rows_by_coin, coins, fail=(), extra=()):
        http, calls = self.stub(rows_by_coin, fail)
        with mock.patch.object(fh, "http", http), mock.patch.object(fh, "COINS", coins), \
                mock.patch.object(fh, "PACE_S", 0.0), quiet(), contextlib.redirect_stderr(io.StringIO()):
            code = fh.main(["--start", self.START, "--end", self.END, "--out", str(self.out), *extra])
        return code, calls

    def test_pages_dedupes_hashes_and_skips_coins_without_history(self):
        data = {"BTC": self.rows(self.hours, drop={100, 101}) + self.rows(5)}       # 5 duplicated timestamps
        code, calls = self.run_fetch(data, ["BTC", "ZZZ"])
        self.assertEqual(code, 0)
        man = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual(man["skipped_no_hl_data"], ["ZZZ"])
        self.assertFalse((self.out / "ZZZ.csv").exists())
        ent = man["files"]["BTC.csv"]
        self.assertEqual(ent["rows"], self.hours - 2)
        self.assertEqual(ent["sha256"], fh.hashlib.sha256((self.out / "BTC.csv").read_bytes()).hexdigest())
        self.assertEqual(man["gaps"]["BTC"]["missing_hours"], 2)
        self.assertGreaterEqual(len([c for c in calls if c["coin"] == "BTC"]), 2)        # more than 500 rows: paged
        self.assertTrue(all(c["type"] == "fundingHistory" for c in calls))
        header = (self.out / "BTC.csv").read_text().splitlines()[0]
        self.assertEqual(header, "time,rate,premium")
        self.assertEqual(len((self.out / "receipts.jsonl").read_text().splitlines()), len(calls))

    def test_failure_exits_1_and_leaves_no_csv(self):
        code, _ = self.run_fetch({"BTC": self.rows(48), "ETH": self.rows(48)}, ["BTC", "ETH"], fail=("ETH",))
        self.assertEqual(code, 1)
        self.assertTrue((self.out / "BTC.csv").exists())
        self.assertFalse((self.out / "ETH.csv").exists())
        man = json.loads((self.out / "manifest.json").read_text())
        self.assertEqual([f["coin"] for f in man["failures"]], ["ETH"])

    def test_refuses_to_overwrite_manifest_receipts_or_csv(self):
        for existing in ("manifest.json", "receipts.jsonl", "BTC.csv"):
            with self.subTest(existing=existing):
                self.out.mkdir(parents=True, exist_ok=True)
                for p in self.out.iterdir():
                    p.unlink()
                (self.out / existing).write_text("keep")
                code, calls = self.run_fetch({"BTC": self.rows(48)}, ["BTC"])
                self.assertEqual(code, 2)
                self.assertEqual(calls, [])
                self.assertEqual((self.out / existing).read_text(), "keep")

    def test_refuses_bad_window(self):
        code, _ = self.run_fetch({}, ["BTC"], extra=["--end", "2024-01-01T00:00:00Z"])
        self.assertEqual(code, 2)
        with mock.patch.object(fh, "now_ms", lambda: fh.epoch_ms("2025-01-15T00:00:00Z")), quiet(), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(fh.main(["--start", self.START, "--end", self.END, "--out", str(self.out)]), 2)

    def test_default_window_covers_the_prereg(self):
        self.assertEqual(fh.DEFAULT_START, "2024-09-27T00:00:00Z")
        self.assertEqual(fh.DEFAULT_END, "2026-12-01T00:00:00Z")
        self.assertEqual(fh.COINS, rg.COINS)
        self.assertEqual(fh.OUT, ROOT / "data" / "bitstamp_gap" / "hl_funding")
        self.assertTrue(all(fh.valid_coin(c) for c in fh.COINS))
        self.assertFalse(fh.valid_coin("BTC\n"))
        self.assertFalse(fh.valid_coin("../x"))

    def test_malformed_page_is_a_failure(self):
        bad = {"BTC": [{"time": self.t0}]}
        code, _ = self.run_fetch(bad, ["BTC"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
