"""R555 lst_fwd_v1: tests on synthetic data only. No test fetches from the network or reads the real lane's results
(L105): every read goes to a temporary lane, through a fake opener that serves synthetic zips."""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_lst_fwd as F  # noqa: E402

D, M = F.D, F.M
BASE = 1.08


def _zip(name, text):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(zipfile.ZipInfo(name.replace(".zip", ".csv"), (2026, 1, 1, 0, 0, 0)), text)
    return b.getvalue()


class Market:
    """Synthetic BNSOLSOL: one trade a minute at BASE, plus event trades {minute ms: [(price, qty), ...]}."""

    def __init__(self, end, events=None, micro=True, header=False, corrupt=None, gaps=()):
        self.end, self.events, self.micro, self.header = end, events or {}, micro, header
        self.corrupt, self.gaps, self.calls = corrupt, set(gaps), []

    def day_files(self, d):
        kl, ag, aid = [], [], d // M
        u = 1000 if self.micro else 1
        for mi in range(1440):
            t = d + mi * M
            trades = [(BASE, 1.0)] + self.events.get(t, [])
            p = [x[0] for x in trades]
            q = [x[1] for x in trades]
            hi = max(p) + (1e-4 if self.corrupt == t else 0.0)
            kl.append(f"{t * u},{p[0]},{hi},{min(p)},{p[-1]},{sum(q)},{(t + M - 1) * u},{sum(a * b for a, b in zip(p, q))},"
                      f"{len(p)},0,0,0")
            for j, (pp, qq) in enumerate(trades):
                aid += 1
                ag.append(f"{aid},{pp},{qq},{aid},{aid},{(t + j) * u},True,True")
        hk = "open_time,open,high,low,close,volume,close_time,quote_volume,count,tb,tq,ignore\n" if self.header else ""
        ha = "agg_id,price,quantity,first,last,transact_time,is_buyer_maker,is_best_match\n" if self.header else ""
        return hk + "\n".join(kl) + "\n", ha + "\n".join(ag) + "\n"

    def opener(self, url):
        self.calls.append(url)
        day = url.split("-")[-3:]
        day = "-".join(day).replace(".zip", "").replace(".CHECKSUM", "")
        d = int(np.datetime64(day, "ms").astype(np.int64))
        if d >= self.end or day in self.gaps:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        k, a = self.day_files(d)
        body = _zip(url.rsplit("/", 1)[1].replace(".CHECKSUM", ""), k if "/klines/" in url else a)
        if url.endswith(".CHECKSUM"):
            name = url.rsplit("/", 1)[1].replace(".CHECKSUM", "")
            return io.BytesIO(f"{hashlib.sha256(body).hexdigest()}  {name}\n".encode())
        return io.BytesIO(body)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lane = Path(self.tmp.name) / "lane"
        self.work = Path(self.tmp.name) / "work"
        self.lane.mkdir()
        self.stages = mock.patch.dict(F.STAGES, {"interim": F.START_MS + 6 * D, "final": F.START_MS + 12 * D})
        self.stages.start()
        self.sleep = mock.patch.object(F.time, "sleep", lambda s: None)
        self.sleep.start()

    def tearDown(self):
        self.stages.stop()
        self.sleep.stop()
        self.tmp.cleanup()

    def after(self, stage):
        return F.STAGES[stage] + F.READ_LAG_D * D

    def read(self, stage, mk, now=None):
        return F.read(stage, now or self.after(stage), self.work, lane=self.lane, opener=mk.opener,
                      verify_prereg=False)


class Dates(unittest.TestCase):
    def test_time_constants_as_dates(self):
        # L107: every time constant is printed as a date
        self.assertEqual(F.day_str(F.START_MS), "2026-12-11")
        self.assertEqual(F.day_str(F.FAIR_FROM_MS), "2026-12-04")
        self.assertEqual(F.day_str(F.STAGES["interim"]), "2027-06-11")
        self.assertEqual(F.day_str(F.STAGES["final"]), "2027-12-11")
        self.assertEqual(F.day_str(F.STAGES["interim"] + F.READ_LAG_D * D), "2027-06-13")
        self.assertEqual(F.day_str(F.STAGES["final"] + F.READ_LAG_D * D), "2027-12-13")
        self.assertEqual(F.START_MS % D, 0)

    def test_the_window_starts_after_the_freeze_day(self):
        self.assertGreater(F.START_MS, int(np.datetime64("2026-12-10T23:59", "ms").astype(np.int64)))

    def test_rule_is_r553_fitted(self):
        self.assertEqual((F.E, F.X), (-30.0, 0.0))
        self.assertEqual(F.FEES["1x"], 7.5)


class Guards(Base):
    def test_fetch_refuses_before_due_and_asks_nothing(self):
        mk = Market(F.STAGES["final"])
        with self.assertRaises(SystemExit):
            F.fetch("final", self.work, self.after("final") - 1, mk.opener)
        self.assertEqual(mk.calls, [])

    def test_read_before_due_starts_nothing(self):
        mk = Market(F.STAGES["interim"])
        out = self.read("interim", mk, now=self.after("interim") - 1)
        self.assertIn("not due", out)
        self.assertEqual(mk.calls, [])
        self.assertFalse((self.lane / "results" / "interim" / ".read_started").exists())

    def test_never_asks_for_a_day_at_or_after_the_end(self):
        mk = Market(F.STAGES["interim"])
        F.fetch("interim", self.work, self.after("interim"), mk.opener)
        days = {c.split("-")[-3:] and "-".join(c.split("-")[-3:]).split(".")[0] for c in mk.calls}
        self.assertEqual(max(days), F.day_str(F.STAGES["interim"] - D))
        self.assertEqual(min(days), "2026-12-04")

    def test_unpublished_end_defers_without_burning(self):
        last = F.day_str(F.STAGES["interim"] - D)
        mk = Market(F.STAGES["interim"], gaps=[last])
        out = self.read("interim", mk)
        self.assertIn("deferred", out)
        self.assertFalse((self.lane / "results" / "interim" / ".read_started").exists())

    def test_checksum_mismatch_stops(self):
        mk = Market(F.STAGES["interim"])
        orig = mk.opener

        def bad(url):
            if url.endswith(".CHECKSUM"):
                return io.BytesIO(b"0" * 64 + b"  x.zip\n")
            return orig(url)
        with self.assertRaises(SystemExit):
            F.fetch("interim", self.work, self.after("interim"), bad)

    def test_runs_once(self):
        mk = Market(F.STAGES["interim"])
        self.read("interim", mk)
        self.assertIn("already read", self.read("interim", mk))


class Replay(Base):
    def dip(self, qty_in, qty_out, day=3):
        t0 = F.START_MS + day * D + 10 * 60 * M
        return {t0: [(BASE * np.exp(-40e-4), qty_in)], t0 + 30 * M: [(BASE * np.exp(5e-4), qty_out)]}

    def test_one_full_trip(self):
        mk = Market(F.STAGES["final"], events=self.dip(30, 30))
        out = self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        r = s["decision_row"]
        self.assertEqual(r["trips"], 1)
        self.assertEqual(r["full_trips"], 1)
        self.assertAlmostEqual(r["mean_net_full_bp"], 30 - 15, delta=1.0)
        self.assertEqual(s["data_check"]["mismatched_minutes"], 0)
        self.assertEqual(s["data_check"]["agg_in_untraded_minutes"], 0)
        self.assertEqual(r["days"], 12)
        self.assertIn("INCONCLUSIVE", out)          # 1 full trip < 8, yield 15/12 >= 0.20

    def test_partial_fill_counts_only_at_smaller_stakes(self):
        mk = Market(F.STAGES["final"], events=self.dip(12, 30))
        self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        full = {(x["cost"], x["stake_bnsol"]): x["full_trips"] for x in s["rows"]}
        self.assertEqual(full[("1x", 10.0)], 1)
        self.assertEqual(full[("1x", 15.0)], 0)
        self.assertEqual(s["decision_row"]["trips"], 1)
        self.assertEqual(s["verdict"], "DEAD")

    def test_header_and_millisecond_files(self):
        mk = Market(F.STAGES["final"], events=self.dip(30, 30), micro=False, header=True)
        self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        self.assertEqual(s["decision_row"]["full_trips"], 1)

    def test_candle_mismatch_is_seen(self):
        t = F.START_MS + 2 * D + 77 * M
        mk = Market(F.STAGES["final"], corrupt=t)
        self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        self.assertEqual(s["data_check"]["mismatched_minutes"], 1)

    def test_interim_continue_writes_the_word_only(self):
        mk = Market(F.STAGES["final"], events={**self.dip(30, 30, 1), **self.dip(30, 30, 3)})
        out = self.read("interim", mk)
        self.assertIn("CONTINUE", out)
        res = self.lane / "results" / "interim"
        self.assertEqual(sorted(p.name for p in res.iterdir()), [".read_started", "inputs_manifest.csv",
                                                                   "summary.json"])
        self.assertEqual(json.loads((res / "summary.json").read_text()), {"stage": "interim", "verdict": "CONTINUE"})

    def test_interim_stop_ends_the_lane(self):
        mk = Market(F.STAGES["final"])
        self.assertIn("STOP", self.read("interim", mk))
        out = F.scheduled(self.after("final"), self.work, lane=self.lane, opener=mk.opener, verify_prereg=False)
        self.assertIn("already read", out[0])
        self.assertIn("stopped at the interim", out[1])
        self.assertFalse((self.lane / "results" / "final" / ".read_started").exists())

    def test_missing_days_are_counted(self):
        mk = Market(F.STAGES["final"], events=self.dip(30, 30), gaps=[F.day_str(F.START_MS + 5 * D)])
        self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        self.assertEqual(s["data_check"]["missing_days"], [F.day_str(F.START_MS + 5 * D)])
        self.assertEqual(s["verdict"], "INCONCLUSIVE")   # 1 of 12 days missing is under 10%


    def test_late_interim_is_skipped_and_the_final_runs_alone(self):
        mk = Market(F.STAGES["final"], events=self.dip(30, 30))
        late = F.STAGES["interim"] + (F.READ_LAG_D + F.INTERIM_LATEST_D) * D
        self.assertIn("missed", self.read("interim", mk, now=late))
        self.assertFalse((self.lane / "results" / "interim").exists())
        out = F.scheduled(max(late, self.after("final")), self.work, lane=self.lane, opener=mk.opener,
                          verify_prereg=False)
        self.assertIn("missed", out[0])
        self.assertIn("INCONCLUSIVE", out[1])

    def test_a_loader_failure_starts_nothing(self):
        mk = Market(F.STAGES["final"])
        with mock.patch.object(F, "build", side_effect=ValueError("bad column")):
            with self.assertRaises(ValueError):
                self.read("final", mk)
        self.assertFalse((self.lane / "results" / "final" / ".read_started").exists())

    def test_a_crash_after_the_start_is_recorded(self):
        mk = Market(F.STAGES["final"])
        with mock.patch.object(F, "simulate", side_effect=RuntimeError("bug")):
            with self.assertRaises(RuntimeError):
                self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        self.assertEqual(s, {"stage": "final", "verdict": "VOID_ERROR", "error": "RuntimeError"})

    def test_a_missing_fair_input_day_voids(self):
        mk = Market(F.STAGES["final"], events=self.dip(30, 30), gaps=["2026-12-06"])
        self.read("final", mk)
        s = json.loads((self.lane / "results" / "final" / "summary.json").read_text())
        self.assertEqual(s["data_check"]["fair_input_days_missing"], ["2026-12-06"])
        self.assertEqual(s["verdict"], "VOID_DATA")


class Decisions(unittest.TestCase):
    ok = {"mismatch_share": 0.0, "missing_days": []}

    def row(self, n, mean, days=365, all_net=None):
        return {"days": days, "full_trips": n, "net_lb_bp_day": n * mean / days, "mean_net_full_bp": mean,
                "net_all_bp_day": (all_net if all_net is not None else n * mean) / days}

    def test_final(self):
        self.assertEqual(F.decide_final(self.row(10, 15), self.ok), "PROMISING")      # 0.41
        self.assertEqual(F.decide_final(self.row(9, 15), self.ok), "INCONCLUSIVE")    # 0.37
        self.assertEqual(F.decide_final(self.row(4, 15), self.ok), "DEAD")            # 0.16
        self.assertEqual(F.decide_final(self.row(7, 25), self.ok), "INCONCLUSIVE")    # 0.48 but 7 < 8 trips
        self.assertEqual(F.decide_final(self.row(40, 7), self.ok), "INCONCLUSIVE")    # 0.77 but 7 < 7.5 bp
        self.assertEqual(F.decide_final(self.row(10, 15), {"mismatch_share": 0.01, "missing_days": []}), "VOID_DATA")
        self.assertEqual(F.decide_final(self.row(10, 15), {"mismatch_share": 0, "missing_days": ["d"] * 37}),
                         "VOID_DATA")

    def test_interim(self):
        self.assertEqual(F.decide_interim(self.row(1, 15, 182), self.ok), "STOP")
        self.assertEqual(F.decide_interim(self.row(2, 15, 182), self.ok), "CONTINUE")
        self.assertEqual(F.decide_interim(self.row(3, 15, 182, all_net=-1), self.ok), "STOP")
        self.assertEqual(F.decide_interim(self.row(0, 15, 182), {"mismatch_share": 1, "missing_days": []}),
                         "CONTINUE_DATA_FLAG")


class Command(unittest.TestCase):
    def test_usage_and_status_only(self):
        # L105: the command test calls the usage and status, never `scheduled` on the real lane
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_lst_fwd.py")], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("usage", p.stderr)
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_lst_fwd.py"), "status"], capture_output=True,
                           text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("2027-12-13", p.stdout)


if __name__ == "__main__":
    unittest.main()
