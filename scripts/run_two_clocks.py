"""R1405 (M632), `experiments/two_clocks_v1/PREREG.md`: a Korean share and its New York line both trade day and night on trade.xyz, while Seoul sleeps through New York's day.
Is the distance that opens between the two contracts in New York's day given back once Seoul opens?

usage: python scripts/run_two_clocks.py fetch | design | read"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
DATA, LANE = ROOT / "data/two_clocks", ROOT / "experiments/two_clocks_v1"
END = "2026-09-30"                                                            # nothing later is fetched
BAR = pd.Timedelta("4h")
MOVE = 15.0                                                                   # bp of distance, per dollar of all legs, that trades
FEE = 0.9                                                                     # taker fee of a side, bp
# half of the spread at 5,000 dollars, bp, at 20:00 and at 04:00 UTC: medians of the books of 16 November to 18 December 2026
HALF = {"SKHX": (.5, .6), "SKHY": (.6, .8), "EWY": (.9, 1.1), "SMSN": (1.1, 1.1)}
# New York line, Seoul legs, first opening read
PAIRS = {"SKHY": (("SKHX",), "2026-07-30"), "EWY": (("SMSN", "SKHX"), "2026-03-17")}
SEOUL_SHUT = pd.to_datetime(["2026-05-01", "2026-05-05", "2026-05-25", "2026-06-03", "2026-07-17", "2026-08-17", "2026-09-24", "2026-09-25"])
NEW_YORK_SHUT = pd.to_datetime(["2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07"])
FIT, LEAST = 180, 60                                                          # weekday candles the shares are fitted on, and the fewest


def ask(body):
    got = subprocess.run(["curl", "-sS", "-m", "30", "-H", "Content-Type: application/json", "-d", json.dumps(body), "https://api.hyperliquid.xyz/info"], capture_output=True, text=True, check=True).stdout
    time.sleep(.6)
    return json.loads(got)


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    stop = int(pd.Timestamp(END).timestamp() * 1000)
    for coin in HALF:
        k = ask({"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "4h", "startTime": 1_760_000_000_000, "endTime": stop - 1}})
        k = pd.DataFrame([{"t": x["t"], "o": float(x["o"]), "c": float(x["c"]), "v": float(x["v"])} for x in k])
        k[k.t < stop].to_csv(DATA / f"{coin}.csv", index=False, lineterminator="\n")
        rows, since = [], int(pd.Timestamp("2026-03-01").timestamp() * 1000)
        while since < stop:
            got = ask({"type": "fundingHistory", "coin": f"xyz:{coin}", "startTime": since, "endTime": stop - 1})
            rows += [(x["time"], float(x["fundingRate"])) for x in got]
            if len(got) < 500:
                break
            since = got[-1]["time"] + 1
        pd.DataFrame(rows, columns=["t", "rate"]).drop_duplicates("t").to_csv(DATA / f"{coin}_paid.csv", index=False, lineterminator="\n")
        print(coin, len(k), "candles,", len(rows), "payments")


def load():
    close, start, paid = {}, {}, {}
    for coin in HALF:
        k = pd.read_csv(DATA / f"{coin}.csv")
        k = k[k.v > 0]
        t = pd.to_datetime(k.t, unit="ms")
        close[coin], start[coin] = pd.Series(k.c.to_numpy(), t + BAR), pd.Series(k.o.to_numpy(), t)
        f = pd.read_csv(DATA / f"{coin}_paid.csv")
        paid[coin] = pd.Series(1e4 * f.rate.to_numpy(), pd.to_datetime(f.t, unit="ms").dt.round("h"))
    return pd.DataFrame(close), pd.DataFrame(start), pd.DataFrame(paid)


def openings():
    """Seoul's trading days, each with the trading day before it, when New York held a session in between."""
    days = [d for d in pd.bdate_range("2026-03-03", pd.Timestamp(END) - pd.Timedelta("1D")) if d not in SEOUL_SHUT]
    return [(d, p) for p, d in zip(days, days[1:]) if any(x not in NEW_YORK_SHUT for x in pd.bdate_range(p, d - pd.Timedelta("1D")))]


def legs(line, close, anchor):
    """Weights of a purchase of the New York line against its Seoul legs, one dollar in all; the shares of the fund are fitted before the anchor."""
    seoul = PAIRS[line][0]
    if len(seoul) == 1:
        w = [1.0]
    else:
        r = np.log(close[[line, *seoul]]).diff()
        r = r[(r.index <= anchor) & (r.index.dayofweek < 5)].dropna().tail(FIT)
        if len(r) < LEAST:
            return None
        w = np.linalg.lstsq(r[list(seoul)].to_numpy(), r[line].to_numpy(), rcond=None)[0].clip(0)
    w = pd.Series([1.0, *-np.asarray(w)], [line, *seoul])
    return w / w.abs().sum()


def trades(close, start, paid, enter=20, move=MOVE):
    """One row a pair and an opening: the distance from 08:00 UTC of Seoul's last day to 20:00 UTC (last trades), then what the same legs do from the next trade to the next trade after 04:00 UTC of the opening day.
    `enter` 24 waits until Seoul's opening."""
    out = []
    for line, (_, first) in PAIRS.items():
        for day, before in openings():
            if day < pd.Timestamp(first):
                continue
            a, e, x = before + pd.Timedelta("8h"), day - pd.Timedelta("4h") if enter == 20 else day, day + pd.Timedelta("4h")
            w = legs(line, close, a)
            if w is None or not {a, e} <= set(close.index) or not {e, x} <= set(start.index):
                continue
            k = list(w.index)
            gap = 1e4 * float(w @ np.log(close.loc[e, k] / close.loc[a, k]))
            after = 1e4 * float(w @ (start.loc[x, k] / start.loc[e, k] - 1))
            p = paid.loc[(paid.index > e) & (paid.index <= x), k]
            if not np.isfinite([gap, after]).all() or abs(gap) < move:
                continue
            side = -np.sign(gap)                                              # against the distance
            cost = float(sum(abs(w[c]) * (sum(HALF[c]) + 2 * FEE) for c in k))
            out.append({"day": day, "line": line, "gap": gap, "after": after, "gross": side * after, "paid": side * float(p.sum() @ w), "hours": len(p), "cost": cost, "seoul": side * 1e4 * float(sum(w[c] * (start.loc[x, c] / start.loc[e, c] - 1) for c in k[1:]))})
    b = pd.DataFrame(out, columns=["day", "line", "gap", "after", "gross", "paid", "hours", "cost", "seoul"])
    b["net"], b["net2"] = b.gross - b.paid - b.cost, b.gross - b.paid - 2 * b.cost
    return b


def nights(b, col):
    return b.groupby("day")[col].mean()


def tweek(x):
    """Mean of the nights over its error, weeks as blocks; and the number of weeks."""
    r = x - x.mean()
    s = r.groupby(r.index.to_period("W-SUN")).sum()
    return (x.mean() / (np.sqrt((s ** 2).sum() * len(s) / (len(s) - 1)) / len(x)) if len(s) > 2 else np.nan), len(s)


def word(b):
    """PAYS: above zero after costs and payments at one chance in twenty, and still above zero at twice the costs. RETURNS: above zero before costs only. ABSENT: under zero after costs, at the same bar."""
    (g, n), (t, _) = tweek(nights(b, "gross")), tweek(nights(b, "net"))
    bar = student.ppf(.95, n - 1)
    if t >= bar and nights(b, "net2").mean() > 0:
        return "PAYS"
    if t <= -bar:
        return "ABSENT"
    return "RETURNS" if g >= bar else "UNDECIDED"


def line_of(name, x):
    if len(x) < 5:
        return f"{name:62s} {len(x)} nights"
    return f"{name:62s} {len(x):3d} nights: {x.mean():+6.1f} bp (t {tweek(x)[0]:+.2f}), middle {x.median():+.1f}, above zero {np.mean(x > 0):.0%}, best {x.max():+.0f}, worst {x.min():+.0f}, skew {x.skew():+.1f}"


def report(data):
    b = trades(*data)
    net = nights(b, "net")
    top = net.sort_values(ascending=False).index[:3]
    out = [f"word: {word(b)}", line_of("after costs and payments (decides)", net), line_of("before costs and payments", nights(b, "gross")), line_of("at twice the costs", nights(b, "net2")), line_of("without the three best nights", net.drop(top)),
           f"openings that could trade: {len({d for d, _ in openings() if d >= pd.Timestamp(PAIRS['EWY'][1])})}; costs {b.cost.mean():.1f} bp, payments {b.paid.mean():+.1f} bp a trade; share of the distance given back {b.gross.sum() / b.gap.abs().sum():+.2f}"]
    for k in PAIRS:
        s = b[b.line == k]
        out += [line_of(f"{k}, after costs", nights(s, "net")), line_of("  of which its Seoul legs, before costs", nights(s, "seoul"))]
    out += [line_of(f"  {m}", x) for m, x in net.groupby(net.index.to_period("M"))]
    monday = net.index.dayofweek == 0
    out += [line_of("openings of Tuesday to Friday", net[~monday]), line_of("openings of Monday", net[monday])]
    out.append(line_of("entered at 00:00 UTC, when Seoul opens", nights(trades(*data, enter=24), "net")))
    big = b[b.gap.abs() >= 2 * MOVE]
    out.append(line_of("distances of 30 bp and more", nights(big, "net")))
    out += [f"  {r.day:%Y-%m-%d} {r.line:5s} distance {r.gap:+7.1f}, before costs {r.gross:+7.1f}, after {r.net:+7.1f}" for r in b.sort_values(["day", "line"]).itertuples()]
    return b, out


def design(data, runs=4000):
    """Counts, sizes and odds only: the sign of what follows is drawn at random by week, so nothing here says whether the distance is given back."""
    b = trades(*data)
    for k in PAIRS:
        s = b[b.line == k]
        print(f"{k}: {len(s)} trades from {s.day.min():%Y-%m-%d} to {s.day.max():%Y-%m-%d}; distance in size: mean {s.gap.abs().mean():.0f}, middle {s.gap.abs().median():.0f}, largest {s.gap.abs().max():.0f} bp; what follows, in size: mean {s.after.abs().mean():.0f} bp; "
              f"cost {s.cost.mean():.2f} bp; payments in size {s.paid.abs().mean():.1f} bp; hours with a payment {s.hours.min()} to {s.hours.max()}")
    print(f"nights with a trade {b.day.nunique()}, weeks {b.day.dt.to_period('W-SUN').nunique()}; both pairs the same night {int((b.day.value_counts() == 2).sum())}")
    rng, weeks = np.random.default_rng(1405), b.day.dt.to_period("W-SUN")
    code, n = pd.factorize(weeks)[0], weeks.nunique()
    for share in (0, .05, .1, .15, .2, .3, .5):
        got = []
        for _ in range(runs // 4):
            s = rng.choice([-1, 1], n)[code]
            x = b.assign(gross=share * b.gap.abs() + s * b.after, paid=0.0)
            x["net"], x["net2"] = x.gross - x.cost, x.gross - 2 * x.cost
            got.append((word(x), nights(x, "net").mean()))
        w = pd.Series([g[0] for g in got]).value_counts(normalize=True)
        print(f"{share:.0%} of the distance given back: {np.mean([g[1] for g in got]):+5.1f} bp a night after costs (error {np.std([g[1] for g in got]):.1f}); " + ", ".join(f"{k} {w.get(k, 0):.0%}" for k in ("PAYS", "RETURNS", "UNDECIDED", "ABSENT")))


def frozen():
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != (LANE / "PREREG.sha256").read_text().split()[0]:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    elif sys.argv[1:] == ["design"]:
        design(load())
    elif sys.argv[1:] == ["read"]:
        frozen()
        path = LANE / "results/read.txt"
        if path.exists():
            sys.exit("already read")
        text = "\n".join(report(load())[1]) + "\n"
        path.write_text(text)
        print(text)
    else:
        print(__doc__)
