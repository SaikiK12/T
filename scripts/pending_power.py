"""Which pending experiments can ever decide anything, and when: power at the read date for every open round.

Read-only. It covers every registry row whose verdict is PENDING or whose status is RUNNING, plus lanes that a bot
still reads after a NULL. It writes docs/reviews/pending_power_20261222/table.csv and prints a summary.

Inputs, all cited per row in the table:
- registry/rounds.csv (status, verdict);
- docs/reviews/pending_power_20261222/params.csv: per lane and book, the read rule (n at the read, t threshold, looks)
  from its PREREG, and the effect and sd from pre-freeze evidence only (its FINDINGS, in-sample results or the PREREG's
  own power section), with file:line sources. Hand-extracted; see the review for what was not checked;
- process health from the bots' branch (default origin/claude/yo-9a1k5w): the last commit that touched the lane's
  journal or results, and counts of journal rows by date. Only date, book, kind and status columns are read. No
  return column of a forward journal is read;
- docs/reviews/pending_power_20261222/workflow_runs.csv: the last 100 runs of each bot workflow from the GitHub REST
  API (`--fetch-runs` refreshes it), for cost (runner minutes a day) and the last run.

Power model: lab.power (day-clustered mean, design effect, normal approximation). Classes:
- KEEP: power >= 80% at the planning effect by the read date;
- EXTEND: 80% power comes later, by the horizon (default 2028-06-30, the deadline the event lanes use), with the date;
- MONITOR-ONLY: cannot reach 80% by the horizon, or has no positive pre-freeze effect to plan on;
- KILL-CANDIDATE: MONITOR-ONLY and ticked by an hourly bot (cadence <= 2 h) or one that costs >= 30 runner-min a day;
- ACCELERATE: not KEEP, but the same frozen rule on more coins or venues (a new lane) would need at most 4x the units;
- DECIDED: the read already happened (the registry row was not updated).
The planning effect is half the in-sample effect, or the PREREG's own lower expectation when it states one.
A bot is dead when its journal had no commit for more than 3 cadences.

    python scripts/pending_power.py                 # writes the table, prints the summary
    python scripts/pending_power.py --fetch-runs    # refresh workflow_runs.csv first (gh api, 32 requests)
"""
import argparse
import csv
import io
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lab import power  # noqa: E402
import lane_census  # noqa: E402

OUT = ROOT / "docs" / "reviews" / "pending_power_20261222"
BOTREF = "origin/claude/yo-9a1k5w"
HORIZON = date(2028, 6, 30)
SAFE_COLUMNS = {"day", "book", "kind", "late", "status", "friday", "day_ms", "settled_at", "action"}
COLUMNS = ["rid", "book", "lane", "status", "kind", "unit", "start", "read_n", "read_date", "read_crit", "look1_n",
           "look1_crit", "effect", "sd", "deff", "plan_effect", "mde_read", "mde_rel", "exp_t_full", "exp_t_half",
           "power_full", "power_half", "power_plan", "n80_full", "date80_full", "n80_plan", "date80_plan",
           "breadth_needed", "obs_units", "obs_rate", "proj_read_date", "last_unit", "bot", "bot_min_day",
           "last_tick", "cadence_h", "gap_h", "dead", "class", "class_date", "reason", "src_rule", "src_effect",
           "note"]


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout


def parse_day(text):
    text = (text or "").strip()
    if not text:
        return None
    if text.isdigit() and len(text) >= 12:           # epoch ms
        return datetime.fromtimestamp(int(text) / 1000, tz=timezone.utc).date()
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def count_units(lane, spec, ref=BOTREF):
    """Distinct dates in a journal file that pass the filters. `spec` = 'file|datecol|col=v;col!=v'. Only columns in
    SAFE_COLUMNS may be named, so no return column is ever read."""
    if not spec:
        return None
    path, col, filt = (spec.split("|") + ["", ""])[:3]
    rel = path if "/" in path else f"journal/{path}"
    rel = f"experiments/{rel}" if rel.count("/") >= 2 and not rel.startswith("journal/") else f"experiments/{lane}/{rel}"
    filters = [f for f in filt.split(";") if f]
    names = {col} | {re.split("!=|=", f)[0] for f in filters}
    if not names <= SAFE_COLUMNS:
        raise ValueError(f"{lane}: unsafe column in {spec}")
    text = git("show", f"{ref}:{rel}")
    if not text:
        return None
    days = set()
    for row in csv.DictReader(io.StringIO(text)):
        row = {k: row.get(k) for k in names}         # drop every other column at once
        ok = True
        for f in filters:
            if "!=" in f:
                k, v = f.split("!=")
                ok &= (row.get(k) or "") != v
            else:
                k, v = f.split("=")
                ok &= (row.get(k) or "") == v
        d = parse_day(row.get(col))
        if ok and d:
            days.add(d)
    if not days:
        return {"n": 0, "first": None, "last": None, "max_gap": None}
    s = sorted(days)
    gap = max([(b - a).days for a, b in zip(s, s[1:])], default=0)
    return {"n": len(s), "first": s[0], "last": s[-1], "max_gap": gap}


def last_tick(lane, ref=BOTREF):
    out = git("log", "-1", "--format=%cI", ref, "--", f"experiments/{lane}/journal", f"experiments/{lane}/results")
    return datetime.fromisoformat(out.strip()) if out.strip() else None


def fetch_runs(path):
    """Last 100 runs of each claude-*/quant-* workflow, from the GitHub REST API (gh api)."""
    repo = "SaikiK12/T"
    wf = subprocess.run(["gh", "api", f"repos/{repo}/actions/workflows?per_page=100", "--jq",
                         '.workflows[] | [.id, .path] | @tsv'], capture_output=True, text=True, timeout=120).stdout
    rows = []
    for line in wf.splitlines():
        wid, p = line.split("\t")
        name = Path(p).name
        if not (name.startswith("claude-") or name.startswith("quant-")):
            continue
        out = subprocess.run(["gh", "api", f"repos/{repo}/actions/workflows/{wid}/runs?per_page=100", "--jq",
                              '.workflow_runs[] | [.created_at, .updated_at, .run_started_at, (.conclusion // "none"),'
                              ' .event] | @tsv'], capture_output=True, text=True, timeout=120).stdout
        rows += [[name] + r.split("\t") for r in out.splitlines()]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workflow", "created_at", "updated_at", "run_started_at", "conclusion", "event"])
        w.writerows(rows)


def bot_costs(path):
    """Per workflow: runs a day, median minutes, runner minutes a day, last run, success share."""
    by = defaultdict(list)
    if not path.exists():
        return {}
    for r in csv.DictReader(open(path, newline="")):
        by[r["workflow"]].append(r)
    out = {}
    P = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    for w, rs in by.items():
        st = [P(r["run_started_at"]) for r in rs]
        du = sorted((P(r["updated_at"]) - P(r["run_started_at"])).total_seconds() / 60 for r in rs)
        span = max((max(st) - min(st)).total_seconds() / 86400, 1 / 24)
        rpd = len(rs) / span if len(rs) > 1 else 0.0
        out[w] = {"runs_day": rpd, "median_min": du[len(du) // 2], "min_day": rpd * sum(du) / len(du),
                  "last": max(st), "ok": sum(r["conclusion"] == "success" for r in rs) / len(rs)}
    return out


def f(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return ""
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def to_date(start, n, per_day):
    if n is None or per_day in (None, 0) or math.isinf(n):
        return None
    return start + timedelta(days=math.ceil(n / per_day))


def analyse(p, status, costs, now, table):
    """One output row for one params row."""
    r = {k: "" for k in COLUMNS}
    r.update({k: p.get(k, "") for k in ("rid", "book", "lane", "kind", "unit", "start", "read_n", "read_crit",
                                        "look1_n", "look1_crit", "effect", "sd", "deff", "plan_effect", "bot",
                                        "cadence_h", "src_rule", "src_effect", "note")})
    r["status"] = status
    kind = p["kind"]
    start = date.fromisoformat(p["start"]) if p.get("start") else None
    per_day = num(p.get("per_day"))
    n_read = num(p.get("read_n"))
    crit = num(p.get("read_crit"))
    eff, sd = num(p.get("effect")), num(p.get("sd"))
    deff = num(p.get("deff")) or 1.0
    plan = num(p.get("plan_effect"))
    fixed = date.fromisoformat(p["read_date_fixed"]) if p.get("read_date_fixed") else None
    read_date = fixed or (to_date(start, n_read, per_day) if start and n_read else None)
    if fixed and start and per_day and not n_read:
        n_read = per_day * (fixed - start).days
    r["read_date"] = read_date.isoformat() if read_date else ""

    # process health (journal dates only)
    cnt = count_units(p["lane"], p.get("count", ""))
    tick = last_tick(p["lane"])
    cad = num(p.get("cadence_h"))
    if cnt:
        r["obs_units"] = cnt["n"]
        r["last_unit"] = cnt["last"].isoformat() if cnt["last"] else ""
        if start and cnt["n"]:
            elapsed = max((now.date() - start).days, 1)
            r["obs_rate"] = f(cnt["n"] / elapsed, 3)
            design = per_day or 0
            rate = cnt["n"] / elapsed
            if n_read and not fixed and rate > 0 and design and rate < 0.9 * design:
                r["proj_read_date"] = (start + timedelta(days=math.ceil(n_read / rate))).isoformat()
    if tick:
        r["last_tick"] = tick.strftime("%Y-%m-%dT%H:%MZ")
        gap = (now - tick).total_seconds() / 3600
        r["gap_h"] = f(gap, 1)
        if cad and cad > 0:
            r["dead"] = "DEAD" if gap > 3 * cad else ""
    bots = [b.strip() for b in re.split(r"\+|;", p.get("bot", "")) if b.strip().endswith(".yml")]
    mins = sum(costs[b]["min_day"] for b in bots if b in costs)
    r["bot_min_day"] = f(mins, 0) if bots else ""

    reason = []
    cls, cls_date = "", ""
    if kind == "decided":
        cls, cls_date = "DECIDED", r["read_date"]
        reason.append("read already made; registry row still PENDING")
    elif kind in ("diagnostic", "conditional", "measurement", "stopped_read"):
        cls = "MONITOR-ONLY"
        reason.append({"diagnostic": "diagnostic; no decision of its own",
                       "conditional": "decides only if its parent passes; no own test",
                       "measurement": "cost or mechanics measurement; no mean test to power",
                       "stopped_read": "lane stopped at gate 0; the bot still reads it"}[kind])
        if kind == "stopped_read":
            cls = "KILL-CANDIDATE"
    elif kind == "fastread":
        po = num(p.get("power_override"))
        r["power_full"] = f(po)
        cls, cls_date = "KEEP", r["read_date"]
        reason.append(f"early-pass read on an existing journal; PREREG power {po:.2f}; no extra bot cost")
    elif kind == "mde_only" or eff is None:
        if sd and n_read and crit:
            m = power.mde(sd, n_read, deff, crit=crit)
            r["mde_read"] = f(m, 3)
        cls = "MONITOR-ONLY"
        reason.append("no positive pre-freeze effect to plan on" if eff is None else "power not computable")
        po = num(p.get("power_override"))
        if po is not None:
            r["power_full"] = f(po)
            reason = [f"PREREG's own power {po:.2f} at the in-sample effect (< 0.80)"]
            if p.get("breadth"):
                cls = "ACCELERATE"
                reason.append(f"breadth: {p['breadth']}")
    elif kind == "anytime":
        theta = eff / sd
        med_f, sh_f = power.table_lookup(table, theta, int(n_read))
        planv = min(eff / 2, plan) if plan is not None else eff / 2
        med_p, sh_p = power.table_lookup(table, planv / sd, int(n_read))
        _, sh_h = power.table_lookup(table, theta / 2, int(n_read))
        r["power_full"], r["power_half"], r["power_plan"] = f(sh_f), f(sh_h), f(sh_p)
        r["exp_t_full"] = f(power.expected_t(eff, sd, n_read))
        r["exp_t_half"] = f(power.expected_t(eff / 2, sd, n_read))
        r["mde_read"] = f(power.mde(sd, n_read, crit=float(power.anytime_boundary([n_read])[0])), 3)
        d80 = next((d for d in range(30, 731) if power.table_lookup(table, planv / sd, d)[1] >= 0.8), None)
        r["n80_plan"] = d80 or ""
        r["date80_plan"] = (start + timedelta(days=d80)).isoformat() if d80 else ""
        r["n80_full"] = med_f or ""
        if sh_p >= 0.8:
            cls, cls_date = "KEEP", r["read_date"]
        else:
            cls = "EXTEND" if d80 else "MONITOR-ONLY"
            cls_date = r["date80_plan"]
            reason.append("the frozen monitor stops at day 180; a longer window needs a new id")
        reason.append(f"lab.anytime crossing share by day {int(n_read)}: {sh_f:.2f} at the effect, "
                      f"{sh_p:.2f} at the plan; median crossing day {med_f} at the effect")
    else:
        planv = min(eff / 2, plan) if plan is not None else eff / 2
        r["mde_read"] = f(power.mde(sd, n_read, deff, crit=crit), 3)
        r["mde_rel"] = f(power.mde(sd, n_read, deff, crit=crit) / eff, 2) if eff > 0 else ""
        r["exp_t_full"] = f(power.expected_t(eff, sd, n_read, deff))
        r["exp_t_half"] = f(power.expected_t(eff / 2, sd, n_read, deff))
        pf = power.power(eff, sd, n_read, deff, crit=crit)
        ph = power.power(eff / 2, sd, n_read, deff, crit=crit)
        pp = power.power(planv, sd, n_read, deff, crit=crit)
        if p.get("look1_n") and p.get("look1_crit"):      # an earlier efficacy look adds to the chance of a PASS
            n1, c1 = num(p["look1_n"]), num(p["look1_crit"])
            pf = max(pf, power.power(eff, sd, n1, deff, crit=c1))
            ph = max(ph, power.power(eff / 2, sd, n1, deff, crit=c1))
            pp = max(pp, power.power(planv, sd, n1, deff, crit=c1))
        r["power_full"], r["power_half"], r["power_plan"] = f(pf), f(ph), f(pp)
        n80f = power.sample_size(eff, sd, deff, crit=crit) if eff > 0 else math.inf
        n80p = power.sample_size(planv, sd, deff, crit=crit) if planv > 0 else math.inf
        r["n80_full"] = "" if math.isinf(n80f) else n80f
        r["n80_plan"] = "" if math.isinf(n80p) else n80p
        d80f, d80p = to_date(start, n80f, per_day), to_date(start, n80p, per_day)
        r["date80_full"] = d80f.isoformat() if d80f else ""
        r["date80_plan"] = d80p.isoformat() if d80p else ""
        if n_read and not math.isinf(n80p):
            r["breadth_needed"] = f(n80p / n_read, 1)
        if eff <= 0:
            cls = "MONITOR-ONLY"
            reason.append("in-sample effect is not positive")
        elif pp >= 0.8:
            cls, cls_date = "KEEP", r["read_date"]
        elif d80p and d80p <= HORIZON:
            cls, cls_date = "EXTEND", d80p.isoformat()
            if fixed:
                reason.append("the frozen read date is fixed; a later read needs a new id")
        else:
            cls = "MONITOR-ONLY"
            reason.append(f"80% power at the plan effect only on {d80p.isoformat() if d80p else 'never'}")
        if cls in ("EXTEND", "MONITOR-ONLY") and p.get("breadth") and r["breadth_needed"] and \
                float(r["breadth_needed"]) <= 4:
            cls = "ACCELERATE"
            reason.append(f"breadth: {p['breadth']}; {r['breadth_needed']}x the units would decide by the read")
    if cls == "MONITOR-ONLY" and kind not in ("stopped_read",):
        hourly = cad is not None and 0 < cad <= 2
        if hourly or mins >= 30:
            cls = "KILL-CANDIDATE"
            reason.append(f"bot cadence {p.get('cadence_h')} h, {mins:.0f} runner-min a day (shared)")
    if r["dead"]:
        reason.append(f"no journal commit for {r['gap_h']} h (> 3 cadences of {p.get('cadence_h')} h)")
    r["class"], r["class_date"], r["reason"] = cls, cls_date, "; ".join(reason)
    return r


def findings_line(lane):
    p = ROOT / "experiments" / lane / "FINDINGS.md"
    if not p.exists():
        return ""
    for line in p.read_text().splitlines()[:14]:
        if re.search(r"Verdict|Answer|^\*\*[A-Z]", line):
            return re.sub(r"\s+", " ", line.strip())[:160]
    return ""


def registry_only(row):
    """Open registry rows with no params row: historical lanes, mostly already run."""
    lane = row["lane"]
    folder = ROOT / "experiments" / lane
    r = {k: "" for k in COLUMNS}
    r.update({"rid": row["id"], "lane": lane, "status": row["status"], "kind": "historical"})
    fl = findings_line(lane)
    if not folder.is_dir():
        r["class"], r["reason"] = "MONITOR-ONLY", "no lane folder in this repository (old session row)"
    elif row["status"] == "ABANDONED":
        r["class"], r["reason"] = "DECIDED", "ABANDONED in the registry; verdict field left PENDING"
    elif fl:
        r["class"] = "DECIDED"
        r["reason"] = "historical lane already run; FINDINGS: " + fl
    elif "supersed" in (row.get("notes", "") + row.get("title", "")).lower() or \
            any((folder / n).exists() for n in ("NOTES.md",)) and not (folder / "results").exists():
        r["class"], r["reason"] = "MONITOR-ONLY", "no FINDINGS; superseded or never run (see NOTES.md)"
    else:
        r["class"], r["reason"] = "MONITOR-ONLY", "no FINDINGS and no params: never run, or a read is pending"
    r["src_rule"] = f"experiments/{lane}/PREREG.md" if (folder / "PREREG.md").exists() else ""
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fetch-runs", action="store_true")
    ap.add_argument("--now", default=None, help="UTC time to measure gaps against (default: now)")
    ap.add_argument("--paths", type=int, default=400)
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    runs = OUT / "workflow_runs.csv"
    if a.fetch_runs:
        fetch_runs(runs)
    costs = bot_costs(runs)
    reg = list(csv.DictReader(open(ROOT / "registry" / "rounds.csv", newline="")))
    open_rows = {r["id"]: r for r in reg if r["verdict"].startswith("PENDING") or r["status"] == "RUNNING"}
    status = {r["id"]: r["status"] for r in reg}
    params = list(csv.DictReader(open(OUT / "params.csv", newline="")))
    any_t = [num(p["effect"]) / num(p["sd"]) for p in params if p["kind"] == "anytime"]
    thetas = sorted({round(t * k, 6) for t in any_t for k in (0.25, 0.5, 1.0)})
    table = power.crossing_table(thetas, horizon=730, n_paths=a.paths, seed=20261222) if thetas else {}
    rows = [analyse(p, status.get(p["rid"], ""), costs, now, table) for p in params]
    covered = {p["rid"] for p in params}
    rows += [registry_only(r) for rid, r in open_rows.items() if rid not in covered]
    missing = sorted(set(open_rows) - {r["rid"] for r in rows})
    assert not missing, missing
    rows.sort(key=lambda r: (int(r["rid"][1:]), r["book"]))
    with open(OUT / "table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    # bot summary
    with open(OUT / "bots.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["workflow", "runs_day", "median_min", "runner_min_day", "last_run", "success_share", "lanes",
                    "lane_classes"])
        lanes = defaultdict(list)
        for r in rows:
            for b in re.split(r"\+|;", r.get("bot", "")):
                if b.strip().endswith(".yml"):
                    lanes[b.strip()].append(f"{r['rid']}{('/' + r['book']) if r['book'] else ''}:{r['class']}")
        for wname, c in sorted(costs.items(), key=lambda kv: -kv[1]["min_day"]):
            cl = Counter(x.split(":")[1] for x in lanes.get(wname, []))
            w.writerow([wname, f(c["runs_day"], 1), f(c["median_min"], 1), f(c["min_day"], 0),
                        c["last"].strftime("%Y-%m-%dT%H:%MZ"), f(c["ok"]), " ".join(sorted(set(lanes.get(wname, [])))),
                        " ".join(f"{k}:{v}" for k, v in sorted(cl.items()))])
    print(f"{len(open_rows)} open registry rows (+{len(covered - set(open_rows))} bot-read lanes); "
          f"{len(rows)} table rows -> {OUT / 'table.csv'}")
    print(Counter(r["class"] for r in rows))
    print("dead:", " ".join(sorted({r["rid"] for r in rows if r["dead"]})))


if __name__ == "__main__":
    main()
