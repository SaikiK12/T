"""Read-only recorder watchdog: freshness from timestamps inside the data, empty or thin files, gaps, carry holes, late R200 hours, failed or stuck workflow runs, and R1429 share-candle gaps from contract id and timestamp only.

Cadence thresholds follow lab.freshness.state: FRESH at most 1.5x cadence, LATE at most 4.5x, else STALE.
R200 lateness uses the same 60-minute rule as scripts/forward_lag.py and docs/GATES.md (a day counts only when every hour is computed within 60 minutes of its close). This script does not import forward_lag.py, which writes a report.

Reads data branches and journals; writes nothing in the repository. Optional --github opens or updates one data-health issue with GITHUB_TOKEN.

usage: python scripts/check_data_health.py [--mode hourly|full] [--fetch] [--github] [--now ISO]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import os
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.freshness import LATE_MIN, state as freshness_state  # noqa: E402

CONFIG = Path(__file__).resolve().parent / "check_data_health.json"
H_MS = 3_600_000
FAILED = {"failure", "timed_out", "startup_failure"}


def utcnow():
    return datetime.now(timezone.utc)


def paris_offset(utc_dt):
    """CET/CEST without tzdata: last Sunday of March 01:00 UTC to last Sunday of October 01:00 UTC is UTC+2."""
    year = utc_dt.year
    def last_sunday(month):
        d = datetime(year, month + 1, 1, tzinfo=timezone.utc) - timedelta(days=1) if month < 12 else datetime(year, 12, 31, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    start = last_sunday(3).replace(hour=1)
    end = last_sunday(10).replace(hour=1)
    return timedelta(hours=2 if start <= utc_dt < end else 1)


def to_paris(utc_dt):
    return utc_dt + paris_offset(utc_dt)


def parse_now(text):
    if not text:
        return utcnow()
    t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def load_config(path=CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def problem(rid, kind, detail, venue=""):
    return {"id": rid, "kind": kind, "detail": detail, "venue": venue}


def age_min(then, now):
    return (now - then).total_seconds() / 60.0


def flag_age(rid, venue, then, now, cadence_min, label):
    if then is None:
        return [problem(rid, "MISSING", f"{label}: no timestamp in the data", venue)]
    age = age_min(then, now)
    st = freshness_state(age, cadence_min)
    if st == "FRESH":
        return []
    return [problem(rid, st, f"{label}: last data {then:%Y-%m-%d %H:%M} UTC, age {age:.0f} min, cadence {cadence_min} min", venue)]


def read_bytes(path):
    p = Path(path)
    if not p.exists():
        return None
    return p.read_bytes()


def read_text(path):
    raw = read_bytes(path)
    if raw is None:
        return None
    if len(raw) == 0:
        return ""
    name = Path(path).name
    if name.endswith(".gz"):
        return gzip.decompress(raw).decode("utf-8", "replace")
    return raw.decode("utf-8", "replace")


def csv_rows(path):
    text = read_text(path)
    if text is None:
        return None
    if text.strip() == "":
        return []
    return list(csv.DictReader(io.StringIO(text)))


def parse_iso(text):
    if not text:
        return None
    text = str(text).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        t = datetime.fromisoformat(text)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def parse_ms(value):
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return None
    if n > 10**12:
        return datetime.fromtimestamp(n / 1000.0, timezone.utc)
    if n > 10**9:
        return datetime.fromtimestamp(n, timezone.utc)
    return None


def file_problem_empty(rid, venue, path, rows):
    p = Path(path)
    if not p.exists():
        return [problem(rid, "MISSING", f"{path} is missing", venue)]
    if p.stat().st_size == 0:
        return [problem(rid, "EMPTY", f"{path} is zero bytes", venue)]
    if rows is None:
        return [problem(rid, "EMPTY", f"{path} could not be read", venue)]
    if len(rows) == 0:
        return [problem(rid, "HEADER", f"{path} has a header and no rows", venue)]
    return []


def hour_floor(now):
    return now.replace(minute=0, second=0, microsecond=0)


def expected_hours(now, lookback_hours, grace_hours):
    end = hour_floor(now) - timedelta(hours=grace_hours)
    start = hour_floor(now) - timedelta(hours=lookback_hours)
    out = []
    t = start
    while t <= end:
        out.append(t)
        t += timedelta(hours=1)
    return out


def check_hourly_gz(rid, rec, root, now, lookback):
    venue = rec.get("venue", "")
    suffix = rec["suffix"]
    grace = int(rec.get("grace_hours", 2))
    min_rows = int(rec.get("min_rows", 1))
    until = rec.get("until")
    if until and now.date().isoformat() > until:
        return []
    missing, thin, empty = [], [], []
    newest = None
    for t in expected_hours(now, lookback, grace):
        path = Path(root) / f"{t:%Y-%m-%d}" / f"{t:%H}{suffix}"
        rows = csv_rows(path)
        bad = file_problem_empty(rid, venue, path, rows)
        if bad:
            if not path.exists():
                missing.append(f"{t:%Y-%m-%d} {t:%H} UTC")
            else:
                empty.extend(bad)
            continue
        if len(rows) < min_rows:
            thin.append(f"{t:%Y-%m-%d} {t:%H} UTC ({len(rows)} rows)")
        newest = t if newest is None or t > newest else newest
    out = []
    if missing:
        out.append(problem(rid, "GAP", "missing hours: " + ", ".join(missing[:24]) + (" …" if len(missing) > 24 else ""), venue))
    out.extend(empty)
    if thin:
        out.append(problem(rid, "PARTIAL", "thin hours: " + ", ".join(thin[:12]), venue))
    if newest is None and not missing:
        out.append(problem(rid, "MISSING", "no hourly file in the lookback", venue))
    elif newest is not None:
        out.extend(flag_age(rid, venue, newest, now, rec.get("cadence_min", 60), "newest hour file"))
    return out


def closure_window(now, holidays):
    monday = (now - timedelta(days=now.weekday())).replace(hour=6, minute=0, second=0, microsecond=0)
    for m in (monday, monday + timedelta(days=7)):
        friday = m - timedelta(days=3)
        start = m - timedelta(hours=55 + 24 * (f"{friday:%Y-%m-%d}" in holidays))
        end = m + timedelta(days=f"{m:%Y-%m-%d}" in holidays)
        if start - timedelta(hours=2) <= now < end:
            return (m - timedelta(days=2)).date(), start, end
    return None


def check_heard_minutes(rid, rec, root, now, cfg):
    venue = rec.get("venue", "")
    holidays = set(cfg.get("xyz_holidays", []))
    window = closure_window(now, holidays)
    if rec.get("active") == "xyz_closure" and window is None:
        return []
    files = sorted(Path(root).glob(rec.get("glob", "trades/*/*.heard.csv")))
    if not files:
        return [problem(rid, "MISSING", "no heard.csv in the lookback", venue)]
    mins = set()
    newest_file_empty = []
    for f in files:
        rows = csv_rows(f)
        bad = file_problem_empty(rid, venue, f, rows)
        if bad:
            newest_file_empty.extend(bad)
            continue
        for row in rows:
            try:
                a, b = int(row.get("first", row.get("0", -1))), int(row.get("last", -1))
            except (TypeError, ValueError):
                continue
            if a >= 0 and b >= a:
                mins.update(range(a, b + 1))
    out = list(newest_file_empty)
    if not mins:
        return out or [problem(rid, "EMPTY", "heard.csv files contain no minutes", venue)]
    start_m, end_m = min(mins), max(mins)
    max_gap = int(rec.get("max_gap_minutes", 5))
    if window:
        _, start, _ = window
        expected_last = int((now - start).total_seconds() // 60) - 1
        if start_m > max_gap:
            out.append(problem(rid, "GAP", f"closure start hole: first heard minute {start_m} (expected near 0)", venue))
        stale_after = float(rec.get("stale_minutes", 480))
        if expected_last - end_m > stale_after:
            out.append(problem(rid, "STALE", f"last heard minute {end_m}, expected about {expected_last}", venue))
    gaps = []
    gap_start = None
    for m in range(start_m, end_m + 1):
        if m not in mins:
            if gap_start is None:
                gap_start = m
        elif gap_start is not None:
            length = m - gap_start
            if length > max_gap:
                gaps.append((gap_start, m - 1, length))
            gap_start = None
    if gap_start is not None and end_m - gap_start + 1 > max_gap:
        gaps.append((gap_start, end_m, end_m - gap_start + 1))
    for a, b, n in gaps:
        out.append(problem(rid, "GAP", f"heard-minute hole {n} min (minutes {a}-{b})", venue))
    return out


def hours_in_csv(rows, ts_field):
    hours = {}
    newest = None
    for row in rows:
        t = parse_ms(row.get(ts_field)) or parse_iso(row.get(ts_field))
        if t is None:
            continue
        key = t.replace(minute=0, second=0, microsecond=0)
        hours[key] = hours.get(key, 0) + 1
        newest = t if newest is None or t > newest else newest
    return hours, newest


def check_csv_day_hours(rid, rec, root, now, lookback):
    venue = rec.get("venue", "")
    folder = Path(root) / rec["dir"]
    cadence = rec.get("cadence_min", 60)
    grace = int(rec.get("grace_hours", 2))
    min_rows = int(rec.get("min_rows_per_hour", 1))
    if not folder.exists():
        return [problem(rid, "MISSING", f"{folder} is missing", venue)]
    hours = {}
    newest = None
    days = {(now - timedelta(hours=h)).date() for h in range(lookback + 1)}
    empty = []
    for day in sorted(days):
        path = folder / f"{day.isoformat()}.csv"
        if not path.exists():
            continue
        rows = csv_rows(path)
        bad = file_problem_empty(rid, venue, path, rows)
        if bad:
            empty.extend(bad)
            continue
        h, n = hours_in_csv(rows, rec.get("ts_field", "ts"))
        hours.update(h)
        newest = n if newest is None or (n and n > newest) else newest
    out = list(empty)
    missing, thin = [], []
    for t in expected_hours(now, lookback, grace):
        n = hours.get(t, 0)
        if n == 0:
            missing.append(f"{t:%Y-%m-%d} {t:%H} UTC")
        elif n < min_rows:
            thin.append(f"{t:%Y-%m-%d} {t:%H} UTC ({n} rows)")
    if missing:
        out.append(problem(rid, "GAP", "missing hours: " + ", ".join(missing[:24]), venue))
    if thin:
        out.append(problem(rid, "PARTIAL", "thin hours: " + ", ".join(thin[:12]), venue))
    out.extend(flag_age(rid, venue, newest, now, cadence, rec["dir"]))
    return out


def check_json_utc(rid, rec, root, now):
    venue = rec.get("venue", "")
    path = Path(root) / rec["path"]
    raw = read_text(path)
    if raw is None:
        return [problem(rid, "MISSING", f"{rec['path']} is missing", venue)]
    if raw.strip() == "":
        return [problem(rid, "EMPTY", f"{rec['path']} is empty", venue)]
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return [problem(rid, "EMPTY", f"{rec['path']} is not JSON", venue)]
    then = parse_iso(obj.get("utc") or obj.get("updated") or "")
    return flag_age(rid, venue, then, now, rec.get("cadence_min", 60), rec["path"])


def check_json_hour(rid, rec, root, now):
    venue = rec.get("venue", "")
    path = Path(root) / rec["path"]
    raw = read_text(path)
    if raw is None:
        return [problem(rid, "MISSING", f"{rec['path']} is missing", venue)]
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return [problem(rid, "EMPTY", f"{rec['path']} is not JSON", venue)]
    then = parse_iso(obj.get(rec.get("field", "last_hour")))
    if then is not None:
        then = then + timedelta(hours=1)  # last_hour is the hour start; the close is one hour later
    return flag_age(rid, venue, then, now, rec.get("cadence_min", 60), rec["path"])


def check_append_csv(rid, rec, root, now):
    venue = rec.get("venue", "")
    path = Path(root) / rec["path"]
    rows = csv_rows(path)
    bad = file_problem_empty(rid, venue, path, rows)
    if bad:
        return bad
    newest = None
    require = rec.get("require_venue")
    for row in rows:
        if require and row.get("venue") != require:
            continue
        t = parse_iso(row.get(rec.get("ts_field", "utc")))
        if t and (newest is None or t > newest):
            newest = t
    return flag_age(rid, venue, newest, now, rec.get("cadence_min", 60), rec["path"])


def check_daily_csv(rid, rec, root, now):
    venue = rec.get("venue", "")
    folder = Path(root) / rec["dir"]
    cadence = rec.get("cadence_min", 1440)
    if not folder.exists():
        return [problem(rid, "MISSING", f"{folder} is missing", venue)]
    files = sorted(folder.glob("*.csv"))
    if not files:
        return [problem(rid, "MISSING", f"{folder} has no csv", venue)]
    newest_day = None
    out = []
    for path in files[-3:]:
        rows = csv_rows(path)
        bad = file_problem_empty(rid, venue, path, rows)
        if bad:
            out.extend(bad)
            continue
        if len(rows) < int(rec.get("min_rows", 1)):
            out.append(problem(rid, "PARTIAL", f"{path.name} has {len(rows)} rows", venue))
        try:
            newest_day = datetime.fromisoformat(path.stem).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    # daily files are named by UTC day; treat the stamp as 00:00 of the next day once the day is closed
    then = None if newest_day is None else newest_day + timedelta(days=1)
    if newest_day and newest_day.date() == now.date():
        then = now
    out.extend(flag_age(rid, venue, then if newest_day else None, now, cadence, rec["dir"]))
    return out


def check_csv_last_ms(rid, rec, root, now):
    venue = rec.get("venue", "")
    path = Path(root) / rec["path"]
    rows = csv_rows(path)
    bad = file_problem_empty(rid, venue, path, rows)
    if bad:
        return bad
    last = rows[-1]
    first = next(iter(last.values()))
    then = parse_ms(first) or parse_iso(first)
    return flag_age(rid, venue, then, now, rec.get("cadence_min", 720), rec["path"])


def check_hl_funding(rid, rec, root, now, lookback):
    venue = rec.get("venue", "")
    folder = Path(root) / rec["dir"]
    if not folder.exists():
        return [problem(rid, "MISSING", f"{folder} is missing", venue)]
    out = []
    newest = None
    today = now.date()
    for h in range(lookback + 24):
        day = (now - timedelta(hours=h)).date()
        path = folder / f"{day.isoformat()}.csv"
        if day == today:
            if not path.exists():
                continue
        elif not path.exists():
            if day >= (now - timedelta(hours=lookback)).date():
                out.append(problem(rid, "MISSING", f"{path.name} is missing", venue))
            continue
        rows = csv_rows(path)
        bad = file_problem_empty(rid, venue, path, rows)
        if bad:
            out.extend(bad)
            continue
        by = {}
        for row in rows:
            t = parse_ms(row.get("time"))
            if t is None:
                continue
            by.setdefault(row.get("coin", ""), set()).add(t.replace(minute=0, second=0, microsecond=0))
            newest = t if newest is None or t > newest else newest
        if day < today:
            short = [c for c, hs in by.items() if len(hs) < 24]
            if short:
                out.append(problem(rid, "PARTIAL", f"{path.name}: {len(short)} coins with fewer than 24 hours (e.g. {short[0]} {len(by[short[0]])})", venue))
        elif by:
            expect = now.hour  # hours 0..now.hour-1 closed; current hour may still arrive
            short = [c for c, hs in by.items() if len(hs) < max(0, expect - 1)]
            if expect >= 2 and short:
                out.append(problem(rid, "PARTIAL", f"{path.name}: {len(short)} coins behind the closed hours of today", venue))
    out.extend(flag_age(rid, venue, newest, now, rec.get("cadence_min", 720), "hl/funding"))
    return out


def check_ticks(rid, rec, root, now, lookback):
    venue = rec.get("venue", "")
    path = Path(root) / rec["path"]
    rows = csv_rows(path)
    bad = file_problem_empty(rid, venue, path, rows)
    if bad:
        return bad
    out = []
    newest_close = None
    late = []
    cutoff = now - timedelta(hours=lookback)
    for row in rows:
        t = parse_ms(row.get("t"))
        run = parse_iso(row.get("run_at"))
        if t is None or run is None:
            continue
        close = t + timedelta(hours=1)
        newest_close = close if newest_close is None or close > newest_close else newest_close
        lag = (run - close).total_seconds() / 60.0
        if close >= cutoff and lag > LATE_MIN:
            late.append(f"{t:%Y-%m-%d %H:%M} lag {lag:.0f} min")
    if late:
        out.append(problem(rid, "LATE", f"{len(late)} R200 hours computed more than {LATE_MIN} min after close: " + "; ".join(late[:8]), venue))
    out.extend(flag_age(rid, venue, newest_close, now, rec.get("cadence_min", 60), "R200 newest hour close"))
    return out


def check_carry(rid, rec, root, now):
    venue = rec.get("venue", "")
    lane = Path(root) / rec["lane"]
    status_path = lane / "journal" / "status.json"
    raw = read_text(status_path)
    if raw is None:
        return [problem(rid, "MISSING", f"{status_path} is missing", venue)]
    try:
        st = json.loads(raw)
    except json.JSONDecodeError:
        return [problem(rid, "EMPTY", "status.json is not JSON", venue)]
    out = []
    then = parse_iso(st.get("updated"))
    out.extend(flag_age(rid, venue, then, now, rec.get("cadence_min", 1440), "status.updated"))
    for venue_name, ready in (st.get("ready") or {}).items():
        try:
            val = float(ready)
        except (TypeError, ValueError):
            continue
        if val < 1:
            out.append(problem(rid, "PARTIAL", f"ready.{venue_name}={val} < 1", venue))
    for venue_name, block in (st.get("data") or {}).items():
        failed = int(block.get("failed") or 0)
        coins = block.get("failed_some") or []
        if failed or coins:
            out.append(problem(rid, "PARTIAL", f"data.{venue_name}.failed={failed} coins={','.join(coins) or '?'}", venue))
    days = csv_rows(lane / "journal" / "days.csv")
    if days:
        last = days[-1].get("day") or days[-1].get(list(days[-1])[0])
        try:
            last_day = datetime.fromisoformat(last).replace(tzinfo=timezone.utc)
            # carry books day D after 00:00; yesterday must be present after 10:00 UTC
            need = (now - timedelta(days=1)).date() if now.hour >= 10 else (now - timedelta(days=2)).date()
            if last_day.date() < need:
                out.append(problem(rid, "STALE", f"days.csv last day {last_day.date()} before {need}", venue))
        except ValueError:
            pass
    elif days is None:
        out.append(problem(rid, "MISSING", "days.csv is missing", venue))
    dec = csv_rows(lane / "journal" / "decisions.csv")
    if dec:
        last = dec[-1]
        ready_txt = last.get("ready", "")
        if ready_txt:
            try:
                ready = json.loads(ready_txt)
                for venue_name, val in ready.items():
                    if float(val) < 1:
                        out.append(problem(rid, "PARTIAL", f"decisions ready.{venue_name}={val} < 1 on {last.get('day')}", venue))
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
    return out


def check_r514(rid, rec, root, now):
    venue = rec.get("venue", "")
    snap_path = Path(root) / "experiments/passive_kraken_fwd/journal/snapshots.csv"
    ev_path = Path(root) / "experiments/passive_kraken_fwd/journal/evaluations.csv"
    snaps = csv_rows(snap_path)
    evs = csv_rows(ev_path)
    out = []
    if snaps is None:
        return [problem(rid, "MISSING", "snapshots.csv is missing", venue)]
    if evs is None:
        out.append(problem(rid, "MISSING", "evaluations.csv is missing", venue))
        evs = []
    late = [r for r in snaps if str(r.get("late", "")).lower() == "true" and (parse_iso(r.get("run")) or now) >= now - timedelta(hours=48)]
    # only flag late snapshots from the last two days of runs
    recent_late = []
    for r in snaps:
        run = parse_iso(r.get("run"))
        if run and run >= now - timedelta(hours=48) and str(r.get("late", "")).lower() == "true":
            recent_late.append(f"{r.get('lane')} {r.get('coin')} {r.get('run')}")
    if recent_late:
        out.append(problem(rid, "LATE", f"{len(recent_late)} late snapshots in 48 h: " + "; ".join(recent_late[:6]), venue))
    evaluated = {(r.get("lane"), r.get("coin"), r.get("snap_ms"), r.get("h")) for r in evs}
    overdue = []
    for r in snaps:
        snap = parse_ms(r.get("snap_ms"))
        if snap is None:
            continue
        # evaluation needs 6 h of tape; carry runs the next morning, so overdue after 30 h
        if now - snap < timedelta(hours=30):
            continue
        for h in ("1", "6"):
            if (r.get("lane"), r.get("coin"), r.get("snap_ms"), h) not in evaluated:
                overdue.append(f"{r.get('lane')} {r.get('coin')} H={h} snap {snap:%Y-%m-%d %H:%M}")
    if overdue:
        out.append(problem(rid, "LATE", f"{len(overdue)} evaluations overdue: " + "; ".join(overdue[:6]), venue))
    # tickets with a Kraken leg and no snapshot
    tickets = []
    for lane, folder in (("R509", "xfund_eea_fwd"), ("R512", "xfund_eea3_fwd")):
        rows = csv_rows(Path(root) / "experiments" / folder / "journal" / "tickets.csv") or []
        for t in rows:
            if t.get("kind") == "replay":
                continue
            longs, shorts = t.get("long", ""), t.get("short", "")
            if "kraken" not in (longs, shorts) and t.get("venue") != "kraken":
                # R512 tickets may use a different layout; snapshots carry the lane
                pass
            run = parse_iso(t.get("run"))
            if run and run >= now - timedelta(hours=48) and ("kraken" in (longs, shorts)):
                tickets.append((lane, t.get("coin"), t.get("run")))
    snap_keys = {(r.get("lane"), r.get("coin"), r.get("run")) for r in snaps}
    missing = [f"{a} {b} {c}" for a, b, c in tickets if (a, b, c) not in snap_keys]
    if missing:
        out.append(problem(rid, "GAP", "Kraken tickets without snapshot: " + "; ".join(missing[:8]), venue))
    newest = None
    for r in snaps:
        t = parse_iso(r.get("run"))
        if t and (newest is None or t > newest):
            newest = t
    out.extend(flag_age(rid, venue, newest, now, rec.get("cadence_min", 1440), "snapshots.run"))
    return out


def last_deribit_digest(repo):
    path = Path(repo) / "experiments/recorders/journal/digests.csv"
    rows = csv_rows(path) or []
    last = None
    for r in rows:
        if str(r.get("path", "")).startswith("deribit_chain/"):
            last = r
    return last


def check_deribit_chain(rid, rec, roots, repo, now):
    venue = rec.get("venue", "")
    cadence = rec.get("cadence_min", 60)
    candidates = []
    branch_root = roots.get(rec.get("branch") or "")
    if branch_root:
        candidates.append(Path(branch_root) / "deribit_chain")
        candidates.append(Path(branch_root))
    candidates.append(Path(repo) / "data/recorders/deribit_chain")
    newest = None
    found_files = 0
    for folder in candidates:
        if not folder.exists():
            continue
        for p in folder.rglob("*"):
            if not p.is_file() or p.suffix not in {".parquet", ".csv", ".gz"}:
                continue
            found_files += 1
            # hour encoded as .../YYYY-MM-DD/HH.parquet
            try:
                hour = int(p.stem)
                day = datetime.fromisoformat(p.parent.name).replace(tzinfo=timezone.utc)
                t = day + timedelta(hours=hour)
                newest = t if newest is None or t > newest else newest
            except ValueError:
                continue
    if newest is not None:
        return flag_age(rid, venue, newest, now, cadence, "deribit_chain hour in the path")
    digest = last_deribit_digest(repo)
    if digest:
        then = parse_iso(digest.get("digested_utc"))
        detail = f"no live hourly snapshot; last digest {digest.get('path')} at {digest.get('digested_utc')}"
        return [problem(rid, "STALE", detail, venue)]
    return [problem(rid, "MISSING", "no Deribit chain snapshot on a data branch or in digests", venue)]


def minutes_saturday(now, holidays):
    monday = (now - timedelta(days=now.weekday())).replace(hour=6, minute=0, second=0, microsecond=0)
    start = monday - timedelta(hours=55 + 24 * (f"{monday - timedelta(days=3):%Y-%m-%d}" in holidays))
    end = monday + timedelta(days=1 if f"{monday:%Y-%m-%d}" in holidays else 0)
    # Before this weekend's Monday 06:00 the due file is the previous Saturday.
    if now < end and now.weekday() >= 5:
        monday = monday - timedelta(days=7)
        start = monday - timedelta(hours=55 + 24 * (f"{monday - timedelta(days=3):%Y-%m-%d}" in holidays))
        end = monday + timedelta(days=1 if f"{monday:%Y-%m-%d}" in holidays else 0)
    saturday = (monday - timedelta(days=2)).date()
    return saturday, start, end, monday


def check_xyz_minutes(rid, rec, root, now, cfg):
    venue = rec.get("venue", "")
    holidays = set(cfg.get("xyz_holidays", []))
    saturday, start, end, monday = minutes_saturday(now, holidays)
    folder = Path(root) / rec.get("dir", "minutes")
    path = folder / f"{saturday.isoformat()}.csv.gz"
    alert_h, alert_m = [int(x) for x in cfg.get("paris_minutes_alert", "09:30").split(":")]
    dead_h, dead_m = [int(x) for x in cfg.get("paris_minutes_deadline", "10:30").split(":")]
    # deadline morning is the Monday after the weekend, or Tuesday if Monday is a holiday
    deadline_day = monday.date()
    if f"{deadline_day.isoformat()}" in holidays:
        deadline_day = deadline_day + timedelta(days=1)
    offset = paris_offset(now)
    alert_utc = datetime(deadline_day.year, deadline_day.month, deadline_day.day, alert_h, alert_m, tzinfo=timezone.utc) - offset
    dead_utc = datetime(deadline_day.year, deadline_day.month, deadline_day.day, dead_h, dead_m, tzinfo=timezone.utc) - offset
    if now < end:
        return []
    exists = path.exists() and path.stat().st_size > 0
    if exists:
        rows = csv_rows(path)
        if not rows:
            return [problem(rid, "HEADER", f"{path.name} is empty or header-only", venue)]
        return []
    paris = to_paris(now)
    if now >= dead_utc:
        return [problem(rid, "MISSING", f"{path.name} missing after 10:30 Paris on {deadline_day}", venue)]
    if now >= alert_utc:
        return [problem(rid, "LATE", f"{path.name} still missing at {paris:%H:%M} Paris (deadline 10:30 Paris)", venue)]
    return []


SHARE_BAR_MS = 4 * 3_600_000
SHARE_WINDOW_START = "2026-11-11"
# Same host and instrument type as scripts/record_okx_xperp.py: X-Perp ids are FUTURES on eea.okx.com.
OKX_INSTRUMENTS = "https://eea.okx.com/api/v5/public/instruments?instType=FUTURES"


def read_share_header(path):
    """Read only the header line, to learn column names. No data row is read here."""
    with Path(path).open(newline="", encoding="utf-8") as f:
        line = f.readline()
    if not line:
        return []
    return next(csv.reader([line]))


def read_share_id_ts(path):
    """Yield (instId, ts_ms) only. Price, volume and dollar fields are discarded and never returned."""
    header = read_share_header(path)
    if "instId" not in header or "ts" not in header:
        return None
    i_id, i_ts = header.index("instId"), header.index("ts")
    out = []
    with Path(path).open(newline="", encoding="utf-8") as f:
        f.readline()
        for row in csv.reader(f):
            if len(row) <= max(i_id, i_ts):
                continue
            inst, raw_ts = row[i_id], row[i_ts]
            del row
            try:
                ts = int(float(raw_ts))
            except (TypeError, ValueError):
                continue
            if ts < 10**12:
                ts *= 1000
            out.append((inst, ts))
    return out


def read_share_universe(path):
    """Universe rows: coin, instId and first only."""
    rows = []
    with Path(path).open(newline="", encoding="utf-8") as f:
        for rec in csv.DictReader(f):
            rows.append({"coin": rec["coin"], "instId": rec["instId"], "first": rec["first"]})
    return rows


def last_share_recorder_run(now, slots, grace_min):
    """Latest twice-daily recorder slot whose grace has elapsed."""
    found = []
    for day_back in (0, 1, 2):
        day = (now - timedelta(days=day_back)).date()
        for slot in slots:
            hh, mm = (int(x) for x in slot.split(":"))
            t = datetime(day.year, day.month, day.day, hh, mm, tzinfo=timezone.utc)
            if t + timedelta(minutes=grace_min) <= now:
                found.append(t)
    return max(found) if found else None


def last_complete_share_bar(run_at, bar_ms=SHARE_BAR_MS):
    """Open time of the last 4h bar that had closed before the recorder run."""
    run_ms = int(run_at.timestamp() * 1000)
    return ((run_ms - bar_ms) // bar_ms) * bar_ms


def share_window_start_ms(first, floor_day):
    start = max(first, floor_day)
    day = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    return int(day.timestamp() * 1000)


def okx_instrument_states():
    """Public FUTURES listing: instId and state only. No price field is kept."""
    req = urllib.request.Request(OKX_INSTRUMENTS, headers={"User-Agent": "lab-research/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if str(payload.get("code")) != "0":
        raise RuntimeError(f"instruments code {payload.get('code')}")
    states = {}
    for item in payload.get("data") or []:
        inst = item.get("instId")
        if inst:
            states[inst] = item.get("state")
    # An empty page, or a page with no X-Perp ids, is a failed read. A real delisting
    # removes some ids; it does not empty the X-Perp listing.
    if not states or not any("XPERP" in inst for inst in states):
        raise RuntimeError("empty listing")
    return states


def check_okx_share_4h(rid, rec, root, now, repo):
    """Per-contract 4h gap counts for R1429. Reads only instId and ts from share_4h. Never a price."""
    venue = rec.get("venue", "")
    folder = Path(root) / rec.get("dir", "share_4h")
    universe_path = Path(repo) / rec.get("universe", "experiments/resting_okx_fwd/universe.csv")
    if not universe_path.is_file():
        return [problem(rid, "MISSING", "universe list is missing", venue)]
    if not folder.is_dir():
        return [problem(rid, "MISSING", "share_4h folder is missing", venue)]
    files = sorted(folder.glob("*.csv"))
    if not files:
        return [problem(rid, "MISSING", "share_4h has no monthly csv", venue)]

    slots = rec.get("recorder_slots_utc") or ["02:37", "14:37"]
    grace = int(rec.get("recorder_grace_min", 120))
    run_at = last_share_recorder_run(now, slots, grace)
    if run_at is None:
        return [problem(rid, "MISSING", "no completed share recorder slot yet", venue)]
    last_open = last_complete_share_bar(run_at)
    floor_day = rec.get("window_start", SHARE_WINDOW_START)

    seen = {}
    for path in files:
        got = read_share_id_ts(path)
        if got is None:
            return [problem(rid, "HEADER", f"{path.name} header has no instId or ts", venue)]
        for inst, ts in got:
            seen.setdefault(inst, set()).add(ts)

    universe = read_share_universe(universe_path)
    problems = []
    absent = []
    gap_contracts = 0
    missing_bars = 0
    stopped = 0
    listing = None
    listing_error = None

    def listing_states():
        nonlocal listing, listing_error
        if listing is None and listing_error is None:
            try:
                listing = okx_instrument_states()
            except (RuntimeError, urllib.error.URLError, OSError, ValueError, TimeoutError) as e:
                listing_error = str(e) or type(e).__name__
                listing = {}
        return listing

    for row in universe:
        inst, coin = row["instId"], row["coin"]
        have = seen.get(inst) or set()
        if not have:
            absent.append(coin)
            continue
        start_ms = share_window_start_ms(row["first"], floor_day)
        expected = []
        t = start_ms
        if t % SHARE_BAR_MS:
            t = ((t + SHARE_BAR_MS - 1) // SHARE_BAR_MS) * SHARE_BAR_MS
        while t <= last_open:
            expected.append(t)
            t += SHARE_BAR_MS
        missing = [t for t in expected if t not in have]
        if not missing:
            continue
        last_have = max(have)
        trailing = [t for t in missing if t > last_have]
        interior = [t for t in missing if t <= last_have]
        # Trailing holes are a delisting only when the public listing confirms it.
        # A live contract, or a failed listing call, stays an actionable gap.
        if trailing and not interior:
            states = listing_states()
            state = states.get(inst)
            confirmed = listing_error is None and (inst not in states or state != "live")
            if confirmed:
                stopped += 1
                since = datetime.fromtimestamp(trailing[0] / 1000.0, timezone.utc)
                shown = "absent" if inst not in states else state
                problems.append(problem(
                    rid, "STOPPED",
                    f"{coin}: stopped since {since:%Y-%m-%d}, state {shown}",
                    venue,
                ))
                continue
        gap_contracts += 1
        missing_bars += len(missing)
        problems.append(problem(
            rid, "GAP",
            f"{coin}: {len(missing)} missing 4h bars since {datetime.fromtimestamp(start_ms / 1000.0, timezone.utc):%Y-%m-%d}",
            venue,
        ))
    if listing_error:
        problems.append(problem(rid, "GAP", f"instruments endpoint failed ({listing_error}); trailing holes counted as gaps", venue))
    if absent:
        problems.append(problem(rid, "MISSING", f"{len(absent)} contracts absent entirely: {', '.join(absent)}", venue))
    # Counts only. No price, return, high, low or volume.
    summary = (
        f"{len(universe)} contracts, {len(absent)} absent, {gap_contracts} with gaps, "
        f"{missing_bars} missing bars, {stopped} stopped"
    )
    if problems:
        problems.insert(0, problem(rid, "GAP" if (absent or gap_contracts) else "STOPPED", summary, venue))
    return problems


def check_bundle(rid, rec, root, now, lookback, cfg, repo, roots):
    out = []
    for sub in rec.get("checks", []):
        merged = dict(rec)
        merged.update(sub)
        merged["id"] = rid
        out.extend(run_check(rid, merged, root, now, lookback, cfg, repo, roots))
    return out


def run_check(rid, rec, root, now, lookback, cfg, repo, roots):
    kind = rec.get("check")
    if kind == "hourly_gz":
        return check_hourly_gz(rid, rec, root, now, lookback)
    if kind == "heard_minutes":
        return check_heard_minutes(rid, rec, root, now, cfg)
    if kind == "csv_day_hours":
        return check_csv_day_hours(rid, rec, root, now, lookback)
    if kind == "json_utc":
        return check_json_utc(rid, rec, root, now)
    if kind == "json_hour":
        return check_json_hour(rid, rec, root, now)
    if kind == "append_csv":
        return check_append_csv(rid, rec, root, now)
    if kind == "daily_csv":
        return check_daily_csv(rid, rec, root, now)
    if kind == "csv_last_ms":
        return check_csv_last_ms(rid, rec, root, now)
    if kind == "hl_funding":
        return check_hl_funding(rid, rec, root, now, lookback)
    if kind == "ticks":
        return check_ticks(rid, rec, root, now, lookback)
    if kind == "carry":
        return check_carry(rid, rec, root, now)
    if kind == "r514":
        return check_r514(rid, rec, root, now)
    if kind == "deribit_chain":
        return check_deribit_chain(rid, rec, roots, repo, now)
    if kind == "xyz_minutes":
        return check_xyz_minutes(rid, rec, root, now, cfg)
    if kind == "okx_share_4h":
        return check_okx_share_4h(rid, rec, root, now, repo)
    if kind == "bundle":
        return check_bundle(rid, rec, root, now, lookback, cfg, repo, roots)
    return [problem(rid, "MISSING", f"unknown check {kind}", rec.get("venue", ""))]


def recorder_root(rec, repo, roots):
    if rec.get("root") == "repo":
        return Path(repo)
    branch = rec.get("branch")
    if branch and branch in roots:
        return Path(roots[branch])
    if rec.get("optional_branch"):
        return Path(roots.get(branch, repo))
    return Path(roots.get(branch, repo))


def check_recorders(cfg, repo, roots, now, mode):
    lookback = int(cfg.get("lookback_hours", 48))
    problems = []
    reports = []
    for rec in cfg["recorders"]:
        if mode == "hourly" and not rec.get("hourly"):
            continue
        rid = rec["id"]
        root = recorder_root(rec, repo, roots)
        found = run_check(rid, rec, root, now, lookback, cfg, repo, roots)
        reports.append({"id": rid, "venue": rec.get("venue", ""), "problems": found})
        problems.extend(found)
    return problems, reports


def gh_api(path, token, method="GET", body=None):
    url = "https://api.github.com" + path
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub API {method} {path} -> {e.code}: {err[:300]}") from e


def check_runs(cfg, now, token, repo):
    if not token:
        return []
    problems = []
    queued_h = float(cfg.get("queued_hours", 6))
    lookback_h = float(cfg.get("failure_lookback_hours", 48))
    seen = set()
    current_run = os.environ.get("GITHUB_RUN_ID", "")
    watched = list(cfg["recorders"]) + list(cfg.get("watch_workflows") or [])
    infra = {"timed_out", "startup_failure"}
    for rec in watched:
        wf = rec.get("workflow_file")
        if not wf or wf in seen:
            continue
        seen.add(wf)
        name = rec.get("workflow_name") or wf
        timeout = int(rec.get("timeout_minutes", 60))
        data = gh_api(f"/repos/{repo}/actions/workflows/{wf}/runs?per_page=100", token)
        runs = data.get("workflow_runs") or []
        fail_set = infra if rec.get("infrastructure_failures_only") else FAILED
        for run in runs:
            if current_run and str(run.get("id")) == str(current_run):
                continue
            created = parse_iso(run.get("created_at"))
            status = run.get("status")
            rid = rec["id"]
            venue = rec.get("venue", "")
            url = run.get("html_url", "")
            if status == "in_progress" and created and age_min(created, now) > timeout + 30:
                problems.append(problem(rid, "STUCK", f"{name} run {run.get('id')} in progress {age_min(created, now):.0f} min {url}", venue))
        finished = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") not in ("cancelled", "skipped")
                    and not (current_run and str(r.get("id")) == str(current_run))]
        if finished:
            last = finished[0]
            if last.get("conclusion") in fail_set:
                problems.append(problem(rec["id"], "FAILED", f"{name} last run {last.get('conclusion')} {last.get('html_url')}", rec.get("venue", "")))
            for run in finished:
                created = parse_iso(run.get("created_at"))
                if created and created >= now - timedelta(hours=lookback_h) and run.get("conclusion") in fail_set:
                    if run is last:
                        continue
                    problems.append(problem(rec["id"], "FAILED", f"{name} failed {run.get('created_at')} {run.get('html_url')}", rec.get("venue", "")))
    # queued flow-paper runs may sit outside the last 20 of a busy workflow; ask the queued list too
    queued = gh_api(f"/repos/{repo}/actions/runs?status=queued&per_page=50", token)
    for run in queued.get("workflow_runs") or []:
        created = parse_iso(run.get("created_at"))
        if created and age_min(created, now) > queued_h * 60:
            problems.append(problem("workflow", "STUCK", f"{run.get('name')} run {run.get('id')} queued {age_min(created, now)/60:.1f} h {run.get('html_url')}", ""))
    return problems


def format_report(problems, reports, now, mode):
    lines = [f"# Data health {now:%Y-%m-%d %H:%M} UTC ({mode})", ""]
    if not problems:
        lines.append("All checked recorders are healthy.")
        return "\n".join(lines) + "\n"
    lines.append(f"{len(problems)} problem(s):")
    lines.append("")
    by = {}
    for p in problems:
        by.setdefault(p["id"], []).append(p)
    for rid, items in by.items():
        venue = items[0].get("venue") or ""
        lines.append(f"## {rid}" + (f" ({venue})" if venue else ""))
        for p in items:
            lines.append(f"- **{p['kind']}**: {p['detail']}")
        lines.append("")
    return "\n".join(lines)


def sync_issue(cfg, problems, report, token, repo):
    label = cfg.get("issue_label", "data-health")
    title = cfg.get("issue_title", "[data-health] recorder watchdog")
    try:
        gh_api(f"/repos/{repo}/labels/{label}", token)
    except RuntimeError:
        try:
            gh_api(f"/repos/{repo}/labels", token, "POST", {"name": label, "color": "B60205", "description": "Recorder watchdog"})
        except RuntimeError:
            pass
    issues = gh_api(f"/repos/{repo}/issues?labels={label}&state=open&per_page=20", token)
    open_issues = [i for i in issues if "pull_request" not in i]
    body = report + "\nThis issue is updated by `.github/workflows/data-health.yml`.\n"
    if problems:
        if open_issues:
            issue = open_issues[0]
            gh_api(f"/repos/{repo}/issues/{issue['number']}", token, "PATCH", {"title": title, "body": body})
            gh_api(f"/repos/{repo}/issues/{issue['number']}/comments", token, "POST", {"body": f"Watchdog update: {len(problems)} problem(s)."})
            return issue.get("html_url")
        created = gh_api(f"/repos/{repo}/issues", token, "POST", {"title": title, "body": body, "labels": [label]})
        return created.get("html_url")
    if open_issues:
        issue = open_issues[0]
        gh_api(f"/repos/{repo}/issues/{issue['number']}/comments", token, "POST", {"body": "All checked recorders are healthy again. Closing."})
        gh_api(f"/repos/{repo}/issues/{issue['number']}", token, "PATCH", {"state": "closed"})
        return issue.get("html_url")
    return None


def git_fetch_branch(repo, branch):
    import subprocess
    r = subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", branch], cwd=repo, capture_output=True, text=True)
    return r.returncode == 0


def extract_branch(repo, branch, dest, paths):
    import subprocess
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "archive", "--format=tar", f"origin/{branch}"]
    if paths:
        cmd.extend(paths)
    r = subprocess.run(cmd, cwd=repo, capture_output=True)
    if r.returncode != 0:
        return False
    with tarfile.open(fileobj=io.BytesIO(r.stdout), mode="r:") as tar:
        try:
            tar.extractall(dest, filter="data")
        except TypeError:
            tar.extractall(dest)
    return True


def materialize(cfg, repo, dest):
    roots = {}
    branches = {}
    for rec in cfg["recorders"]:
        b = rec.get("branch")
        if not b:
            continue
        branches.setdefault(b, set()).update(rec.get("extract") or [])
    for branch, paths in branches.items():
        if not git_fetch_branch(repo, branch):
            continue
        target = Path(dest) / branch.replace("/", "_")
        extract_branch(repo, branch, target, sorted(paths) if paths else None)
        roots[branch] = str(target)
    return roots


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--mode", choices=("hourly", "full"), default="full")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--roots", default="")
    ap.add_argument("--github", action="store_true")
    ap.add_argument("--now", default="")
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    now = parse_now(a.now)
    repo = Path(a.repo)
    tmp = None
    roots = {}
    if a.roots:
        roots = json.loads(Path(a.roots).read_text(encoding="utf-8"))
    elif a.fetch:
        tmp = tempfile.TemporaryDirectory(prefix="data-health-")
        roots = materialize(cfg, repo, tmp.name)
    problems, reports = check_recorders(cfg, repo, roots, now, a.mode)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "SaikiK12/T")
    if a.github or token:
        try:
            problems.extend(check_runs(cfg, now, token, gh_repo))
        except RuntimeError as e:
            problems.append(problem("workflow", "FAILED", str(e)))
    report = format_report(problems, reports, now, a.mode)
    sys.stdout.write(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        Path(summary).write_text(report, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps({"problems": problems, "reports": reports}, indent=2), encoding="utf-8")
    actionable = [p for p in problems if p.get("kind") != "STOPPED"]
    if a.github and token:
        try:
            sync_issue(cfg, actionable, report, token, gh_repo)
        except RuntimeError as e:
            sys.stderr.write(str(e) + "\n")
            return 1
    if tmp:
        tmp.cleanup()
    return 1 if actionable else 0


if __name__ == "__main__":
    sys.exit(main())
