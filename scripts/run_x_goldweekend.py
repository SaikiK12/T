"""R947 x_goldweekend_v1: the week-end give-back on tokenized gold and the euro, Binance spot, 2021 to 2026-09 (PREREG).

usage: python scripts/run_x_goldweekend.py fetch | read
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_goldweekend_v1"
DATA = ROOT / "data" / "binance_spot_weekend_20261226"
BASE = "https://data.binance.vision/data/spot/monthly/klines"
MARKETS = {"PAXGUSDT": (20.0, 8.0), "EURUSDT": (10.0, 3.9)}  # bar and cost there and back, bp
FIRST, LAST = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-09-25")  # Fridays
MONTHS = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]


def get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    files = []
    for sym in MARKETS:
        for month in MONTHS:
            name = f"{sym}-1h-{month}.zip"
            path = DATA / name
            url = f"{BASE}/{sym}/1h/{name}"
            if not path.exists():
                blob = get(url)
                want = get(url + ".CHECKSUM").split()[0].decode()
                if hashlib.sha256(blob).hexdigest() != want:
                    raise SystemExit(f"checksum mismatch: {name}")
                path.write_bytes(blob)
                time.sleep(0.5)
            files.append({"path": name, "bytes": path.stat().st_size,
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    record = {"folder": f"data/{DATA.name}", "source": BASE, "script": "scripts/run_x_goldweekend.py",
              "recorded_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "cut_utc": "2026-10-01T00:00:00Z", "files": len(files), "bytes": sum(f["bytes"] for f in files),
              "file_hashes": files}
    (ROOT / "docs" / "provenance" / f"{DATA.name}.json").write_text(json.dumps(record, indent=1) + "\n")
    print(f"{len(files)} archives, {record['bytes']} bytes, all checksums equal")


def bars(sym: str) -> pd.DataFrame:
    """Hourly bars indexed by opening time (UTC): open, close, trades."""
    parts = []
    for month in MONTHS:
        with zipfile.ZipFile(DATA / f"{sym}-1h-{month}.zip") as z:
            rows = [r for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))) if r and r[0].isdigit()]
        a = np.array([[r[0], r[1], r[4], r[8]] for r in rows], dtype=float)
        stamp = np.where(a[:, 0] > 1e14, a[:, 0] / 1000, a[:, 0])  # microseconds since 2025
        parts.append(pd.DataFrame({"open": a[:, 1], "close": a[:, 2], "trades": a[:, 3]},
                                  index=pd.to_datetime(stamp, unit="ms")))
    out = pd.concat(parts).sort_index()
    assert not out.index.duplicated().any() and out.index.max() < pd.Timestamp("2026-10-01")
    return out


def trades(k: pd.DataFrame, bar: float, start_h: int, end_h: int, exit_h: int) -> pd.DataFrame:
    """One row per week-end whose move reaches the bar. Hours are counted from Friday 00:00 UTC: the move is from
    the last trade before start_h to the last before end_h; the trade is taken at end_h and closed at exit_h."""
    out = []
    for friday in pd.date_range(FIRST, LAST, freq="W-FRI"):
        at = [friday + pd.Timedelta(hours=h) for h in (start_h - 1, end_h - 1, end_h, exit_h)]
        if not all(t in k.index and k.trades[t] > 0 for t in at):
            continue
        before, after, entry, leave = k.close[at[0]], k.close[at[1]], k.open[at[2]], k.open[at[3]]
        move = 1e4 * float(np.log(after / before))
        if abs(move) >= bar:
            out.append({"friday": friday, "move": move, "gross": -np.sign(move) * 1e4 * (leave / entry - 1)})
    return pd.DataFrame(out, columns=["friday", "move", "gross"])


RULE = (20, 68, 72)     # Friday 20:00, Sunday 20:00, Monday 00:00
CONTROL = (20, 44, 48)  # Friday 20:00, Saturday 20:00, Sunday 00:00


def word(net: np.ndarray) -> str:
    n = len(net)
    if n < 30:
        return "UNDECIDED"
    mean = net.mean()
    if mean <= 0:
        return "FADED"
    p = student.sf(mean / (net.std(ddof=1) / n**0.5), n - 1)
    return "HOLDS" if p <= 0.05 and np.delete(net, net.argmax()).mean() > 0 else "UNDECIDED"


def line(x: np.ndarray) -> str:
    if len(x) < 2:
        return f"{len(x):3d} trades"
    t = x.mean() / (x.std(ddof=1) / len(x) ** 0.5)
    return (f"{len(x):3d} trades  mean {x.mean():+6.1f} bp (t {t:+5.2f}, sd {x.std(ddof=1):4.0f})  above zero "
            f"{np.mean(x > 0):3.0%}  worst {x.min():+5.0f}  best {x.max():+5.0f}")


def winter(day: pd.Series) -> np.ndarray:
    """True where New York is on standard time that Sunday (the reopening is an hour later in UTC)."""
    sunday = (day + pd.Timedelta(days=2, hours=18)).dt.tz_localize("America/New_York")
    return np.array([s.utcoffset().total_seconds() == -5 * 3600 for s in sunday])


def read() -> None:
    prereg.verify(LANE / "PREREG.md")
    out = LANE / "results"
    if (out / "read.txt").exists():
        raise SystemExit("already read")
    lines = []
    for sym, (bar, cost) in MARKETS.items():
        k = bars(sym)
        t = trades(k, bar, *RULE)
        t["net"] = t.gross - cost
        c = trades(k, bar, *CONTROL)
        net = t.net.to_numpy()
        lines += [f"{sym}, move of {bar:.0f} bp or more, {len(k)} hourly bars {k.index.min():%Y-%m-%d} to "
                  f"{k.index.max():%Y-%m-%d}: {word(net)}",
                  f"  after {cost} bp   {line(net)}  without the best {np.delete(net, net.argmax()).mean():+.1f}",
                  f"  before costs   {line(t.gross.to_numpy())}",
                  f"  costs twice    {line(net - cost)}",
                  f"  control, a day earlier (before costs)  {line(c.gross.to_numpy())}"]
        for year, g in t.groupby(t.friday.dt.year):
            lines.append(f"  {year}           {line(g.net.to_numpy())}")
        cold = winter(t.friday)
        lines += [f"  winter clock   {line(net[cold])}", f"  summer clock   {line(net[~cold])}"]
        out.mkdir(exist_ok=True)
        t.to_csv(out / f"trades_{sym}.csv", index=False, float_format="%.3f", lineterminator="\n")
    text = "\n".join(lines) + "\n"
    (out / "read.txt").write_text(text)
    print(text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("fetch", "read"))
    a = ap.parse_args(argv)
    fetch() if a.step == "fetch" else read()
    return 0


if __name__ == "__main__":
    sys.exit(main())
