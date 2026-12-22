"""R569 kraken_fast_v1: R565's computed carry rule, and 5 slots against 20, on Kraken's four pairs, days nobody has read.

Window 2026-10-01 to 2027-06-30, read once on 2027-07-01 or soon after. Kraken serves one year of funding, so the files
start on 2026-07-01: the first fit sees 92 days, the later ones up to 180. PREREG: experiments/kraken_fast_v1/PREREG.md.

usage: python scripts/run_kraken_fast.py dev      (R565's days, already read: 2026-02-15 to 2026-09-30)
       python scripts/run_kraken_fast.py run      (once, from 2027-07-01, after the fetches listed in the PREREG)"""
import hashlib
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.events import clustered_t  # noqa: E402
from scripts import run_carry_band as rb  # noqa: E402

v1, v2 = rb.v1, rb.v2
LANE = ROOT / "experiments/kraken_fast_v1"
FILES_FROM, FIRST, LAST = "2026-07-01", "2026-10-01", "2027-06-30"
END_MS = 1814400000000                 # 2027-07-01 00:00 UTC
BLOCK = 14                             # days in a cluster


def load(a, b, start, last):
    s = tomllib.loads(rb.SPEC.read_text())
    return rb.loader.load(s | {"symbols": rb.SYMBOLS, "start": start, "end": last}, v2, {a, b})


def pair(u, a, b, d0):
    """Daily net of the four books of one pair from day d0, at 1x, 2x and 3x costs, and its trades."""
    vset = [u.names.index(a), u.names.index(b)]
    y = rb.gaps(u, vset)
    made = {"fixed20": (v2.Book(vset, 14, 0.05, 20), 20), "band20": (rb.BandBook(u, vset, y), 20),
            "fixed5": (v2.Book(vset, 14, 0.05, 5), 5), "late20": (rb.BandBook(u, vset, y, late=1), 20)}
    cols, trades = {}, []
    for name, (book, n) in made.items():
        rows, tr = v2.replay(u, book, d0)
        for c, cost in zip((1, 2, 3), rb.COSTS):
            cols[f"{name}_{c}x"] = np.asarray(v2.net(rows, n, cost))
        cols[f"{name}_legs"], cols[f"{name}_held"], cols["day"] = rows.legs.to_numpy(), rows.held.to_numpy(), rows.day.to_numpy()
        trades.append(pd.DataFrame(tr).assign(book=name))
    t = pd.DataFrame(cols, index=pd.to_datetime(u.t0 + cols["day"] * v1.DAY, unit="ms")).drop(columns="day")
    return t, pd.concat(trades, ignore_index=True)


def read(tables, x, y):
    """Mean over pairs of column x minus y: bp a day, t clustered by 14 days, critical value, mean without the best day."""
    d = pd.concat({k: t[x] - t[y] for k, t in tables.items()}, axis=1).mean(axis=1) * 1e4
    block = (d.index - d.index[0]).days.to_numpy() // BLOCK
    g = len(np.unique(block))
    _, mu, ts = clustered_t(d.to_numpy(), block)
    return {"days": len(d), "blocks": g, "bp_day": float(mu), "t": float(ts), "crit": float(student.ppf(0.975, g - 1)),
            "without_best_day": float(d.drop(d.idxmax()).mean()), "by_month": {f"{k}": float(v) for k, v in
                                                                             d.groupby(d.index.to_period("M")).mean().items()},
            "by_pair": {k: float((t[x] - t[y]).mean() * 1e4) for k, t in tables.items()}}


def decide(tables):
    if len(tables) < 4 or any(t.isna().any(axis=None) or t.empty for t in tables.values()):
        return {"T1": "INCOMPLETE", "T2": "INCOMPLETE"}
    a, b = read(tables, "band20_2x", "fixed20_2x"), read(tables, "fixed5_3x", "fixed20_3x")
    name = lambda r: ("PASS" if r["t"] >= r["crit"] else "HARM" if r["t"] <= -r["crit"] else "NULL")
    return {"T1": name(a), "T2": name(b), "T1_read": a, "T2_read": b}


def report(tables):
    out = decide(tables)
    for c in "123":
        for b in ("fixed20", "band20", "fixed5", "late20"):
            out[f"{b}_{c}x"] = rb.shape(pd.concat([t[f"{b}_{c}x"] for t in tables.values()], axis=1).mean(axis=1))
            out[f"{b}_{c}x"]["by_pair"] = {k: float(t[f"{b}_{c}x"].mean() * 1e4) for k, t in tables.items()}
        for x, y in (("band20", "fixed20"), ("late20", "fixed20"), ("fixed5", "fixed20")):
            out[f"{x}-{y}_{c}x"] = read(tables, f"{x}_{c}x", f"{y}_{c}x")
    return out


def inputs():
    s, rows = pd.read_csv(ROOT / rb.SYMBOLS, dtype=str).fillna(""), []
    for v in tomllib.loads(rb.SPEC.read_text())["venues"]:
        for k in sorted(set(s[v["name"]][s.kraken != ""]) - {""}) if v["name"] in {x for p in rb.KRAKEN for x in p} else []:
            for kind in ("prices", "funding"):
                q = ROOT / "data" / v[kind] / f"{k}.parquet"
                t = pd.read_parquet(q, columns=["t"]).t if q.exists() else []
                rows.append({"venue": v["name"], "kind": kind, "symbol": k, "rows": len(t), "first_t": int(t.min()) if len(t) else 0,
                             "last_t": int(t.max()) if len(t) else 0, "sha256": hashlib.sha256(q.read_bytes()).hexdigest() if q.exists() else ""})
    return pd.DataFrame(rows)


def ready(files, end_ms=END_MS, need=80):
    """Why the run may not start, or None: rows past the window, or under `need` coins a group that hold its first and last days."""
    if (files.last_t >= end_ms).any():
        return "an input file holds rows after 2027-06-30"
    start = int(pd.Timestamp(FILES_FROM, tz="UTC").value // 10**6)
    full = files[(files.last_t >= end_ms - v1.DAY) & (files.first_t <= start + 10 * v1.DAY)].groupby(["venue", "kind"]).size()
    if len(full) < 2 * files.venue.nunique() or full.min() < need:
        return f"inputs incomplete, nothing read:\n{full}"
    return None


def main(argv):
    if argv == ["dev"]:
        us = {p: load(*p, "2021-01-01", "2026-09-30") for p in rb.KRAKEN}
        d0 = {p: rb.first_fit_day(u, [u.names.index(x) for x in p], rb.gaps(u, [u.names.index(x) for x in p])) for p, u in us.items()}
        print(json.dumps(report({"+".join(p): pair(u, *p, d0[p])[0] for p, u in us.items()}), indent=1, default=float))
    elif argv == ["run"]:
        files, out = inputs(), LANE / "results"
        why = ready(files)
        if why:
            sys.exit(why)
        us = {p: load(*p, FILES_FROM, LAST) for p in rb.KRAKEN}
        d0 = int((pd.Timestamp(FIRST) - pd.Timestamp(FILES_FROM)).days)
        out.mkdir(exist_ok=True)
        try:
            (out / ".read_started").touch(exist_ok=False)
        except FileExistsError:
            sys.exit("already started once: this lane is read one time")
        files.to_csv(out / "inputs.csv", index=False, lineterminator="\n")
        got = {"+".join(p): pair(u, *p, d0) for p, u in us.items()}
        for i, name in enumerate(("daily", "trades")):
            pd.concat([v[i].assign(pair=k) for k, v in got.items()]).to_csv(out / f"{name}.csv.gz", float_format="%.7g", lineterminator="\n",
                                                                           compression={"method": "gzip", "mtime": 0})
        res = report({k: v[0] for k, v in got.items()})
        (out / "decision.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
        print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1:])
