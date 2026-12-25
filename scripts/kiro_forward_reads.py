"""Forward reads of 2027 (FWDREADS, wave 12): which frozen lane read is due, its exact commands, its skip markers.

.github/workflows/kiro-forward-reads.yml runs this daily from 2027-06-30 to 2027-07-31. Six frozen lanes are read
once each, on or after their read date, by their own frozen scripts (never edited here; R933 added by REV3-PREREG):
- R877 x_shortsel_v1    run_x_shortsel.py forward (R509's root + warm-up archive rows)       from 2027-06-30T01:00Z
- R878 x_euperps_v1     euperps_fetch.py forward, then run_x_euperps.py read                  from 2027-07-01T00:00Z
- R922 x_onetrade_fwd_v1 onetrade_fwd_fetch.py, then run_x_onetrade_fwd.py read               from 2027-06-30T01:00Z
- R923 x_stepdecay_v1   run_x_stepdecay.py forward, then x_stepdecay_forward_label.py          from 2027-06-30T01:00Z
- R924 x_eueu_v1        eueu_fetch.py forward --pair kraken_onetrading, then run_x_eueu.py read from 2027-06-30T01:00Z
- R926 x_position_v1    run_x_position.py forward-fetch, then forward (R509's root)             from 2027-06-30T01:00Z
- R933 x_revdyn_v1      rev3_fwd.py fetch, then rev3_fwd.py read (needs the lab's held data)  from 2027-06-30T01:00Z
- R941 x_dyn2_v1        rev3_fwd.py fetch (R933's), then run_x_dyn2.py forward (held data)   from 2027-06-30T01:00Z
- R942 x_redeem_v1      x_redeem_fwd.py fetch, then x_redeem_fwd.py read (held data)          from 2027-06-30T01:00Z
- R943 x_carrylife_v1   run_x_carrylife.py forward (R509's root + warm-up archive rows)       from 2027-06-30T01:00Z

Skip logic (idempotent daily cron). A read step is pending while its frozen script's own start marker is absent,
done when its output file exists, and BROKEN when the marker exists without the output (the frozen script refuses a
second read; a human must look). Markers are the forward read's own: R877, R923 and R926 already hold the gate-0
`results/.read_started`, so their forward reads are keyed on `results/.forward_read_started`.

Preflight (why this wrapper exists). A frozen read writes its start marker before it loads any row, so a read
launched on a missing or empty data root would burn the lane's only read. `run` therefore checks, before each read
step, that the inputs exist and cover the window: R509's root (both venues, at least 75% of the table's symbols
reaching 2027-06-30 00:00), the warm-up archive rows from 2026-08-15 (R877, R923), the Kraken contracts list (R924)
and the fetched folders (at least 75% of the logged requests answered; for R933 also every forward GMX frame,
scripts/rev3_fwd_check.py). A failed preflight exits 3 and writes nothing.

Clock. Every date check here uses the real clock (`time.time()`); `plan` and `run` take a `now_ms` parameter for
the tests only, never set from the command line. The dry run (tests/test_kiro_forward_reads.py) mocks the clock of
the frozen scripts with a sitecustomize module of its own, enabled by KIRO_FWDREADS_FAKE_NOW, which exists only in
the test's temporary directory: the workflow never sets that variable and nothing in the repository reads it.

Paper only: public endpoints, no key, no order. `plan`, `paths` and `notice` need only the standard library (they run
before the locked runtime is installed); `run` needs the locked runtime (pyarrow).

usage:
  python3 scripts/kiro_forward_reads.py plan [--event schedule|workflow_dispatch] [--github-output]
  .venv/bin/python scripts/kiro_forward_reads.py run --lane R877
  python3 scripts/kiro_forward_reads.py paths --lane R877
  python3 scripts/kiro_forward_reads.py notice --lanes R877,R922 --out FILE
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
H, DAY = 3_600_000, 86_400_000


def utc_ms(y, m, d, hh=0):
    return int(datetime(y, m, d, hh, tzinfo=timezone.utc).timestamp() * 1000)


CUT_MS = utc_ms(2026, 10, 1)                 # first row reserved at the freezes (R569 and the denylist)
WARM_MS = utc_ms(2026, 8, 15)                # R877/R923 warm-up rows (run_x_shortsel.FWD_WARM)
END_MS = utc_ms(2027, 6, 30)                 # last close and last settlement every window uses
READ_0630 = utc_ms(2027, 6, 30, 1)           # R877, R922, R923, R924, R926
READ_0701 = utc_ms(2027, 7, 1)               # R878
SCHEDULE_END_MS = utc_ms(2027, 8, 1)         # the daily crons cover 2027-06-30..2027-07-31; later schedules do nothing
ROOT_DIR = "data/xfund_eea_fwd"              # R509's forward root, carrylane layout (claude-carry-paper.yml cache)
ARCHIVE_DIR = "data/allvenue_funding"        # the frozen scripts' POOL; absent on a runner, rebuilt bounded
SYMBOLS = "experiments/xfund_eea_v1/symbols.csv"
MIN_SHARE = 0.75
PREFLIGHT_EXIT = 3


@dataclass
class Step:
    name: str
    argv: list
    kind: str                                 # "fetch" (repeatable) or "read" (one-shot)
    marker: str = ""                          # read: the frozen script's own start marker (lane-relative)
    output: str = ""                          # read: the file it writes last (lane-relative)
    fetched: str = ""                         # fetch: the data folder it writes
    timeout: int = 3600


@dataclass
class Lane:
    rid: str
    folder: str
    read_from: int
    steps: list
    root: bool = False                        # needs R509's root (restored from the cache or rebuilt)
    warm: bool = False                        # needs archive rows 2026-08-15..2026-09-30 under data/allvenue_funding
    contracts: bool = False                   # needs data/allvenue_funding/kraken/contracts.csv
    sources: dict = field(default_factory=dict)
    needs: tuple = ()                         # data folders that must exist before any step (not on a runner)

    @property
    def path(self):
        return f"experiments/{self.folder}"


ROOT_ARGS = ["--root", ROOT_DIR]
LANES = {
    "R877": Lane("R877", "x_shortsel_v1", READ_0630, [
        Step("T2 read", ["scripts/run_x_shortsel.py", "forward", *ROOT_ARGS, "--layout", "carrylane"], "read",
             "results/.forward_read_started", "results/forward.json")], root=True, warm=True),
    "R878": Lane("R878", "x_euperps_v1", READ_0701, [
        Step("fetch", ["scripts/euperps_fetch.py", "forward"], "fetch", fetched="data/euperps_fwd_20270701"),
        Step("T2 read", ["scripts/run_x_euperps.py", "read"], "read", "results/t2_read.json", "results/t2_read.json")],
        sources={"data/euperps_fwd_20270701": "Bitstamp funding_rate_history + ohlc, Hyperliquid info (public)"}),
    "R922": Lane("R922", "x_onetrade_fwd_v1", READ_0630, [
        Step("fetch", ["scripts/onetrade_fwd_fetch.py"], "fetch", fetched="data/onetrade_fwd_20270630"),
        Step("read", ["scripts/run_x_onetrade_fwd.py", "read"], "read", "results/.read_started", "results/read.json")],
        sources={"data/onetrade_fwd_20270630": "One Trading fast/v1 funding-rate history, Hyperliquid info (public)"}),
    "R923": Lane("R923", "x_stepdecay_v1", READ_0630, [
        Step("T2 read", ["scripts/run_x_stepdecay.py", "forward", *ROOT_ARGS], "read",
             "results/.forward_read_started", "results/forward.json"),
        Step("label", ["scripts/x_stepdecay_forward_label.py", *ROOT_ARGS], "read",
             "results/.forward_label_started", "results/forward_label_unseen.json")], root=True, warm=True),
    "R924": Lane("R924", "x_eueu_v1", READ_0630, [
        Step("fetch", ["scripts/eueu_fetch.py", "forward", "--pair", "kraken_onetrading"], "fetch",
             fetched="data/eueu_fwd_20270630"),
        Step("T3 read", ["scripts/run_x_eueu.py", "read"], "read", "results/.t3_read_started", "results/t3_read.json")],
        contracts=True,
        sources={"data/eueu_fwd_20270630": "Kraken futures historicalfundingrates + charts, One Trading (public)"}),
    "R926": Lane("R926", "x_position_v1", READ_0630, [
        Step("fetch", ["scripts/run_x_position.py", "forward-fetch", "--out", "data/position_fwd_20270630"], "fetch",
             fetched="data/position_fwd_20270630"),
        Step("T3 read", ["scripts/run_x_position.py", "forward", *ROOT_ARGS, "--pos", "data/position_fwd_20270630",
                         "--layout", "carrylane"], "read", "results/.forward_read_started", "results/forward.json")],
        root=True, sources={"data/position_fwd_20270630": "Kraken futures analytics long-short-info (public)"}),
    "R933": Lane("R933", "x_revdyn_v1", READ_0630, [
        Step("fetch", ["scripts/rev3_fwd.py", "fetch"], "fetch", fetched="data/rev3_fwd_20270630"),
        Step("read", ["scripts/rev3_fwd.py", "read"], "read", "results/.fwd_read_started", "results/forward.json")],
        sources={"data/rev3_fwd_20270630": "data.binance.vision monthly zips (BTCUSDT, ETHUSDT), GMX Subsquid indexer"},
        needs=("data/rev3_gmx_20261224",)),
    # R941 (DYN2LANE): after R933, whose fetch it reuses (the fetch skips files already saved)
    "R941": Lane("R941", "x_dyn2_v1", READ_0630, [
        Step("fetch", ["scripts/rev3_fwd.py", "fetch"], "fetch", fetched="data/rev3_fwd_20270630"),
        Step("read", ["scripts/run_x_dyn2.py", "forward"], "read", "results/.fwd_read_started", "results/forward.json")],
        sources={"data/rev3_fwd_20270630": "data.binance.vision monthly zips (BTCUSDT, ETHUSDT), GMX Subsquid indexer"},
        needs=("data/rev3_gmx_20261224", "data/dyn2_experts_20261224")),
    # R942 (REDEEMLANE): archive eth_call on the forward window's daily blocks; the read needs the gate-0 folders
    "R942": Lane("R942", "x_redeem_v1", READ_0630, [
        Step("fetch", ["scripts/x_redeem_fwd.py", "fetch"], "fetch", fetched="data/redeem_fwd_20270630"),
        Step("T3 read", ["scripts/x_redeem_fwd.py", "read"], "read", "results/.fwd_read_started",
             "results/forward.json")],
        sources={"data/redeem_fwd_20270630": "Ethereum archive eth_call (cloudflare-eth.com, eth.drpc.org), "
                                             "validatorqueue history, growthepie txcosts (public)"},
        needs=("data/redeem_20261224", "data/redeem_ext_20261225")),
    # R943 (CARRYLIFE): R275's book on R509's root spliced to seen rows from 2026-08-15, as R877 and R923 read it;
    # the frozen read also reads the seen funding panel and universe.csv (listing dates), so it runs on the lab host
    "R943": Lane("R943", "x_carrylife_v1", READ_0630, [
        Step("T-FWD read", ["scripts/run_x_carrylife.py", "forward", *ROOT_ARGS, "--layout", "carrylane"], "read",
             "results/.forward_read_started", "results/forward.json")], root=True, warm=True,
        needs=("data/kraken_analytics_20261222",)),
}


def now_utc_ms():
    return int(time.time() * 1000)


# ---------------------------------------------------------------- status and plan (standard library only)
def step_state(root, lane, step):
    """read steps: pending | done | broken; fetch steps: fetch."""
    if step.kind != "read":
        return "fetch"
    base = Path(root) / lane.path
    if (base / step.output).exists():
        return "done"
    if (base / step.marker).exists():
        return "broken"
    return "pending"


def lane_status(rid, root=ROOT, now_ms=None, event="workflow_dispatch"):
    """(status, detail): read | broken | not_due | expired | due."""
    lane = LANES[rid]
    now_ms = now_utc_ms() if now_ms is None else now_ms
    states = [step_state(root, lane, s) for s in lane.steps if s.kind == "read"]
    if "broken" in states:
        bad = [s.marker for s in lane.steps if s.kind == "read" and step_state(root, lane, s) == "broken"]
        return "broken", f"start marker without output: {', '.join(bad)} (the frozen script refuses a second read)"
    if all(s == "done" for s in states):
        return "read", "every read step has its output"
    if now_ms < lane.read_from:
        return "not_due", f"reads from {datetime.fromtimestamp(lane.read_from / 1000, timezone.utc):%Y-%m-%dT%H:%MZ}"
    if event == "schedule" and now_ms >= SCHEDULE_END_MS:
        return "expired", "the scheduled window ended 2027-07-31; dispatch by hand if a read is still wanted"
    return "due", "pending: " + ", ".join(s.name for s in lane.steps if s.kind == "read"
                                         and step_state(root, lane, s) == "pending")


def plan(root=ROOT, now_ms=None, event="workflow_dispatch"):
    out = {}
    for rid in LANES:
        out[rid] = lane_status(rid, root, now_ms, event)
    return out


def matrix(statuses):
    return [{"lane": rid, "root": LANES[rid].root, "warm": LANES[rid].warm, "contracts": LANES[rid].contracts}
            for rid, (st, _) in statuses.items() if st == "due"]


# ---------------------------------------------------------------- preflight (locked runtime: pyarrow)
def _max_min_t(path):
    import pyarrow.parquet as pq
    t = pq.read_table(path, columns=["t"]).column("t").to_pylist()
    return (max(t), min(t)) if t else (None, None)


def table_symbols(root, venue):
    with open(Path(root) / SYMBOLS, newline="") as f:
        return [r[venue] for r in csv.DictReader(f) if r.get(venue)]


def coverage(base, layout, root=ROOT, lo=None, hi=END_MS, venues=("kraken", "hyperliquid")):
    """{venue: share of the table's symbols whose prices and funding files reach the window's end (and start at or
    before `lo` when given)}. layout carrylane: prices/funding; archive: bars/funding."""
    sub = {"carrylane": ("prices", "funding"), "archive": ("bars", "funding")}[layout]
    out = {}
    for v in venues:
        syms = table_symbols(root, v)
        ok = 0
        for s in syms:
            p, f = Path(base) / v / sub[0] / f"{s}.parquet", Path(base) / v / sub[1] / f"{s}.parquet"
            if not (p.exists() and f.exists()):
                continue
            (pmax, pmin), (fmax, fmin) = _max_min_t(p), _max_min_t(f)
            if pmax is None or fmax is None:
                continue
            good = pmax >= hi - DAY and fmax >= hi - DAY
            if lo is not None:
                good = good and pmin <= lo + DAY and fmin <= lo + DAY
            ok += good
        out[v] = ok / len(syms) if syms else 0.0
    return out


def fetch_share(folder):
    """(requests logged, share answered) from a fetch folder's fetch_log.jsonl: a record with a status counts when
    it is 200; a record without one (R926's log) when it holds a response sha256."""
    p = Path(folder) / "fetch_log.jsonl"
    if not p.exists():
        return 0, 0.0
    recs = []
    for line in p.read_text().splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and "url" in r:
            recs.append(r)
    if not recs:
        return 0, 0.0
    ok = sum((r.get("status") == 200) if "status" in r else ("sha256" in r) for r in recs)
    return len(recs), ok / len(recs)


def preflight(lane, step, root=ROOT):
    """[] when the read step may start, else the reasons it may not."""
    root = Path(root)
    bad = []
    if lane.root:
        cov = coverage(root / ROOT_DIR, "carrylane", root)
        if min(cov.values()) < MIN_SHARE:
            bad.append(f"R509 root {ROOT_DIR} covers {cov} of the table to 2027-06-30 (< {MIN_SHARE})")
    if lane.warm:
        cov = coverage(root / ARCHIVE_DIR, "archive", root, lo=WARM_MS, hi=CUT_MS)
        if min(cov.values()) < MIN_SHARE:
            bad.append(f"warm-up archive {ARCHIVE_DIR} covers {cov} of 2026-08-15..09-30 (< {MIN_SHARE})")
    if lane.contracts and not (root / ARCHIVE_DIR / "kraken" / "contracts.csv").exists():
        bad.append(f"{ARCHIVE_DIR}/kraken/contracts.csv missing (scripts/kiro_forward_rebuild.py contracts)")
    for s in lane.steps:
        if s.kind == "fetch" and s.fetched:
            n, share = fetch_share(root / s.fetched)
            if n == 0 or share < MIN_SHARE:
                bad.append(f"{s.fetched}: {n} logged requests, {share:.0%} answered (< {MIN_SHARE:.0%})")
            if lane.rid == "R922" and not (root / s.fetched / "fetch_done.json").exists():
                bad.append(f"{s.fetched}/fetch_done.json missing")
            if lane.rid in ("R933", "R941"):          # R941 reads R933's fetched frames
                bad += r933_frames(root, s.fetched, lane.needs[0])
    return bad


def r933_frames(root, fetched, held):
    """R933 (REV3-FIX, review finding 5): its frozen read claims its marker before it parses the GMX frames, so
    scripts/rev3_fwd_check.py parses and counts every forward frame first (each weekly window >= 0.5 x the held
    evaluation weekly median of accounts, the end-state window non-empty)."""
    p = str(Path(root) / "scripts")
    if p not in sys.path:
        sys.path.insert(0, p)
    import rev3_fwd_check as chk
    bad, _ = chk.problems(Path(root) / fetched, Path(root) / held)
    return [f"{fetched} frames: {b}" for b in bad]


# ---------------------------------------------------------------- run
def provenance(root, folder, name, source, script, py):
    """docs/provenance/<name>.json through the repo's own scripts/data_provenance.py (sha256 of every file)."""
    if not (Path(root) / folder).is_dir():
        return None
    cmd = [py, "scripts/data_provenance.py", folder, "--name", name, "--source", source, "--script", script]
    r = subprocess.run(cmd, cwd=root, timeout=900)
    return f"docs/provenance/{name}.json" if r.returncode == 0 else None


def run(rid, root=ROOT, now_ms=None, py=sys.executable, runner=subprocess.run, log=print):
    """Run the lane's due steps in order; stop at the first failure. Returns an exit code."""
    lane = LANES[rid]
    st, detail = lane_status(rid, root, now_ms)
    if st != "due":
        log(f"{rid} SKIP {st}: {detail}")
        return 0 if st in ("read", "not_due", "expired") else 4
    pending = [s for s in lane.steps if s.kind == "read" and step_state(root, lane, s) == "pending"]
    miss = [d for d in lane.needs if not (Path(root) / d).is_dir()]
    if miss:                                  # e.g. R933 on a runner: its held inputs live in the lab's data pool
        log(f"{rid} PREFLIGHT: missing {', '.join(miss)}; run this lane where they exist (no step started)")
        return PREFLIGHT_EXIT
    first_read = lane.steps.index(pending[0])
    for i, s in enumerate(lane.steps):
        if s.kind == "fetch" and i > first_read:
            continue
        if s.kind == "read" and step_state(root, lane, s) != "pending":
            log(f"{rid} {s.name}: {step_state(root, lane, s)}, not rerun")
            continue
        if s.kind == "read":
            bad = preflight(lane, s, root)
            if bad:
                for b in bad:
                    log(f"{rid} PREFLIGHT {s.name}: {b}")
                log(f"{rid} {s.name} not started: no marker written, the read stays available")
                return PREFLIGHT_EXIT
        log(f"{rid} {s.name}: {' '.join(s.argv)}")
        env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        r = runner([py, *s.argv], cwd=root, env=env, timeout=s.timeout)
        if s.kind == "fetch" and s.fetched:
            log_p = Path(root) / s.fetched / "fetch_log.jsonl"
            if log_p.exists():
                dest = Path(root) / lane.path / "results" / f"fetch_log_{Path(s.fetched).name}.jsonl"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(log_p, dest)
            provenance(root, s.fetched, Path(s.fetched).name, lane.sources.get(s.fetched, "public endpoints"),
                       s.argv[0], py)
        if r.returncode != 0:
            log(f"{rid} {s.name} exit {r.returncode}")
            return r.returncode
    if lane.root:
        key = os.environ.get("R509_CACHE_KEY") or "none: rebuilt with lab.carrylane"
        provenance(root, ROOT_DIR, f"fwdreads_{rid}_xfund_eea_fwd", f"R509 root; Actions cache key {key}",
                   "scripts/kiro_forward_rebuild.py", py)
    if lane.warm:
        provenance(root, ARCHIVE_DIR, f"fwdreads_{rid}_warm", "Kraken futures + Hyperliquid public APIs, rows "
                   "2026-08-15..2026-09-30 rebuilt at the read", "scripts/kiro_forward_rebuild.py", py)
    return 0


def paths(rid, root=ROOT):
    """Files the workflow commits for a lane: its results/ and the data manifests this run wrote."""
    lane = LANES[rid]
    out = [f"{lane.path}/results"]
    names = [Path(s.fetched).name for s in lane.steps if s.kind == "fetch" and s.fetched]
    if lane.root:
        names.append(f"fwdreads_{rid}_xfund_eea_fwd")
    if lane.warm:
        names.append(f"fwdreads_{rid}_warm")
    out += [f"docs/provenance/{n}.json" for n in names if (Path(root) / "docs" / "provenance" / f"{n}.json").exists()]
    return [p for p in out if (Path(root) / p).exists()]


# ---------------------------------------------------------------- notice (issue #7 comment or summary file)
def notice(rids, root=ROOT, run_url=""):
    """(text, lanes read) for the lanes that were due at the plan and now hold their decisive output."""
    sys.path.insert(0, str(Path(root) / "scripts"))
    import kiro_forward_registry as reg
    lines, read = [], []
    for rid in rids:
        lane = LANES[rid]
        st, detail = lane_status(rid, root, now_utc_ms())
        o = reg.lane_outcome(rid, root)
        if o is None:
            lines.append(f"- {rid} `{lane.path}`: no read ({st}: {detail})")
            continue
        read.append(rid)
        lines.append(f"- {rid} `{lane.path}`: {o['summary']} (`{lane.path}/{o['file']}`)")
    head = ["**Kiro forward reads 2027** (kiro-forward-reads.yml" + (f", {run_url}" if run_url else "") + ")",
            "", *lines, "",
            "Registry rows to append: `python scripts/kiro_forward_registry.py` (prints them; it writes nothing).",
            "Paper only: no order, no key."]
    return "\n".join(head) + "\n", read


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--event", default="workflow_dispatch", choices=["schedule", "workflow_dispatch"])
    p.add_argument("--github-output", action="store_true", help="append include=<json> to $GITHUB_OUTPUT")
    r = sub.add_parser("run")
    r.add_argument("--lane", required=True, choices=sorted(LANES))
    q = sub.add_parser("paths")
    q.add_argument("--lane", required=True, choices=sorted(LANES))
    n = sub.add_parser("notice")
    n.add_argument("--lanes", required=True, help="comma-separated round ids that were due at the plan")
    n.add_argument("--out", required=True)
    n.add_argument("--run-url", default="")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        st = plan(event=a.event)
        for rid, (s, d) in st.items():
            print(f"{rid} {LANES[rid].folder}: {s} ({d})")
        inc = matrix(st)
        if a.github_output:
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"include={json.dumps(inc, separators=(',', ':'))}\n")
                f.write(f"lanes={','.join(x['lane'] for x in inc)}\n")
                f.write(f"broken={','.join(k for k, (s, _) in st.items() if s == 'broken')}\n")
            return 0          # a broken lane must not stop the due ones; the notify job fails the run instead
        return 1 if any(s == "broken" for s, _ in st.values()) else 0
    if a.cmd == "run":
        return run(a.lane)
    if a.cmd == "paths":
        print("\n".join(paths(a.lane)))
        return 0
    rids = [x for x in a.lanes.split(",") if x]
    bad = [x for x in rids if x not in LANES]
    if bad:
        raise SystemExit(f"unknown lanes {bad}")
    text, read = notice(rids, run_url=a.run_url)
    Path(a.out).write_text(text)
    print(text)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"read={','.join(read)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
