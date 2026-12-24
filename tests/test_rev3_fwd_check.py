"""Known-answer tests for scripts/rev3_fwd_check.py (R933, REV3-FIX, review finding 5): the forward GMX frame check
that runs before the frozen one-shot read, on synthetic frames (empty, complete, thin, missing, error), the failure
it prevents in the frozen read, its use in scripts/kiro_forward_reads.py preflight and run, and its threshold."""
import gzip
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import revdyn as rd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kiro_forward_reads as fr  # noqa: E402
import rev3_fwd as fw  # noqa: E402
import rev3_fwd_check as chk  # noqa: E402


def body(obj):
    return gzip.compress(json.dumps(obj).encode())


def rows(n):
    return [{"id": f"0x{i:040x}", "volume": "0"} for i in range(n)]


def write_frames(fwd, n, override=None):
    """One gzipped periodAccountStats body per forward window (n distinct accounts); override {window: bytes|None}."""
    override = override or {}
    for k, (f, t) in enumerate(chk.windows()):
        p = Path(fwd) / "gmx" / f"frame_{f}_{t}.json.gz"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.unlink(missing_ok=True)
        if k in override:
            if override[k] is not None:
                p.write_bytes(override[k])
            continue
        p.write_bytes(body({"data": {"periodAccountStats": rows(n)}}))


class FrameCheckTest(unittest.TestCase):
    def test_windows_are_the_fetched_ones(self):
        w = chk.windows()
        self.assertEqual(len(w), 40)
        self.assertEqual(w[:-1], rd.forward_weeks())
        self.assertEqual(w[-1], (1814313600, 1814313600 + 86400))       # end-state window 2027-06-30

    def test_empty_frames_fail_on_every_window(self):
        with tempfile.TemporaryDirectory() as d:
            write_frames(d, 0)
            bad, counts = chk.problems(d, median=2996.0)
            self.assertEqual((len(counts), set(counts.values()), len(bad)), (40, {0}, 40))
            self.assertTrue(all(b.endswith("empty periodAccountStats list") for b in bad))
            # what the check prevents: the frozen parser yields no row and the frozen cohort builder raises KeyError
            # 'from', which in rev3_fwd.read comes after the one-shot marker is claimed
            old, fw.FWD = fw.FWD, Path(d)
            try:
                frames = fw.gmx_forward_frames()
            finally:
                fw.FWD = old
            self.assertEqual(len(frames), 0)
            held = pd.DataFrame({"account": ["C"], "week": [3], "mtm_pnl": [1.0], "volume": [1.0],
                                 "max_capital": [1.0], "active": [True], "ret_on_max_capital": [0.5]})
            with self.assertRaises(KeyError):
                fw.cohort_inputs_from(held, pd.DataFrame({"account": ["C"], "week": [3]}), frames, 13)

    def test_threshold_is_half_the_median_inclusive(self):
        with tempfile.TemporaryDirectory() as d:
            write_frames(d, 10)
            bad, counts = chk.problems(d, median=20.0)
            self.assertEqual((bad, set(counts.values())), ([], {10}))
            write_frames(d, 10, {5: body({"data": {"periodAccountStats": rows(9) + rows(9)}})})   # 9 distinct
            bad, counts = chk.problems(d, median=20.0)
            f, t = chk.windows()[5]
            self.assertEqual(bad, [f"frame_{f}_{t}: 9 accounts < 10 (0.5 x the evaluation weekly median 20)"])

    def test_missing_error_unreadable_and_end_state(self):
        with tempfile.TemporaryDirectory() as d:
            bad_frames = {0: None, 1: body({"errors": [{"message": "x"}], "data": None}), 2: b"not gzip",
                          3: body({"data": {}}), 39: body({"data": {"periodAccountStats": rows(1)}})}
            write_frames(d, 10, bad_frames)
            bad, counts = chk.problems(d, median=20.0)
            why = [b.split(": ", 1)[1] for b in bad]
            self.assertEqual(why, ["missing", "error response", "unreadable (BadGzipFile)",
                                   "no periodAccountStats list"])
            self.assertEqual(counts[list(counts)[-1]], 1)       # one account is enough in the end-state window
            write_frames(d, 10, {39: body({"data": {"periodAccountStats": []}})})
            bad, _ = chk.problems(d, median=20.0)
            self.assertEqual(len(bad), 1)
            self.assertTrue(bad[0].endswith("empty periodAccountStats list"))

    def test_command_refuses_before_the_read_date(self):
        self.assertEqual(chk.main(now_s=rd.READ_FROM_S - 60), 1)

    @unittest.skipUnless((chk.HELD / "panel" / "weekly_accounts.parquet").exists(), "held data absent")
    def test_threshold_from_the_held_panel(self):
        self.assertEqual(chk.eval_median(), 2996.0)                     # so 1,498 accounts a forward week


class WrapperTest(unittest.TestCase):
    def test_r933_read_never_starts_on_empty_frames(self):
        lane = fr.LANES["R933"]
        fetch, read = lane.steps
        tmp = Path(tempfile.mkdtemp(prefix="rev3_fwd_check_"))
        try:
            fwd = tmp / fetch.fetched
            write_frames(fwd, 0)
            (fwd / "fetch_log.jsonl").write_text("".join(json.dumps({"url": "u", "status": 200}) + "\n"
                                                         for _ in range(40)))
            panel = tmp / lane.needs[0] / "panel"
            panel.mkdir(parents=True)
            weeks = np.concatenate([np.repeat(np.arange(113, 165), 20), [100] * 5])
            accs = [f"a{i}" for i in range(20)] * 52 + ["b"] * 5
            pd.DataFrame({"week": weeks, "account": accs}).to_parquet(panel / "weekly_accounts.parquet")
            self.assertEqual(chk.eval_median(tmp / lane.needs[0]), 20.0)        # week 100 is not evaluation
            (tmp / "scripts").mkdir()
            (tmp / "scripts" / "data_provenance.py").write_text("")             # the wrapper's provenance step
            bad = fr.preflight(lane, read, tmp)
            self.assertEqual(len(bad), 40)
            self.assertTrue(all(b.startswith(f"{fetch.fetched} frames: frame_") for b in bad))
            calls, logs = [], []

            def runner(argv, **kw):
                calls.append(argv[1:])
                return subprocess.CompletedProcess(argv, 0)

            code = fr.run("R933", tmp, now_ms=fr.READ_0630, runner=runner, log=logs.append)
            self.assertEqual(code, fr.PREFLIGHT_EXIT)
            self.assertEqual(calls, [fetch.argv])                               # the read step never ran
            self.assertFalse((tmp / lane.path / read.marker).exists())
            self.assertEqual(fr.lane_status("R933", tmp, fr.READ_0630)[0], "due")   # the read stays available
            self.assertTrue(any("not started: no marker written" in x for x in logs), logs)
            write_frames(fwd, 10)
            self.assertEqual(fr.preflight(lane, read, tmp), [])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
