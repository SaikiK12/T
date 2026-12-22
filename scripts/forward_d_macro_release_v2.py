"""R754 d_macro_release_fwd_v2: R750 d_macro_release_v1 trial T1 (continuation after a US CPI, payrolls or FOMC
release) read forward on releases after its freeze, as an exploratory paper monitor
(experiments/d_macro_release_fwd_v2/PREREG.md). Supersedes R753 (experiments/d_macro_release_fwd, runner
scripts/forward_d_macro_release.py) before R753's first event; the rule, window, read date and costs are R753's.
What changed against R753's runner, after review v1 of 2026-12-21:
  - a file that keeps failing (HTTP error other than 404, network error, checksum mismatch) no longer stops the run:
    that event waits, the other events go on, the run exits 1 at the end so the workflow shows it, and once the file's
    7-day grace has passed the coin is ticketed `missing` (file status error or bad_checksum);
  - a file whose Binance .CHECKSUM is not out waits inside the grace like the file itself; past the grace it is used
    with checksum `none published`, and status.json and the read count such files;
  - a release absent from a later schedule capture of its own type and year, taken before it, is dropped (an FOMC
    meeting moved into another month, or a cancelled release), listed in status.json and the read; the calendar
    check also appends a capture that only removes a release;
  - the read computes everything before it creates results/.read_started, so a read-time exception leaves no marker
    and the next run retries the read (the same journal gives the same read);
  - retry sleeps go through SLEEP so the tests do not wait.

The rule is R750's, imported unchanged from scripts/run_d_macro_release.py (frozen in R750's PREREG, sha 60624740...):
signal r0 = ln(close of minute t0+14 / open of minute t0) per coin (BTCUSDT, ETHUSDT, SOLUSDT, Binance USD-M perps),
side = sign(r0), entry at the open of minute t0+16, exit at the open of minute t0+256, 12 bp a coin round trip at 1x;
the event return is the mean over the coins that trade; placebos at the same New York clock 7 and 14 days earlier on
non-release days. Only T1 is read.

Events: every scheduled CPI, NFP and FOMC release with t0 in [START, END). Calendar: FOMC from the committed
research/intake/macro_calendar_20261221/releases.csv; CPI and NFP 2027 from research/intake/bls_schedule_20261221/
releases_2027.csv (BLS schedule pages via the Wayback Machine, 2026-12-13/14). Each run also checks the latest BLS
schedule pages (live bls.gov, else the newest Wayback capture) and the live Fed calendar page, and appends their rows
to journal/calendar_checks.csv; a release whose date moved is traded at the date of the latest capture taken before
it (the schedule is public before the release). A failed check is printed and never blocks the tickets.

Prices: Binance's public daily 1m kline zips (data.binance.vision, no key; fapi REST answers 451 on US runners), each
checked against Binance's CHECKSUM, into a work folder outside the repo. A ticket is written once all files of the
event's clock times are out: the event day and the next one (the 24 h horizon), for the event and its placebos. A
file still missing PUBLISH_GRACE_D days after its day ends makes that coin absent at that clock (status missing).

Journal (append-only, one row per clock and coin, never rewritten): journal/tickets.csv; file receipts:
journal/files.csv; calendar captures: journal/calendar_checks.csv. results/status.json holds counts only (no PnL).
The read runs once on or after READ_AT (results/.read_started blocks a second): R750's trial_stats and decide() on
the forward events, plus lab.gate.go_real on the 2x event nets, into results/read.json.

usage: python scripts/forward_d_macro_release_v2.py run [--now YYYY-MM-DDTHH:MMZ]   (daily: tickets, then the read)
       python scripts/forward_d_macro_release_v2.py status
       python scripts/forward_d_macro_release_v2.py power
       python scripts/forward_d_macro_release_v2.py intake DIR      (BLS 2027 schedule from the Wayback Machine)
       python scripts/forward_d_macro_release_v2.py replay T0_UTC OUTDIR   (one past event through the forward path)
exit 1 from run when a file error made an event wait (the tickets that could be written are written first).
env: D_MACRO_FWD_WORKDIR = folder for the daily zips (default /tmp/d_macro_fwd_data)
"""
import csv
import gzip
import hashlib
import html as htmllib
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_d_macro_release as P  # noqa: E402  R750's frozen rule

LANE = ROOT / "experiments" / "d_macro_release_fwd_v2"
PARENT_PREREG = ROOT / "experiments" / "d_macro_release_v1" / "PREREG.md"
PARENT_SHA = "606247403e9253ed2ea98c143582c6a5189b7014950eade3569eafa25ede3905"
FROZEN_CAL = ROOT / "research" / "intake" / "macro_calendar_20261221" / "releases.csv"
BLS_2027 = ROOT / "research" / "intake" / "bls_schedule_20261221" / "releases_2027.csv"

M, D = P.M, P.D
START = "2026-12-22T00:00:00Z"                   # the day after the freeze (2026-12-21)
END = "2027-12-11T00:00:00Z"                     # t0 < END: the last listed 2027 release is CPI 2027-12-10
READ_AT = "2027-12-20T00:00:00Z"                 # every file of the last event is out by then (grace included)
WINDOW_DAYS = 354                                # 2026-12-22 .. 2027-12-10 inclusive, for the bp/day line
PUBLISH_GRACE_D = 7
TRIAL = "T1"
LAST_MIN = P.ENTRY + max(P.HOLD, *P.SECONDARY)   # the latest minute a clock reads: t0 + 1456

KLINE_URL = "https://data.binance.vision/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{day}.zip"
BLS_PAGES = {"CPI": "https://www.bls.gov/schedule/news_release/cpi.htm",
             "NFP": "https://www.bls.gov/schedule/news_release/empsit.htm"}
CDX = "https://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=-3&filter=statuscode:200"
WAYBACK = "https://web.archive.org/web/{ts}id_/{url}"
FOMC_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
UA = "curl/8.5.0"
NY = P.NY

TICKET_COLS = ["written_utc", "kind", "event_t0_utc", "types", "weeks_before", "clock_utc", "coin", "status",
               "r0_bp", "side", "entry_open", "exit_open", "ret_60_bp", "ret_240_bp", "ret_1440_bp", "gross_bp",
               "net1_bp", "net2_bp", "net3_bp", "fp_outcome", "fp_gross_bp"]
FILE_COLS = ["written_utc", "day", "coin", "url", "status", "sha256", "checksum"]
CAL_COLS = ["checked_utc", "snapshot_utc", "source_url", "event_type", "reference_period", "release_ts_utc"]
BLS_COLS = ["event_type", "reference_period", "release_ts_utc", "release_local", "source_url", "source_detail",
            "snapshot_utc"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


SLEEP = time.sleep


class NotYet(Exception):
    """A file of a clock is not published yet and is still inside its grace: the event waits for a later run."""


class FileError(NotYet):
    """A file failed (HTTP error other than 404, network error, checksum mismatch) inside its grace: the event waits
    like NotYet, and the run reports an error at the end."""


def ms(iso):
    return P._ms(iso)


def iso(t):
    return datetime.fromtimestamp(t / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def day_str(t):
    return time.strftime("%Y-%m-%d", time.gmtime(t // 1000))


# ---- calendar -------------------------------------------------------------------------------------------------------

def parse_bls_schedule(page, event_type, source_url, snapshot_utc):
    """Rows from a BLS release-schedule page ('Reference Month Release Date Release Time' table)."""
    import pandas as pd
    text = re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", page)))
    pat = (r"(%s) (\d{4}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.? (\d{1,2}), (\d{4}) (\d{1,2}):(\d{2}) "
           r"(AM|PM)" % "|".join(MONTHS))
    rows = []
    for m in re.finditer(pat, text):
        ref = f"{m.group(2)}-{MONTHS.index(m.group(1)) + 1:02d}"
        mon = [x[:3] for x in MONTHS].index(m.group(3)) + 1
        hh = int(m.group(6)) % 12 + (12 if m.group(8) == "PM" else 0)
        local = pd.Timestamp(int(m.group(5)), mon, int(m.group(4)), hh, int(m.group(7))).tz_localize(NY)
        rows.append({"event_type": event_type, "reference_period": ref,
                     "release_ts_utc": local.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "release_local": local.strftime("%Y-%m-%dT%H:%M%z"), "source_url": source_url,
                     "source_detail": f"BLS schedule page, {m.group(0)}", "snapshot_utc": snapshot_utc})
    return rows


def fomc_page_rows(page, snapshot_utc):
    """2027+ FOMC statement rows from the live Fed calendar page (parser of scripts/fetch_release_calendar.py)."""
    from scripts import fetch_release_calendar as C
    rows, _, _ = C.fomc_rows({y: v for y, v in C.parse_fomc(page).items() if y >= 2027}, [], [])
    return [{**r, "snapshot_utc": snapshot_utc} for r in rows]


def read_csv(path):
    if not Path(path).exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _year(t):
    return time.gmtime(t // 1000).tm_year


def captures(rows):
    """{(event_type, snap ms): {reference_period: t0 ms}}: each schedule capture (one source page at one time)."""
    out = {}
    for r in rows:
        if r["event_type"] in P.SCHEDULED and r["release_ts_utc"]:
            cap = out.setdefault((r["event_type"], ms(r["snapshot_utc"])), {})
            cap[r["reference_period"]] = ms(r["release_ts_utc"])
    return out


def absent_later(kind, key, snap, t0, caps):
    """The snapshot (ms) of the first capture of `kind` taken after `snap` and before t0 that lists releases in t0's
    year but not `key`, or None. Such a capture removed the release, or moved it to another key (an FOMC meeting
    moved into another month)."""
    for (k, s), listed in sorted(caps.items(), key=lambda x: x[0][1]):
        if k == kind and snap < s < t0 and key not in listed and any(_year(t) == _year(t0) for t in listed.values()):
            return s
    return None


def load_calendar(lane=None, frozen=None, bls=None):
    """(events, release_dates, dropped). Records: the frozen calendar (snapshot 0), the BLS 2027 file and the lane's
    calendar checks. For each (event_type, reference_period) the record used is the one from the latest capture taken
    before its own listed release time; it is dropped if a later capture of the same type, taken before that time and
    listing that year, does not hold it. events: [{t0, types}] with t0 in [START, END); release_dates as R750's (a
    dropped release's day stays a release day for the placebos); dropped: [{event_type, reference_period, t0,
    absent_from}] in the window."""
    from datetime import date, timedelta
    lane, frozen, bls = lane or LANE, frozen or FROZEN_CAL, bls or BLS_2027
    recs = []
    for r in read_csv(frozen):
        recs.append({**r, "snap": 0})
    later = read_csv(bls) + read_csv(Path(lane) / "journal" / "calendar_checks.csv")
    for r in later:
        recs.append({**r, "snap": ms(r["snapshot_utc"])})
    caps = captures(later)
    best, release_dates = {}, set()
    for r in recs:
        kind = r["event_type"]
        if kind == P.UNSCHEDULED:
            d = date.fromisoformat(r["release_local"][:10])
            release_dates.update({d, d + timedelta(days=1)})
            continue
        if kind not in P.SCHEDULED or not r["release_ts_utc"]:
            continue
        t0 = ms(r["release_ts_utc"])
        if r["snap"] >= t0:
            continue                             # a capture taken after the release says nothing ahead of it
        key = (kind, r["reference_period"])
        if key not in best or r["snap"] >= best[key][0]:
            best[key] = (r["snap"], t0)
    lo, hi = ms(START), ms(END)
    by_ts, dropped = {}, []
    for (kind, ref), (snap, t0) in sorted(best.items()):
        release_dates.add(P._ny_date(t0))
        if not lo <= t0 < hi:
            continue
        gone = absent_later(kind, ref, snap, t0, caps)
        if gone is not None:
            dropped.append({"event_type": kind, "reference_period": ref, "t0": iso(t0), "absent_from": iso(gone)})
            continue
        by_ts.setdefault(t0, set()).add(kind)
    events = [{"t0": t0, "types": "+".join(sorted(k))} for t0, k in sorted(by_ts.items())]
    return events, release_dates, dropped


# ---- network --------------------------------------------------------------------------------------------------------

def _default_opener(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120)


def get(url, opener=_default_opener, tries=4):
    """Bytes (gzip bodies decompressed), or None on a 404. Other errors retry, then raise."""
    for k in range(tries):
        try:
            with opener(url) as r:
                body = r.read()
            return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if k == tries - 1:
                raise
        SLEEP(2 ** k)


def latest_capture(url, opener=_default_opener):
    """(timestamp, body) of the newest Wayback capture of url with status 200."""
    rows = json.loads(get(CDX.format(url=url.replace("https://", "")), opener).decode())
    ts = max(r[1] for r in rows[1:])
    return ts, get(WAYBACK.format(ts=ts, url=url), opener)


def wayback_utc(ts):
    return f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}T{ts[8:10]}:{ts[10:12]}:{ts[12:14]}Z"


def check_calendar(lane, now, opener=_default_opener):
    """Append rows of new schedule captures to journal/calendar_checks.csv. Returns printable notes; never raises."""
    path = Path(lane) / "journal" / "calendar_checks.csv"
    seen = {(r["source_url"], r["snapshot_utc"]) for r in read_csv(path)}
    new, notes = [], []
    for kind, url in BLS_PAGES.items():
        try:
            body, snap, src = None, iso(now)[:-1] + ":00Z", url
            try:
                body = get(url, opener, tries=1)
            except Exception as e:                # bls.gov answers 403 to scripts: fall back on the archive
                notes.append(f"{url}: {e}; trying the Wayback Machine")
            if not body:
                ts, body = latest_capture(url, opener)
                snap, src = wayback_utc(ts), WAYBACK.format(ts=ts, url=url)
            if (src, snap) in seen:
                continue
            rows = parse_bls_schedule(body.decode("utf-8", "replace"), kind, url, snap)
            if not rows:
                raise ValueError("no schedule row parsed")
            new += [{"checked_utc": iso(now), "snapshot_utc": snap, "source_url": src, "event_type": r["event_type"],
                     "reference_period": r["reference_period"], "release_ts_utc": r["release_ts_utc"]} for r in rows]
        except Exception as e:
            notes.append(f"calendar check {kind} failed: {e}")
    try:
        snap = iso(now)[:-1] + ":00Z"
        if (FOMC_URL, snap) not in seen:
            body = get(FOMC_URL, opener)
            rows = fomc_page_rows(body.decode("utf-8", "replace"), snap)
            if not rows:
                raise ValueError("no 2027 meeting parsed")
            new += [{"checked_utc": iso(now), "snapshot_utc": snap, "source_url": FOMC_URL,
                     "event_type": r["event_type"], "reference_period": r["reference_period"],
                     "release_ts_utc": r["release_ts_utc"]} for r in rows]
    except Exception as e:
        notes.append(f"calendar check FOMC failed: {e}")
    if new:
        changed = _changes(lane, new)
        if changed:
            append_rows(path, CAL_COLS, new)
            notes.append(f"calendar: {len(new)} rows appended, {len(changed)} differ: {changed[:6]}")
        else:
            notes.append("calendar: captures agree with the schedule in use; nothing appended")
    return notes


def _changes(lane, rows):
    """What a new capture changes against the schedule in use: rows whose release time differs from the newest record
    held for the same release (a new release month counts too), and releases still to come in a year the capture
    lists that the capture no longer holds, as (type, period, 'removed'). Only such a capture is worth appending."""
    latest = {}
    recs = [{**r, "snapshot_utc": "0"} for r in read_csv(FROZEN_CAL)]
    held = read_csv(BLS_2027) + read_csv(Path(lane) / "journal" / "calendar_checks.csv")
    recs += held
    for r in recs:
        if r["event_type"] in P.SCHEDULED and r["release_ts_utc"]:
            key = (r["event_type"], r["reference_period"])
            snap = 0 if r["snapshot_utc"] == "0" else ms(r["snapshot_utc"])
            if key not in latest or snap >= latest[key][0]:
                latest[key] = (snap, r["release_ts_utc"])
    out = [(r["event_type"], r["reference_period"], r["release_ts_utc"]) for r in rows
           if latest.get((r["event_type"], r["reference_period"]), (0, None))[1] != r["release_ts_utc"]]
    caps = captures(held)
    for (kind, snap), listed in captures(rows).items():
        years = {_year(t) for t in listed.values()}
        for (k, ref), (s, ts) in sorted(latest.items()):
            t0 = ms(ts)
            if k != kind or ref in listed or t0 <= snap or _year(t0) not in years:
                continue
            if absent_later(kind, ref, s, t0, caps) is None:     # not already removed by an earlier capture
                out.append((kind, ref, "removed"))
    return out


def append_rows(path, cols, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


# ---- prices ---------------------------------------------------------------------------------------------------------

def days_of(t):
    """UTC day starts (ms) a clock time reads: minutes t .. t + LAST_MIN."""
    return list(range((t // D) * D, ((t + LAST_MIN * M) // D) * D + 1, D))


def fetch_day(sym, d, workdir, now, opener=_default_opener):
    """(path or None, receipt). None = no usable file past its grace (status missing, error or bad_checksum).
    Raises NotYet before the file is due or while it (or its .CHECKSUM) is unpublished inside its grace, and
    FileError when it fails inside its grace."""
    if now < d + D:
        raise NotYet(f"{sym} {day_str(d)} has not ended")
    url = KLINE_URL.format(sym=sym, day=day_str(d))
    dest = Path(workdir) / url.rsplit("/", 1)[1]
    in_grace = now < d + D + PUBLISH_GRACE_D * D

    def gone(status, sha=""):
        return None, {"day": day_str(d), "coin": sym, "url": url, "status": status, "sha256": sha, "checksum": ""}
    if not dest.exists():
        try:
            body = get(url, opener)
            ck = get(url + ".CHECKSUM", opener) if body is not None else None
        except Exception as e:                   # anything but a 404, after get()'s retries
            if in_grace:
                raise FileError(f"{url}: {type(e).__name__}: {e}")
            return gone("error")
        if body is None:
            if in_grace:
                raise NotYet(f"{url} not published yet")
            return gone("missing")
        want = ck.decode().split()[0] if ck else ""
        got = hashlib.sha256(body).hexdigest()
        if want and want != got:
            if in_grace:
                raise FileError(f"{url}: sha256 {got} != Binance's CHECKSUM {want}")
            return gone("bad_checksum", got)
        if not want and in_grace:
            raise NotYet(f"{url}.CHECKSUM not published yet")
        dest.parent.mkdir(parents=True, exist_ok=True)
        (dest.parent / (dest.name + ".CHECKSUM.txt")).write_text(want)
        dest.write_bytes(body)
    want = (dest.parent / (dest.name + ".CHECKSUM.txt"))
    return dest, {"day": day_str(d), "coin": sym, "url": url, "status": "ok",
                  "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                  "checksum": "match" if want.exists() and want.read_text() else "none published"}


def parse_zip(path):
    """(t, open, high, low, close) arrays from a Binance UM daily 1m kline zip (header line optional)."""
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0]).decode()
    lines = [x for x in raw.splitlines() if x.strip()]
    if lines and not re.match(r"^\s*-?\d", lines[0]):
        lines = lines[1:]
    a = np.array([[float(v) for v in x.split(",")[:5]] for x in lines]) if lines else np.zeros((0, 5))
    t = a[:, 0].astype(np.int64)
    t = np.where(t > 10**14, t // 1000, t)
    return t, a[:, 1], a[:, 2], a[:, 3], a[:, 4]


def klines_for(t, workdir, now, receipts, opener=_default_opener):
    """{sym: k} in R750's format for the days clock t reads; a coin whose file is missing past grace is left out."""
    out = {}
    for sym in P.COINS:
        parts = []
        for d in days_of(t):
            path, rec = fetch_day(sym, d, workdir, now, opener)
            receipts[rec["url"]] = rec
            if path is None:
                parts = None
                break
            parts.append(parse_zip(path))
        if not parts:
            continue
        cols = [np.concatenate([p[i] for p in parts]) for i in range(5)]
        order = np.argsort(cols[0], kind="stable")
        t_, o, h, lo, c = (x[order] for x in cols)
        keep = np.concatenate([[True], np.diff(t_) > 0])
        out[sym] = {"t": t_[keep], "open": o[keep], "high": h[keep], "low": lo[keep], "close": c[keep],
                    "start": ms(P.COIN_START[sym] + "T00:00:00Z")}
    return out


def clock_rows(kind, event, wk, t, klines, written):
    """One ticket row per coin at clock t, with R750's measures and T1's side and nets."""
    coins = P.measure(klines, t)
    rows = []
    for sym in P.COINS:
        base = {"written_utc": written, "kind": kind, "event_t0_utc": iso(event["t0"]), "types": event["types"],
                "weeks_before": wk, "clock_utc": iso(t), "coin": sym}
        if sym not in klines:
            rows.append({**base, "status": "missing"})
            continue
        c = coins.get(sym)
        if c is None:
            rows.append({**base, "status": "absent"})   # a minute of the signal or the 4 h exit is not in the file
            continue
        k = klines[sym]
        s = P.side_of(c["r0"], TRIAL)
        fp = c.get(f"fp_{TRIAL}")
        g = s * c["ret_240"] if s else None
        rows.append({**base, "status": "ok", "r0_bp": P._bp(c["r0"]), "side": s,
                     "entry_open": k["open"][P.bar(k, t + P.ENTRY * M)],
                     "exit_open": k["open"][P.bar(k, t + (P.ENTRY + P.HOLD) * M)],
                     "ret_60_bp": _b(c["ret_60"]), "ret_240_bp": _b(c["ret_240"]), "ret_1440_bp": _b(c["ret_1440"]),
                     "gross_bp": _b(g), **{f"net{x}_bp": _b(None if g is None else g - x * P.COST_RT)
                                           for x in (1, 2, 3)},
                     "fp_outcome": fp[0] if fp else "", "fp_gross_bp": _b(fp[1]) if fp else ""})
    return rows


def _b(x):
    v = P._bp(x) if x is not None else None
    return "" if v is None else v


def ticket_event(event, release_dates, workdir, now, written, opener=_default_opener):
    """(rows, receipts) for one event and its placebos, or raises NotYet."""
    receipts, rows = {}, []
    clocks = [("event", "", event["t0"])] + [("placebo", w, t) for w, t in P.placebo_times(event["t0"], release_dates)]
    loaded = [(kind, w, t, klines_for(t, workdir, now, receipts, opener)) for kind, w, t in clocks]
    for kind, w, t, kl in loaded:
        rows += clock_rows(kind, event, w, t, kl, written)
    return rows, [{**r, "written_utc": written} for r in receipts.values()]


# ---- run ------------------------------------------------------------------------------------------------------------

def check_hashes(prereg):
    return P.check_hashes(prereg)


def run(now, workdir, lane=LANE, opener=_default_opener, verify_prereg=True, calendar=True):
    """Tickets for every due event not yet in the journal, then the read if due. Returns printable lines."""
    lane = Path(lane)
    if verify_prereg:
        from lab.prereg import verify
        verify(lane / "PREREG.md")
        check_hashes(lane / "PREREG.md")
        if hashlib.sha256(PARENT_PREREG.read_bytes()).hexdigest() != PARENT_SHA:
            raise SystemExit("R750's PREREG changed")
    out = []
    if now < ms(START):
        out.append(f"before the start {START}: nothing fetched, nothing written")
        return out
    if calendar:
        out += check_calendar(lane, now, opener)
    events, release_dates, dropped = load_calendar(lane)
    for x in dropped:
        out.append(f"dropped {x['event_type']} {x['reference_period']} {x['t0']}: absent from the capture of "
                   f"{x['absent_from']}")
    jpath = lane / "journal" / "tickets.csv"
    done = {r["event_t0_utc"] for r in read_csv(jpath) if r["kind"] == "event"}
    written = iso(now)
    added = waiting = errors = 0
    for e in events:
        if iso(e["t0"]) in done:
            continue
        if now < days_of(e["t0"])[-1] + D:
            continue                             # not due: its last day has not ended
        try:
            rows, recs = ticket_event(e, release_dates, workdir, now, written, opener)
        except FileError as x:
            waiting += 1
            errors += 1
            out.append(f"ERROR {iso(e['t0'])} {e['types']}: waiting ({x})")
            continue
        except NotYet as x:
            waiting += 1
            out.append(f"{iso(e['t0'])} {e['types']}: waiting ({x})")
            continue
        except Exception as x:                   # any other failure stays with this event; the others go on
            waiting += 1
            errors += 1
            out.append(f"ERROR {iso(e['t0'])} {e['types']}: waiting ({type(x).__name__}: {x})")
            continue
        fpath = lane / "journal" / "files.csv"
        have = {r["url"] for r in read_csv(fpath)}
        append_rows(fpath, FILE_COLS, [r for r in recs if r["url"] not in have])
        append_rows(jpath, TICKET_COLS, rows)
        added += 1
        ev = [r for r in rows if r["kind"] == "event"]
        out.append(f"{iso(e['t0'])} {e['types']}: ticket, {sum(r['status'] == 'ok' for r in ev)} coins, "
                   f"{len(rows) - len(ev)} placebo rows")
    write_status(lane, events, now, waiting, errors, dropped)
    out.append(f"{added} new event tickets, {waiting} waiting, {errors} on a file error")
    if now >= ms(READ_AT):
        try:
            out += read(lane, events, now, dropped)
        except Exception as x:                   # no marker was written: the next run retries the read
            out.append(f"ERROR read failed ({type(x).__name__}: {x}); results/.read_started not written, will retry")
    return out


def file_counts(lane):
    """{status or 'no_checksum': n} over journal/files.csv."""
    c = {}
    for r in read_csv(Path(lane) / "journal" / "files.csv"):
        c[r["status"]] = c.get(r["status"], 0) + 1
        if r["status"] == "ok" and r["checksum"] != "match":
            c["no_checksum"] = c.get("no_checksum", 0) + 1
    return dict(sorted(c.items()))


def write_status(lane, events, now, waiting, errors=0, dropped=()):
    tk = read_csv(Path(lane) / "journal" / "tickets.csv")
    done = {r["event_t0_utc"] for r in tk if r["kind"] == "event"}
    doc = {"updated_utc": iso(now), "events_in_window": len(events), "events_ticketed": len(done),
           "events_waiting": waiting, "events_waiting_on_a_file_error": errors,
           "events_to_come": sum(1 for e in events if e["t0"] > now), "files": file_counts(lane),
           "releases_dropped": list(dropped), "read_at": READ_AT, "note": "counts only; tickets in journal/tickets.csv"}
    p = Path(lane) / "results" / "status.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(p.read_text()) if p.exists() else {}
    if {k: v for k, v in old.items() if k != "updated_utc"} != {k: v for k, v in doc.items() if k != "updated_utc"}:
        p.write_text(json.dumps(doc, indent=1) + "\n")


def journal_events(lane, events):
    """R750's event structure from the journal: [{t0, types, coins, placebos}]."""
    tk = read_csv(Path(lane) / "journal" / "tickets.csv")
    by = {}
    for r in tk:
        by.setdefault(r["event_t0_utc"], []).append(r)
    out = []
    for e in events:
        rows = by.get(iso(e["t0"]))
        if not rows:
            continue

        def coins(rs):
            c = {}
            for r in rs:
                if r["status"] != "ok":
                    continue
                f = lambda k: float(r[k]) / 1e4 if r[k] != "" else None   # noqa: E731
                c[r["coin"]] = {"r0": f("r0_bp"), "ret_60": f("ret_60_bp"), "ret_240": f("ret_240_bp"),
                                "ret_1440": f("ret_1440_bp"),
                                f"fp_{TRIAL}": (r["fp_outcome"], f("fp_gross_bp")) if r["fp_outcome"] else None}
            return c
        ev = coins([r for r in rows if r["kind"] == "event"])
        pl = {}
        for r in rows:
            if r["kind"] == "placebo":
                pl.setdefault(r["clock_utc"], []).append(r)
        placebos = [x for x in (coins(v) for _, v in sorted(pl.items())) if x]
        out.append({**e, "coins": ev, "placebos": placebos})
    return out


def read(lane, events, now, dropped=()):
    """The one read: R750's T1 statistics and verdict rule on the forward events, and go_real on 2x nets. Everything
    is computed before results/.read_started is created, so an exception here leaves no marker and no read."""
    from lab.gate import go_real
    res = Path(lane) / "results"
    if (res / ".read_started").exists():
        return ["already read"]
    evs = journal_events(lane, events)
    missing = [iso(e["t0"]) for e in events if iso(e["t0"]) not in {iso(x["t0"]) for x in evs}]
    st = P.trial_stats(evs, TRIAL, days=WINDOW_DAYS)
    nets = [P.event_return(e["coins"], TRIAL, cost=2) for e in evs]
    keep = [(e, x) for e, x in zip(evs, nets) if x is not None]
    gr = go_real([x for _, x in keep], entry_days=[day_str(e["t0"]) for e, _ in keep])
    tk = read_csv(Path(lane) / "journal" / "tickets.csv")
    coin_status = {}
    for r in tk:
        if r["kind"] == "event":
            coin_status[r["status"]] = coin_status.get(r["status"], 0) + 1
    doc = {"read_utc": iso(now), "events_ticketed": len(evs), "events_without_ticket": missing,
           "event_coin_rows_by_status": dict(sorted(coin_status.items())), "files": file_counts(lane),
           "releases_dropped": list(dropped),
           "rule": "R750 T1 (scripts/run_d_macro_release.py trial_stats/decide), exploratory",
           "verdict_by_r750_rule": st.get("verdict"), "stats": st, "go_real_2x": gr,
           "power_note": "a monitor: see PREREG Power; a PASS here buys a confirmatory lane, not money"}
    text = json.dumps(doc, indent=1, default=str) + "\n"
    res.mkdir(parents=True, exist_ok=True)
    os.close(os.open(res / ".read_started", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    tmp = res / "read.json.tmp"
    tmp.write_text(text)
    os.replace(tmp, res / "read.json")
    return [f"READ: {len(evs)} events, verdict by R750's rule {st.get('verdict')}, go_real 2x pass {gr['pass']}"]


# ---- other commands -------------------------------------------------------------------------------------------------

def intake(dest, opener=_default_opener, captures=None):
    """releases_2027.csv (CPI and NFP rows of the BLS schedule pages from their Wayback captures) and receipt.json."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    rows, rec = [], {"fetched_utc": iso(int(time.time() * 1000)),
                     "script": "scripts/forward_d_macro_release_v2.py intake",
                     "why": "bls.gov answers 403 to scripts (2026-12-21); the Wayback Machine serves its pages",
                     "pages": {}}
    for kind, url in BLS_PAGES.items():
        if captures and kind in captures:
            ts = captures[kind]
            body = get(WAYBACK.format(ts=ts, url=url), opener)
        else:
            ts, body = latest_capture(url, opener)
        name = url.rsplit("/", 1)[1]
        (dest / name).write_bytes(body)
        got = parse_bls_schedule(body.decode("utf-8", "replace"), kind, url, wayback_utc(ts))
        rec["pages"][kind] = {"url": url, "capture": WAYBACK.format(ts=ts, url=url), "file": name,
                              "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body), "rows": len(got)}
        rows += got
    rows = sorted([r for r in rows if r["release_ts_utc"] >= START], key=lambda r: r["release_ts_utc"])
    with open(dest / "releases_2027.csv", "w", newline="") as f:
        w = csv.DictWriter(f, BLS_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    rec["releases_2027.csv"] = {"rows": len(rows), "sha256": hashlib.sha256((dest / "releases_2027.csv").read_bytes())
                                .hexdigest(), "first": rows[0]["release_ts_utc"] if rows else None,
                                "last": rows[-1]["release_ts_utc"] if rows else None}
    (dest / "receipt.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def replay(t0_iso, outdir, workdir, now=None, opener=_default_opener):
    """One past event through the forward path into outdir (never the lane's journal), to compare with R750's
    results/events.csv. Reads only an event R750 already read."""
    t0 = ms(t0_iso)
    _, release_dates = P.load_calendar(FROZEN_CAL)
    now = now or int(time.time() * 1000)
    rows, recs = ticket_event({"t0": t0, "types": "replay"}, release_dates, workdir, now, iso(now), opener)
    append_rows(Path(outdir) / "tickets.csv", TICKET_COLS, rows)
    append_rows(Path(outdir) / "files.csv", FILE_COLS, recs)
    return rows


def power(n_events=None):
    """Expected t at the read, using the event sd implied by R750's verdict sample (gross mean / t)."""
    from statistics import NormalDist
    s = json.loads((ROOT / "experiments" / "d_macro_release_v1" / "results" / "summary.json").read_text())
    v = s["samples"]["verdict"]["T1"]
    sd = v["net0_mean_bp"] * math.sqrt(v["events"]) / v["net0_t"]
    n = n_events or len(load_calendar()[0])
    lines = [f"R750 verdict T1: {v['events']} events, gross {v['net0_mean_bp']} bp, t {v['net0_t']:.2f}: "
             f"event sd {sd:.1f} bp; forward events in window {n}"]
    for eff in (15.0, 27.4, 40.0, 78.0):
        for c in (0, 2):
            et = (eff - c * 1e4 * P.COST_RT) * math.sqrt(n) / sd
            lines.append(f"gross {eff:.1f} bp, cost {c}x: expected t {et:.2f}, P(t >= 2) "
                         f"{1 - NormalDist().cdf(2 - et):.3f}")
    need = (2 + 0.8416) ** 2 * sd ** 2 / (27.4 - 0) ** 2
    lines.append(f"events for 80% power of gross t >= 2 at 27.4 bp: {need:.0f} (about {need / 32:.1f} years)")
    return lines


def main(argv):
    work = Path(os.environ.get("D_MACRO_FWD_WORKDIR", "/tmp/d_macro_fwd_data"))
    if len(argv) >= 1 and argv[0] == "run":
        now = ms(argv[2]) if len(argv) == 3 and argv[1] == "--now" else int(time.time() * 1000)
        lines = run(now, work)
        for line in lines:
            print(line)
        if any(x.startswith("ERROR") for x in lines):
            sys.exit(1)
    elif argv == ["status"]:
        events, _, dropped = load_calendar()
        tk = read_csv(LANE / "journal" / "tickets.csv")
        print(f"window {START} .. {END}, read at {READ_AT}: {len(events)} events, "
              f"{len({r['event_t0_utc'] for r in tk if r['kind'] == 'event'})} ticketed, {len(dropped)} dropped")
        for e in events:
            print(iso(e["t0"]), e["types"])
        for x in dropped:
            print("dropped", x)
    elif argv == ["power"]:
        print("\n".join(power()))
    elif len(argv) == 2 and argv[0] == "intake":
        print(json.dumps(intake(argv[1]), indent=1))
    elif len(argv) == 3 and argv[0] == "replay":
        for r in replay(argv[1], argv[2], work):
            print(r)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
