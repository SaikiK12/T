"""Registry rows for the 2027 forward reads (FWDREADS, wave 12): prints them, never writes the registry.

After kiro-forward-reads.yml has read a lane, the orchestrator appends (append-only files, lab.registry.append):
- to registry/forecasts.csv, one `resolve` row per open forecast of the lane, outcome 1 or 0 by the rule below;
- to registry/rounds.csv, one verdict row naming the lane's RUNNING/PENDING row. It has an empty `lane` and `path`
  because a second row claiming the lane folder fails `lab integrity` (DUPLICATE_LANE); its trials are 0 because
  the lane's own row already counts them (program_trials would double them).

Outcome rules (the forecast's event in registry/forecasts.csv; PREREG and handoff of each lane):
- R877 (x_shortsel_v1, results/forward.json): F380 R877-T2 = [T2 == PASS]; F385 R877-T2b = [T2b_absD SUPPORTED]
  (UNREADABLE leaves it open). Lane: PASS if T2 PASS, NULL otherwise (PREREG).
- R878 (x_euperps_v1, results/t2_read.json): F388 R878-T2 = [verdict == CONFIRMED]; F391 R878-T2-ANY = [CONFIRMED or
  PARTIAL]; INCONCLUSIVE leaves both open. Lane: decide_t2's word; INCONCLUSIVE -> NULL, named in the notes.
- R922 (x_onetrade_fwd_v1, results/read.json): F908 R922-T1 = [T1 PASS] (INCONCLUSIVE open); F909 R922-NET = [2x net
  > 0]; F910 R922-T2 = [design share >= 0.5]; F911 R922-G = [G <= -2.93 bp/day]. Lane: the read's registry_verdict
  (PREREG: PASS -> CONFIRMED, FAIL or INCONCLUSIVE -> NULL).
- R923 (x_stepdecay_v1, results/forward.json): F919 R923-T2 = [T2 == PASS] (UNDECIDABLE open). Lane (PREREG): PASS if
  T1 STEP_FORMULA and T2 PASS, PARTIAL if exactly one holds, NULL otherwise; T1 is gate 0's word in summary.json.
- R924 (x_eueu_v1, results/t3_read.json): F920 R924-T3 = [verdict == PASS] (INCONCLUSIVE open). Lane: the PREREG
  names no lane rule; this helper proposes PASS -> CONFIRMED, FAIL or INCONCLUSIVE -> NULL (R922's mapping).
- R926 (x_position_v1, results/forward.json): F940 R926-T3 = [T3 == PASS]. Lane: no PREREG rule; proposed PASS ->
  CONFIRMED, FAIL -> NULL.
The verdict column uses the lab's words (CONFIRMED, PARTIAL, NULL); the PREREG's own word goes in the notes.

Row ids are the orchestrator's: pass --forecast-ids F1010,F1011,... and --round-ids R940,... (in the order printed)
or the rows carry <F?> / <R?>. Standard library only.

usage: python scripts/kiro_forward_registry.py [--lanes R877,R922] [--forecast-ids ...] [--round-ids ...]
       [--date YYYY-MM-DD]
"""
import argparse
import csv
import io
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LANES = {"R877": ("x_shortsel_v1", "results/forward.json"),
         "R878": ("x_euperps_v1", "results/t2_read.json"),
         "R922": ("x_onetrade_fwd_v1", "results/read.json"),
         "R923": ("x_stepdecay_v1", "results/forward.json"),
         "R924": ("x_eueu_v1", "results/t3_read.json"),
         "R926": ("x_position_v1", "results/forward.json")}
FORECAST_KEYS = {"F380": "R877-T2", "F385": "R877-T2b", "F388": "R878-T2", "F391": "R878-T2-ANY",
                 "F908": "R922-T1", "F909": "R922-NET", "F910": "R922-T2", "F911": "R922-G",
                 "F919": "R923-T2", "F920": "R924-T3", "F940": "R926-T3"}
FORECAST_HEADER = ["row_id", "kind", "forecast_id", "written_utc", "event", "p", "source", "outcome", "note"]
ROUND_HEADER = ["id", "date", "lane", "title", "status", "verdict", "trials", "prereg_sha", "path", "notes"]


def num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return x


def f2(x):
    x = num(x)
    return "nan" if math.isnan(x) else f"{x:+.2f}"


def ind(cond):
    return 1 if cond else 0


def week(cell):
    """(mean, t) of a week_t list [mean, se, t, weeks]."""
    if isinstance(cell, (list, tuple)) and len(cell) >= 3:
        return num(cell[0]), num(cell[2])
    return float("nan"), float("nan")


# ---------------------------------------------------------------- per-lane rules: (forecasts, verdict, prereg word, note)
def r877(r, root):
    t2, t2b = r.get("T2"), (r.get("T2b_absD") or {}).get("verdict")
    d, td = week(((r.get("cells") or {}).get("2x") or {}).get("diff"))
    o, _ = week(((r.get("cells") or {}).get("2x") or {}).get("only_k"))
    fc = [("F380", ind(t2 == "PASS") if t2 in ("PASS", "FAIL") else None, f"T2 {t2}: only_k minus all at 2x "
           f"{f2(d)} bp/day (week t {f2(td)}), only_k net {f2(o)}"),
          ("F385", {"SUPPORTED": 1, "NULL": 0}.get(t2b), f"T2b {t2b}: b {f2((r.get('T2b_absD') or {}).get('b'))} "
           f"(t {f2((r.get('T2b_absD') or {}).get('t'))})")]
    word = "PASS" if t2 == "PASS" else "NULL"
    return fc, {"PASS": "CONFIRMED"}.get(word, "NULL"), word, f"T2 {t2} {f2(d)} bp/day (t {f2(td)}); T2b {t2b}"


def r878(r, root):
    v = r.get("verdict")
    note = (f"T2 {v}: G {f2(r.get('G_bp_day'))} bp/day (NW t {f2(r.get('t_G_nw10'))}), 2x net "
            f"{f2(r.get('net_2x_bp'))} (t {f2(r.get('net_2x_t'))})")
    known = v in ("CONFIRMED", "PARTIAL", "NULL")
    fc = [("F388", ind(v == "CONFIRMED") if known else None, note),
          ("F391", ind(v in ("CONFIRMED", "PARTIAL")) if known else None, note)]
    return fc, v if known else "NULL", v, note


def r922(r, root):
    t1 = (r.get("T1") or {}).get("verdict")
    net2 = num((((r.get("book") or {}).get("cells") or {}).get("2x") or {}).get("net_bp_day"))
    share = num((r.get("T2") or {}).get("design_share"))
    g = num((r.get("gap") or {}).get("G_bp_day"))
    ex, tn = (r.get("T1") or {}).get("excess_2x_bp_day"), (r.get("T1") or {}).get("t_nw10")
    fc = [("F908", {"PASS": 1, "FAIL": 0}.get(t1), f"T1 {t1}: 2x excess over cash {f2(ex)} bp/day (NW t {f2(tn)})"),
          ("F909", None if math.isnan(net2) else ind(net2 > 0), f"2x net {f2(net2)} bp/day"),
          ("F910", None if math.isnan(share) else ind(share >= 0.5), f"design share {f2(share)}"),
          ("F911", None if math.isnan(g) else ind(g <= -2.93), f"G {f2(g)} bp/day (rule <= -2.93)")]
    verdict = r.get("registry_verdict") or {"PASS": "CONFIRMED"}.get(t1, "NULL")
    return fc, verdict, t1, f"T1 {t1}, 2x excess {f2(ex)} (NW t {f2(tn)}), G {f2(g)}"


def r923(r, root):
    t2 = r.get("T2")
    summ = Path(root) / "experiments" / "x_stepdecay_v1" / "results" / "summary.json"
    t1 = None
    if summ.exists():
        t = json.loads(summ.read_text()).get("T1")          # gate 0: {"S1": ..., "T1": "NOT_STEP"}
        t1 = t.get("T1") if isinstance(t, dict) else t
    note = (f"T2 {t2}: 2x net {f2(r.get('N_fwd_2x'))} bp/day vs threshold {f2(r.get('threshold_bp_day'))} "
            f"(N_post {f2(r.get('N_post_2x'))}); T1 at gate 0 {t1}")
    fc = [("F919", {"PASS": 1, "FAIL": 0}.get(t2), note)]
    held = int(t1 == "STEP_FORMULA") + int(t2 == "PASS")
    word = "PASS" if held == 2 else "PARTIAL" if held == 1 else "NULL"
    return fc, {"PASS": "CONFIRMED", "PARTIAL": "PARTIAL"}.get(word, "NULL"), word, note


def r924(r, root):
    v = r.get("verdict")
    n2 = r.get("net_2x") or {}
    note = (f"T3 {v}: {r.get('pair')} 2x net {f2(n2.get('net_bp'))} bp/day (NW t of excess over cash "
            f"{f2(n2.get('t_excess_over_cash'))}), {r.get('scored_days')} scored days")
    fc = [("F920", {"PASS": 1, "FAIL": 0}.get(v), note)]
    return fc, {"PASS": "CONFIRMED"}.get(v, "NULL"), v, note + " (lane rule proposed by the helper; PREREG silent)"


def r926(r, root):
    v = r.get("T3")
    c = ((r.get("cells") or {}).get("skip1") or {}).get("2x") or {}
    d, td = week(c.get("diff"))
    n, _ = week(c.get("net"))
    note = f"T3 {v}: skip1 minus R275 at 2x {f2(d)} bp/day (week t {f2(td)}), skip1 net {f2(n)}"
    fc = [("F940", ind(v == "PASS") if v in ("PASS", "FAIL") else None, note)]
    return fc, {"PASS": "CONFIRMED"}.get(v, "NULL"), v, note + " (lane rule proposed by the helper; PREREG silent)"


RULES = {"R877": r877, "R878": r878, "R922": r922, "R923": r923, "R924": r924, "R926": r926}


def lane_outcome(rid, root=ROOT):
    """None before the read; else {file, forecasts [(row_id, key, outcome, note)], verdict, word, note, summary}."""
    folder, rel = LANES[rid]
    p = Path(root) / "experiments" / folder / rel
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    fc, verdict, word, note = RULES[rid](r, root)
    return {"file": rel, "forecasts": [(f, FORECAST_KEYS[f], o, n) for f, o, n in fc], "verdict": verdict,
            "word": word, "note": note, "summary": f"{word} -> registry {verdict}; {note}"}


def _csv_rows(path):
    p = Path(path)
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def rows_for(rids, root=ROOT, date=None, forecast_ids=(), round_ids=()):
    """(forecast resolve rows, round verdict rows, messages) as lists of dicts in the registry's columns."""
    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fcs = _csv_rows(Path(root) / "registry" / "forecasts.csv")
    rounds = {r["id"]: r for r in _csv_rows(Path(root) / "registry" / "rounds.csv")}
    by_row = {r["row_id"]: r for r in fcs}
    resolved = {r["forecast_id"] for r in fcs if r.get("kind") == "resolve"}
    fids, rids_new = list(forecast_ids), list(round_ids)
    f_out, r_out, msgs = [], [], []
    for rid in rids:
        o = lane_outcome(rid, root)
        folder, rel = LANES[rid]
        if o is None:
            msgs.append(f"{rid}: not read yet (experiments/{folder}/{rel} absent)")
            continue
        src = f"experiments/{folder}/{rel}"
        for row_id, key, outcome, note in o["forecasts"]:
            fr = by_row.get(row_id)
            if fr is None or fr.get("forecast_id") != key or fr.get("kind") != "forecast":
                msgs.append(f"{rid}: forecast {row_id} ({key}) not found as a forecast row; skipped")
                continue
            if key in resolved:
                msgs.append(f"{rid}: {row_id} ({key}) already has a resolve row; skipped")
                continue
            if outcome is None:
                msgs.append(f"{rid}: {row_id} ({key}) left open: {note}")
                continue
            f_out.append({"row_id": fids.pop(0) if fids else "<F?>", "kind": "resolve", "forecast_id": key,
                          "written_utc": date, "event": "", "p": "", "source": src, "outcome": str(outcome),
                          "note": f"forward read resolve of {row_id} (p {fr.get('p')}): {note}"})
        base = rounds.get(rid, {})
        trials = base.get("trials", "")
        r_out.append({"id": rids_new.pop(0) if rids_new else "<R?>", "date": date, "lane": "",
                      "title": f"Verdict of {rid} {folder}: forward read by kiro-forward-reads.yml", "status": "DONE",
                      "verdict": o["verdict"], "trials": "0", "prereg_sha": base.get("prereg_sha", ""), "path": "",
                      "notes": (f"supersedes {rid}'s {base.get('status', '?')}/{base.get('verdict', '?')} row "
                                f"(rounds.csv is append-only); trials stay counted in {rid}'s row ({trials}); "
                                f"lane verdict {o['word']}; {o['note']}; read file {src}")})
    return f_out, r_out, msgs


def render(header, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lanes", default=",".join(LANES))
    ap.add_argument("--forecast-ids", default="")
    ap.add_argument("--round-ids", default="")
    ap.add_argument("--date", default=None)
    a = ap.parse_args(argv)
    rids = [x for x in a.lanes.split(",") if x]
    bad = [x for x in rids if x not in LANES]
    if bad:
        raise SystemExit(f"unknown lanes {bad}; known {sorted(LANES)}")
    f_rows, r_rows, msgs = rows_for(rids, date=a.date, forecast_ids=[x for x in a.forecast_ids.split(",") if x],
                                    round_ids=[x for x in a.round_ids.split(",") if x])
    for m in msgs:
        print(f"# {m}")
    print(f"# registry/forecasts.csv: {len(f_rows)} resolve rows ({','.join(FORECAST_HEADER)})")
    sys.stdout.write(render(FORECAST_HEADER, f_rows))
    print(f"# registry/rounds.csv: {len(r_rows)} verdict rows ({','.join(ROUND_HEADER)})")
    sys.stdout.write(render(ROUND_HEADER, r_rows))
    print("# nothing was written; append with lab.registry.append after review")
    return 0


if __name__ == "__main__":
    sys.exit(main())
