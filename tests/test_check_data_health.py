"""Known-answer tests for scripts/check_data_health.py on synthetic fixtures."""
import csv
import gzip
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


class Report(unittest.TestCase):
    def test_report_lists_each_problem(self):
        text = h.format_report(
            [h.problem("r200", "LATE", "hour late", "Binance")],
            [], NOW, "hourly")
        self.assertIn("r200", text)
        self.assertIn("LATE", text)


if __name__ == "__main__":
    unittest.main()
