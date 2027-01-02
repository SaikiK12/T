"""Known-answer tests for scripts/check_data_health.py on synthetic fixtures."""
import csv
import gzip
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_data_health as h  # noqa: E402

NOW = datetime(2027, 1, 2, 10, 40, tzinfo=timezone.utc)


def write_gz(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(text.encode(), mtime=0))


class Freshness(unittest.TestCase):
    def test_fresh_hourly_file_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            t = datetime(2027, 1, 2, 8, tzinfo=timezone.utc)
            write_gz(root / "2027-01-02" / "08.best.csv.gz", "s,coin\n" + "\n".join(f"{i},BTC" for i in range(250)))
            rec = {"suffix": ".best.csv.gz", "grace_hours": 2, "min_rows": 200, "cadence_min": 60, "venue": "Lighter"}
            # only require the one expected hour by shrinking lookback via grace: hours up to 08:00 with grace 2 at 10:40
            found = h.check_hourly_gz("lighter-best", rec, root, NOW, lookback=2)
            kinds = {p["kind"] for p in found}
            self.assertNotIn("EMPTY", kinds)
            self.assertNotIn("HEADER", kinds)

    def test_missing_hour_is_a_gap(self):
        with tempfile.TemporaryDirectory() as d:
            rec = {"suffix": ".best.csv.gz", "grace_hours": 1, "min_rows": 2, "cadence_min": 60, "venue": "Lighter"}
            found = h.check_hourly_gz("lighter-best", rec, Path(d), NOW, lookback=3)
            self.assertTrue(any(p["kind"] == "GAP" for p in found))

    def test_zero_byte_and_header_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            empty = root / "z.csv"
            empty.write_bytes(b"")
            header = root / "h.csv"
            header.write_text("a,b\n", encoding="utf-8")
            self.assertEqual(h.file_problem_empty("x", "", empty, h.csv_rows(empty))[0]["kind"], "EMPTY")
            self.assertEqual(h.file_problem_empty("x", "", header, h.csv_rows(header))[0]["kind"], "HEADER")

    def test_partial_hour_rows(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_gz(root / "2027-01-02" / "08.best.csv.gz", "s,coin\n1,BTC\n")
            rec = {"suffix": ".best.csv.gz", "grace_hours": 2, "min_rows": 200, "cadence_min": 60, "venue": "Lighter"}
            found = h.check_hourly_gz("lighter-best", rec, root, NOW, lookback=2)
            self.assertTrue(any(p["kind"] == "PARTIAL" for p in found))

    def test_stale_json_utc(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "last_run.json").write_text(json.dumps({"utc": "2027-01-01T00:00:00+00:00"}), encoding="utf-8")
            rec = {"path": "last_run.json", "cadence_min": 60, "venue": "HL"}
            found = h.check_json_utc("hl", rec, root, NOW)
            self.assertTrue(found and found[0]["kind"] in {"LATE", "STALE"})


class Gaps(unittest.TestCase):
    def test_heard_minute_hole(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "trades" / "2027-01-02" / "a.heard.csv"
            p.parent.mkdir(parents=True)
            p.write_text("first,last\n0,10\n20,40\n", encoding="utf-8")
            rec = {"glob": "trades/*/*.heard.csv", "max_gap_minutes": 5, "cadence_min": 120,
                   "active": "xyz_closure", "venue": "xyz"}
            cfg = {"xyz_holidays": ["2027-01-01"], "fresh_mult": 1.5}
            found = h.check_heard_minutes("xyz-trades", rec, root, NOW, cfg)
            self.assertTrue(any(p["kind"] == "GAP" and "hole" in p["detail"] for p in found))

    def test_r200_late_hour(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / "ticks.csv"
            # hour 04:00 closes 05:00, computed 08:16 -> 196 min late
            path.write_text(
                "t,utc,n_elig,n_feat,n_tvc0,n_t240,n_t40,run_at,late\n"
                "1798776000000,2027-01-01 04:00,50,50,6,6,6,2027-01-01T08:16:00Z,0\n",
                encoding="utf-8",
            )
            rec = {"path": "ticks.csv", "cadence_min": 60, "venue": "Binance"}
            found = h.check_ticks("r200", rec, root, NOW, lookback=48)
            self.assertTrue(any(p["kind"] == "LATE" for p in found))


class Carry(unittest.TestCase):
    def test_failed_coin_and_ready_below_one(self):
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d) / "experiments" / "xfund_eea_fwd" / "journal"
            lane.mkdir(parents=True)
            (lane / "status.json").write_text(json.dumps({
                "updated": "2027-01-02T01:21:14+00:00",
                "ready": {"kraken": 1.0, "hyperliquid": 0.991},
                "data": {"hyperliquid": {"failed": 1, "failed_some": ["SNX"]}},
            }), encoding="utf-8")
            (lane / "days.csv").write_text("day,book\n2027-01-02,A\n", encoding="utf-8")
            (lane / "decisions.csv").write_text(
                'run,day,book,kind,exits,entries,held,ready\n'
                '2027-01-02T01:20:15Z,2027-01-02,A,ontime,0,0,20,"{""hyperliquid"": 0.991, ""kraken"": 1.0}"\n',
                encoding="utf-8",
            )
            rec = {"lane": "experiments/xfund_eea_fwd", "cadence_min": 1440, "venue": "Kraken"}
            found = h.check_carry("r509-carry", rec, Path(d), NOW)
            text = " ".join(p["detail"] for p in found)
            self.assertIn("SNX", text)
            self.assertIn("0.991", text)


class Minutes(unittest.TestCase):
    def test_monday_after_new_year_alerts_when_missing(self):
        with tempfile.TemporaryDirectory() as d:
            rec = {"dir": "minutes", "venue": "xyz"}
            cfg = {"xyz_holidays": ["2027-01-01"], "paris_minutes_alert": "09:30", "paris_minutes_deadline": "10:30"}
            now = datetime(2027, 1, 4, 8, 35, tzinfo=timezone.utc)  # 09:35 Paris
            found = h.check_xyz_minutes("xyz-minutes", rec, Path(d), now, cfg)
            self.assertTrue(found and found[0]["kind"] in {"LATE", "MISSING"})

    def test_file_present_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_gz(root / "minutes" / "2027-01-02.csv.gz", "coin,minute\nSP500,0\n")
            rec = {"dir": "minutes", "venue": "xyz"}
            cfg = {"xyz_holidays": ["2027-01-01"], "paris_minutes_alert": "09:30", "paris_minutes_deadline": "10:30"}
            now = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)
            self.assertEqual(h.check_xyz_minutes("xyz-minutes", rec, root, now, cfg), [])


class Deribit(unittest.TestCase):
    def test_missing_live_snapshots_flag_from_digest(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            digest = repo / "experiments/recorders/journal/digests.csv"
            digest.parent.mkdir(parents=True)
            digest.write_text(
                "path,bytes,sha256,digested_utc\n"
                "deribit_chain/2026-11-06/14.parquet,1,x,2026-11-06T14:36:00Z\n",
                encoding="utf-8",
            )
            rec = {"cadence_min": 60, "venue": "Deribit", "branch": "claude/deribit-chain-data"}
            found = h.check_deribit_chain("deribit-chain", rec, {}, repo, NOW)
            self.assertTrue(found and found[0]["kind"] == "STALE")

    def test_hourly_snapshot_on_branch_passes_when_fresh(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "deribit_chain" / "2027-01-02" / "10.parquet"
            p.parent.mkdir(parents=True)
            p.write_bytes(b"parquet")
            rec = {"cadence_min": 60, "venue": "Deribit", "branch": "b"}
            found = h.check_deribit_chain("deribit-chain", rec, {"b": str(root)}, Path(d), NOW)
            self.assertEqual(found, [])


class Runs(unittest.TestCase):
    def test_queued_over_six_hours(self):
        cfg = {"queued_hours": 6, "failure_lookback_hours": 48, "recorders": [
            {"id": "r200", "workflow_file": "claude-flow-paper.yml", "workflow_name": "Flow paper lanes (Claude)",
             "timeout_minutes": 150, "venue": "Binance"}
        ]}
        created = (NOW - timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def fake(path, token, method="GET", body=None):
            if "status=queued" in path:
                return {"workflow_runs": [{"id": 53001391115, "name": "Flow paper lanes (Claude)",
                                           "created_at": created, "html_url": "http://x", "status": "queued"}]}
            return {"workflow_runs": []}

        old = h.gh_api
        h.gh_api = fake
        try:
            found = h.check_runs(cfg, NOW, "token", "SaikiK12/T")
        finally:
            h.gh_api = old
        self.assertTrue(any(p["kind"] == "STUCK" and "53001391115" in p["detail"] for p in found))

    def test_deribit_and_watchdog_runs_are_watched(self):
        cfg = {"queued_hours": 6, "failure_lookback_hours": 48, "recorders": [
            {"id": "deribit-chain", "workflow_file": "claude-deribit-chain.yml",
             "workflow_name": "Deribit chain recorder (Claude)", "timeout_minutes": 10, "venue": "Deribit"}
        ], "watch_workflows": [
            {"id": "data-health", "workflow_file": "data-health.yml", "workflow_name": "Data health watchdog",
             "timeout_minutes": 10, "venue": "watchdog", "infrastructure_failures_only": True}
        ]}
        failed_at = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        stuck_at = (NOW - timedelta(minutes=50)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def fake(path, token, method="GET", body=None):
            if "claude-deribit-chain.yml" in path:
                return {"workflow_runs": [{"id": 11, "status": "completed", "conclusion": "failure",
                                           "created_at": failed_at, "html_url": "http://d"}]}
            if "data-health.yml" in path:
                return {"workflow_runs": [
                    {"id": 99, "status": "in_progress", "conclusion": None, "created_at": stuck_at, "html_url": "http://h"},
                    {"id": 22, "status": "completed", "conclusion": "timed_out", "created_at": failed_at, "html_url": "http://t"},
                ]}
            if "status=queued" in path:
                return {"workflow_runs": []}
            return {"workflow_runs": []}

        old = h.gh_api
        h.gh_api = fake
        try:
            found = h.check_runs(cfg, NOW, "token", "SaikiK12/T")
        finally:
            h.gh_api = old
        text = " ".join(p["detail"] for p in found)
        self.assertIn("Deribit chain recorder", text)
        self.assertIn("timed_out", text)
        self.assertTrue(any(p["kind"] == "STUCK" and "data-health" in p["id"] or "Data health" in p["detail"] for p in found))


def write_share_month(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["instId,ts,o,h,l,c,dollars"]
    for inst, ts in rows:
        lines.append(f"{inst},{ts},POISON_O,POISON_H,POISON_L,POISON_C,POISON_V")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def share_bars(inst, start, end, skip=()):
    out = []
    t = start
    while t <= end:
        if t not in skip:
            out.append((inst, t))
        t += 4 * 3_600_000
    return out


class Share4h(unittest.TestCase):
    START = int(datetime(2026, 11, 11, tzinfo=timezone.utc).timestamp() * 1000)
    # Full check at 2027-01-02 10:40 UTC: last recorder slot 02:37, last complete bar opens 2027-01-01 20:00.
    END = int(datetime(2027, 1, 1, 20, tzinfo=timezone.utc).timestamp() * 1000)

    def rec(self, universe):
        return {
            "dir": "share_4h",
            "universe": str(universe),
            "window_start": "2026-11-11",
            "recorder_slots_utc": ["02:37", "14:37"],
            "recorder_grace_min": 120,
            "venue": "OKX",
        }

    def universe(self, root, rows):
        path = root / "universe.csv"
        path.write_text("coin,instId,first\n" + "".join(f"{c},{i},{f}\n" for c, i, f in rows), encoding="utf-8")
        return path

    def test_poison_price_columns_are_never_touched(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.universe(root, [("AAA", "AAA-X", "2026-11-11")])
            write_share_month(root / "share_4h" / "2026-11.csv", share_bars("AAA-X", self.START, self.END))
            seen_idx = []
            real_reader = csv.reader

            class Guard(list):
                def __getitem__(self, i):
                    if list.__getitem__(self, 0) != "instId" and isinstance(i, int):
                        seen_idx.append(i)
                        if i not in (0, 1):
                            raise AssertionError(f"price column {i} was touched")
                    return list.__getitem__(self, i)

            def guarded(f, *args, **kwargs):
                reader = real_reader(f, *args, **kwargs)
                name = str(getattr(f, "name", "")).replace("\\", "/")
                if "share_4h" not in name:
                    return reader
                def rows():
                    for row in reader:
                        yield Guard(row)
                return rows()

            old = h.csv.reader
            h.csv.reader = guarded
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.csv.reader = old
            text = " ".join(p["detail"] for p in found)
            self.assertNotIn("POISON", text)
            self.assertEqual(found, [])
            self.assertTrue(seen_idx)
            self.assertTrue(set(seen_idx) <= {0, 1})

    def test_gap_is_counted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.universe(root, [("AAA", "AAA-X", "2026-11-11"), ("BBB", "BBB-X", "2026-11-11")])
            hole = self.START + 4 * 3_600_000
            rows = share_bars("AAA-X", self.START, self.END, skip={hole})
            rows += share_bars("BBB-X", self.START, self.END)
            write_share_month(root / "share_4h" / "2026-11.csv", rows)
            found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            text = " ".join(p["detail"] for p in found)
            self.assertTrue(any(p["kind"] == "GAP" and "AAA: 1 missing" in p["detail"] for p in found))
            self.assertIn("1 with gaps", text)
            self.assertNotIn("POISON", text)
            self.assertNotIn("BBB:", text)

    def trailing_fixture(self, root):
        uni = self.universe(root, [("AAA", "AAA-X", "2026-11-11"), ("BBB", "BBB-X", "2026-11-11")])
        stop = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
        rows = share_bars("AAA-X", self.START, stop)
        rows += share_bars("BBB-X", self.START, self.END)
        write_share_month(root / "share_4h" / "2026-12.csv", rows)
        return uni

    def test_trailing_holes_and_absent_instrument_are_stopped(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.trailing_fixture(root)
            old = h.okx_instrument_states
            h.okx_instrument_states = lambda: {"BBB-X": "live"}
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.okx_instrument_states = old
            self.assertTrue(any(p["kind"] == "STOPPED" and "AAA: stopped since 2026-12-01, state absent" in p["detail"] for p in found))
            self.assertFalse(any(p["kind"] == "GAP" and p["detail"].startswith("AAA:") for p in found))

    def test_trailing_holes_and_live_instrument_are_a_gap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.trailing_fixture(root)
            old = h.okx_instrument_states
            h.okx_instrument_states = lambda: {"AAA-X": "live", "BBB-X": "live"}
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.okx_instrument_states = old
            self.assertTrue(any(p["kind"] == "GAP" and p["detail"].startswith("AAA:") for p in found))
            self.assertFalse(any(p["kind"] == "STOPPED" for p in found))

    def test_trailing_holes_and_endpoint_error_are_a_gap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.trailing_fixture(root)

            def boom():
                raise OSError("down")

            old = h.okx_instrument_states
            h.okx_instrument_states = boom
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.okx_instrument_states = old
            self.assertTrue(any(p["kind"] == "GAP" and p["detail"].startswith("AAA:") for p in found))
            self.assertTrue(any(p["kind"] == "GAP" and "instruments endpoint failed" in p["detail"] for p in found))
            self.assertFalse(any(p["kind"] == "STOPPED" for p in found))

    def listing_response(self, payload):
        class Resp(io.BytesIO):
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
        return Resp(json.dumps(payload).encode())

    def test_empty_listing_is_a_gap_with_a_note(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.trailing_fixture(root)
            old = h.urllib.request.urlopen
            h.urllib.request.urlopen = lambda req, timeout=30: self.listing_response({"code": "0", "data": []})
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.urllib.request.urlopen = old
            self.assertTrue(any(p["kind"] == "GAP" and p["detail"].startswith("AAA:") for p in found))
            self.assertTrue(any(p["kind"] == "GAP" and "instruments endpoint failed" in p["detail"] and "empty listing" in p["detail"] for p in found))
            self.assertFalse(any(p["kind"] == "STOPPED" for p in found))

    def test_listing_without_xperp_ids_is_a_gap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.trailing_fixture(root)
            old = h.urllib.request.urlopen
            h.urllib.request.urlopen = lambda req, timeout=30: self.listing_response({
                "code": "0",
                "data": [{"instId": "BTC-USDT", "state": "live"}],
            })
            try:
                found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            finally:
                h.urllib.request.urlopen = old
            self.assertTrue(any(p["kind"] == "GAP" and p["detail"].startswith("AAA:") for p in found))
            self.assertTrue(any(p["kind"] == "GAP" and "empty listing" in p["detail"] for p in found))
            self.assertFalse(any(p["kind"] == "STOPPED" for p in found))

    def test_clean_series_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            uni = self.universe(root, [("AAA", "AAA-X", "2026-11-11")])
            write_share_month(root / "share_4h" / "2026-11.csv", share_bars("AAA-X", self.START, self.END))
            found = h.check_okx_share_4h("okx-share-4h", self.rec(uni), root, NOW, root)
            self.assertEqual(found, [])


class Report(unittest.TestCase):
    def test_report_lists_each_problem(self):
        text = h.format_report(
            [h.problem("r200", "LATE", "hour late", "Binance")],
            [], NOW, "hourly")
        self.assertIn("r200", text)
        self.assertIn("LATE", text)


if __name__ == "__main__":
    unittest.main()
