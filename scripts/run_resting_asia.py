"""R1426 (M648), `experiments/resting_asia_v1/PREREG.md`: waiting orders like R1422's, renewed every hour, on eight Asian share contracts of trade.xyz, on the weekday nights their home exchange is shut. One read.
Every hour, one order to buy 200 bp under and one to sell 200 bp above the price at the home close moved by the middle contract; what is filled is closed about an hour into the next home session.

usage: python scripts/run_resting_asia.py design    the learning nights (8 June to 27 August 2026)
       python scripts/run_resting_asia.py read      the nights from 31 August to 9 November 2026, once"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import asiaclose_rule as clock                                                   # noqa: E402
import run_late_hours as late                                                    # noqa: E402
import run_resting_weekend as rest                                               # noqa: E402

LANE, DATA, H = ROOT / "experiments/resting_asia_v1", ROOT / "data/xyz_asia_1h", 3_600_000
AWAY, THROUGH, SHARE = rest.AWAY, rest.THROUGH, rest.SHARE                       # 200 bp, 5 bp, 15% of the capital a fill: R1422's
SMALL, YEAR = 3000., 195                                                         # dollars traded in the hour of the fill; nights a year
HOME = dict(SKHX="KRX", SMSN="KRX", HYUNDAI="KRX", SOFTBANK="TSE", KIOXIA="TSE", MINIMAX="HKEX", ZHIPU="HKEX", GIGADEV="SSE")
COST = dict(SKHX=2.8, SMSN=3.3, HYUNDAI=11.5, SOFTBANK=29.5, KIOXIA=11.7, MINIMAX=10.9, ZHIPU=7.2, GIGADEV=21.9)   # bp a fill: two fees of 0.9 and the dear tenth of the recorded books at 1,000 dollars, 00:00 to 04:00 UTC
SHUT = dict(KRX=(11, 24, 25), TSE=(15, 23, 25), HKEX=(8, 25, 27), SSE=(7, 25, 27))   # UTC hours from midnight of the evening: trade.xyz's last outside price, orders until, exit
NIGHTS = dict(design=("2026-06-08", "2026-08-27"), read=("2026-08-31", "2026-11-09"))
SPAN = dict(design=("2026-06-01", "2026-08-28T04:00"), read=("2026-08-24", "2026-11-10T04:00"))


def fetch(a, b):
    a, b = (int(pd.Timestamp(x).value // 10 ** 6) for x in (a, b))
    rows = []
    for c in HOME:
        ask = {"type": "candleSnapshot", "req": {"coin": f"xyz:{c}", "interval": "1h", "startTime": a, "endTime": b - 1}}
        for k in range(7):
            try:
                q = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(ask).encode(), {"Content-Type": "application/json"})
                got = json.load(urllib.request.urlopen(q, timeout=40))
                break
            except OSError:
                if k == 6:
                    raise
                time.sleep(4 * (k + 1))
        rows += [(c, x["t"], *(float(x[z]) for z in "ohlcv"), int(x["n"])) for x in got if a <= x["t"] < b]
        time.sleep(1.2)
    return pd.DataFrame(rows, columns="coin t o h l c v n".split())


def night(px, d):
    """{contract: (first hour, last, exit, close, high, low, dollars)} for the evening d, in bp of its price at the home close; index: hours from midnight.
    Its exchange trades on d and on d + 1; the contract is seven days old and traded in the hour before the close. An hour without a trade keeps the last price."""
    s, out = int(pd.Timestamp(d).value // 10 ** 6), {}
    for c, g in px.items():
        a, b, x = SHUT[HOME[c]]
        if not all(clock.trading_day(HOME[c], (pd.Timestamp(d) + pd.Timedelta(days=k)).date()) for k in (0, 1)):
            continue
        if g.index.min() > s - 7 * 24 * H or not g.n.get(s + (a - 1) * H, 0) > 0:
            continue
        r = g.reindex([s + k * H for k in range(27)])
        last = r.c.ffill().to_numpy()
        out[c] = a, b, x, *(1e4 * np.log(v / last[a - 1]) for v in (last, r.h.to_numpy(), r.l.to_numpy())), (r.v * r.c).fillna(0).to_numpy()
    return out


def middle(w, a, k):
    """The middle contract's move from hour a - 1 to hour k (closes); 0 under three contracts with a price."""
    v = [x[3][k] - x[3][a - 1] for x in w.values()]
    v = [x for x in v if x == x]
    return float(np.median(v)) if len(v) > 2 else 0.


def whole(p, a, b):
    """The contracts whose hours are not all there: a short answer would drop them in silence."""
    hours = pd.date_range(a, b, freq="h", inclusive="left").as_unit("ms").asi8
    have = p.groupby("coin").t.agg(lambda t: len(np.intersect1d(t, hours)) if hours[0] in set(t) else 0)
    return [c for c in HOME if have.get(c, 0) < .99 * len(hours)]


def fills(px, days, away=AWAY, through=THROUGH, small=SMALL, fair=1):
    """First fill of each contract on each side, each night. `bare`: from the order's price to the exit; `gain`: less the middle contract's move since the end of the hour of the fill."""
    out = []
    for d in days:
        w = night(px, d)
        for c, (a, b, x, last, hi, lo, usd) in w.items():
            for side in (1, -1):
                for k in range(a, b):
                    at = fair * middle(w, a, k - 1) - side * away
                    if side * (last[k - 1] - at) <= 0:                           # the price is already beyond: the order waits at the last price
                        at = last[k - 1]
                    if side * ((lo if side > 0 else hi)[k] - at) < -through and usd[k] >= small:
                        bare = side * (last[x - 1] - at)
                        out.append((d, c, side, k, bare - side * (middle(w, a, x - 1) - middle(w, a, k)), bare))
                        break
    return pd.DataFrame(out, columns="night coin side hour gain bare".split())


def account(q, days, col="bare", times=1, more=0.):
    return (SHARE * (q[col] - times * q.coin.map(COST) - more)).groupby(q.night).sum().reindex(days, fill_value=0.)


def line(name, x):
    return f"{late.line(name, x).replace('week-ends', 'nights')}; {x.mean() * YEAR / 365 * .2:+.2f} euros a day on 2,000"


def report(p, days):
    px = {c: g.set_index("t") for c, g in p.groupby("coin") if c in HOME}
    q = fills(px, days)
    a = account(q, days)
    half = len(days) // 2
    best = q.groupby("coin").bare.sum().nlargest(2).index
    return [f"word (decides): {rest.word(a)}", f"{len(days)} nights, {len(q)} fills, {(q.bare > 0).mean():.0%} above zero, at most {q.groupby(['night', 'side']).size().max()} one way", line("account, no hedge, after costs, bp of capital", a),
            line("  costs twice", account(q, days, times=2)), line("  with an ideal hedge (the middle contract, 4 bp)", account(q, days, "gain", more=4.)),
            *(line(f"  filled only when traded {x:.0f} bp beyond", account(fills(px, days, through=x), days)) for x in (20., 50.)), line("  orders at 300 bp", account(fills(px, days, 300.), days)), line("  the price at the close as fair price, no middle contract", account(fills(px, days, fair=0), days)),
            line(f"  without its two best contracts ({', '.join(best)})", account(q[~q.coin.isin(best)], days)), line("  Korea alone", account(q[q.coin.map(HOME) == "KRX"], days)),
            line("  first half of the nights", a.iloc[:half]), line("  second half", a.iloc[half:]),
            "by contract, fills and mean bp before costs: " + ", ".join(f"{c} {len(g)} {g.bare.mean():+.0f}" for c, g in q.groupby("coin"))], a


def main(what, lane=LANE, data=DATA, get=fetch):
    out = Path(lane) / f"results/{what}.txt"
    if what == "read":
        if hashlib.sha256((Path(lane) / "PREREG.md").read_bytes()).hexdigest() != (Path(lane) / "PREREG.sha256").read_text().split()[0]:
            sys.exit("the page changed after its freeze")
        if out.exists():
            sys.exit("already read")
    f = Path(data) / f"{what}.parquet"
    if not f.exists():
        p = get(*SPAN[what])
        if what == "read" and whole(p, *SPAN[what]):
            sys.exit(f"hours missing, nothing read: {whole(p, *SPAN[what])}")
        f.parent.mkdir(parents=True, exist_ok=True)
        p.to_parquet(f)
    days = [d.date() for d in pd.date_range(*NIGHTS[what]) if d.weekday() < 4]
    p = pd.read_parquet(f)
    text, a = report(p, days)
    if what == "design":
        text[0] = "learning nights, no word"
        rng, n = np.random.default_rng(1426), sum(pd.Timestamp(x).weekday() < 4 for x in pd.date_range(*NIGHTS["read"]))
        px = {c: g.set_index("t") for c, g in p.groupby("coin")}
        a = a[[len(night(px, d)) > 5 for d in days]]                                  # the read has seven contracts a night, the first learning weeks fewer
        text += [f"drawn from the {len(a)} nights with six contracts or more, {n} nights, {s:.0%} of the gain real: PAYS {h:.0%}, LOSES {z:.0%}" for s in (1, .5, .25, 0) for h, z in [rest.odds(a, n, s, rng)]]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    if sys.argv[1:] not in (["design"], ["read"]):
        sys.exit(__doc__)
    main(sys.argv[1])
