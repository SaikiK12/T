"""Tests for scripts/run_pendle_hazard.py (R556). Synthetic data only; the command test uses a temporary lane (L105)."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_pendle_hazard as h  # noqa: E402

D0 = date(2024, 1, 1)


def series(vals, start=D0):
    return {start + timedelta(days=i): v for i, v in enumerate(vals)}


def tok(listed=D0, sym="T"):
    return {"symbol": sym, "issuer": "x", "listed": listed, "last_expiry": date(2026, 6, 1), "n_markets": 1}


def chart_body(addr, px):
    pts = [{"timestamp": int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp()) - 30, "price": p}
           for d, p in sorted(px.items())]
    return {"coins": {f"ethereum:{addr}": {"symbol": "T", "decimals": 18, "confidence": 0.99, "prices": pts}}}


class Rule(unittest.TestCase):
    def test_day_of_rounds_to_nearest_midnight(self):
        ts = int(datetime(2024, 1, 1, 23, 57, tzinfo=timezone.utc).timestamp())
        self.assertEqual(h.day_of(ts), date(2024, 1, 2))
        self.assertEqual(h.day_of(ts + 600), date(2024, 1, 2))

    def test_yield_bearing_drift_is_not_a_failure_but_a_10pct_fall_is(self):
        up = [1.10 * (1.0003 ** i) for i in range(400)]
        r = h.token_record("a", tok(), series(up), "peak", end=D0 + timedelta(days=400))
        self.assertEqual((r["measured"], r["fail_main"]), (1, 0))
        fall = up[:200] + [up[199] * 0.85] * 30 + up[230:]
        r = h.token_record("a", tok(), series(fall), "peak", end=D0 + timedelta(days=400))
        self.assertEqual(r["fail_main"], 1)
        self.assertEqual(r["fail_day_main"], D0 + timedelta(days=200))
        # the par reading cannot see it: 1.1 x 0.85 > 0.90
        r = h.token_record("a", tok(), series(fall), "par", end=D0 + timedelta(days=400))
        self.assertEqual(r["fail_main"], 0)

    def test_single_spike_does_not_lift_the_peak(self):
        v = [1.0] * 100
        v[50] = 5.0
        r = h.token_record("a", tok(), series(v), "peak", end=D0 + timedelta(days=100))
        self.assertEqual(r["fail_main"], 0)

    def test_six_days_below_is_not_a_failure(self):
        v = [1.0] * 50 + [0.8] * 6 + [1.0] * 50
        self.assertEqual(h.token_record("a", tok(), series(v), "peak", end=D0 + timedelta(days=106))["fail_main"], 0)

    def test_entry_is_listing_day(self):
        r = h.token_record("a", tok(listed=D0 + timedelta(days=10)), series([1.0, 1.001] * 50), "peak",
                           end=D0 + timedelta(days=100))
        self.assertEqual(r["entry"], D0 + timedelta(days=10))
        self.assertAlmostEqual(r["years_main"], 90 / 365)

    def test_unpriced_is_unmeasured(self):
        r = h.token_record("a", tok(), {}, "peak")
        self.assertEqual((r["measured"], r["priced"]), (0, 0))

    def test_parse_chart_drops_nonfinite(self):
        b = chart_body("0x" + "1" * 40, series([1.0, float("nan"), 1.0]))
        b["coins"]["ethereum:0x" + "1" * 40]["prices"][1]["price"] = None
        px, meta = h.parse_chart([b])
        self.assertEqual(len(px), 2)
        self.assertEqual(meta["decimals"], 18)

    def test_live_window_stops_after_last_expiry(self):
        tk = tok()
        tk["last_expiry"] = D0 + timedelta(days=99)
        v = [1.0, 1.001] * 100 + [0.5] * 100
        live = h.token_record("a", tk, series(v), "peak", end=tk["last_expiry"] + timedelta(days=1))
        full = h.token_record("a", tk, series(v), "peak", end=D0 + timedelta(days=300))
        self.assertEqual((live["fail_main"], full["fail_main"]), (0, 1))
        self.assertAlmostEqual(live["years_main"], 100 / 365)

    def test_peak_is_causal(self):
        v = [1.0] * 30 + [2.0] * 30
        n = h.peak_normalise(series(v), D0)
        self.assertEqual(n[D0 + timedelta(days=10)], 1.0)

    def test_place(self):
        self.assertEqual([h.place(x, [0.026, 0.145]) for x in (0.01, 0.05, 0.2)], ["below", "inside", "above"])


class Command(unittest.TestCase):
    """The frozen command end to end on a temporary lane: one base coin, one yield-bearing wrapper, one LP-scale
    token (L102, L103). Never `run` on the real lane (L105)."""

    def test_end_to_end_on_a_temp_lane(self):
        from lab.prereg import freeze
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "experiments"))
        try:
            shutil.copy(ROOT / "experiments/pendle_hazard_v1/universe.csv", tmp / "universe.csv")
            uni = list(csv.DictReader(open(tmp / "universe.csv")))
            addrs = sorted({r[c].lower() for r in uni for c in h.POPS.values()})
            probe = tmp / "results" / "probe"
            probe.mkdir(parents=True)
            start = date(2023, 1, 1)
            for i, a in enumerate(addrs):
                kind = i % 3
                vals = ([1.0 + 0.001 * (j % 2) for j in range(1400)] if kind == 0 else
                        [1.1 * 1.0002 ** j for j in range(1400)] if kind == 1 else
                        [50.0 * (1 + 0.001 * (j % 3)) for j in range(1400)])
                if a == "0xe868084cf08f3c3db11f4b73a95473762d9463f7":   # make one failure
                    vals = vals[:900] + [0.3] * 500
                px = series(vals, start)
                for k in range(h.CHUNKS):
                    lo = h.PROBE_START + timedelta(days=500 * k)
                    part = {d: p for d, p in px.items() if lo <= d < lo + timedelta(days=500)}
                    (probe / f"{a}_{k}.json").write_text(json.dumps(chart_body(a, part)))
            rel = lambda p: str(Path(p).resolve().relative_to(ROOT))
            rows = "\n".join(f"| `{rel(p)}` | {h.r550.sha256_file(p) if hasattr(h.r550, 'sha256_file') else __import__('hashlib').sha256(Path(p).read_bytes()).hexdigest()} |"
                             for p in (ROOT / "scripts/run_pendle_hazard.py", ROOT / "scripts/run_stable_failure.py"))
            (tmp / "PREREG.md").write_text(f"# temp\n\n| File | sha256 |\n|---|---|\n{rows}\n\nProbe sha256: `{h.probe_digest(probe)}`\n")
            freeze(tmp / "PREREG.md")
            out = subprocess.run([sys.executable, "scripts/run_pendle_hazard.py", "run", "--lane", str(tmp)],
                                 cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            s = json.loads((tmp / "results" / "summary.json").read_text())
            self.assertEqual(s["coverage"]["E"]["listed"], 146)
            self.assertEqual(s["coverage"]["A"]["listed"], 66)
            self.assertGreaterEqual(s["cells"]["E_peak"]["main"]["failures"], 1)
            self.assertEqual(s["losers"]["YU (Yala)"]["E"]["fail_main"], 1)
            self.assertTrue(s["coverage"]["E"]["not_dollar_scaled"])
        finally:
            shutil.rmtree(tmp)

    def test_run_refuses_unfrozen_lane(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            out = subprocess.run([sys.executable, "scripts/run_pendle_hazard.py", "run", "--lane", str(tmp)],
                                 cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("not frozen", out.stderr)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
