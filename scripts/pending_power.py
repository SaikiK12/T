"""Which pending experiments can ever decide anything, and when: power at the read date for every open round.

Read-only. It covers every registry row whose verdict is PENDING or whose status is RUNNING, plus lanes that a bot
still reads after a NULL. It writes, under docs/reviews/pending_power_20261222/:
- table.csv: one row per lane and book (power, MDE, 80%-power date, process health, class);
- bots.csv: one row per claude-*/quant-* workflow (runs a day, runner minutes, last success, dead flag, lanes);
- next_looks.csv: the next looks after the two forward reads that already passed (R510, R527), conditional on them.
It prints a summary.

Inputs, all cited per row in the table:
- registry/rounds.csv (status, verdict);
- params.csv: per lane and book, the read rule (n at the read, t threshold, an earlier look's pass and futility
  thresholds) from its PREREG or FORWARD.md, and the effect and sd from pre-freeze evidence only (its FINDINGS, its
  in-sample results or the PREREG's own power section), with file:line sources;
- process health from the bots' branch (default origin/claude/yo-9a1k5w): the last commit that touched the lane's
  journal or results, and counts of journal rows by date. Only date, book, kind and status columns are read, never a
  return column (`count_units` refuses any other column);
- workflow_runs.csv: the last 100 runs of each claude-*/quant-* workflow from the GitHub REST API (`--fetch-runs`
  refreshes it), for cost (runner minutes a day), the last successful run and the cadence.

Power model: lab.power's day-clustered mean (normal approximation, design effect `deff`). A rule with several looks is
simulated as one Brownian path read at each look (`seq_power`): PASS at the first look whose t clears its pass bound,
stop at a futility bound, otherwise continue. Classes:
- KEEP: power >= 80% at the planning effect by the read date (or an early read on an existing journal, at no extra
  bot cost, whose PREREG states its power);
- EXTEND: 80% power at the planning effect comes later, by the horizon (2028-06-30, the event lanes' deadline);
- MONITOR-ONLY: cannot reach 80% by the horizon, or has no positive pre-freeze effect to plan on;
- KILL-CANDIDATE: MONITOR-ONLY and ticked by an hourly bot (cadence <= 2 h) or one costing >= 30 runner-min a day, or
  a lane already decided that a bot still reads;
- ACCELERATE: not KEEP, but the same frozen rule on more coins or venues (a new lane, new id) would decide by the read
  date with at most 4x the units;
- DECIDED: the read already happened (the registry row on this branch was not updated).
The planning effect is half the in-sample effect, or the PREREG's own lower expectation when it states a lower one.
A lane's bot is dead when its journal had no commit for more than 3 cadences; a workflow is dead when its last
successful run is older than 3 of its scheduled intervals.

    python scripts/pending_power.py                 # writes the tables, prints the summary
    python scripts/pending_power.py --fetch-runs    # refresh workflow_runs.csv first (gh api REST, ~35 requests)
"""
import argparse
import csv
import io
import json
import math
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import power  # noqa: E402

OUT = ROOT / "docs" / "reviews" / "pending_power_20261222"
BOTREF = "origin/claude/yo-9a1k5w"
REPO = "SaikiK12/T"
HORIZON = date(2028, 6, 30)
SAFE_COLUMNS = {"day", "book", "kind", "late", "status", "friday", "day_ms", "settled_at", "action"}
COLUMNS = ["rid", "book", "lane", "status", "kind", "unit", "start", "read_n", "read_date", "read_crit", "look1_n",
           "look1_crit", "look1_fut", "effect", "sd", "deff", "plan_effect", "mde_read", "mde_rel", "exp_t_full",
           "exp_t_half", "power_full", "power_half", "power_plan", "power_prereg", "n80_full", "date80_full",
           "n80_plan", "date80_plan", "breadth_needed", "obs_units", "obs_rate", "proj_read_date", "last_unit", "bot",
           "bot_min_day", "last_tick", "cadence_h", "gap_h", "dead", "class", "class_date", "reason", "src_rule",
           "src_effect", "note"]
N_DRAWS = 200_000


# ---- power of a frozen multi-look rule ----------------------------------------------------------------------------

def seq_power(theta, looks, n_draws=N_DRAWS, seed=20261222, start=None):
    """Chance of a PASS under a frozen rule with looks [(n, pass_t or None, fut_t or None), ...] in increasing n.

    The lane's t at n units is S_n / sqrt(n), where S is a Brownian path with drift `theta` per unit (theta = mean /
    long-run sd) and unit variance per unit. At each look: PASS if t >= pass_t, stop if t <= fut_t, else go on.
    `start` = (n0, s0) conditions on an observed standardized sum s0 at n0 units (every look must be after n0)."""
    rng = np.random.default_rng(seed)
    n0, s = (0, np.zeros(n_draws)) if start is None else (start[0], np.full(n_draws, float(start[1])))
    alive = np.ones(n_draws, bool)
    passed = np.zeros(n_draws, bool)
    for n, cp, cf in looks:
        dn = n - n0
        if dn < 0:
            raise ValueError("looks must be increasing and after the conditioning point")
        if dn:
            s = s + rng.standard_normal(n_draws) * math.sqrt(dn) + theta * dn
        n0 = n
        t = s / math.sqrt(n)
        if cp is not None:
            hit = alive & (t >= cp)
            passed |= hit
            alive &= ~hit
        if cf is not None:
            alive &= ~(t <= cf)
    return float(passed.mean())


def conditional_power(t1, n1, n2, crit, theta):
    """Closed form: chance that t at n2 clears `crit` given t1 at n1 (one remaining look, no futility)."""
    return power.cdf((theta * (n2 - n1) + t1 * math.sqrt(n1) - crit * math.sqrt(n2)) / math.sqrt(n2 - n1))


def looks_of(p):
    """The frozen looks of a params row: an optional earlier look (pass and/or futility bound), then the read."""
    out = []
    if p.get("look1_n"):
        cp, cf = num(p.get("look1_crit")), num(p.get("look1_fut"))
        if cp is not None or cf is not None:
            out.append((float(p["look1_n"]), cp, cf))
    out.append((float(p["read_n"]), num(p.get("read_crit")), None))
    return out


# ---- process health -------------------------------------------------------------------------------------------------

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


def journal_path(lane, spec_path):
    """'tickets.csv' -> experiments/<lane>/journal/tickets.csv; 'other_lane/journal/x.csv' -> experiments/other_lane/..."""
    if "/" in spec_path:
        return f"experiments/{spec_path}"
    return f"experiments/{lane}/journal/{spec_path}"


def check_spec(lane, spec):
    """Parse 'file|datecol|col=v;col!=v' and refuse any column outside SAFE_COLUMNS (no return column is read)."""
    path, col, filt = (spec.split("|") + ["", ""])[:3]
    filters = [f for f in filt.split(";") if f]
    names = {col} | {re.split("!=|=", f)[0] for f in filters}
    if not names <= SAFE_COLUMNS:
        raise ValueError(f"{lane}: unsafe column in {spec}: {sorted(names - SAFE_COLUMNS)}")
    return journal_path(lane, path), col, filters, names


def count_text(text, col, filters, names):
    """Distinct dates in a journal CSV text that pass the filters (only `names` columns are kept from each row)."""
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


def count_units(lane, spec, ref=BOTREF):
    if not spec:
        return None
    rel, col, filters, names = check_spec(lane, spec)
    text = git("show", f"{ref}:{rel}")
    return count_text(text, col, filters, names) if text else None


def last_tick(lane, ref=BOTREF):
    out = git("log", "-1", "--format=%cI", ref, "--", f"experiments/{lane}/journal", f"experiments/{lane}/results")
    return datetime.fromisoformat(out.strip()) if out.strip() else None


def is_dead(gap_h, cadence_h):
    """No tick for more than 3 cadences. A cadence of 0 (a fixed-date read) or unknown is never dead."""
    return bool(cadence_h and cadence_h > 0 and gap_h is not None and gap_h > 3 * cadence_h)


def _cron_field(spec, lo, hi):
    """The set of values a cron field allows: '*', '*/n', 'a-b', 'a-b/n', 'a,b,c'."""
    out = set()
    for part in spec.split(","):
        rng, _, step = part.partition("/")
        step = int(step) if step else 1
        if rng == "*":
            a, b = lo, hi
        elif "-" in rng:
            a, b = (int(x) for x in rng.split("-"))
        else:
            a = b = int(rng)
        out |= set(range(a, b + 1, step))
    return out


def cron_matcher(expr):
    """A function datetime -> bool for a 5-field cron (GitHub's UTC schedule; day-of-month and day-of-week are ORed
    when both are restricted, as in standard cron; Sunday is 0 or 7)."""
    mi, ho, dom, mon, dow = expr.split()
    M, H, D, MO = _cron_field(mi, 0, 59), _cron_field(ho, 0, 23), _cron_field(dom, 1, 31), _cron_field(mon, 1, 12)
    W = {d % 7 for d in _cron_field(dow, 0, 7)}
    dom_any, dow_any = dom == "*", dow == "*"

    def match(t):
        if t.minute not in M or t.hour not in H or t.month not in MO:
            return False
        d_ok, w_ok = t.day in D, (t.isoweekday() % 7) in W
        if dom_any or dow_any:
            return d_ok and w_ok
        return d_ok or w_ok
    return match


def cron_fires(crons, since, until, cap_days=60):
    """Number of scheduled fire times in (since, until] for a list of cron expressions (scanned minute by minute)."""
    if not crons or since is None:
        return 0
    since = max(since, until - timedelta(days=cap_days))
    ms = [cron_matcher(c) for c in crons]
    t = since.replace(second=0, microsecond=0) + timedelta(minutes=1)
    n = 0
    while t <= until:
        if any(m(t) for m in ms):
            n += 1
        t += timedelta(minutes=1)
    return n


def workflow_crons(name, ref=BOTREF):
    """Cron expressions of a workflow as it exists on the default branch (schedules only fire there)."""
    text = git("show", f"{ref}:.github/workflows/{name}")
    return re.findall(r"^\s*-?\s*cron:\s*['\"]?([^'\"#\n]+?)['\"]?\s*$", text, flags=re.M), bool(text)


def workflow_rids(name, ref=BOTREF):
    """Distinct registry ids a workflow file names (for sharing its runner minutes between lanes)."""
    return set(re.findall(r"\bR\d{3,4}\b", git("show", f"{ref}:.github/workflows/{name}")))


def gh_json(path):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=120)
    time.sleep(0.5)                                  # at most 2 requests a second
    if out.returncode:
        raise RuntimeError(f"gh api {path}: {out.stderr.strip()[:200]}")
    return json.loads(out.stdout)


def fetch_runs(path):
    """Last 100 runs of each claude-*/quant-* workflow, from the GitHub REST API (gh api; no GraphQL)."""
    wfs = gh_json(f"repos/{REPO}/actions/workflows?per_page=100")["workflows"]
    rows = []
    for w in wfs:
        name = Path(w["path"]).name
        if not (name.startswith("claude-") or name.startswith("quant-")):
            continue
        runs = gh_json(f"repos/{REPO}/actions/workflows/{w['id']}/runs?per_page=100")["workflow_runs"]
        rows += [[name, r["created_at"], r["updated_at"], r.get("run_started_at") or r["created_at"],
                  r.get("conclusion") or "none", r["event"]] for r in runs]
    with open(path, "w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["workflow", "created_at", "updated_at", "run_started_at", "conclusion", "event"])
        wr.writerows(rows)


def bot_costs(path, now=None, crons=None):
    """Per workflow: runs a day, median minutes, runner minutes a day, last run, last success, success share, and the
    scheduled fires missed since the last success (from its crons on the default branch). Dead: 3 or more missed
    fires. `crons` maps a workflow name to (cron list, exists on the default branch); None reads them with git."""
    by = defaultdict(list)
    if not path.exists():
        return {}
    for r in csv.DictReader(open(path, newline="")):
        by[r["workflow"]].append(r)
    out = {}
    P = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    for w, rs in by.items():
        st = [P(r["run_started_at"]) for r in rs]
        du = sorted(max((P(r["updated_at"]) - P(r["run_started_at"])).total_seconds(), 0) / 60 for r in rs)
        span = max((max(st) - min(st)).total_seconds() / 86400, 1 / 24)
        rpd = len(rs) / span if len(rs) > 1 else 0.0
        ok = [P(r["run_started_at"]) for r in rs if r["conclusion"] == "success"]
        last_ok = max(ok) if ok else None
        # alive: the last run that succeeded or is still in progress (a long sleeper job has no conclusion yet)
        live = [P(r["run_started_at"]) for r in rs if r["conclusion"] in ("success", "none", "")]
        last_live = max(live) if live else None
        cr, exists = (crons or {}).get(w) or (workflow_crons(w) if crons is None else ([], False))
        missed = cron_fires(cr, last_live or min(st), now) if now else 0
        gap_live = (now - last_live).total_seconds() / 3600 if (now and last_live) else None
        eff_cad = 24 / rpd if rpd else None          # GitHub drops many scheduled runs: use the observed spacing too
        out[w] = {"runs_day": rpd, "median_min": du[len(du) // 2], "min_day": rpd * sum(du) / len(du),
                  "last": max(st), "last_ok": last_ok, "ok": sum(r["conclusion"] == "success" for r in rs) / len(rs),
                  "crons": " | ".join(cr), "missed": missed, "on_default": exists,
                  "gap_ok_h": (now - last_ok).total_seconds() / 3600 if (now and last_ok) else None,
                  "dead": workflow_dead(missed, gap_live, eff_cad)}
    return out


def workflow_dead(missed, gap_live_h, eff_cadence_h):
    """Dead: at least 3 scheduled fires since the last live run, and longer than 3 observed run intervals."""
    if missed < 3:
        return False
    return gap_live_h is None or eff_cadence_h is None or gap_live_h > 3 * eff_cadence_h


def lane_share(bots, costs, n_lanes):
    """Runner minutes a day charged to one lane: each workflow's minutes split between the lanes it serves."""
    return sum(costs[b]["min_day"] / max(n_lanes.get(b, 1), 1) for b in bots if b in costs)


# ---- table ----------------------------------------------------------------------------------------------------------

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




def analyse(p, status, costs, now, table, n_lanes=None):
    """One output row for one params row. `n_lanes` maps a workflow to the number of lanes sharing its minutes."""
    r = {k: "" for k in COLUMNS}
    r.update({k: p.get(k, "") for k in ("rid", "book", "lane", "kind", "unit", "start", "read_n", "read_crit",
                                        "look1_n", "look1_crit", "look1_fut", "effect", "sd", "deff", "plan_effect",
                                        "bot", "cadence_h", "src_rule", "src_effect", "note")})
    r["status"] = status
    kind = p["kind"]
    start = date.fromisoformat(p["start"]) if p.get("start") else None
    per_day = num(p.get("per_day"))
    n_read = num(p.get("read_n"))
    crit = num(p.get("read_crit"))
    eff, sd = num(p.get("effect")), num(p.get("sd"))
    deff = num(p.get("deff")) or 1.0
    plan = num(p.get("plan_effect"))
    po = num(p.get("power_override"))
    r["power_prereg"] = f(po) if po is not None else p.get("prereg_power", "")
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
            rate = cnt["n"] / elapsed
            r["obs_rate"] = f(rate, 3)
            if n_read and not fixed and rate > 0 and per_day and rate < 0.9 * per_day:
                r["proj_read_date"] = (start + timedelta(days=math.ceil(n_read / rate))).isoformat()
    gap = None
    if tick:
        r["last_tick"] = tick.strftime("%Y-%m-%dT%H:%MZ")
        gap = (now - tick).total_seconds() / 3600
        r["gap_h"] = f(gap, 1)
    r["dead"] = "DEAD" if is_dead(gap, cad) else ""
    bots = [b.strip() for b in re.split(r"\+|;", p.get("bot", "")) if b.strip().endswith(".yml")]
    mins = lane_share(bots, costs, n_lanes or {})
    r["bot_min_day"] = f(mins, 0) if bots else ""

    reason = []
    cls, cls_date = "", ""
    if kind == "decided":
        cls, cls_date = "DECIDED", r["read_date"]
        reason.append("read already made (PASS); see next_looks.csv; registry row on this branch still PENDING")
    elif kind in ("diagnostic", "conditional", "measurement", "stopped_read"):
        cls = "MONITOR-ONLY"
        reason.append({"diagnostic": "diagnostic; no decision of its own",
                       "conditional": "decides only if its parent passes; no own test",
                       "measurement": "cost or mechanics measurement; no mean test to power",
                       "stopped_read": "lane stopped at gate 0; the bot still reads it"}[kind])
        if kind == "stopped_read":
            cls = "KILL-CANDIDATE"
    elif kind == "fastread":
        r["power_full"] = f(po)
        cls, cls_date = "KEEP", r["read_date"]
        reason.append(f"early read on an existing journal at no extra bot cost; PREREG power {po:.2f} at the "
                      f"in-sample level{' (below 0.80)' if po < 0.8 else ''}; a NOT YET hands over to the lane's own looks")
    elif kind == "mde_only" or eff is None or sd is None:
        if sd and n_read and crit:
            r["mde_read"] = f(power.mde(sd, n_read, deff, crit=crit), 3)
        cls = "MONITOR-ONLY"
        if po is not None:
            r["power_full"] = f(po)
            reason.append(f"PREREG's own power {po:.2f} at the in-sample effect"
                          + (" (< 0.80)" if po < 0.8 else ""))
            if po >= 0.8:
                cls, cls_date = "KEEP", r["read_date"]
            elif p.get("breadth"):
                cls = "ACCELERATE"
                reason.append(f"breadth: {p['breadth']}")
        else:
            reason.append("no positive pre-freeze effect to plan on" if eff is None else "no pre-freeze sd")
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
        d80f = next((d for d in range(30, 731) if power.table_lookup(table, theta, d)[1] >= 0.8), None)
        r["n80_plan"], r["n80_full"] = d80 or "", d80f or ""
        r["date80_plan"] = (start + timedelta(days=d80)).isoformat() if d80 else ""
        r["date80_full"] = (start + timedelta(days=d80f)).isoformat() if d80f else ""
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
        lr = sd * math.sqrt(deff)                     # long-run sd the NW t divides by
        looks = looks_of(p)
        m = power.mde(sd, n_read, deff, crit=crit)
        r["mde_read"] = f(m, 3)
        r["mde_rel"] = f(m / eff, 2) if eff > 0 else ""
        r["exp_t_full"] = f(power.expected_t(eff, sd, n_read, deff))
        r["exp_t_half"] = f(power.expected_t(eff / 2, sd, n_read, deff))
        pf = seq_power(eff / lr, looks)
        ph = seq_power(eff / 2 / lr, looks)
        pp = seq_power(planv / lr, looks)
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
            reason.append("the frozen read date is fixed; a later read needs a new id")
        else:
            cls = "MONITOR-ONLY"
            reason.append(f"80% power at the plan effect only on {d80p.isoformat() if d80p else 'never'}")
        if cls in ("EXTEND", "MONITOR-ONLY") and eff > 0 and p.get("breadth") and r["breadth_needed"] and \
                float(r["breadth_needed"]) <= 4:
            cls = "ACCELERATE"
            reason.append(f"breadth: {p['breadth']}; {r['breadth_needed']}x the units would decide by the read")
    if cls == "MONITOR-ONLY":
        hourly = cad is not None and 0 < cad <= 2
        if hourly or mins >= 30:
            cls = "KILL-CANDIDATE"
            reason.append(f"bot cadence {p.get('cadence_h')} h, {mins:.0f} runner-min a day (its share)")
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
    """Open registry rows with no params row: historical or gate-0 lanes, mostly already run."""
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
    elif not (folder / "results").exists():
        r["class"], r["reason"] = "MONITOR-ONLY", "no FINDINGS and no results: never run, or its read is pending"
    else:
        r["class"], r["reason"] = "MONITOR-ONLY", "results but no FINDINGS: a run without a written verdict"
    r["src_rule"] = f"experiments/{lane}/PREREG.md" if (folder / "PREREG.md").exists() else ""
    return r


# ---- the reads that already passed (R510, R527): their next looks -------------------------------------------------

# Inputs read on origin/claude/yo-9a1k5w (the lanes' FINDINGS and the december_reads JSON) and in the frozen PREREGs.
R510_LOOK1 = {"n": 30, "net_cum_bp": 118.95, "net_t": 2.96, "fund_t": 4.54,
              "src": "docs/reviews/december_reads/R510_2026-12-19.json (net_book_cum 0.0118951559); "
                     "experiments/xfund_eea_fast/FINDINGS.md table (net_book NW t lag 5 2.96), origin/claude/yo-9a1k5w"}
R527_LOOK1 = {"n": 20, "fund_t": 5.18, "net_t": 1.66,
              "src": "experiments/gap_combo3_fast/FINDINGS.md table (combined fund_book NW t 5.18, net_book 1.66 at 20 "
                     "common days), origin/claude/yo-9a1k5w"}


def next_looks():
    """Conditional power of the looks that follow the two passes, under each lane's frozen rule.

    R510 passed, so its own look 2 never runs (PREREG: look 2 only after NOT YET); the money question moves to R509's
    looks (90 and 180 scored days, NW t >= 2.5 of net_book, FAIL at 90 if the mean <= 0). R510's 30 days are R509's
    first 30, so R509's power is conditioned on their sum. Primary sd: R508's in-sample 18 bp/day
    (experiments/xfund_eea_fast/PREREG.md:19); sensitivity: the long-run sd implied by the look itself.
    R527's verdict is final (PREREG); its 30-common-day read is the money mapping's second period
    (docs/archive/december_decision_20261125.md:141) under the same rule (NW t >= 3.0 of the combined fund_book)."""
    rows = []
    n1 = R510_LOOK1["n"]
    s_bp = R510_LOOK1["net_cum_bp"]
    sd_pre = 18.0
    sd_fwd = (s_bp / n1) * math.sqrt(n1) / R510_LOOK1["net_t"]      # mean / t * sqrt(n): long-run sd of the look
    looks = [(90.0, 2.5, 0.0), (180.0, 2.5, None)]
    effects = [("in-sample 6.65 (R508 343 days)", 6.65), ("half of it, 3.33", 3.325),
               ("R508 second half 4.32", 4.32), ("look 1's own mean 3.97", s_bp / n1), ("zero", 0.0)]
    for sd_lab, sd in (("pre-freeze 18.0 (PREREG)", sd_pre), (f"look-1 implied {sd_fwd:.2f} (sensitivity)", sd_fwd)):
        s0 = s_bp / sd                               # standardized sum after 30 days
        for lab_e, mu in effects:
            th = mu / sd
            p90 = seq_power(th, looks[:1], start=(n1, s0))
            p180 = seq_power(th, looks, start=(n1, s0))
            rows.append({"after": "R510 look 1 PASS (2026-12-19)", "next_look": "R509 look 1 (90 d, ~2027-02-17) / "
                         "look 1 or 2 (180 d, ~2027-05-18)", "rule": "NW t lag 10 of net_book >= 2.5; FAIL at 90 if "
                         "mean <= 0 (2x-cost sum and -3% drawdown guards not modelled)", "sd": sd_lab,
                         "effect": lab_e, "t_now": f(s0 / math.sqrt(n1)), "power_next": f(p90),
                         "power_by_final": f(p180), "src": R510_LOOK1["src"]})
    # R527: one remaining look at 30 common days, conditional on t 5.18 at 20 (the t already standardizes)
    th_in = (3.0 + power.z(0.86)) / math.sqrt(20)    # PREREG power 0.86 at 20 days -> standardized drift
    for lab_e, th in (("in-sample (PREREG power 0.86 at 20 d)", th_in), ("half of it", th_in / 2),
                      ("look 1's own drift", R527_LOOK1["fund_t"] / math.sqrt(20)), ("zero", 0.0)):
        p = conditional_power(R527_LOOK1["fund_t"], 20, 30, 3.0, th)
        rows.append({"after": "R527 look 1 PASS (2026-12-15)", "next_look": "30 common days (~2026-12-25), the "
                     "mapping's second period; R527's own verdict is final", "rule": "NW t lag 5 of combined "
                     "fund_book >= 3.0 and cumulative net_book > 0", "sd": "look's own t (standardized)",
                     "effect": lab_e, "t_now": f(R527_LOOK1["fund_t"]), "power_next": f(p),
                     "power_by_final": "", "src": R527_LOOK1["src"]})
    # the net_book guard at 30 days, at zero future drift
    g = conditional_power(R527_LOOK1["net_t"], 20, 30, 0.0, 0.0)
    rows.append({"after": "R527 look 1 PASS (2026-12-15)", "next_look": "30 common days: the guard alone",
                 "rule": "cumulative combined net_book > 0", "sd": "look's own t (standardized)",
                 "effect": "zero drift on the 10 new days", "t_now": f(R527_LOOK1["net_t"]), "power_next": f(g),
                 "power_by_final": "", "src": R527_LOOK1["src"]})
    return rows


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
    costs = bot_costs(runs, now)
    reg = list(csv.DictReader(open(ROOT / "registry" / "rounds.csv", newline="")))
    open_rows = {r["id"]: r for r in reg if r["verdict"].startswith("PENDING") or r["status"] == "RUNNING"}
    status = {r["id"]: r["status"] for r in reg}
    params = list(csv.DictReader(open(OUT / "params.csv", newline="")))
    any_t = [num(p["effect"]) / num(p["sd"]) for p in params if p["kind"] == "anytime"]
    thetas = sorted({round(t * k, 6) for t in any_t for k in (0.25, 0.5, 1.0)})
    table = power.crossing_table(thetas, horizon=730, n_paths=a.paths, seed=20261222) if thetas else {}
    users = defaultdict(set)
    for p in params:
        for b in re.split(r"\+|;", p.get("bot", "")):
            if b.strip().endswith(".yml"):
                users[b.strip()].add(p["rid"])
    n_lanes = {w: max(len(users.get(w, ())), len(workflow_rids(w))) for w in costs}
    rows = [analyse(p, status.get(p["rid"], ""), costs, now, table, n_lanes) for p in params]
    covered = {p["rid"] for p in params}
    rows += [registry_only(r) for rid, r in open_rows.items() if rid not in covered]
    missing = sorted(set(open_rows) - {r["rid"] for r in rows})
    assert not missing, missing
    rows.sort(key=lambda r: (int(r["rid"][1:]), r["book"]))
    with open(OUT / "table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "bots.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["workflow", "runs_day", "median_min", "runner_min_day", "last_run", "last_success",
                    "success_share", "crons", "missed_fires", "hours_since_success", "dead", "on_default_branch",
                    "lanes_sharing", "lanes", "lane_classes"])
        lanes = defaultdict(list)
        for r in rows:
            for b in re.split(r"\+|;", r.get("bot", "")):
                if b.strip().endswith(".yml"):
                    lanes[b.strip()].append(f"{r['rid']}{('/' + r['book']) if r['book'] else ''}:{r['class']}")
        for wname, c in sorted(costs.items(), key=lambda kv: -kv[1]["min_day"]):
            cl = Counter(x.split(":")[1] for x in lanes.get(wname, []))
            w.writerow([wname, f(c["runs_day"], 1), f(c["median_min"], 1), f(c["min_day"], 0),
                        c["last"].strftime("%Y-%m-%dT%H:%MZ"),
                        c["last_ok"].strftime("%Y-%m-%dT%H:%MZ") if c["last_ok"] else "", f(c["ok"]),
                        c["crons"], c["missed"], f(c["gap_ok_h"], 1), "DEAD" if c["dead"] else "",
                        "yes" if c["on_default"] else "no", n_lanes.get(wname, 0),
                        " ".join(sorted(set(lanes.get(wname, [])))),
                        " ".join(f"{k}:{v}" for k, v in sorted(cl.items()))])
        for wname in sorted(set(users) - set(costs)):    # named by a lane but never ran in the fetched window
            cr, exists = workflow_crons(wname)
            w.writerow([wname, "0", "", "0", "", "", "", " | ".join(cr), "", "", "", "yes" if exists else "no",
                        len(users[wname]), " ".join(sorted(users[wname])), ""])
    nl = next_looks()
    with open(OUT / "next_looks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(nl[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(nl)
    print(f"{len(open_rows)} open registry rows (+{len(covered - set(open_rows))} bot-read lanes); "
          f"{len(rows)} table rows -> {OUT / 'table.csv'}")
    print(Counter(r["class"] for r in rows))
    print("dead lanes:", " ".join(sorted({r["rid"] for r in rows if r["dead"]})))
    print("dead workflows:", " ".join(sorted(w for w, c in costs.items() if c["dead"])))


if __name__ == "__main__":
    main()
