"""The two orders of R1425 (`experiments/resting_fwd/PREREG.md`) for the coming four hours, written out for a person. It sends nothing, holds no key and places no order.

usage: python scripts/weekend_orders.py now DOLLARS [CONTRACT:buy|sell ...]     the lines already taken this closure, in any order
It shows nothing before R1425's look has said PAYS: until then nobody here may see a week-end's prices."""
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_fwd as fwd                                                    # noqa: E402
import run_resting_holiday as hol                                                # noqa: E402

LOOK = ROOT / "experiments/resting_fwd/results/look.txt"


def waiting(p, start, bars, k, taken):
    """Orders to leave during bar `k` (1: the closure's first four hours), knowing only the candles of the bars before it: [(contract, +1 buy or -1 sell, dollars a unit)]."""
    s = int(pd.Timestamp(start).value // 10 ** 6)
    p = p[p.t < s + (k - 1) * fwd.BAR]
    names, c, _, _, m = hol.panel(p, start, bars)
    usual, net, out = fwd.steps(p, start, names), sum(side for _, side in taken), []
    if len(taken) >= fwd.MOST or not 1 <= k <= bars:
        return out
    last = p[p.t < s].sort_values("t").groupby("coin").c.last()
    for side in (1, -1):
        near = [(max(side * (c[i, k - 1] - m[k - 1]) + fwd.AWAY, 0.), i) for i, n in enumerate(names) if (n, side) not in taken and usual[i] > 0]
        for _, n, i, gap in sorted((gap / usual[i], names[i], i, gap) for gap, i in near)[:max(1 - side * net, 0)]:
            out.append((n, side, float(last[n] * np.exp((c[i, k - 1] - side * gap) / 1e4))))
    return out


def ticket(price, side, dollars, decimals):
    """Price and size as the venue takes them: five figures, 6 less `decimals` decimals, never nearer than the rule; size rounded down."""
    keep = min(max(4 - math.floor(math.log10(price)), 0), 6 - decimals)
    a = (math.floor if side > 0 else math.ceil)(round(price * 10 ** keep, 6)) / 10 ** keep
    return round(a, keep), math.floor(round(dollars / a * 10 ** decimals, 6)) / 10 ** decimals


def when(now):
    """The closure under way or the next one, and the bar that now belongs to (0: not started)."""
    day = pd.Timestamp(now).floor("D")
    for start, bars in fwd.closures(f"{day - pd.Timedelta(days=9):%Y-%m-%d}", f"{day + pd.Timedelta(days=9):%Y-%m-%d}"):
        k = math.floor((pd.Timestamp(now) - start) / pd.Timedelta(hours=4)) + 1
        if k <= bars:
            return start, bars, max(k, 0)


def allowed(look=LOOK):
    return look.exists() and "word (decides): PAYS" in look.read_text()


def ask(body):
    return json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=25))


def main(argv):
    if len(argv) < 2 or argv[0] != "now":
        sys.exit(__doc__)
    if not allowed():
        sys.exit("R1425 has not said PAYS: no order is shown, and no price of a week-end is asked for")
    money, taken = float(argv[1]), [(a.split(":")[0], {"buy": 1, "sell": -1}[a.split(":")[1]]) for a in argv[2:]]
    now = pd.Timestamp(time.time(), unit="s")
    start, bars, k = when(now)
    if k == 0:
        sys.exit(f"New York is open; the next closure starts on {start:%Y-%m-%d} at 00:00 UTC")
    s, rows = int(start.value // 10 ** 6), []
    for c in pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin:
        rows += fwd.winter.candles(c, s - fwd.MONTH - 2 * fwd.BAR, s + (k - 1) * fwd.BAR - 1)
        time.sleep(.3)
    p = pd.DataFrame(rows, columns="coin t o h l c v n".split()).query("n > 0")
    decimals = {x["name"].split(":")[-1]: x["szDecimals"] for x in ask({"type": "meta", "dex": "xyz"})["universe"]}
    print(f"closure of {start:%Y-%m-%d}, four hours number {k} of {bars}; {len(taken)} lines taken; good until {start + k * pd.Timedelta(hours=4):%H:%M} UTC, then ask again")
    for n, side, at in waiting(p, start, bars, k, taken):
        px, size = ticket(at, side, fwd.SHARE * money, decimals[n])
        print(f"{'BUY ' if side > 0 else 'SELL'} {n}: {size} at {px}, waiting only (post only), isolated {fwd.LEVERAGE}x")
    print(f"way out: everything at the market at {start + (bars + 1) * pd.Timedelta(hours=4):%A %H:%M} UTC, at the latest")


if __name__ == "__main__":
    main(sys.argv[1:])
