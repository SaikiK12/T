"""After R1405's read (2026-12-25), on the same nights: where and when the gain of the fund's pair comes from. Description only, nothing is decided here.
usage: python experiments/two_clocks_v1/results/after.py fetch | show      (hourly candles from 2026-05-30, the oldest the exchange still gives)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import run_two_clocks as r  # noqa: E402

HOURLY, H = ROOT / "data/two_clocks_1h", pd.Timedelta("1h")
COINS = ("SKHX", "SKHY", "EWY", "SMSN", "KR200", "KORU")


def fetch():
    HOURLY.mkdir(exist_ok=True)
    stop = int(pd.Timestamp(r.END).timestamp() * 1000)
    for coin in COINS:
        k = r.ask({"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "1h", "startTime": 1_780_000_000_000, "endTime": stop - 1}})
        k = pd.DataFrame([{"t": x["t"], "o": float(x["o"]), "h": float(x["h"]), "l": float(x["l"]), "c": float(x["c"]), "v": float(x["v"]), "n": x["n"]} for x in k])
        k[k.t < stop].to_csv(HOURLY / f"{coin}.csv", index=False, lineterminator="\n")
        print(coin, len(k), pd.to_datetime(k.t.min(), unit="ms"))


def show():
    data = r.load()
    close, start, _ = data
    b = r.trades(*data)
    f = b[b.line == "EWY"].reset_index(drop=True)
    print("FUND ALONE, after costs, by month")
    for m, x in r.nights(f, "net").groupby(f.day.dt.to_period("M").to_numpy()):
        print(r.line_of(f"  {m}", x))
    n = r.nights(f, "net")
    print(r.line_of("  without March and April", n[n.index >= "2026-05-01"]))
    print(r.line_of("  from June on", n[n.index >= "2026-06-01"]))
    late = r.trades(*data, enter=24)
    late = late[late.line == "EWY"]
    print(r.line_of("  entered at 00:00 UTC", r.nights(late, "net")))
    for lab, k in (("fund dearer than its shares", f.gap > 0), ("fund cheaper than its shares", f.gap < 0)):
        print(r.line_of("  " + lab, r.nights(f[k], "net")))
    x, y = f.gap.to_numpy(), f.after.to_numpy()
    print(f"  what follows on the distance: slope {np.polyfit(x, y, 1)[0]:+.2f}, correlation {np.corrcoef(x, y)[0, 1]:+.2f}; from June {np.corrcoef(x[f.day >= '2026-06-01'], y[f.day >= '2026-06-01'])[0, 1]:+.2f}")
    print("\nTHE SAME RULE AT OTHER HOURS OF THE DAY (fund; distance over 12 hours, held 8; before costs; Seoul awake or not)")
    for hour in (0, 4, 8, 12, 16, 20):
        g = []
        for day, before in r.openings():
            e = before + pd.Timedelta(hours=hour) if hour >= 8 else day + pd.Timedelta(hours=hour)
            a, z = e - pd.Timedelta("12h"), e + pd.Timedelta("8h")
            w = r.legs("EWY", close, a) if a in close.index else None
            if w is None or not {a, e} <= set(close.index) or not {e, z} <= set(start.index):
                continue
            k = list(w.index)
            d, q = 1e4 * float(w @ np.log(close.loc[e, k] / close.loc[a, k])), 1e4 * float(w @ (start.loc[z, k] / start.loc[e, k] - 1))
            if np.isfinite([d, q]).all() and abs(d) >= r.MOVE:
                g.append((day, -np.sign(d) * q))
        print(r.line_of(f"  decided at {hour:02d}:00 UTC", pd.Series(dict(g))))
    c = pd.DataFrame({k: (lambda q: pd.Series(q.c.to_numpy(), pd.to_datetime(q.t, unit="ms") + H))(pd.read_csv(HOURLY / f"{k}.csv")) for k in COINS})
    o = pd.DataFrame({k: (lambda q: pd.Series(q.o.to_numpy(), pd.to_datetime(q.t, unit="ms")))(pd.read_csv(HOURLY / f"{k}.csv")) for k in COINS})
    print("\nHOUR BY HOUR, fund, hourly candles, nights from June (same trades): gain before costs, bp, from the next trade after 20:00 UTC")
    j = f[f.day >= "2026-06-02"]
    path = []
    for t in j.itertuples():
        a, e = pd.Timestamp(dict(r.openings())[t.day]) + pd.Timedelta("8h"), t.day - pd.Timedelta("4h")
        w = r.legs("EWY", close, a)
        k = list(w.index)
        path.append([-np.sign(t.gap) * 1e4 * float(w @ (o.loc[e + i * H, k] / o.loc[e, k] - 1)) for i in range(0, 19)])
    path = pd.DataFrame(path, j.day)
    print("  hour   " + " ".join(f"{(20 + i) % 24:5d}" for i in range(1, 19)))
    print("  mean   " + " ".join(f"{v:5.0f}" for v in path.mean()[1:]))
    print("  middle " + " ".join(f"{v:5.0f}" for v in path.median()[1:]))
    for wait in (1, 2, 3):
        s = path[8] - path[wait]
        print(r.line_of(f"  entered {wait} h later, before costs", s))
    for coin in ("SMSN", "SKHX", "EWY"):
        q = pd.read_csv(HOURLY / f"{coin}.csv")
        q["at"] = pd.to_datetime(q.t, unit="ms")
        z = q[q["at"].dt.hour == 19]
        print(f"  {coin}, 19:00 to 20:00 UTC: trades an hour, middle {z.n.median():.0f}, fewest {z.n.min()}; dollars, middle {(z.c * z.v).median() / 1e3:.0f} k; high less low, middle {1e4 * ((z.h - z.l) / z.c).median():.0f} bp")


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else show()
