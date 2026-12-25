"""Dry run of kiro-forward-reads.yml's jobs in a scratch copy (FWDREADS, wave 12), without network.

The scratch copy holds scripts/, lab/, the six lanes' folders, R508's symbol table and R895's treatment table, and no
data/ (as on a runner). The frozen read scripts' clocks are mocked by a sitecustomize module written into this
test's temporary directory and enabled by KIRO_FWDREADS_FAKE_NOW (epoch seconds) on PYTHONPATH: it replaces
time.time, time.sleep and datetime.datetime.now and blocks urllib and sockets (every attempted URL goes to
KIRO_FWDREADS_NETLOG). Nothing in the repository reads that variable and the workflow never sets it.

Checks:
- plan: which lanes are due at which instant, the matrix the workflow gets, the end of the scheduled window;
- every frozen command line parses (argparse never answers) and refuses before its date, writing nothing;
- after the date, offline: each job's commands run, and no one-shot read starts on missing inputs (preflight);
- skip logic: done, broken and partly done lanes;
- end to end on a synthetic R509 root and warm-up archive: R877's and R923's frozen reads run through the wrapper
  in the scratch copy, and a second run skips them;
- the rebuild helper's request bounds and output windows (fake venue fetchers);
- the workflow file: pinned actions, R509's cache restored read-only with claude-carry-paper.yml's key, crons,
  permissions, [skip ci], actionlint when the binary is present.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kiro_forward_reads as fr  # noqa: E402
import kiro_forward_rebuild as rb  # noqa: E402

PY = sys.executable
WORKFLOW = ROOT / ".github" / "workflows" / "kiro-forward-reads.yml"
CARRY = ROOT / ".github" / "workflows" / "claude-carry-paper.yml"
ACTIONLINT = Path("/projects/sandbox/tools/actionlint")
LANE_DIRS = ["x_shortsel_v1", "x_euperps_v1", "x_onetrade_fwd_v1", "x_stepdecay_v1", "x_eueu_v1", "x_position_v1",
             "x_revdyn_v1", "x_dyn2_v1", "x_carrylife_v1"]
H, DAY = fr.H, fr.DAY

SITECUSTOMIZE = '''
import os
if os.environ.get("KIRO_FWDREADS_FAKE_NOW"):
    import datetime as _dt, socket as _socket, time as _time, urllib.error as _ue, urllib.request as _ur
    _base, _real = float(os.environ["KIRO_FWDREADS_FAKE_NOW"]), _time.time
    _start = _real()

    def _fake_time():
        return _base + (_real() - _start)

    _time.time = _fake_time
    _time.sleep = lambda s: None

    class _FakeDateTime(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(_fake_time(), tz)

        @classmethod
        def utcnow(cls):
            return cls.utcfromtimestamp(_fake_time())

    _dt.datetime = _FakeDateTime
    _netlog = os.environ.get("KIRO_FWDREADS_NETLOG")

    def _blocked_urlopen(req, *a, **k):
        if _netlog:
            with open(_netlog, "a") as f:
                f.write(getattr(req, "full_url", str(req)) + "\\n")
        raise _ue.URLError("network blocked in the FWDREADS dry run")

    def _blocked(*a, **k):
        raise OSError("network blocked in the FWDREADS dry run")

    _ur.urlopen = _blocked_urlopen
    _socket.create_connection = _blocked
    _socket.getaddrinfo = _blocked
'''

S = lambda ms: ms / 1000
BEFORE = fr.utc_ms(2027, 6, 30) + 30 * 60_000          # 2027-06-30T00:30Z: every lane refuses
MID = fr.utc_ms(2027, 6, 30, 12)                         # R878 still refuses, the five others are due
AFTER = fr.utc_ms(2027, 7, 1, 9) + 53 * 60_000           # 2027-07-01T09:53Z: the second scheduled run


class FakeVenue:
    """A venue of lab.carrylane's shape whose fetchers record their bounds and serve rows past them."""

    def __init__(self, bar_h=24, vol="volume", seed=0):
        self.bar_h, self.vol, self.workers, self.calls = bar_h, vol, 1, []
        self.rng = np.random.default_rng(seed)

    def prices(self, s, start, end):
        self.calls.append(("prices", s, start, end))
        t = np.arange(start - start % DAY, end + 3 * DAY, DAY, dtype=np.int64)       # 3 days past the bound
        c = 100.0 * (1 + 0.1 * np.sin(t / DAY / 5.0))           # one path on both venues: the identity guard holds
        return pd.DataFrame({"t": t, "close": c, self.vol: np.full(len(t), 1e6)})

    def funding(self, s, start, end):
        self.calls.append(("funding", s, start, end))
        t = np.arange(start - start % H, end + 5 * H, H, dtype=np.int64)
        return pd.DataFrame({"t": t + 7, "rate": self.rng.normal(1e-5, 2e-5, len(t))})


def scratch_copy(dest):
    """A runner-like tree: code, the six lanes, the two tables they read; no data/."""
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "scripts", dest / "scripts", ignore=ign)
    shutil.copytree(ROOT / "lab", dest / "lab", ignore=ign)
    for d in LANE_DIRS:
        shutil.copytree(ROOT / "experiments" / d, dest / "experiments" / d, ignore=ign)
    for f in ("experiments/xfund_eea_v1/symbols.csv", "experiments/x_shortcon_v1/treatment.csv",
              ".github/workflows/kiro-forward-reads.yml"):
        (dest / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / f, dest / f)
    (dest / "docs" / "provenance").mkdir(parents=True)


def lane_files(root):
    """{relative path: size} of every file in the six lanes' results/ folders."""
    out = {}
    for d in LANE_DIRS:
        base = Path(root) / "experiments" / d / "results"
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file():
                    out[str(p.relative_to(root))] = p.stat().st_size
    return out


class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="fwdreads_dry_"))
        cls.root = cls.tmp / "T"
        scratch_copy(cls.root)
        cls.site = cls.tmp / "site"
        cls.site.mkdir()
        (cls.site / "sitecustomize.py").write_text(SITECUSTOMIZE)
        cls.netlog = cls.tmp / "netlog.txt"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def sh(self, argv, now_ms, root=None, extra=None, timeout=900):
        env = dict(os.environ, PYTHONPATH=str(self.site), KIRO_FWDREADS_FAKE_NOW=str(S(now_ms)),
                   KIRO_FWDREADS_NETLOG=str(self.netlog), OMP_NUM_THREADS="1", **(extra or {}))
        env.pop("GITHUB_OUTPUT", None)
        env.update(extra or {})
        return subprocess.run([PY, *argv], cwd=root or self.root, env=env, capture_output=True, text=True,
                              timeout=timeout)

    def urls(self):
        return self.netlog.read_text().split() if self.netlog.exists() else []


class TestPlanAndSkip(Scratch):
    def test_plan_by_date(self):
        st = fr.plan(self.root, now_ms=fr.utc_ms(2027, 6, 30, 1) - 1)
        self.assertEqual({s for s, _ in st.values()}, {"not_due"})
        st = fr.plan(self.root, now_ms=fr.utc_ms(2027, 6, 30, 1))
        self.assertEqual([r for r, (s, _) in st.items() if s == "due"], ["R877", "R922", "R923", "R924", "R926", "R933",
                                                                         "R941", "R942", "R943"])
        self.assertEqual(st["R878"][0], "not_due")
        st = fr.plan(self.root, now_ms=fr.utc_ms(2027, 7, 1), event="schedule")
        self.assertEqual({s for s, _ in st.values()}, {"due"})
        self.assertEqual({s for s, _ in fr.plan(self.root, now_ms=fr.utc_ms(2027, 8, 1), event="schedule").values()},
                         {"expired"})
        self.assertEqual({s for s, _ in fr.plan(self.root, now_ms=fr.utc_ms(2027, 8, 1)).values()}, {"due"})

    def test_plan_job_command_with_mocked_clock(self):
        out = self.tmp / "gh_output.txt"
        for now, lanes in ((BEFORE, ""), (MID, "R877,R922,R923,R924,R926,R933,R941,R942,R943"),
                           (AFTER, "R877,R878,R922,R923,R924,R926,R933,R941,R942,R943")):
            out.write_text("")
            r = self.sh(["scripts/kiro_forward_reads.py", "plan", "--event", "schedule", "--github-output"], now,
                        extra={"GITHUB_OUTPUT": str(out)})
            self.assertEqual(r.returncode, 0, r.stderr)
            kv = dict(line.split("=", 1) for line in out.read_text().splitlines())
            self.assertEqual(kv["lanes"], lanes)
            inc = json.loads(kv["include"])
            self.assertEqual(",".join(x["lane"] for x in inc), lanes)
            for x in inc:
                self.assertEqual((x["root"], x["warm"], x["contracts"]),
                                 {"R877": (True, True, False), "R878": (False, False, False),
                                  "R922": (False, False, False), "R923": (True, True, False),
                                  "R924": (False, False, True), "R926": (True, False, False),
                                  "R933": (False, False, False), "R941": (False, False, False),
                                  "R942": (False, False, False), "R943": (True, True, False)}[x["lane"]])
            self.assertEqual(kv["broken"], "")

    def test_skip_logic(self):
        res = lambda rid: self.root / "experiments" / fr.LANES[rid].folder / "results"
        made = []

        def touch(rid, name, text="x\n"):
            p = res(rid) / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
            made.append(p)

        calls = []
        runner = lambda *a, **k: calls.append(a) or subprocess.CompletedProcess(a, 0)
        try:
            touch("R877", "forward.json", "{}")                       # read: skipped, nothing run
            self.assertEqual(fr.lane_status("R877", self.root, AFTER)[0], "read")
            self.assertEqual(fr.run("R877", self.root, AFTER, runner=runner, log=lambda *a: None), 0)
            touch("R878", "t2_read.json", "{}")
            self.assertEqual(fr.lane_status("R878", self.root, AFTER)[0], "read")
            touch("R922", ".read_started")                            # marker without output: broken, refused
            self.assertEqual(fr.lane_status("R922", self.root, AFTER)[0], "broken")
            self.assertEqual(fr.run("R922", self.root, AFTER, runner=runner, log=lambda *a: None), 4)
            touch("R923", ".forward_read_started")                    # T2 done, label pending: only the label
            touch("R923", "forward.json", "{}")
            st, detail = fr.lane_status("R923", self.root, AFTER)
            self.assertEqual((st, detail), ("due", "pending: label"))
            msgs = []
            self.assertEqual(fr.run("R923", self.root, AFTER, runner=runner, log=msgs.append), fr.PREFLIGHT_EXIT)
            self.assertTrue(any("PREFLIGHT label" in m for m in msgs), msgs)
            self.assertEqual(calls, [])
            out = self.tmp / "gh_output_skip.txt"
            out.write_text("")
            r = self.sh(["scripts/kiro_forward_reads.py", "plan", "--event", "schedule", "--github-output"], AFTER,
                        extra={"GITHUB_OUTPUT": str(out)})
            kv = dict(line.split("=", 1) for line in out.read_text().splitlines())
            self.assertEqual((r.returncode, kv["lanes"], kv["broken"]),
                             (0, "R923,R924,R926,R933,R941,R942,R943", "R922"))
        finally:
            for p in made:
                p.unlink()


class TestFrozenCommands(Scratch):
    def test_every_command_parses_and_refuses_before_its_date(self):
        before = lane_files(self.root)
        self.netlog.unlink(missing_ok=True)
        refuse = re.compile(r"not before|on or after|reads from|read from|fetched on or after|after the frozen")
        for rid, lane in fr.LANES.items():
            for step in lane.steps:
                with self.subTest(lane=rid, step=step.name):
                    r = self.sh(step.argv, BEFORE)
                    self.assertEqual(r.returncode, 1, r.stderr[-800:])
                    self.assertRegex(r.stderr, refuse)
                    self.assertNotIn("usage:", r.stderr)
        r = self.sh(fr.LANES["R878"].steps[0].argv, MID)                # R878 keeps its later date
        self.assertEqual(r.returncode, 1)
        self.assertIn("2027-07-01", r.stderr)
        r = self.sh(["scripts/run_x_shortsel.py", "forward", "--rooot", "x"], BEFORE)   # a typo is caught by argparse
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stderr)
        self.assertEqual(lane_files(self.root), before)
        self.assertEqual(self.urls(), [])

    def test_after_date_offline_no_read_starts_without_inputs(self):
        before = lane_files(self.root)
        self.netlog.unlink(missing_ok=True)
        r = self.sh(["scripts/kiro_forward_rebuild.py", "contracts"], AFTER)   # the R924 job's step
        self.assertEqual(r.returncode, 0, r.stderr)
        expect = {"R877": fr.PREFLIGHT_EXIT, "R878": fr.PREFLIGHT_EXIT, "R922": fr.PREFLIGHT_EXIT,
                  "R923": fr.PREFLIGHT_EXIT, "R924": fr.PREFLIGHT_EXIT, "R933": fr.PREFLIGHT_EXIT,
                  "R941": fr.PREFLIGHT_EXIT, "R942": fr.PREFLIGHT_EXIT, "R943": fr.PREFLIGHT_EXIT}
        for rid in fr.LANES:
            with self.subTest(lane=rid):
                r = self.sh(["scripts/kiro_forward_reads.py", "run", "--lane", rid], AFTER)
                if rid in expect:
                    self.assertEqual(r.returncode, expect[rid], r.stdout[-1500:] + r.stderr[-1500:])
                    self.assertIn("PREFLIGHT", r.stdout)
                else:                      # R926: Kraken analytics raises on the blocked network, before the read
                    self.assertNotEqual(r.returncode, 0)
                    self.assertNotIn("T3 read: scripts/run_x_position.py forward", r.stdout)
        after = lane_files(self.root)
        new = sorted(set(after) - set(before))
        # only the fetch logs the wrapper copies: no start marker and no read output was written
        self.assertTrue(new and all(Path(p).name.startswith("fetch_log_") for p in new), new)
        for rid, lane in fr.LANES.items():
            self.assertEqual(fr.lane_status(rid, self.root, AFTER)[0], "due", rid)
        hosts = {u.split("/")[2] for u in self.urls()}
        self.assertTrue(hosts, "the fetches passed their guards and tried the network")
        self.assertLessEqual(hosts, {"www.bitstamp.net", "api.hyperliquid.xyz", "api.onetrading.com",
                                     "docs.onetrading.com", "futures.kraken.com"}, hosts)   # docs: R922's static page
        r = self.sh(["scripts/kiro_forward_rebuild.py", "root"], AFTER, timeout=1800)   # rebuild offline: fails
        self.assertEqual(r.returncode, 1, r.stdout[-800:] + r.stderr[-800:])
        shutil.rmtree(self.root / "data", ignore_errors=True)
        for f in (self.root / "docs" / "provenance").glob("*.json"):
            f.unlink()
        for f in set(lane_files(self.root)) - set(before):
            (self.root / f).unlink()


class TestEndToEnd(Scratch):
    def test_r877_and_r923_read_on_a_synthetic_root_then_skip(self):
        fake = {"kraken": FakeVenue(seed=1), "hyperliquid": FakeVenue(seed=2)}
        rb.build_root(self.root / fr.ROOT_DIR, venues=fake, root=self.root)
        rb.build_warm(self.root / fr.ARCHIVE_DIR, venues=fake, root=self.root)
        for rid in ("R877", "R923"):
            lane = fr.LANES[rid]
            self.assertEqual(fr.preflight(lane, lane.steps[-1], self.root), [])
            r = self.sh(["scripts/kiro_forward_reads.py", "run", "--lane", rid], AFTER, timeout=1800)
            self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
            for s in lane.steps:
                self.assertTrue((self.root / lane.path / s.output).exists(), (rid, s.output))
            res = json.loads((self.root / lane.path / "results" / "forward.json").read_text())
            self.assertEqual(res["first_day"], "2026-10-01")
            self.assertEqual(res["last_day"], "2027-06-29")
            self.assertIn(res["T2"], ("PASS", "FAIL"))
            paths = fr.paths(rid, self.root)
            self.assertEqual(paths[0], f"{lane.path}/results")
            self.assertIn(f"docs/provenance/fwdreads_{rid}_xfund_eea_fwd.json", paths)
            self.assertIn(f"docs/provenance/fwdreads_{rid}_warm.json", paths)
            r2 = self.sh(["scripts/kiro_forward_reads.py", "run", "--lane", rid], AFTER)
            self.assertEqual(r2.returncode, 0)
            self.assertIn("SKIP read", r2.stdout)
        sys.path.insert(0, str(ROOT / "scripts"))
        text, read = fr.notice(["R877", "R922", "R923"], self.root)
        self.assertEqual(read, ["R877", "R923"])
        self.assertIn("R922 `experiments/x_onetrade_fwd_v1`: no read", text)


class TestRebuildBounds(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fwdreads_rb_"))
        (self.tmp / "experiments" / "xfund_eea_v1").mkdir(parents=True)
        pd.DataFrame({"key": ["BTC", "ETH", "AAA"], "kraken": ["PF_XBTUSD", "PF_ETHUSD", "PF_AAAUSD"],
                      "hyperliquid": ["BTC", "ETH", ""]}).to_csv(self.tmp / fr.SYMBOLS, index=False)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_root_build_then_extend_bounded(self):
        fake = {"kraken": FakeVenue(seed=3), "hyperliquid": FakeVenue(seed=4)}
        out = self.tmp / "root"
        rb.build_root(out, venues=fake, root=self.tmp)
        for v, ven in fake.items():
            self.assertTrue(ven.calls)
            for kind, s, a, b in ven.calls:
                self.assertEqual((a, b), (rb.R509_WARM_MS, fr.END_MS))
        p = pd.read_parquet(out / "kraken" / "prices" / "PF_XBTUSD.parquet")
        f = pd.read_parquet(out / "kraken" / "funding" / "PF_XBTUSD.parquet")
        self.assertEqual((int(p.t.min()), int(p.t.max())), (rb.R509_WARM_MS, fr.END_MS - DAY))
        self.assertEqual((int(f.t.min()), int(f.t.max())), (rb.R509_WARM_MS, fr.END_MS))
        self.assertTrue((f.t % H == 0).all())
        self.assertFalse((out / "hyperliquid" / "prices" / ".parquet").exists())
        cut = fr.utc_ms(2027, 5, 1)                               # a restored cache that stopped on 2027-05-01
        p[p.t < cut].to_parquet(out / "kraken" / "prices" / "PF_XBTUSD.parquet", index=False)
        f[f.t < cut].to_parquet(out / "kraken" / "funding" / "PF_XBTUSD.parquet", index=False)
        fake2 = {"kraken": FakeVenue(seed=5), "hyperliquid": FakeVenue(seed=6)}
        rb.build_root(out, venues=fake2, root=self.tmp)
        self.assertEqual(fake2["hyperliquid"].calls, [])           # complete files are not requested
        self.assertEqual(sorted((k, s) for k, s, _, _ in fake2["kraken"].calls),
                         [("funding", "PF_XBTUSD"), ("prices", "PF_XBTUSD")])
        for kind, s, a, b in fake2["kraken"].calls:
            last = cut - DAY if kind == "prices" else cut - H
            self.assertEqual((a, b), (last - 2 * DAY, fr.END_MS))
        p2 = pd.read_parquet(out / "kraken" / "prices" / "PF_XBTUSD.parquet")
        self.assertEqual(int(p2.t.max()), fr.END_MS - DAY)
        self.assertEqual(len(p2), (fr.END_MS - DAY - rb.R509_WARM_MS) // DAY + 1)
        old = p[p.t < cut - 3 * DAY].set_index("t").close
        self.assertTrue(np.allclose(p2.set_index("t").close.loc[old.index], old))   # rows before the overlap kept
        cov = fr.coverage(out, "carrylane", self.tmp)
        self.assertEqual(cov, {"kraken": 1.0, "hyperliquid": 1.0})

    def test_warm_rows_end_before_the_cut(self):
        fake = {"kraken": FakeVenue(seed=7), "hyperliquid": FakeVenue(seed=8)}
        out = self.tmp / "archive"
        rb.build_warm(out, venues=fake, root=self.tmp)
        for ven in fake.values():
            for kind, s, a, b in ven.calls:
                self.assertEqual((a, b), (fr.WARM_MS, fr.CUT_MS - 1))
        b = pd.read_parquet(out / "hyperliquid" / "bars" / "BTC.parquet")
        f = pd.read_parquet(out / "hyperliquid" / "funding" / "BTC.parquet")
        self.assertEqual(list(b.columns), ["t", "close", "volume"])
        self.assertEqual((int(b.t.min()), int(b.t.max())), (fr.WARM_MS, fr.CUT_MS - DAY))
        self.assertEqual((int(f.t.min()), int(f.t.max())), (fr.WARM_MS, fr.CUT_MS - H))
        self.assertEqual(fr.coverage(out, "archive", self.tmp, lo=fr.WARM_MS, hi=fr.CUT_MS),
                         {"kraken": 1.0, "hyperliquid": 1.0})

    def test_contracts_are_the_pools_mapping(self):
        p, n = rb.contracts(self.tmp / "a", root=ROOT)
        self.assertEqual(n, 10)
        ours = pd.read_csv(p)
        pool = ROOT / "data" / "allvenue_funding" / "kraken" / "contracts.csv"
        if not pool.exists():
            self.skipTest("no data pool here (CI): the mapping was checked on the lab host")
        c = pd.read_csv(pool)                                    # static contract list, no market rows
        for _, r in ours.iterrows():
            m = c[c.asset == r.asset]
            self.assertEqual(str(m.symbol.iloc[0]), r.symbol)

    def test_fetch_share_counts_answers(self):
        d = self.tmp / "f"
        d.mkdir()
        recs = [{"url": "u", "status": 200}, {"url": "u", "status": 500}, {"url": "u", "status": "error:URLError"},
                {"url": "u", "status": 200}, {"note": "summary line"}]
        (d / "fetch_log.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\nnot json\n")
        self.assertEqual(fr.fetch_share(d), (4, 0.5))
        (d / "fetch_log.jsonl").write_text(json.dumps({"url": "u", "sha256": "ab"}) + "\n" +
                                           json.dumps({"url": "u", "symbol": "PF_XBTUSD"}) + "\n")
        self.assertEqual(fr.fetch_share(d), (2, 0.5))
        self.assertEqual(fr.fetch_share(self.tmp / "missing"), (0, 0.0))


class TestWorkflowFile(unittest.TestCase):
    def setUp(self):
        self.y = WORKFLOW.read_text()

    def test_pins_cache_and_schedule(self):
        uses = re.findall(r"uses:\s*(\S+)", self.y)
        self.assertTrue(uses)
        for u in uses:
            self.assertRegex(u, r"^[\w./-]+@[0-9a-f]{40}$")
        self.assertNotIn("actions/cache/save", self.y)
        self.assertNotRegex(self.y, r"actions/cache@")
        block = self.y.split("id: restore\n", 1)[1].split("- name:", 1)[0]
        self.assertIn("path: data/xfund_eea_fwd\n", block)
        self.assertIn("key: carry-eea-data-${{ github.run_id }}\n", block)
        self.assertIn("restore-keys: carry-eea-data-\n", block)
        carry = CARRY.read_text()                                  # the other session's save, unchanged pattern
        save = carry.split("- name: Save R509's data root", 1)[1].split("- name:", 1)[0]
        self.assertIn("path: data/xfund_eea_fwd", save)
        self.assertIn("key: carry-eea-data-${{ github.run_id }}", save)
        self.assertEqual(re.findall(r"cron: '([^']+)'", self.y), ["53 9 30 6 *", "53 9 * 7 *"])
        self.assertIn("workflow_dispatch:", self.y)

    def test_permissions_skip_ci_and_no_clock_override(self):
        self.assertIn("permissions:\n  contents: read\n", self.y)
        self.assertEqual(len(re.findall(r"^\s+issues: write$", self.y, re.M)), 1)     # one permission line
        self.assertNotIn("actions: read", self.y)
        notify = self.y.split("\n  notify:\n", 1)[1]
        self.assertIn("issues: write", notify)
        for m in re.findall(r'git commit -q -m "([^"]+)"', self.y):
            self.assertIn("[skip ci]", m)
        self.assertNotIn("KIRO_FWDREADS", self.y)
        for d in ("scripts", "lab"):
            for p in (ROOT / d).rglob("*.py"):
                self.assertNotIn("KIRO_FWDREADS_FAKE_NOW", p.read_text(errors="ignore").replace(
                    "enabled by KIRO_FWDREADS_FAKE_NOW", ""), p)
        for rid in fr.LANES:
            self.assertIn(rid, self.y)

    def test_actionlint_clean(self):
        if not ACTIONLINT.exists():
            self.skipTest("actionlint is not installed here")
        r = subprocess.run([str(ACTIONLINT), str(WORKFLOW)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
