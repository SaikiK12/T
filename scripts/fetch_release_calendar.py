"""US macro release calendar 2020-01..2026-12 from primary records: CPI, the Employment Situation (payrolls) and
scheduled FOMC statements, one row per release with its source (lane d_macro_release_v1, R750).

Sources and rules:
- CPI and payrolls: ALFRED vintages, https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=<S>,<S>,..&vintage_date=
  <d1>,<d2>,.. (CPIAUCSL, PAYEMS; no key). One request returns up to 12 vintages (measured 2026-12-21, about 10 s per
  request). The release date of a reference month is the first vintage date on which that month's observation
  appears: a weekly coarse scan brackets it, a daily scan inside the bracket finds the day. A reference month that
  never appears (not published) is listed in the manifest, not in releases.csv. Every body is checked to be the CSV
  (first bytes 'observation_date,'), never an HTML error page; a browser User-Agent timed out on 2026-12-21, so the
  request uses curl's.
- Release clock: 08:30 America/New_York, unless the BLS release schedule (a primary record, iCalendar
  https://www.bls.gov/schedule/news_release/bls.ics, read with scripts/bls_calendar.py) lists the same release on
  the same day at another time; then that time is used and source_detail says so. The archived copy
  research/intake/bls_schedule_20261103/schedule.ics is read first; a live copy is tried (bls.gov answered 403 on
  2026-12-21).
- FOMC: scheduled statement days 2021-2027 from https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
  (the last day of each listed meeting; notation votes are not meetings), checked against lab/sessions.py FOMC;
  2020 from https://www.federalreserve.gov/monetarypolicy/fomchistorical2020.htm. Statement clock 14:00 ET.
  Unscheduled 2020 actions are kept as event_type FOMC_UNSCHEDULED (no clock on the page) so a lane can drop them.

Files (gitignored): data/macro_calendar/releases.csv (event_type, reference_period, release_ts_utc, release_local,
source_url, source_detail), data/macro_calendar/raw/ (every response body), data/macro_calendar/manifest.json.
Raw bodies are cached, so a rerun resumes. Data collection only.

usage: python scripts/fetch_release_calendar.py [--start 2020-01-01] [--end 2026-12-31] [--workers 4]
           [--intake research/intake/macro_calendar_20261221]
"""
import argparse
import hashlib
import importlib.util
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "macro_calendar"
ALFRED = "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={ids}&vintage_date={dates}"
FOMC_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FOMC_2020_URL = "https://www.federalreserve.gov/monetarypolicy/fomchistorical2020.htm"
BLS_URL = "https://www.bls.gov/schedule/news_release/bls.ics"
BLS_ARCHIVE = ROOT / "research" / "intake" / "bls_schedule_20261103" / "schedule.ics"
SERIES = {"CPI": ("CPIAUCSL", "Consumer Price Index"), "NFP": ("PAYEMS", "Employment Situation")}
PER_REQUEST = 12
UA = "curl/8.5.0"
NY = "America/New_York"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
COLS = ["event_type", "reference_period", "release_ts_utc", "release_local", "source_url", "source_detail"]
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def http(url, ua=UA, tries=4, timeout=90):
    delay = 3.0
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or i == tries - 1:
                raise
        except OSError:
            if i == tries - 1:
                raise
        time.sleep(delay)
        delay *= 2


def cached(name, url, check, out=OUT, get=http):
    """Body of url, from out/raw/<name> when present; a fresh body must pass check() before it is saved."""
    path = out / "raw" / name
    if path.exists():
        return path.read_bytes()
    body = get(url)
    if not check(body):
        raise ValueError(f"{url}: unexpected body {body[:80]!r}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(body)
    tmp.replace(path)
    return body


def is_csv(body):
    return body.startswith(b"observation_date,")


def vintages(series, dates, out=OUT, get=http):
    """Frame of observations (index month) by vintage date (columns, YYYY-MM-DD) for up to 12 vintage dates."""
    assert 0 < len(dates) <= PER_REQUEST
    url = ALFRED.format(ids=",".join([series] * len(dates)), dates=",".join(dates))
    name = f"alfred_{series}_{dates[0]}_{dates[-1]}_{len(dates)}.csv"
    df = pd.read_csv(io.BytesIO(cached(name, url, is_csv, out, get)), na_values=["."])
    df = df.set_index("observation_date")
    df.columns = [f"{c.rsplit('_', 1)[1][:4]}-{c.rsplit('_', 1)[1][4:6]}-{c.rsplit('_', 1)[1][6:]}" for c in df.columns]
    if sorted(df.columns) != sorted(dates):
        raise ValueError(f"{name}: vintage columns {list(df.columns)} differ from the request")
    empty = [c for c in df.columns if df[c].isna().all()]
    if empty:
        raise ValueError(f"{name}: vintage columns with no data {empty}")
    return df


def first_seen(frames, refs):
    """For each reference month 'YYYY-MM', the earliest vintage date whose column holds a value for it, or None."""
    cols = {}
    for df in frames:
        for c in df.columns:
            cols[c] = df[c]
    out = {}
    for ref in refs:
        key = ref + "-01"
        hit = [c for c in sorted(cols) if key in cols[c].index and pd.notna(cols[c].get(key))]
        out[ref] = hit[0] if hit else None
    return out


def chunks(xs, n=PER_REQUEST):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def release_dates(series, start, end, refs, out=OUT, get=http, workers=4):
    """First vintage per reference month: weekly scan, then a daily scan inside each bracket."""
    coarse = [d.strftime("%Y-%m-%d") for d in pd.date_range(start, end, freq="7D")]
    with ThreadPoolExecutor(workers) as ex:
        frames = list(ex.map(lambda ds: vintages(series, ds, out, get), chunks(coarse)))
    rough = first_seen(frames, refs)
    before = {r for r, hit in rough.items() if hit == coarse[0]}   # released on or before the scan start
    fine = set()
    for ref, hit in rough.items():
        if hit is None or ref in before:
            continue
        i = coarse.index(hit)
        lo = pd.Timestamp(coarse[i - 1]) + pd.Timedelta(days=1) if i else pd.Timestamp(hit)
        fine.update(d.strftime("%Y-%m-%d") for d in pd.date_range(lo, hit, freq="D"))
    with ThreadPoolExecutor(workers) as ex:
        frames += list(ex.map(lambda ds: vintages(series, ds, out, get), chunks(sorted(fine))))
    exact = {r: (None if r in before else d) for r, d in first_seen(frames, refs).items()}
    n_requests = len(chunks(coarse)) + len(chunks(sorted(fine)))
    return exact, n_requests


def bls_clock(raw):
    """{(title, Eastern day): 'HH:MM'} from a BLS iCalendar body."""
    spec = importlib.util.spec_from_file_location("bls_calendar", ROOT / "scripts" / "bls_calendar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = {}
    for item in mod.parse(raw, "2000-01-01").values():
        f = item["fields"]
        utc = item["etime"][2]
        if not utc:
            continue
        local = pd.Timestamp(utc).tz_convert(NY)
        out[(f["title"], f["schedule_day"])] = local.strftime("%H:%M")
    return out


def parse_fomc(html):
    """{year: [(month label, date text)]} from a federalreserve.gov FOMC calendar page."""
    parts = re.split(r"(\d{4}) FOMC Meetings", html)
    out = {}
    for y, body in zip(parts[1::2], parts[2::2]):
        rows = re.findall(r'fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<',
                          body, re.S)
        if rows and int(y) not in out:
            out[int(y)] = [(m.strip(), d.strip()) for m, d in rows]
    return out


def statement_day(year, month_label, date_text):
    """Last day of a meeting: ('Apr/May', '30-1') -> 'YYYY-05-01'; None for notation votes."""
    if "notation" in date_text.lower():
        return None
    days = re.findall(r"\d+", date_text)
    month = month_label.split("/")[-1]
    m = next(i for i, name in enumerate(MONTHS, 1) if name.startswith(month[:3]))
    return f"{year}-{m:02d}-{int(days[-1]):02d}"


def parse_fomc_2020(html):
    """[(Eastern day, scheduled?)] for 2020 from the historical page headings 'March 15 (unscheduled) Meeting - 2020'."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    out = []
    for m in re.finditer(r"(%s) (\d+)(?:-(\d+))? (\(unscheduled\) )?Meeting - 2020" % "|".join(MONTHS), text):
        mon = MONTHS.index(m.group(1)) + 1
        out.append((f"2020-{mon:02d}-{int(m.group(3) or m.group(2)):02d}", m.group(4) is None))
    return sorted(set(out))


def row(event, ref, day, clock, url, detail):
    local = pd.Timestamp(f"{day} {clock}").tz_localize(NY) if clock else None
    return {"event_type": event, "reference_period": ref,
            "release_ts_utc": local.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") if local is not None else "",
            "release_local": local.strftime("%Y-%m-%dT%H:%M%z") if local is not None else day,
            "source_url": url, "source_detail": detail}


def macro_rows(event, series, title, dates, clocks):
    rows, skipped = [], []
    for ref, day in sorted(dates.items()):
        if day is None:
            skipped.append(ref)
            continue
        clock, detail = "08:30", f"ALFRED {series}: first vintage holding {ref}; 08:30 ET default"
        sched = clocks.get((title, day))
        if sched:
            detail = f"ALFRED {series}: first vintage holding {ref}; BLS schedule lists {title} that day at {sched} ET"
            clock = sched
        rows.append(row(event, ref, day, clock, f"https://alfred.stlouisfed.org/series?seid={series}", detail))
    return rows, skipped


def fomc_rows(pages, fomc_2020, known):
    rows, notes = [], []
    for year, items in sorted(pages.items()):
        for month, text in items:
            day = statement_day(year, month, text)
            if day is None:
                notes.append(f"{year} {month} {text}: notation vote, not a meeting")
                continue
            rows.append(row("FOMC", day[:7], day, "14:00", FOMC_URL, f"scheduled meeting {month} {text} {year}; "
                            "statement 14:00 ET"))
    for day, scheduled in fomc_2020:
        if scheduled:
            rows.append(row("FOMC", day[:7], day, "14:00", FOMC_2020_URL, "scheduled meeting 2020; statement 14:00 ET"))
        else:
            rows.append(row("FOMC_UNSCHEDULED", day[:7], day, "", FOMC_2020_URL,
                            "unscheduled 2020 action; no clock on the page; not a scheduled statement"))
    listed = {r["release_local"][:10] for r in rows if r["event_type"] == "FOMC"}
    mismatch = sorted(set(d for d in known if "2021" <= d[:4] <= "2026") ^ {d for d in listed if "2021" <= d[:4] <= "2026"})
    return rows, notes, mismatch


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write_intake(dest, out=OUT):
    """Copy releases.csv into a committed intake folder with a receipt (URLs, fetch time, sha256)."""
    body = (out / "releases.csv").read_bytes()
    man = json.loads((out / "manifest.json").read_text())
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "releases.csv").write_bytes(body)
    raw = sorted(p for p in (out / "raw").glob("*") if p.is_file())
    receipt = {"file": "releases.csv", "sha256": sha(body), "bytes": len(body), "rows": man["rows"],
               "source_copy": "data/macro_calendar/releases.csv", "script": "scripts/fetch_release_calendar.py",
               "fetched_utc": man["fetched_utc"], "requests": man["requests"],
               "urls": sorted({ALFRED.split("?")[0], FOMC_URL, FOMC_2020_URL, BLS_URL}),
               "sources": man["sources"],
               "raw_bodies": {"files": len(raw),
                              "written_utc": [time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(f(p.stat().st_mtime
                                                                                               for p in raw)))
                                              for f in (min, max)] if raw else [],
                              "combined_sha256": sha("".join(f"{p.name}\t{sha(p.read_bytes())}\n"
                                                                              for p in raw).encode())},
               "limits": ["ALFRED vintage dates are the day a value entered the archive; the clock is 08:30 ET unless "
                          "the BLS schedule lists another time that day.",
                          "2027 CPI and payroll dates are absent: bls.gov answered 403; FOMC 2027 rows are the "
                          "tentative published schedule."]}
    (dest / "receipt.json").write_text(json.dumps(receipt, indent=1, default=str) + "\n")
    return receipt


def main(argv=None, out=OUT, get=http):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2026-12-31")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--intake", help="also copy releases.csv and a receipt into this folder (e.g. "
                    "research/intake/macro_calendar_20261221)")
    a = ap.parse_args(argv)
    t0 = time.time()
    scan_end = min(pd.Timestamp(a.end), pd.Timestamp.utcnow().tz_localize(None).normalize()).strftime("%Y-%m-%d")
    refs = [str(p) for p in pd.period_range(pd.Timestamp(a.start) - pd.DateOffset(months=2), a.end, freq="M")]
    man = {"fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "start": a.start, "end": a.end,
           "sources": {}, "requests": {}}
    clocks = {}
    for label, loader in (("archive", lambda: BLS_ARCHIVE.read_bytes()),
                          ("live", lambda: cached("bls.ics", BLS_URL, lambda b: b.startswith(b"BEGIN:VCALENDAR"), out,
                                                  lambda u: http(u, ua="lab/1")))):
        try:
            raw = loader()
            c = bls_clock(raw)
            clocks.update(c)
            man["sources"][f"bls_{label}"] = {"url": BLS_URL if label == "live" else str(BLS_ARCHIVE.relative_to(ROOT)),
                                              "sha256": sha(raw), "bytes": len(raw), "events": len(c)}
        except Exception as e:  # noqa: BLE001 - recorded; the calendar falls back to 08:30
            man["sources"][f"bls_{label}"] = {"url": BLS_URL, "error": f"{type(e).__name__}: {e}"}
            log(f"BLS {label}: {type(e).__name__}: {e}")
    rows = []
    for event, (series, title) in SERIES.items():
        dates, n = release_dates(series, a.start, scan_end, refs, out, get, a.workers)
        dates = {r: d for r, d in dates.items() if d is None or a.start <= d <= a.end}
        dates = {r: d for r, d in dates.items() if d is not None or r >= a.start[:7]}
        got, skipped = macro_rows(event, series, title, dates, clocks)
        rows += got
        man["requests"][series] = n
        man["sources"][series] = {"url": ALFRED.split("?")[0] + f"?id={series}", "releases": len(got),
                                  "reference_months_not_found": skipped}
        bls_days = {d for (t, d) in clocks if t == title}
        alfred_days = {r["release_local"][:10] for r in got}
        overlap = [d for d in bls_days if a.start <= d <= scan_end]
        man["sources"][series]["bls_schedule_days_not_alfred"] = sorted(set(overlap) - alfred_days)
        man["sources"][series]["alfred_days_not_bls"] = sorted(d for d in alfred_days - bls_days
                                                               if min(bls_days, default="9") <= d <= max(bls_days, default="0"))
        log(f"{series}: {len(got)} releases, {n} requests, not found {skipped}")
    pages = {}
    try:
        html = cached("fomccalendars.htm", FOMC_URL, lambda b: b"FOMC Meetings" in b, out, get)
        pages = parse_fomc(html.decode("utf-8", "replace"))
        man["sources"]["fomc"] = {"url": FOMC_URL, "sha256": sha(html), "years": sorted(pages)}
        h20 = cached("fomchistorical2020.htm", FOMC_2020_URL, lambda b: b"Meeting - 2020" in b, out, get)
        f20 = parse_fomc_2020(h20.decode("utf-8", "replace"))
        man["sources"]["fomc_2020"] = {"url": FOMC_2020_URL, "sha256": sha(h20), "meetings": f20}
    except Exception as e:  # noqa: BLE001 - recorded
        man["sources"]["fomc_error"] = f"{type(e).__name__}: {e}"
        f20 = []
    from lab.sessions import FOMC
    got, notes, mismatch = fomc_rows(pages, f20, FOMC)
    rows += got                            # FOMC rows run to the end of the published schedule (2027)
    man["sources"]["fomc_notes"] = notes
    man["sources"]["fomc_vs_lab_sessions_mismatch"] = mismatch
    df = pd.DataFrame(rows, columns=COLS).drop_duplicates().sort_values(["release_local", "event_type"])
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "releases.csv.part"
    df.to_csv(tmp, index=False)
    tmp.replace(out / "releases.csv")
    man["rows"] = df.event_type.value_counts().to_dict()
    man["releases_sha256"] = sha((out / "releases.csv").read_bytes())
    man["seconds"] = round(time.time() - t0, 1)
    (out / "manifest.json").write_text(json.dumps(man, indent=1, default=str))
    log(f"releases.csv: {len(df)} rows {man['rows']}, sha {man['releases_sha256'][:12]}, {man['seconds']} s")
    if a.intake:
        write_intake(ROOT / a.intake, out)
    return df


if __name__ == "__main__":
    main()
