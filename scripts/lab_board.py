"""The global board: one read-only screen of the whole lab, run at every cycle's open step (plan step 2, L068).

The owner, 2026-11-30: "tu es incapable de rester globale". One subject per cycle had left the repo, old runs,
recorders and registry to drift. This prints, in seconds:
1. repo health: modified, untracked and root-level files; tracked logs; tracked files over 1 MB; loose git objects;
2. registry truth: rows still RUNNING/REGISTERED/ARMED/PLANNED whose folder has a FINDINGS.md and that
   `docs/reviews/room_20261125/label_caveats.md` does not already close; rows pointing at missing folders;
3. data freshness: the latest date in each `docs/provenance/*.json` and `data/*/manifest.json`, oldest first, the
   provenance records whose folder is absent in this checkout, and those whose folder is present but whose sampled
   files are missing or have another size than recorded (refetched or extended: a rerun may not reproduce; L084);
4. recorders: the newest file under each `data/recorders/*`, and each `origin/claude/*-data` branch's last commit;
   and every GitHub robot whose last finished run failed (one failed ten times in a row unseen on 2026-12-28);
5. forecasts still open in `registry/forecasts.csv`;
6. the refresh queue, `registry/refresh_queue.csv` rows not done.

It writes nothing. usage: python scripts/lab_board.py [--days 30]
"""
import argparse
import csv
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPEN = ("RUNNING", "REGISTERED", "ARMED", "PLANNED")
DATE = re.compile(r"(20\d\d-\d\d-\d\d)")


def sh(*args):
    r = subprocess.run(list(args), cwd=ROOT, capture_output=True, text=True)
    return r.stdout


def latest_date(obj):
    """Latest date found in a JSON object: keys 'last'/'end'/'until' as epoch ms or 'YYYY-MM-DD' strings."""
    best = None

    def walk(o, key=""):
        nonlocal best
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif key.lower() in ("last", "end", "until", "last_day", "end_date"):
            d = None
            if isinstance(o, (int, float)) and o > 1e12:
                d = datetime.fromtimestamp(o / 1000, timezone.utc).date().isoformat()
            elif isinstance(o, str):
                m = DATE.search(o)
                d = m.group(1) if m else None
            if d and (best is None or d > best):
                best = d
    walk(obj)
    return best


def drift(record, root=ROOT, n=40):
    """Sample up to n of a provenance record's file_hashes (evenly spaced) and count the files now missing or of
    another size. Sizes, not hashes: a rebuilt parquet can hold the same rows in other bytes (R541's pre-check found
    rebuilt folders whose every hash differs and whose content reproduces exactly). Returns (checked, missing, resized)."""
    fh = record.get("file_hashes") or []
    folder = record.get("folder", "")
    if not fh or not folder or not (root / folder).exists():
        return 0, 0, 0
    step = max(1, len(fh) // n)
    sample = fh[::step][:n]
    missing = resized = 0
    for e in sample:
        f = root / folder / e.get("path", "")
        if not f.exists():
            missing += 1
        elif "bytes" in e and f.stat().st_size != int(e["bytes"]):
            resized += 1
    return len(sample), missing, resized


def stale_labels(rows, caveats_text, root=ROOT):
    """Open-status rows whose folder holds a FINDINGS.md and whose id the caveat file does not mention."""
    out = []
    for r in rows:
        if r["status"] in OPEN and r["path"] and (root / r["path"] / "FINDINGS.md").exists():
            if not re.search(rf"\b{r['id']}\b", caveats_text):
                out.append(r["id"])
    return out


def open_forecasts(rows):
    resolved = {r["forecast_id"] for r in rows if r["kind"] in ("resolve", "void")}
    return [r["row_id"] + " " + r["forecast_id"] for r in rows if r["kind"] == "forecast"
            and r["forecast_id"] not in resolved]


def failing(runs):
    """runs: (robot, conclusion, when), any order. The robots whose newest finished run did not succeed: name, failures since the last success, when it last ran."""
    out = []
    for name in sorted({x[0] for x in runs}):
        mine = sorted((x for x in runs if x[0] == name and x[1] not in ("", "cancelled", "skipped")), key=lambda x: x[2], reverse=True)
        bad = next((k for k, x in enumerate(mine) if x[1] == "success"), len(mine))
        if bad:
            out.append((name, bad, mine[0][2]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    today = datetime.now(timezone.utc).date().isoformat()
    print(f"# Lab board, {today}\n")

    st = sh("git", "status", "--short").splitlines()
    root_untracked = [s[3:] for s in st if s.startswith("?? ") and "/" not in s[3:].rstrip("/")]
    tracked = sh("git", "ls-files").splitlines()
    logs = [f for f in tracked if f.endswith(".log")]
    big = [f for f in tracked if (ROOT / f).is_file() and (ROOT / f).stat().st_size > 1_000_000]
    loose = re.search(r"size: (\d+)", sh("git", "count-objects", "-v"))
    print("## 1. Repo health")
    print(f"- changed {sum(1 for s in st if not s.startswith('??'))}, untracked {sum(1 for s in st if s.startswith('??'))}, "
          f"untracked at the root {len(root_untracked)}{' (STOP: run scripts/precommit_guard.py)' if root_untracked else ''}")
    print(f"- tracked logs {len(logs)}; tracked files over 1 MB {len(big)} "
          f"({sum((ROOT / f).stat().st_size for f in big) / 1e6:.0f} MB); loose git objects "
          f"{int(loose.group(1)) / 1e6 if loose else 0:.2f} GB\n")

    with open(ROOT / "registry" / "rounds.csv", newline="") as f:
        rounds = list(csv.DictReader(f))
    cav = ROOT / "docs" / "reviews" / "room_20261125" / "label_caveats.md"
    stale = stale_labels(rounds, cav.read_text() if cav.exists() else "")
    missing = [r["id"] for r in rounds if r["path"] and not (ROOT / r["path"]).exists()]
    noted = [m for m in missing if re.search(rf"\b{m}\b", cav.read_text() if cav.exists() else "")]
    print("## 2. Registry truth")
    print(f"- open-status rows with a FINDINGS, not in label_caveats (candidates to close; a forward lane may run on): "
          f"{len(stale)}: {' '.join(stale[:50])}")
    print(f"- rows pointing at missing folders, not in label_caveats: {len(missing) - len(noted)}: "
          f"{' '.join(m for m in missing if m not in noted)} (noted there: {len(noted)})\n")

    print("## 3. Data freshness (latest date; oldest first)")
    found = []
    for p in sorted((ROOT / "docs" / "provenance").glob("*.json")):
        try:
            d = latest_date(json.loads(p.read_text()))
        except (json.JSONDecodeError, OSError):
            d = None
        found.append((d or "unknown", f"docs/provenance/{p.name}"))
    for p in sorted((ROOT / "data").glob("*/manifest.json")):
        try:
            d = latest_date(json.loads(p.read_text()))
        except (json.JSONDecodeError, OSError):
            d = None
        found.append((d or "unknown", str(p.relative_to(ROOT))))
    for d, p in sorted(found)[:25]:
        print(f"- {d}  {p}")
    absent = []
    for p in sorted((ROOT / "docs" / "provenance").glob("*.json")):
        try:
            folder = json.loads(p.read_text()).get("folder", "")
        except (json.JSONDecodeError, OSError, AttributeError):
            continue
        if folder and not (ROOT / folder).exists():
            absent.append(folder)
    print(f"- provenance records whose folder is absent in this checkout (data a method may think is held): "
          f"{len(absent)}: {' '.join(absent)}")
    drifted = []
    for p in sorted((ROOT / "docs" / "provenance").glob("*.json")):
        try:
            rec = json.loads(p.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(rec, dict):
            continue
        k, miss, size = drift(rec)
        if miss or size:
            drifted.append(f"{rec.get('folder')} ({miss} missing, {size} resized of {k})")
    print(f"- provenance records whose present folder differs from the record (a rerun may not reproduce): "
          f"{len(drifted)}: {'; '.join(drifted)}")
    print()

    print("## 4. Recorders and data branches")
    book = ROOT / "experiments/vol_cost_v1/journal/book.csv"
    if book.exists() and today < "2027-04-06":
        last = datetime.fromtimestamp(int(book.read_text().rstrip().split("\n")[-1].split(",")[0]) / 1000, timezone.utc)
        print(f"- R596, written by claude-vol-books.yml about every four hours until 2027-04-05: last record {last:%Y-%m-%d %H:%M} UTC" + (" (the platform closed this contract on 28 December, see experiments/vol_cost_v1/DEVIATIONS.md: nothing to record unless it reopens)" if (datetime.now(timezone.utc) - last).total_seconds() > 8 * 3600 else ""))
    for rec in sorted((ROOT / "data" / "recorders").glob("*")):
        files = [x for x in rec.rglob("*") if x.is_file()]
        last = max((x.stat().st_mtime for x in files), default=None)
        print(f"- local {rec.name}: last file {datetime.fromtimestamp(last, timezone.utc).date() if last else 'none'}")
    for line in sh("git", "for-each-ref", "--format=%(refname:short) %(committerdate:short)",
                   "refs/remotes/origin").splitlines():
        if "data" in line:
            print(f"- branch {line}")
    runs = [tuple(x.split("\t")) for p in (1, 2, 3) for x in sh("gh", "api", f"repos/SaikiK12/T/actions/runs?per_page=100&page={p}", "--jq", '.workflow_runs[]|[.name,.conclusion//"",.created_at]|@tsv').splitlines()]
    bad = failing([x for x in runs if len(x) == 3])
    print(f"- robots on GitHub: {len({x[0] for x in runs})} seen in the last {len(runs)} runs; last run failed: {len(bad)}" + ("" if runs else " **not read**"))
    for name, n, when in bad:
        print(f"  - **{name}: {n} failure(s) since its last success, last on {when}**")
    print()

    with open(ROOT / "registry" / "forecasts.csv", newline="") as f:
        fc = list(csv.DictReader(f))
    of = open_forecasts(fc)
    print(f"## 5. Open forecasts: {len(of)}")
    for x in of:
        print(f"- {x}")
    print()

    q = ROOT / "registry" / "refresh_queue.csv"
    print("## 6. Refresh queue")
    if q.exists():
        with open(q, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("status", "").lower() != "done":
                    print(f"- {r['id']} [{r['status']}] {r['item']}")
    else:
        print("- no registry/refresh_queue.csv")


if __name__ == "__main__":
    main()
