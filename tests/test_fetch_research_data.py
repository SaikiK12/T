"""Offline tests for scripts/fetch_rth_night.py and scripts/fetch_oracle_echo.py (audit items X-01..X-05).

Every test uses a temporary directory and a fake HTTP function. Nothing here touches the network or data/.
"""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import fetch_oracle_echo as oe
from scripts import fetch_rth_night as rt

ROOT = Path(__file__).resolve().parent.parent
HOUR = 3_600_000
NOW = rt.epoch_ms("2026-12-04T09:20:00Z")      # the pretend fetch time
START = "2026-12-04T05:00:00Z"
END = "2026-12-04T10:00:00Z"                   # later than NOW, so the 09:00 candle is still forming


def candle(t):
    return {"t": t, "T": t + HOUR - 1, "o": "1", "h": "2", "l": "0.5", "c": "1.5", "v": "10", "n": 3}


class FakeHyperliquid:
    """Stands in for fetch_rth_night.http: takes the request body, returns raw response bytes."""

    def __init__(self, fail=(), candle_override=None, funding_override=None):
        self.fail, self.calls = set(fail), []
        self.candle_override, self.funding_override = candle_override, funding_override

    def __call__(self, body, tries=6):
        self.calls.append(body)
        if body["type"] == "candleSnapshot":
            req = body["req"]
            if req["coin"] in self.fail:
                raise OSError("boom " + req["coin"])
            if self.candle_override is not None:
                return json.dumps(self.candle_override(req)).encode()
            first = rt.hour_floor(req["startTime"] + HOUR - 1)
            return json.dumps([candle(t) for t in range(first, req["endTime"], HOUR)]).encode()
        if self.funding_override is not None:
            return json.dumps(self.funding_override(body)).encode()
        return json.dumps([{"time": rt.epoch_ms(START) + HOUR, "fundingRate": "0.0001", "premium": "0"}]).encode()


class RthBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.out = self.dir / "out"
        self.universe = self.dir / "universe.csv"
        self.set_universe(["AAA", "BBB"])
        for target, value in (("UNIVERSE", self.universe), ("CONTROL_N", 2), ("TREATED", []),
                              ("PACE_S", 0), ("OUT", self.dir / "must_not_be_used")):
            p = mock.patch.object(rt, target, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(rt, "now_ms", lambda: NOW)
        p.start()
        self.addCleanup(p.stop)

    def set_universe(self, coins):
        self.universe.write_text("coin\n" + "".join(c + "\n" for c in coins))

    def run_main(self, fake, *extra, out=None):
        with mock.patch.object(rt, "http", fake):
            return rt.main(["--start", START, "--end", END, "--out", str(out or self.out), *extra])

    def manifest(self):
        return json.loads((self.out / "manifest.json").read_text())


class RthFailureTest(RthBase):
    def test_x01_failures_give_exit_1_and_no_stale_csv(self):
        (self.out / "candles").mkdir(parents=True)
        stale = self.out / "candles" / "BBB.csv"
        stale.write_text("t,T,o,h,l,c,v,n\n1,2,3,4,5,6,7,8\n")
        fake = FakeHyperliquid(fail={"xyz:BBB"})
        self.assertEqual(self.run_main(fake), 1)
        self.assertFalse(stale.exists())
        self.assertFalse((self.out / "candles" / "BBB.csv.tmp").exists())
        self.assertTrue((self.out / "candles" / "AAA.csv").exists())
        m = self.manifest()
        self.assertEqual([(f["coin"], f["endpoint"]) for f in m["failures"]], [("BBB", "candleSnapshot")])
        self.assertNotIn("candles/BBB.csv", m["files"])
        self.assertIn("candles/AAA.csv", m["files"])

    def test_x01_funding_failure_gives_exit_1_and_no_csv(self):
        def boom(body):
            if body["coin"] == "xyz:AAA":
                raise OSError("funding down")
            return []
        self.assertEqual(self.run_main(FakeHyperliquid(funding_override=boom)), 1)
        self.assertFalse((self.out / "funding" / "AAA.csv").exists())
        self.assertEqual([f["endpoint"] for f in self.manifest()["failures"]], ["fundingHistory"])

    def test_x01_clean_run_exits_0(self):
        self.assertEqual(self.run_main(FakeHyperliquid()), 0)
        self.assertEqual(self.manifest()["failures"], [])

    def test_x01_module_exits_with_main_status(self):
        # the refusal path runs before any network or universe access; a non-zero status proves sys.exit(main())
        (self.out).mkdir()
        (self.out / "manifest.json").write_text("{}")
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_rth_night.py"), "--out", str(self.out)],
                           capture_output=True, text=True, cwd=ROOT, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("refusing", r.stderr)

    def test_failed_write_leaves_no_partial_file_and_keeps_the_old_one(self):
        target = self.dir / "x.csv"
        target.write_text("old\n")
        with self.assertRaises(ValueError):
            rt.write_csv(target, ["a"], _BadRows())
        self.assertEqual(target.read_text(), "old\n")
        self.assertFalse((self.dir / "x.csv.tmp").exists())


class _BadRows:
    def __iter__(self):
        raise ValueError("bad rows")


class RthOverwriteTest(RthBase):
    def test_x02_refuses_when_manifest_exists(self):
        self.out.mkdir()
        (self.out / "manifest.json").write_text('{"keep": 1}')
        fake = FakeHyperliquid()
        self.assertEqual(self.run_main(fake), 2)
        self.assertEqual(fake.calls, [])
        self.assertEqual((self.out / "manifest.json").read_text(), '{"keep": 1}')
        self.assertFalse((self.out / "candles").exists())

    def test_x02_never_appends_to_existing_receipts(self):
        self.out.mkdir()
        (self.out / "receipts.jsonl").write_text('{"old": 1}\n')
        fake = FakeHyperliquid()
        self.assertEqual(self.run_main(fake), 2)
        self.assertEqual(fake.calls, [])
        self.assertEqual((self.out / "receipts.jsonl").read_text(), '{"old": 1}\n')

    def test_x02_new_directory_runs_and_receipts_are_one_per_request(self):
        fake = FakeHyperliquid()
        self.assertEqual(self.run_main(fake), 0)
        lines = (self.out / "receipts.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), len(fake.calls))
        # a second run into the same directory is refused, so receipts cannot accumulate
        self.assertEqual(self.run_main(FakeHyperliquid()), 2)
        self.assertEqual((self.out / "receipts.jsonl").read_text().splitlines(), lines)
        # and into a new directory it works, with its own receipts
        other = self.dir / "other"
        fake2 = FakeHyperliquid()
        self.assertEqual(self.run_main(fake2, out=other), 0)
        self.assertEqual(len((other / "receipts.jsonl").read_text().splitlines()), len(fake2.calls))

    def test_x02_default_out_is_unchanged(self):
        src = (ROOT / "scripts" / "fetch_rth_night.py").read_text()
        self.assertIn('OUT = ROOT / "data" / "rth_night"', src)
        self.assertIn('ap.add_argument("--out", default=str(OUT)', src)


class RthFormingTest(RthBase):
    def test_x03_forming_candle_is_dropped_and_counted(self):
        self.assertEqual(self.run_main(FakeHyperliquid()), 0)
        m = self.manifest()
        last_complete = rt.epoch_ms("2026-12-04T08:00:00Z")
        for coin in ("AAA", "BBB"):
            rows = (self.out / "candles" / f"{coin}.csv").read_text().splitlines()[1:]
            self.assertEqual(int(rows[-1].split(",")[0]), last_complete)
            self.assertEqual(m["files"][f"candles/{coin}.csv"]["last_t"], last_complete)
        self.assertEqual(m["dropped_forming_candles"]["total"], 2)
        self.assertEqual(m["dropped_forming_candles"]["by_coin"], {"AAA": 1, "BBB": 1})

    def test_x03_boundary_candle_closing_exactly_at_fetch_time_is_kept(self):
        kept, n = rt.drop_forming([candle(NOW - HOUR), candle(NOW - HOUR + 1), candle(NOW)], NOW)
        self.assertEqual([int(x["t"]) for x in kept], [NOW - HOUR])
        self.assertEqual(n, 2)

    def test_x03_historical_window_drops_nothing(self):
        out2 = self.dir / "hist"
        with mock.patch.object(rt, "http", FakeHyperliquid()):
            self.assertEqual(rt.main(["--start", START, "--end", "2026-12-04T08:00:00Z", "--out", str(out2)]), 0)
        m = json.loads((out2 / "manifest.json").read_text())
        self.assertEqual(m["dropped_forming_candles"]["total"], 0)


class RthPagingTest(RthBase):
    def test_x04_candle_page_cap_raises(self):
        s0 = rt.epoch_ms(START)

        def full_pages(req):
            return [candle(req["startTime"] + i * HOUR) for i in range(5000)]
        with mock.patch.object(rt, "MAX_PAGES", 3), mock.patch.object(rt, "http", FakeHyperliquid(
                candle_override=full_pages)), mock.patch.object(rt, "PACE_S", 0):
            with self.assertRaisesRegex(RuntimeError, "page cap"):
                with open(self.dir / "r.jsonl", "w") as rec:
                    rt.candles("xyz:AAA", s0, s0 + 10 ** 12, rec)

    def test_x04_funding_page_cap_raises(self):
        s0 = rt.epoch_ms(START)

        def full_pages(body):
            return [{"time": body["startTime"] + i, "fundingRate": "0", "premium": "0"} for i in range(500)]
        with mock.patch.object(rt, "MAX_PAGES", 3), mock.patch.object(rt, "http", FakeHyperliquid(
                funding_override=full_pages)):
            with self.assertRaisesRegex(RuntimeError, "page cap"):
                with open(self.dir / "r.jsonl", "w") as rec:
                    rt.funding("xyz:AAA", s0, s0 + 10 ** 12, rec)

    def test_x04_history_that_ends_inside_the_cap_is_not_an_error(self):
        s0 = rt.epoch_ms(START)
        pages = {0: 5000, 1: 5000, 2: 7}      # third and last page is short
        calls = []

        def paged(req):
            k = len(calls)
            calls.append(k)
            return [candle(req["startTime"] + i * HOUR) for i in range(pages[k])]
        with mock.patch.object(rt, "MAX_PAGES", 3), mock.patch.object(rt, "http", FakeHyperliquid(
                candle_override=paged)):
            with open(self.dir / "r.jsonl", "w") as rec:
                got = rt.candles("xyz:AAA", s0, s0 + 10 ** 12, rec)
        self.assertEqual(len(got), 10007)

    def test_x04_non_list_json_is_a_recorded_failure(self):
        fake = FakeHyperliquid(candle_override=lambda req: {"error": "rate limited"},
                               funding_override=lambda body: "oops")
        self.assertEqual(self.run_main(fake), 1)
        errs = [f["error"] for f in self.manifest()["failures"]]
        self.assertEqual(len(errs), 4)           # 2 coins x (candles, funding)
        self.assertTrue(all("expected a JSON list" in e for e in errs))
        self.assertEqual(list((self.out / "candles").glob("*")), [])

    def test_x04_malformed_rows_are_rejected(self):
        with self.assertRaises(RuntimeError):
            rt.check_page([{"t": 1}], rt.CANDLE_KEYS, "x")
        with self.assertRaises(RuntimeError):
            rt.check_page([[1, 2, 3]], rt.CANDLE_KEYS, "x")
        self.assertEqual(rt.check_page(None, rt.CANDLE_KEYS, "x"), [])


class RthCoinNameTest(RthBase):
    def test_x05_strict_regex(self):
        for ok in ("AAA", "a-b_c.1", "XYZ100", "BRK.B"):
            self.assertTrue(rt.valid_coin(ok), ok)
        for bad in ("", "../evil", "a/b", "a\\b", "a b", "A\n", "a:b", "é", "a;rm", None, 5):
            self.assertFalse(rt.valid_coin(bad), repr(bad))
        with self.assertRaises(ValueError):
            rt.check_coin("../x")

    def test_x05_bad_universe_name_is_refused_before_any_path_or_request(self):
        self.set_universe(["AAA", "../evil"])
        fake = FakeHyperliquid()
        self.assertEqual(self.run_main(fake), 2)
        self.assertEqual(fake.calls, [])
        self.assertFalse(self.out.exists())
        self.assertFalse((self.dir / "evil.csv").exists())


# ---- fetch_oracle_echo ----------------------------------------------------------------------------------------


START_DATE = "2026-06-09"
START_MS = int(oe.datetime.strptime(START_DATE, "%Y-%m-%d").replace(tzinfo=oe.timezone.utc).timestamp() * 1000)


def okx_row(k, confirm="1"):
    return [str(START_MS + k * HOUR), "1", "2", "0.5", "1.5", confirm]


class FakeOkx:
    """Replaces Fetcher.get: path -> (data, url)."""

    def __init__(self, series_rows=None, components=None):
        self.series_rows = series_rows if series_rows is not None else [okx_row(2, "0"), okx_row(1), okx_row(0)]
        self.components = components if components is not None else {"components": [{"symbol": "X"}], "ts": "1"}
        self.paths = []

    def __call__(self, fetcher, path):
        self.paths.append(path)
        url = "https://fake.invalid/api/v5/" + path
        if path.startswith("market/index-components"):
            return self.components, url
        return self.series_rows, url


class OracleBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "out"

    def run_main(self, fake):
        with mock.patch.object(oe.Fetcher, "get", lambda fetcher, path: fake(fetcher, path)):
            return oe.main(["--out", str(self.out), "--start", START_DATE])

    def manifest(self):
        return json.loads((self.out / "manifest.json").read_text())


class OracleTest(OracleBase):
    def test_x02_refuses_when_manifest_exists(self):
        self.out.mkdir()
        (self.out / "manifest.json").write_text('{"keep": 1}')
        fake = FakeOkx()
        self.assertEqual(self.run_main(fake), 2)
        self.assertEqual(fake.paths, [])
        self.assertEqual((self.out / "manifest.json").read_text(), '{"keep": 1}')
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["manifest.json"])

    def test_x02_new_directory_runs_then_second_run_is_refused(self):
        self.assertEqual(self.run_main(FakeOkx()), 0)
        before = (self.out / "manifest.json").read_bytes()
        fake = FakeOkx()
        self.assertEqual(self.run_main(fake), 2)
        self.assertEqual(fake.paths, [])
        self.assertEqual((self.out / "manifest.json").read_bytes(), before)

    def test_x02_default_out_is_unchanged(self):
        src = (ROOT / "scripts" / "fetch_oracle_echo.py").read_text()
        self.assertIn('ap.add_argument("--out", default=str(ROOT / "data" / "oracle_echo"))', src)

    def test_x03_unconfirmed_rows_are_dropped_from_csv_and_counted(self):
        self.assertEqual(self.run_main(FakeOkx()), 0)
        m = self.manifest()
        self.assertEqual(m["dropped_forming_total"], 8)           # 4 index + 4 mark series, one row each
        self.assertTrue(all(s["dropped_forming"] == 1 and s["rows"] == 2 for s in m["series"]))
        csv_lines = (self.out / "index_1h" / "AAPL-USD.csv").read_text().splitlines()
        self.assertEqual(len(csv_lines), 3)                       # header + 2 confirmed rows
        self.assertNotIn(str(START_MS + 2 * HOUR), "".join(csv_lines))
        raw = json.loads((self.out / "raw" / "index_1h_AAPL-USD.json").read_text())
        self.assertEqual(raw["pages"][0]["rows"][0][5], "0")      # the raw page keeps the forming row

    def test_x03_drop_forming_helper(self):
        kept, n = oe.drop_forming([okx_row(0, "0"), okx_row(1, "1"), ["5", "1", "1", "1", "1"], okx_row(2, "")])
        self.assertEqual((len(kept), n), (2, 2))                  # rows without a flag are kept; "" is not "1"

    def test_x04_page_cap_raises_instead_of_truncating(self):
        class Endless:
            def __init__(self):
                self.n = 0

            def get(self, path):
                self.n += 1
                base = START_MS + 10 ** 12 - self.n * 100 * HOUR
                return [[str(base - i * HOUR), "1", "2", "3", "4", "1"] for i in range(100)], "u"
        with self.assertRaisesRegex(RuntimeError, "page cap"):
            oe.pages(Endless(), "market/x?instId=A", START_MS, max_pages=3)

    def test_x04_history_ending_inside_the_cap_is_complete(self):
        class Short:
            n = 0

            def get(self, path):
                self.n += 1
                if self.n < 3:
                    base = START_MS + 10 ** 12 - self.n * 100 * HOUR
                    return [[str(base - i * HOUR), "1", "2", "3", "4", "1"] for i in range(100)], "u"
                return [[str(START_MS), "1", "2", "3", "4", "1"]], "u"
        rows, recs = oe.pages(Short(), "market/x?instId=A", START_MS, max_pages=3)
        self.assertEqual((len(rows), len(recs)), (201, 3))

    def test_x04_page_cap_is_a_recorded_failure_in_main(self):
        with mock.patch.object(oe, "MAX_PAGES", 2):
            def endless(fetcher, path):
                if path.startswith("market/index-components"):
                    return {"components": [], "ts": "1"}, "u"
                after = int(path.split("after=")[1]) if "after=" in path else START_MS + 10 ** 12
                return [[str(after - i * HOUR), "1", "2", "3", "4", "1"] for i in range(1, 101)], "u"
            self.assertEqual(self.run_main(endless), 1)
        m = self.manifest()
        self.assertEqual(len(m["failures"]), 8)
        self.assertTrue(all("page cap" in f for f in m["failures"]))
        self.assertEqual(list((self.out / "index_1h").glob("*")), [])

    def test_x04_non_dict_json_is_a_clean_runtime_error(self):
        f = oe.Fetcher(pause=0, tries=1)
        with mock.patch.object(oe.urllib.request, "urlopen", lambda req, timeout=None: io.BytesIO(b"[1, 2]")), \
                mock.patch.object(oe.time, "sleep", lambda s: None):
            with self.assertRaises(RuntimeError) as cm:
                f.get("market/x")
        self.assertIn("expected a JSON object", str(cm.exception))

    def test_x04_non_list_page_and_non_dict_components_are_failures(self):
        fake = FakeOkx(series_rows={"oops": 1}, components=[1, 2])
        self.assertEqual(self.run_main(fake), 1)
        self.assertEqual(len(self.manifest()["failures"]), 12)    # 4 components + 8 series


if __name__ == "__main__":
    unittest.main()
