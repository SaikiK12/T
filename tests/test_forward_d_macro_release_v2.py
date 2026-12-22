"""R754 d_macro_release_fwd_v2: tests on synthetic data only. No test touches the network or the real lane: every run
goes to a temporary lane and calendar, through a fake opener that serves synthetic Binance daily zips."""
import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import forward_d_macro_release_v2 as F  # noqa: E402

M, D = F.M, F.D
T0 = F.ms("2027-01-08T13:30:00Z")                # an NFP clock (08:30 New York)
CAL_COLS = ["event_type", "reference_period", "release_ts_utc", "release_local", "source_url", "source_detail"]


def _zip(name, text):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(zipfile.ZipInfo(name.replace(".zip", ".csv"), (2027, 1, 1, 0, 0, 0)), text)
    return b.getvalue()


class _Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


class Market:
    """Every coin at 100 except around the event clock: up to 101 by t0+14, then 102 from t0+100 on (T1 wins).
    missing: set of (sym, day) served as 404; bad_checksum: serve a wrong CHECKSUM; errors: set of (sym, day) that
    answer 503 on every try; no_checksum: set of (sym, day) whose .CHECKSUM is a 404."""

    def __init__(self, t0=T0, missing=(), bad_checksum=False, errors=(), no_checksum=()):
        self.t0, self.missing, self.bad, self.calls = t0, set(missing), bad_checksum, []
        self.errors, self.no_ck = set(errors), set(no_checksum)

    def price(self, t):
        d = (t - self.t0) // M
        if 0 <= d <= 15:
            return 100.0 + d / 14.0 if d <= 14 else 101.0
        if 16 <= d < 100:
            return 101.0
        if 100 <= d < 2000:
            return 102.0
        return 100.0

    def body(self, sym, day):
        start = F.ms(day + "T00:00:00Z")
        lines = ["open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,"
                 "taker_buy_quote_volume,ignore"]
        for i in range(1440):
            t = start + i * M
            o = self.price(t)
            lines.append(f"{t},{o},{o},{o},{o},1,{t + M - 1},1,1,1,1,0")
        return _zip(f"{sym}-1m-{day}.zip", "\n".join(lines) + "\n")

    def __call__(self, url):
        self.calls.append(url)
        if "data.binance.vision" not in url:
            raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        name = url.rsplit("/", 1)[1]
        sym, _, day = name.replace(".zip.CHECKSUM", "").replace(".zip", "").split("-", 2)
        if (sym, day) in self.missing:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        if (sym, day) in self.errors:
            raise urllib.error.HTTPError(url, 503, "Service Unavailable", {}, None)
        if url.endswith(".CHECKSUM") and (sym, day) in self.no_ck:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        z = self.body(sym, day)
        if url.endswith(".CHECKSUM"):
            h = "0" * 64 if self.bad else hashlib.sha256(z).hexdigest()
            return _Resp(f"{h}  {name[:-9]}\n".encode())
        return _Resp(z)


class Lane(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.lane, self.work = base / "lane", base / "work"
        self.lane.mkdir()
        frozen, bls = base / "frozen.csv", base / "bls.csv"
        with open(frozen, "w", newline="") as f:
            w = csv.DictWriter(f, CAL_COLS, lineterminator="\n")
            w.writeheader()
            w.writerow({"event_type": "FOMC", "reference_period": "2027-01", "release_ts_utc": "2027-01-27T19:00:00Z",
                        "release_local": "2027-01-27T14:00-0500", "source_url": "x", "source_detail": "x"})
            w.writerow({"event_type": "CPI", "reference_period": "2026-11", "release_ts_utc": "2026-12-10T13:30:00Z",
                        "release_local": "2026-12-10T08:30-0500", "source_url": "x", "source_detail": "x"})
        with open(bls, "w", newline="") as f:
            w = csv.DictWriter(f, F.BLS_COLS, lineterminator="\n")
            w.writeheader()
            w.writerow({"event_type": "NFP", "reference_period": "2026-12", "release_ts_utc": "2027-01-08T13:30:00Z",
                        "release_local": "2027-01-08T08:30-0500", "source_url": "x", "source_detail": "x",
                        "snapshot_utc": "2026-12-14T05:40:11Z"})
        self.patches = [mock.patch.object(F, "FROZEN_CAL", frozen), mock.patch.object(F, "BLS_2027", bls),
                        mock.patch.object(F, "LANE", self.lane),
                        mock.patch.object(F, "SLEEP", lambda s: None)]          # no retry waits in tests
        self.frozen, self.bls = frozen, bls
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def run_at(self, iso, market=None):
        return F.run(F.ms(iso), self.work, lane=self.lane, opener=market or Market(), verify_prereg=False,
                     calendar=False)

    def tickets(self):
        return F.read_csv(self.lane / "journal" / "tickets.csv")


class Calendar(Lane):
    def test_events_in_window_only(self):
        ev, rd, _ = F.load_calendar(self.lane)
        self.assertEqual([(F.iso(e["t0"]), e["types"]) for e in ev],
                         [("2027-01-08T13:30Z", "NFP"), ("2027-01-27T19:00Z", "FOMC")])
        from datetime import date
        self.assertIn(date(2026, 12, 10), rd)    # a release day before the window still blocks placebos

    def test_a_moved_release_uses_the_latest_capture_before_it(self):
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2027-01-02T00:00:00Z", "source_url": "s", "event_type": "NFP",
             "reference_period": "2026-12", "release_ts_utc": "2027-01-15T13:30:00Z"},
            # a capture taken after its own listed time is ignored
            {"checked_utc": "x", "snapshot_utc": "2027-02-01T00:00:00Z", "source_url": "s", "event_type": "NFP",
             "reference_period": "2026-12", "release_ts_utc": "2027-01-20T13:30:00Z"}])
        ev, _, _ = F.load_calendar(self.lane)
        self.assertIn("2027-01-15T13:30Z", [F.iso(e["t0"]) for e in ev])
        self.assertNotIn("2027-01-08T13:30Z", [F.iso(e["t0"]) for e in ev])
        self.assertNotIn("2027-01-20T13:30Z", [F.iso(e["t0"]) for e in ev])

    def test_an_fomc_moved_into_another_month_is_traded_once(self):
        # a Fed capture of 2027-01-05 lists the January meeting as 2027-02-03 (statement month 2027-02), not 2027-01
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2027-01-05T09:23:00Z", "source_url": F.FOMC_URL,
             "event_type": "FOMC", "reference_period": "2027-02", "release_ts_utc": "2027-02-03T19:00:00Z"}])
        ev, rd, dropped = F.load_calendar(self.lane)
        t = [F.iso(e["t0"]) for e in ev]
        self.assertIn("2027-02-03T19:00Z", t)
        self.assertNotIn("2027-01-27T19:00Z", t)
        self.assertEqual(dropped, [{"event_type": "FOMC", "reference_period": "2027-01", "t0": "2027-01-27T19:00Z",
                                    "absent_from": "2027-01-05T09:23Z"}])
        from datetime import date
        self.assertIn(date(2027, 1, 27), rd)     # the old day still blocks placebos

    def test_a_capture_after_the_release_does_not_drop_it(self):
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2027-02-01T09:23:00Z", "source_url": F.FOMC_URL,
             "event_type": "FOMC", "reference_period": "2027-03", "release_ts_utc": "2027-03-17T18:00:00Z"}])
        ev, _, dropped = F.load_calendar(self.lane)
        self.assertIn("2027-01-27T19:00Z", [F.iso(e["t0"]) for e in ev])
        self.assertEqual(dropped, [])

    def test_a_capture_of_another_year_drops_nothing(self):
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2027-01-05T09:23:00Z", "source_url": F.FOMC_URL,
             "event_type": "FOMC", "reference_period": "2028-01", "release_ts_utc": "2028-01-26T19:00:00Z"}])
        _, _, dropped = F.load_calendar(self.lane)
        self.assertEqual(dropped, [])

    def test_a_capture_that_only_removes_a_release_is_worth_appending_once(self):
        rows = [{"checked_utc": "x", "snapshot_utc": "2027-01-05T09:23:00Z", "source_url": F.FOMC_URL,
                 "event_type": "FOMC", "reference_period": "2027-03", "release_ts_utc": "2027-03-17T18:00:00Z"}]
        with open(self.frozen, "a", newline="") as f:
            csv.DictWriter(f, CAL_COLS, lineterminator="\n").writerow(
                {"event_type": "FOMC", "reference_period": "2027-03", "release_ts_utc": "2027-03-17T18:00:00Z",
                 "release_local": "2027-03-17T14:00-0400", "source_url": "x", "source_detail": "x"})
        self.assertEqual(F._changes(self.lane, rows), [("FOMC", "2027-01", "removed")])
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, rows)
        again = [{**rows[0], "snapshot_utc": "2027-01-06T09:23:00Z"}]
        self.assertEqual(F._changes(self.lane, again), [])

    def test_the_committed_calendar_gives_32_events_and_drops_none(self):
        ev, _, dropped = F.load_calendar(self.lane, frozen=F.ROOT / "research" / "intake" / "macro_calendar_20261221"
                                         / "releases.csv",
                                         bls=F.ROOT / "research" / "intake" / "bls_schedule_20261221" /
                                         "releases_2027.csv")
        self.assertEqual(len(ev), 32)
        self.assertEqual(dropped, [])
        self.assertEqual(F.iso(ev[0]["t0"]), "2027-01-08T13:30Z")

    def test_bls_page_parser_and_dst(self):
        page = ("<table><tr><th>Reference Month</th><th>Release Date</th><th>Release Time</th></tr>"
                "<tr><td>February 2027</td><td>Mar. 10, 2027</td><td>08:30 AM</td></tr>"
                "<tr><td>May 2027</td><td>Jun. 04, 2027</td><td>08:30&nbsp;AM</td></tr></table>")
        rows = F.parse_bls_schedule(page, "CPI", "u", "2026-12-13T09:41:58Z")
        self.assertEqual([(r["reference_period"], r["release_ts_utc"]) for r in rows],
                         [("2027-02", "2027-03-10T13:30:00Z"), ("2027-05", "2027-06-04T12:30:00Z")])

    def test_the_committed_2027_file_holds_twelve_cpi_and_twelve_nfp(self):
        rows = F.read_csv(ROOT / "research" / "intake" / "bls_schedule_20261221" / "releases_2027.csv")
        self.assertEqual(sum(r["event_type"] == "CPI" for r in rows), 12)
        self.assertEqual(sum(r["event_type"] == "NFP" for r in rows), 12)
        self.assertTrue(all(r["release_ts_utc"] >= F.START for r in rows))

    def test_a_failed_calendar_check_never_raises(self):
        def opener(url):
            raise urllib.error.URLError("down")
        notes = F.check_calendar(self.lane, F.ms("2027-01-01T00:00:00Z"), opener)
        self.assertTrue(any("failed" in n for n in notes))
        self.assertFalse((self.lane / "journal" / "calendar_checks.csv").exists())

    def test_only_a_capture_that_changes_a_date_is_appended(self):
        page = ("Reference Month Release Date Release Time December 2026 Jan. 08, 2027 08:30 AM "
                "January 2027 Feb. 05, 2027 08:30 AM")
        moved = page.replace("Jan. 08", "Jan. 15")
        fed = "<html>no meeting</html>"

        def make(p):
            def opener(url):
                if url.startswith("https://www.bls.gov") and "empsit" in url:
                    return _Resp(p.encode())
                if url.startswith("https://www.bls.gov"):
                    raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
                if "federalreserve" in url:
                    return _Resp(fed.encode())
                raise urllib.error.URLError("no wayback in tests")
            return opener
        # the same date for 2026-12 but a new reference month (2027-01): appended
        F.check_calendar(self.lane, F.ms("2026-12-23T00:00:00Z"), make(page))
        n1 = len(F.read_csv(self.lane / "journal" / "calendar_checks.csv"))
        self.assertEqual(n1, 2)
        F.check_calendar(self.lane, F.ms("2026-12-24T00:00:00Z"), make(page))
        self.assertEqual(len(F.read_csv(self.lane / "journal" / "calendar_checks.csv")), n1)
        F.check_calendar(self.lane, F.ms("2026-12-25T00:00:00Z"), make(moved))
        self.assertEqual(len(F.read_csv(self.lane / "journal" / "calendar_checks.csv")), n1 + 2)
        ev, _, _ = F.load_calendar(self.lane)
        self.assertIn("2027-01-15T13:30Z", [F.iso(e["t0"]) for e in ev])


class Tickets(Lane):
    def test_nothing_before_the_start(self):
        m = Market()
        out = self.run_at("2026-12-21T12:00:00Z", m)
        self.assertIn("before the start", out[0])
        self.assertEqual(m.calls, [])
        self.assertFalse((self.lane / "journal").exists())
        self.assertFalse((self.lane / "results").exists())

    def test_not_due_until_the_last_day_has_ended(self):
        m = Market()
        self.run_at("2027-01-09T23:00:00Z", m)
        self.assertEqual(self.tickets(), [])
        self.assertEqual(m.calls, [])

    def test_one_ticket_with_r750_numbers(self):
        self.run_at("2027-01-10T09:00:00Z")
        rows = self.tickets()
        ev = [r for r in rows if r["kind"] == "event"]
        self.assertEqual([r["coin"] for r in ev], list(F.P.COINS))
        for r in ev:
            self.assertEqual(r["status"], "ok")
            self.assertEqual(r["side"], "1")
            self.assertAlmostEqual(float(r["r0_bp"]), 1e4 * __import__("math").log(101 / 100), places=2)
            g = 1e4 * __import__("math").log(102 / 101)
            self.assertAlmostEqual(float(r["gross_bp"]), g, places=2)
            self.assertAlmostEqual(float(r["net1_bp"]), g - 12, places=2)
            self.assertAlmostEqual(float(r["net2_bp"]), g - 24, places=2)
            self.assertAlmostEqual(float(r["net3_bp"]), g - 36, places=2)
            self.assertEqual(r["entry_open"], "101.0")
            self.assertEqual(r["exit_open"], "102.0")
        pl = [r for r in rows if r["kind"] == "placebo"]
        self.assertEqual(sorted({r["weeks_before"] for r in pl}), ["1", "2"])
        self.assertTrue(all(r["status"] == "ok" and r["side"] == "0" for r in pl))   # flat placebo: no trade
        files = F.read_csv(self.lane / "journal" / "files.csv")
        self.assertEqual(len(files), 3 * 2 * 3)                                     # 3 clocks x 2 days x 3 coins
        self.assertTrue(all(f["checksum"] == "match" for f in files))

    def test_rerun_on_the_same_day_is_idempotent(self):
        self.run_at("2027-01-10T09:00:00Z")
        before = (self.lane / "journal" / "tickets.csv").read_bytes()
        files = (self.lane / "journal" / "files.csv").read_bytes()
        m = Market()
        self.run_at("2027-01-10T21:00:00Z", m)
        self.assertEqual((self.lane / "journal" / "tickets.csv").read_bytes(), before)
        self.assertEqual((self.lane / "journal" / "files.csv").read_bytes(), files)
        self.assertEqual(m.calls, [])

    def test_the_journal_only_grows(self):
        self.run_at("2027-01-10T09:00:00Z")
        before = (self.lane / "journal" / "tickets.csv").read_bytes()
        self.run_at("2027-01-30T09:00:00Z", Market(t0=F.ms("2027-01-27T19:00:00Z")))
        after = (self.lane / "journal" / "tickets.csv").read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertGreater(len(after), len(before))
        self.assertEqual(sorted({r["event_t0_utc"] for r in self.tickets()}),
                         ["2027-01-08T13:30Z", "2027-01-27T19:00Z"])

    def test_a_file_in_grace_defers_the_whole_event(self):
        m = Market(missing={("SOLUSDT", "2027-01-09")})
        out = self.run_at("2027-01-10T09:00:00Z", m)
        self.assertEqual(self.tickets(), [])
        self.assertTrue(any("waiting" in x for x in out))

    def test_a_file_missing_past_grace_makes_the_coin_missing(self):
        m = Market(missing={("SOLUSDT", "2027-01-09")})
        self.run_at("2027-01-20T09:00:00Z", m)
        ev = {r["coin"]: r["status"] for r in self.tickets() if r["kind"] == "event"}
        self.assertEqual(ev, {"BTCUSDT": "ok", "ETHUSDT": "ok", "SOLUSDT": "missing"})
        files = F.read_csv(self.lane / "journal" / "files.csv")
        self.assertIn("missing", {f["status"] for f in files})

    def test_a_bad_checksum_waits_with_an_error_inside_grace(self):
        out = self.run_at("2027-01-10T09:00:00Z", Market(bad_checksum=True))
        self.assertEqual(self.tickets(), [])
        self.assertTrue(any(x.startswith("ERROR") and "CHECKSUM" in x for x in out))
        self.assertEqual(list(self.work.glob("*.zip")), [])                 # a mismatched file is not kept

    def test_a_bad_checksum_past_grace_makes_the_coins_missing(self):
        self.run_at("2027-01-20T09:00:00Z", Market(bad_checksum=True))
        ev = {r["coin"]: r["status"] for r in self.tickets() if r["kind"] == "event"}
        self.assertEqual(set(ev.values()), {"missing"})
        self.assertEqual({f["status"] for f in F.read_csv(self.lane / "journal" / "files.csv")}, {"bad_checksum"})

    def test_a_persistent_error_on_one_file_does_not_stop_later_events(self):
        # a CPI on 2027-01-13 follows the 2027-01-08 NFP, whose SOL file of 2027-01-08 answers 503 forever
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2026-12-13T09:41:58Z", "source_url": "s", "event_type": "CPI",
             "reference_period": "2026-12", "release_ts_utc": "2027-01-13T13:30:00Z"}])
        m = Market(t0=F.ms("2027-01-13T13:30:00Z"), errors={("SOLUSDT", "2027-01-08")})
        out = self.run_at("2027-01-15T09:00:00Z", m)
        self.assertTrue(any(x.startswith("ERROR 2027-01-08T13:30Z") and "503" in x for x in out))
        self.assertEqual({r["event_t0_utc"] for r in self.tickets()}, {"2027-01-13T13:30Z"})
        doc = json.loads((self.lane / "results" / "status.json").read_text())
        self.assertEqual(doc["events_waiting_on_a_file_error"], 1)
        # past the file's grace (2027-01-16 00:00) the coin turns missing and the event is ticketed
        out = self.run_at("2027-01-17T09:00:00Z", m)
        self.assertFalse(any(x.startswith("ERROR") for x in out))
        ev = {r["coin"]: r["status"] for r in self.tickets()
              if r["kind"] == "event" and r["event_t0_utc"] == "2027-01-08T13:30Z"}
        self.assertEqual(ev, {"BTCUSDT": "ok", "ETHUSDT": "ok", "SOLUSDT": "missing"})
        self.assertIn("error", {f["status"] for f in F.read_csv(self.lane / "journal" / "files.csv")})

    def test_any_other_failure_stays_with_its_event(self):
        F.append_rows(self.lane / "journal" / "calendar_checks.csv", F.CAL_COLS, [
            {"checked_utc": "x", "snapshot_utc": "2026-12-13T09:41:58Z", "source_url": "s", "event_type": "CPI",
             "reference_period": "2026-12", "release_ts_utc": "2027-01-13T13:30:00Z"}])
        self.work.mkdir(parents=True)
        (self.work / "SOLUSDT-1m-2027-01-08.zip").write_bytes(b"not a zip")      # a corrupt cached file
        out = self.run_at("2027-01-15T09:00:00Z", Market(t0=F.ms("2027-01-13T13:30:00Z")))
        self.assertTrue(any(x.startswith("ERROR 2027-01-08T13:30Z") and "BadZipFile" in x for x in out))
        self.assertEqual({r["event_t0_utc"] for r in self.tickets()}, {"2027-01-13T13:30Z"})

    def test_a_missing_checksum_waits_then_is_counted(self):
        m = Market(no_checksum={("BTCUSDT", "2027-01-09")})
        out = self.run_at("2027-01-10T09:00:00Z", m)
        self.assertEqual(self.tickets(), [])
        self.assertTrue(any("CHECKSUM not published yet" in x for x in out))
        self.assertFalse(any(x.startswith("ERROR") for x in out))
        self.run_at("2027-01-20T09:00:00Z", m)
        ev = {r["coin"]: r["status"] for r in self.tickets() if r["kind"] == "event"}
        self.assertEqual(set(ev.values()), {"ok"})
        files = F.read_csv(self.lane / "journal" / "files.csv")
        self.assertEqual(sum(f["checksum"] == "none published" for f in files), 1)
        doc = json.loads((self.lane / "results" / "status.json").read_text())
        self.assertEqual(doc["files"]["no_checksum"], 1)

    def test_main_exits_1_on_an_error_line(self):
        with mock.patch.object(F, "run", lambda now, work: ["ERROR x: waiting", "0 new event tickets"]), \
                mock.patch("builtins.print"):
            with self.assertRaises(SystemExit) as cm:
                F.main(["run", "--now", "2027-01-10T09:00Z"])
        self.assertEqual(cm.exception.code, 1)

    def test_status_holds_counts_only(self):
        self.run_at("2027-01-10T09:00:00Z")
        doc = json.loads((self.lane / "results" / "status.json").read_text())
        self.assertEqual(doc["events_ticketed"], 1)
        self.assertNotIn("net", json.dumps(doc))


class Read(Lane):
    def test_read_once_with_r750_rule(self):
        self.run_at("2027-01-10T09:00:00Z")
        self.run_at("2027-01-30T09:00:00Z", Market(t0=F.ms("2027-01-27T19:00:00Z")))
        with mock.patch.object(F, "READ_AT", "2027-02-01T00:00:00Z"):
            out = self.run_at("2027-02-01T09:00:00Z")
            self.assertTrue(any(x.startswith("READ:") for x in out))
            doc = json.loads((self.lane / "results" / "read.json").read_text())
            self.assertEqual(doc["events_ticketed"], 2)
            self.assertIn(doc["verdict_by_r750_rule"], ("PASS", "PARTIAL", "NULL"))
            self.assertAlmostEqual(doc["stats"]["net0_mean_bp"], 1e4 * __import__("math").log(102 / 101), places=2)
            self.assertEqual(doc["go_real_2x"]["n"], 2)
            self.assertFalse(doc["go_real_2x"]["checks"]["enough_scored"])
            again = self.run_at("2027-02-02T09:00:00Z")
            self.assertIn("already read", again)

    def test_a_read_time_exception_leaves_no_marker_and_the_next_run_reads(self):
        self.run_at("2027-01-10T09:00:00Z")
        with mock.patch.object(F, "READ_AT", "2027-02-01T00:00:00Z"):
            with mock.patch.object(F.P, "trial_stats", side_effect=RuntimeError("boom")):
                out = self.run_at("2027-02-01T09:00:00Z")
            self.assertTrue(any(x.startswith("ERROR read failed") for x in out))
            self.assertFalse((self.lane / "results" / ".read_started").exists())
            self.assertFalse((self.lane / "results" / "read.json").exists())
            out = self.run_at("2027-02-02T09:00:00Z")
            self.assertTrue(any(x.startswith("READ:") for x in out))
            doc = json.loads((self.lane / "results" / "read.json").read_text())
            self.assertIn("files", doc)
            self.assertEqual(doc["releases_dropped"], [])
            self.assertTrue((self.lane / "results" / ".read_started").exists())

    def test_no_read_before_read_at(self):
        self.run_at("2027-01-10T09:00:00Z")
        self.assertFalse((self.lane / "results" / "read.json").exists())


class Power(unittest.TestCase):
    def test_power_uses_r750_event_sd(self):
        lines = F.power(n_events=32)
        self.assertIn("event sd 195.8", lines[0])
        self.assertTrue(any("gross 27.4 bp, cost 0x: expected t 0.79" in x for x in lines))


if __name__ == "__main__":
    unittest.main()
