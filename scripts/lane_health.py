"""Lane health: is every forward lane still being written by its bot before its read date?

A generated view, never an authority: `registry/rounds.csv` holds each round's status, each frozen PREREG its read
rule, and the GitHub Actions run list the bots' history. For every lane with a frozen PREREG
(`experiments/<lane>/PREREG.sha256`) it reports:
- status and verdict of the lane's rounds (registry/rounds.csv, rows whose lane or path is the folder);
- expected cadence: the longest gap between consecutive firings of its writers' crons over the 8 weeks before now
  (at least 1 h), else a cadence word in its PREREG (hourly, daily, weekly);
- the last commit that touched experiments/<lane>/journal or experiments/<lane>/results (on --ref);
- the next read date: the earliest date on or after today among the PREREG's "on or after <date>" / "Read date:
  <date>" lines and the look schedule (start + look-1 and final n) in docs/reviews/pending_power_20261222/params.csv;
- the workflow(s) that write it: a workflow whose commit step stages the lane's folder (a literal
  experiments/<lane> path, a path built from a variable such as experiments/$l/journal, or a bare `git add -A`) and
  that names the lane; with each writer's last 10 runs (gh api repos/SaikiK12/T/actions/workflows/<file>/runs).

Flags: DONE (every round decided: status DONE/ABANDONED, or a verdict other than PENDING and not RUNNING); otherwise
ORPHAN (no writer found, for a lane with a journal, a bot commit or a _fwd name), FAILING (a writer's last 3 completed
runs all failed), STALE (the last journal/results commit is older than 2x the cadence) and SILENT with it when no
writer has a successful run within 2x the cadence, OK, WAITING (a writer and no write yet) or IDLE (an open one-shot
lane no bot is expected to write). --check exits 1 on FAILING or STALE+SILENT; a STALE lane whose writer runs green
has nothing to write (no ticket, a closed window) and is listed, not alarmed.

    python scripts/lane_health.py --fetch --runs R.json     # gh api: last 10 runs of each writer -> R.json
    python scripts/lane_health.py --runs R.json --md T.md --csv T.csv      # the view from that snapshot
    python scripts/lane_health.py --fetch --check            # exit 1 if an open lane is STALE or FAILING
    python scripts/lane_health.py --fetch --check --alarms research/discovery/radar/alarms.json   # + lane_health key
    python scripts/lane_health.py --runs R.json --causes C.json   # failed step and log lines per STALE/FAILING lane

Read-only on the repository except the files named by --md/--csv/--runs/--causes/--alarms. Network: gh api only
(GitHub REST, at most 2 requests a second); without --fetch it reads the --runs snapshot.
"""
import argparse
import csv
import functools
import json
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "SaikiK12/T"
WORKFLOWS = ROOT / ".github" / "workflows"
ROUNDS = ROOT / "registry" / "rounds.csv"
PARAMS = ROOT / "docs" / "reviews" / "pending_power_20261222" / "params.csv"
FAILED = {"failure", "timed_out", "startup_failure"}
LETTER = {"success": "S", "failure": "F", "timed_out": "T", "startup_failure": "F", "cancelled": "C",
          "skipped": "K", "neutral": "N", "action_required": "A", None: "R"}
DECIDED_STATUS = {"DONE", "ABANDONED"}
OPEN_VERDICTS = {"", "PENDING"}
FWD_NAME = re.compile(r"_fwd\d*$")
CRON = re.compile(r"""^\s*-\s*cron:\s*['"]([^'"]+)['"]""", re.M)
GIT_ADD = re.compile(r"git add\b([^\n;&|]*)")
READ_LINE = re.compile(r"(?:on or after|read date:?|reads? on|decides? on)\W{0,6}(20\d\d-\d\d-\d\d)", re.I)
CADENCE_WORDS = [(re.compile(r"\b(hourly|every hour|each hour)\b", re.I), 1.0),
                 (re.compile(r"\b(daily|every day|each day|once a day)\b", re.I), 24.0),
                 (re.compile(r"\b(weekly|every week|each week)\b", re.I), 168.0)]
TS = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ?")


# ---------------------------------------------------------------- cron
def _field(spec, lo, hi):
    out = set()
    for part in spec.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = (int(x) for x in part.split("-"))
        else:
            a = b = int(part)
            if step > 1:
                b = hi
        out.update(range(a, b + 1, step))
    return out


def cron_times(expr, start, end):
    """UTC firing times of a 5-field cron expression in [start, end). As in cron, a set day-of-month and a set
    day-of-week match either (OR); 0 and 7 are Sunday."""
    mi, ho, dom, mon, dow = expr.split()
    minutes, hours = sorted(_field(mi, 0, 59)), sorted(_field(ho, 0, 23))
    days, months = _field(dom, 1, 31), _field(mon, 1, 12)
    weekdays = {d % 7 for d in _field(dow, 0, 7)}
    out = []
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    while day < end:
        wd = (day.weekday() + 1) % 7
        if day.month in months:
            if dom == "*" and dow == "*":
                ok = True
            elif dom == "*":
                ok = wd in weekdays
            elif dow == "*":
                ok = day.day in days
            else:
                ok = day.day in days or wd in weekdays
            if ok:
                for h in hours:
                    for m in minutes:
                        t = day + timedelta(hours=h, minutes=m)
                        if start <= t < end:
                            out.append(t)
        day += timedelta(days=1)
    return out


@functools.lru_cache(maxsize=None)
def _cron_cadence(exprs, now, window_days):
    ts = sorted({t for e in exprs for t in cron_times(e, now - timedelta(days=window_days), now)})
    if len(ts) < 2:
        return None
    return max(1.0, max((b - a).total_seconds() for a, b in zip(ts, ts[1:])) / 3600)


def cron_cadence_h(exprs, now, window_days=400):
    """Longest gap in hours between consecutive firings of the union of the crons in the window_days before now,
    floored at 1 h (a journal moves at most once an hour); None with fewer than two firings. The window covers a
    year so that a workflow firing only in yearly read windows gets its long gap, not a fallback."""
    return _cron_cadence(tuple(sorted(set(exprs))), now.replace(second=0, microsecond=0), window_days)


def prereg_cadence_h(text):
    """(hours, phrase) for the first cadence word in a PREREG (hourly, daily, weekly), else (None, '')."""
    hits = [(m.start(), h, m.group(1)) for rx, h in CADENCE_WORDS for m in [rx.search(text)] if m]
    if not hits:
        return None, ""
    _, h, word = min(hits)
    return h, word


# ---------------------------------------------------------------- writers
def lane_rx(lane):
    return re.compile(rf"(?<![\w-]){re.escape(lane)}(?![\w-])")


def find_writers(workflows, lanes):
    """{lane: sorted workflow files}. workflows: {file: text}. A workflow writes a lane when its commit step stages
    the lane's folder (literal experiments/<lane>, a variable path, or a bare git add -A) and its text names the
    lane."""
    out = {lane: [] for lane in lanes}
    for name, text in sorted(workflows.items()):
        adds = [a.strip() for a in GIT_ADD.findall(text)]
        if not adds:
            continue
        literal = set(re.findall(r"experiments/([\w-]+)", " ".join(adds)))
        loose = any("$" in a or re.fullmatch(r"(-A|--all|\.|-A \.)?", a) for a in adds)
        for lane in lanes:
            if lane in literal or (loose and lane_rx(lane).search(text)):
                out[lane].append(name)
    return out


def workflow_crons(text):
    return CRON.findall(text)


# ---------------------------------------------------------------- registry, reads, git
def lane_rounds(rows, lane):
    return [r for r in rows if r.get("lane") == lane or Path(r.get("path") or "x").name == lane]


def is_done(rounds):
    """Decided: every round is DONE/ABANDONED, or its last row (the registry is append-only, so a later row is the
    current state) has a verdict other than PENDING and no RUNNING status."""
    if not rounds:
        return False
    last = {}
    for r in rounds:
        last[r["id"]] = r
    return all(r["status"] in DECIDED_STATUS or (r["verdict"] not in OPEN_VERDICTS and r["status"] != "RUNNING")
               for r in last.values())


def read_dates(prereg_text, params_rows, today):
    """Sorted [(date, source)] of the lane's reads on or after today: the PREREG's own dated read lines when it has
    any (they are the rule), else the look schedule start + n / per_day of pending_power's params.csv (the earliest
    date the counted units allow)."""
    out = set()
    for i, line in enumerate(prereg_text.splitlines(), 1):
        for m in READ_LINE.finditer(line.replace("*", "")):
            d = date.fromisoformat(m.group(1))
            if d >= today:
                out.add((d, f"PREREG.md:{i}"))
    if out:
        return sorted(out)
    for p in params_rows:
        if p.get("read_date_fixed"):
            d = date.fromisoformat(p["read_date_fixed"])
            if d >= today:
                out.add((d, "params.csv fixed"))
        try:
            start, per_day = date.fromisoformat(p["start"]), float(p["per_day"])
        except (KeyError, ValueError):
            continue
        for key in ("look1_n", "read_n"):
            try:
                n = float(p[key])
            except (KeyError, ValueError):
                continue
            d = start + timedelta(days=int(-(-n // per_day)))
            if d >= today:
                out.add((d, f"params.csv {p['rid']}/{p['book']} {key}={int(n)}"))
    return sorted(out)


def last_writes(lane, ref, n=21):
    """[(datetime, author, subject)] of the last n commits on ref touching the lane's journal or results, newest
    first."""
    r = subprocess.run(["git", "log", f"-{n}", "--format=%cI%x09%an%x09%s", ref, "--",
                        f"experiments/{lane}/journal", f"experiments/{lane}/results"],
                       cwd=ROOT, capture_output=True, text=True, check=True)
    out = []
    for line in r.stdout.strip().splitlines():
        t, author, subject = line.split("\t", 2)
        out.append((datetime.fromisoformat(t).astimezone(timezone.utc), author, subject))
    return out


def git_cadence_h(writes, min_writes=5):
    """Median gap in hours between the lane's consecutive bot writes (newest first), None with fewer than
    min_writes bot writes."""
    ts = [w[0] for w in writes if w[1].endswith("[bot]")]
    if len(ts) < min_writes:
        return None
    gaps = sorted((a - b).total_seconds() / 3600 for a, b in zip(ts, ts[1:]))
    k = len(gaps)
    return gaps[k // 2] if k % 2 else (gaps[k // 2 - 1] + gaps[k // 2]) / 2


# ---------------------------------------------------------------- GitHub
def gh(path, raw=False):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=120)
    time.sleep(0.5)
    if r.returncode:
        raise RuntimeError(f"gh api {path}: {r.stderr.strip()[:300]}")
    return r.stdout if raw else json.loads(r.stdout)


def fetch_runs(files, n=10):
    out = {}
    for f in sorted(files):
        d = gh(f"repos/{REPO}/actions/workflows/{f}/runs?per_page={n}&exclude_pull_requests=true")
        out[f] = [{k: r.get(k) for k in ("id", "event", "status", "conclusion", "created_at", "head_branch")}
                  for r in d.get("workflow_runs", [])]
    return out


def is_failing(runs, k=3):
    done = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") != "cancelled"]
    return len(done) >= k and all(r.get("conclusion") in FAILED for r in done[:k])


def writer_alive(wruns, now, within_h):
    """True when a writer has a successful run created within within_h hours of now (the bot runs; a stale lane
    then has nothing to write, as an event lane between events)."""
    for runs in wruns.values():
        for r in runs:
            if r.get("conclusion") == "success" and r.get("created_at"):
                t = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
                if (now - t).total_seconds() / 3600 <= within_h:
                    return True
    return False


def letters(runs):
    return "".join(LETTER.get(r.get("conclusion"), "?") for r in runs)


def cause_lines(log, keys=(), before=3):
    """The evidence in a job log, timestamps stripped: the first '##[error]' line with up to `before` non-empty
    lines before it; without an error line, the lines that name one of keys (a lane, its round ids), at most 6."""
    lines = [TS.sub("", x).rstrip() for x in log.splitlines()]
    for i, x in enumerate(lines):
        if "##[error]" in x:
            prev = [y for y in lines[max(0, i - 12):i] if y.strip() and not y.startswith("##[")][-before:]
            return prev + [x]
    for i, x in enumerate(lines):          # a ::group:: named after the lane or one of its rounds
        if x.startswith("##[group]") and x[len("##[group]"):].strip() in keys:
            block = []
            for y in lines[i + 1:]:
                if y.startswith("##[endgroup]"):
                    break
                if y.strip():
                    block.append(y)
            return block[:4] + (["..."] + block[-4:] if len(block) > 8 else block[4:])
    hits = [x for x in lines if keys and any(lane_rx(k).search(x) for k in keys)]
    return hits[:6]


def run_cause(run, keys):
    """{run, step, lines}: for a failed run its failed job's failed step and error lines; for another its log lines
    naming keys."""
    jobs = gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs").get("jobs", [])
    if not jobs:
        return {"run": run["id"], "step": "", "lines": ["no job (the run never started a job)"]}
    job = next((j for j in jobs if j.get("conclusion") in FAILED), jobs[0])
    step = next((s["name"] for s in job.get("steps", []) if s.get("conclusion") in FAILED), "")
    log = gh(f"repos/{REPO}/actions/jobs/{job['id']}/logs", raw=True)
    return {"run": run["id"], "job": job["id"], "conclusion": run.get("conclusion"), "step": step,
            "lines": cause_lines(log, keys)}


# ---------------------------------------------------------------- the view
def expected_cadence(crons, prereg, writes, now):
    """(hours, source): the writers' cron cadence, else the PREREG's cadence word; raised to the lane's own median
    gap between bot writes when that is longer (one workflow writes hourly and daily lanes)."""
    cad, src = cron_cadence_h(crons, now), "cron"
    if cad is None:
        cad, word = prereg_cadence_h(prereg)
        src = f"PREREG '{word}'" if cad else ""
    g = git_cadence_h(writes)
    if g and (cad is None or g > cad):
        cad, src = g, "median write gap"
    return cad, src


def lane_row(lane, rounds, prereg, writers, wf_text, runs, params_rows, writes, now, has_journal=None):
    today = now.date()
    crons = [c for w in writers for c in workflow_crons(wf_text.get(w, ""))]
    cad, cad_src = expected_cadence(crons, prereg, writes, now)
    reads = read_dates(prereg, params_rows, today)
    lw = writes[0] if writes else None
    age_h = (now - lw[0]).total_seconds() / 3600 if lw else None
    wruns = {w: runs.get(w, []) for w in writers}
    if has_journal is None:
        has_journal = (ROOT / "experiments" / lane / "journal").is_dir()
    by_bot = any(w[1].endswith("[bot]") for w in writes)
    needs_bot = has_journal or by_bot or bool(FWD_NAME.search(lane))
    flags = []
    if is_done(rounds):
        flags = ["DONE"]
    elif not writers:
        flags = ["ORPHAN"] if needs_bot else ["IDLE"]
    else:
        if any(is_failing(r) for r in wruns.values()):
            flags.append("FAILING")
        if lw and cad and age_h > 2 * cad:
            flags.append("STALE")
            if not writer_alive(wruns, now, 2 * cad):
                flags.append("SILENT")
        if not flags:
            flags = ["OK"] if lw else ["WAITING"]
    return {
        "lane": lane, "rounds": "/".join(r["id"] for r in rounds),
        "status": "/".join(sorted({r["status"] for r in rounds})),
        "verdict": "/".join(sorted({r["verdict"] or "-" for r in rounds})),
        "flags": " ".join(flags),
        "cadence_h": f"{round(cad, 1):g}" if cad else "", "cadence_src": cad_src,
        "last_write_utc": lw[0].strftime("%Y-%m-%dT%H:%MZ") if lw else "",
        "age_h": f"{age_h:.1f}" if age_h is not None else "",
        "last_writer": lw[1] if lw else "",
        "next_read": reads[0][0].isoformat() if reads else "", "next_read_src": reads[0][1] if reads else "",
        "writers": " ".join(writers),
        "last10": " ".join(f"{w}:{letters(r)}" for w, r in wruns.items()),
    }


def repo_writers():
    """(workflow texts, lanes with a frozen PREREG, {lane: writers})."""
    wf_text = {p.name: p.read_text(encoding="utf-8") for p in sorted(WORKFLOWS.glob("*.yml"))}
    lanes = sorted(p.parent.name for p in (ROOT / "experiments").glob("*/PREREG.sha256"))
    return wf_text, lanes, find_writers(wf_text, lanes)


def build(now, ref, runs):
    rows = list(csv.DictReader(ROUNDS.open(encoding="utf-8")))
    params = list(csv.DictReader(PARAMS.open(encoding="utf-8"))) if PARAMS.exists() else []
    wf_text, lanes, writers = repo_writers()
    table = []
    for lane in lanes:
        prereg_p = ROOT / "experiments" / lane / "PREREG.md"
        prereg = prereg_p.read_text(encoding="utf-8", errors="replace") if prereg_p.exists() else ""
        table.append(lane_row(lane, lane_rounds(rows, lane), prereg, writers[lane], wf_text, runs,
                              [p for p in params if p.get("lane") == lane], last_writes(lane, ref), now))
    return table, writers


COLS = ["lane", "rounds", "status", "verdict", "flags", "cadence_h", "cadence_src", "last_write_utc", "age_h",
        "last_writer", "next_read", "next_read_src", "writers", "last10"]


def markdown(table, now, only_open=True):
    head = ["lane", "rounds", "status", "flags", "cadence h", "last journal/results commit", "age h", "next read",
            "writer: last 10 runs (newest first)"]
    out = [f"Generated by scripts/lane_health.py at {now.strftime('%Y-%m-%dT%H:%MZ')}. Runs: S success, F failure, "
           "T timed out, C cancelled, K skipped, R running or queued.", "",
           "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in table:
        if only_open and r["flags"] in ("DONE", "IDLE"):
            continue
        out.append("| " + " | ".join([f"`{r['lane']}`", r["rounds"], r["status"], r["flags"], r["cadence_h"],
                                       r["last_write_utc"], r["age_h"], r["next_read"],
                                       r["last10"].replace(".yml:", ".yml: ") or "-"]) + " |")
    return "\n".join(out) + "\n"


def flagged(table):
    """Lanes flagged STALE or FAILING (the review explains each)."""
    return [r for r in table if {"STALE", "FAILING"} & set(r["flags"].split())]


def at_risk(table):
    """What --check alarms on: FAILING, or STALE with a SILENT writer (no successful run within 2x the cadence).
    A stale lane whose bot runs green has nothing to write (no ticket, no status change, a closed window)."""
    return [r for r in table if "FAILING" in r["flags"].split() or {"STALE", "SILENT"} <= set(r["flags"].split())]


def merge_alarms(path, table, now):
    """Add or replace the 'lane_health' key of the radar's alarms.json (schema radar-alarms/1 only)."""
    p = Path(path)
    if not p.exists():
        print(f"{p}: missing, lane_health not written")
        return
    al = json.loads(p.read_text(encoding="utf-8"))
    if al.get("schema") != "radar-alarms/1":
        print(f"{p}: schema {al.get('schema')!r}, lane_health not written")
        return
    risky = at_risk(table)
    al["lane_health"] = {
        "source": "scripts/lane_health.py --check", "generated_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "level": "ALARM" if risky else "OK",
        "lanes": [{k: r[k] for k in ("lane", "rounds", "flags", "age_h", "cadence_h", "next_read", "writers")}
                  for r in risky],
        "stale_writer_green": [r["lane"] for r in flagged(table) if r not in risky],
        "orphans": [r["lane"] for r in table if r["flags"] == "ORPHAN"],
    }
    p.write_text(json.dumps(al, indent=1) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fetch", action="store_true", help="fetch each writer's last 10 runs with gh api")
    ap.add_argument("--runs", help="runs snapshot JSON: read it, or write it with --fetch")
    ap.add_argument("--ref", default="HEAD", help="git ref for the last journal/results commit (default HEAD)")
    ap.add_argument("--now", help="ISO UTC time to evaluate at (default: now)")
    ap.add_argument("--md", help="write the open lanes' table here (Markdown)")
    ap.add_argument("--csv", help="write every lane's row here")
    ap.add_argument("--causes", help="fetch the failed step and log lines of each STALE/FAILING lane's last run")
    ap.add_argument("--alarms", help="with --check: add the lane_health key to this radar alarms.json")
    ap.add_argument("--check", action="store_true", help="exit 1 if an open lane is STALE or FAILING")
    a = ap.parse_args(argv)
    now = (datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else datetime.now(timezone.utc))
    now = now.astimezone(timezone.utc)
    runs = {}
    if a.fetch:
        runs = fetch_runs({w for ws in repo_writers()[2].values() for w in ws})
        if a.runs:
            Path(a.runs).write_text(json.dumps({"fetched_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "repo": REPO,
                                                "runs": runs}, indent=1) + "\n", encoding="utf-8")
    elif a.runs and Path(a.runs).exists():
        runs = json.loads(Path(a.runs).read_text(encoding="utf-8"))["runs"]
    table, writers = build(now, a.ref, runs)
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLS, lineterminator="\n")
            w.writeheader()
            w.writerows(table)
    if a.md:
        Path(a.md).write_text(markdown(table, now), encoding="utf-8")
    if a.causes:
        causes = {}
        for r in flagged(table):
            keys = [r["lane"]] + r["rounds"].split("/")
            for wf in r["writers"].split():
                wr = runs.get(wf, [])
                pick = next((x for x in wr if x.get("conclusion") in FAILED), None) if "FAILING" in r["flags"] \
                    else next((x for x in wr if x.get("status") == "completed"), None)
                if pick:
                    causes.setdefault(r["lane"], {})[wf] = run_cause(pick, keys)
        Path(a.causes).write_text(json.dumps(causes, indent=1) + "\n", encoding="utf-8")
    flags = {}
    for r in table:
        for fl in r["flags"].split():
            flags[fl] = flags.get(fl, 0) + 1
    print(f"{len(table)} lanes with a frozen PREREG at {now.strftime('%Y-%m-%dT%H:%MZ')}: "
          + ", ".join(f"{k} {v}" for k, v in sorted(flags.items())))
    risky = at_risk(table)
    for r in flagged(table):
        print(f"  {'ALARM' if r in risky else 'note':<6}{r['flags']:<15} {r['lane']:<22} {r['rounds']:<12} age "
              f"{r['age_h']} h (cadence {r['cadence_h']} h), next read {r['next_read'] or '-'}, writer {r['writers']}")
    if a.check and a.alarms:
        merge_alarms(a.alarms, table, now)
    return 1 if a.check and risky else 0


if __name__ == "__main__":
    sys.exit(main())
