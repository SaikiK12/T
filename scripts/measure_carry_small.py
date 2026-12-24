"""What the carry books of R439 (five venues, and four: without KuCoin) cost and earn at the size of a small account: 2,000 dollars cut
into 20 pairs is 40 legs of 50.

The legs of its trades since 2025-10-01 are priced on the books shown now (half-spread and walk for 50, 250 and 1,000 dollars, plus the
taker fee each venue lists for the contract). Binance's futures interface is closed to us: its leg is set by hand. No payment, no price
move and no direction is read; the gains are those already published in experiments/carry5_v1/results.

usage: python scripts/measure_carry_small.py books | yield"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import record_book_costs as rb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
R439 = ROOT / "experiments/carry5_v1"
OUT = ROOT / "docs/reviews/carry_small_books.csv"
SIZES = (50, 250, 1000)
BOOKS = {"book5": "five venues", "ref4": "four venues, without KuCoin"}
BINANCE = 10.0                                                      # bp a leg-side: 5 of fee, 5 for a thin book. Assumed
GATE = "https://api.gateio.ws/api/v4/futures/usdt"
HL_FEE = 0.00045


def trades(tag):
    t = pd.read_csv(R439 / "results/trades_v2.csv")
    t = t[t.tag == tag]
    d = pd.read_csv(R439 / "results/daily.csv", parse_dates=["date"])
    day0 = d[d.tag == tag].date.min() - pd.Timedelta(days=int(t.entry_day.min()))
    return t.assign(entry=day0 + pd.to_timedelta(t.entry_day, unit="D"), exit=day0 + pd.to_timedelta(t.exit_day, unit="D"))


def gate(names):
    info = {c["name"]: c for c in rb.http(f"{GATE}/contracts")}
    for n in names:
        c = info.get(n)
        if c and not c.get("in_delisting"):
            m = float(c["quanto_multiplier"])
            b = rb.http(f"{GATE}/order_book?contract={quote(n)}&limit=50")
            yield n, [[(float(x["p"]), float(x["s"]) * m) for x in b[s]] for s in ("bids", "asks")], float(c["taker_fee_rate"]), m * float(c.get("order_size_min") or 1)


def hyperliquid(names):
    import urllib.request
    for n in names:
        q = urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps({"type": "l2Book", "coin": n}).encode(), {"Content-Type": "application/json", "User-Agent": "lab/1"})
        b = json.loads(urllib.request.urlopen(q, timeout=20).read())
        time.sleep(0.25)
        if b and b["levels"][0] and b["levels"][1]:
            yield n, [[(float(x["px"]), float(x["sz"])) for x in s] for s in b["levels"]], HL_FEE, 0.0


def listed(venue, names):
    info = {s: e for s, _, e in rb.VENUES[venue][0](rb.http)}
    for n in names:
        if n in info:
            time.sleep(0.12)
            yield n, rb.VENUES[venue][1](rb.http, n, info[n]), float(info[n]["taker_fee"]), info[n]["mult"]


def one(venue, names):
    get = {"gate": gate, "hyperliquid": hyperliquid}.get(venue) or (lambda n: listed(venue, n))
    rows = []
    for n, (bids, asks), fee, unit in get(names):
        if not bids or not asks or asks[0][0] <= bids[0][0]:
            continue
        mid = (bids[0][0] + asks[0][0]) / 2
        walk = {f"walk_{s}": (rb.impact(asks, s, mid) + rb.impact(bids, s, mid)) / 2 for s in SIZES}
        rows.append(dict(venue=venue, symbol=n, fee_bp=1e4 * fee, unit_usd=unit * mid, **walk))
    return rows


def books():
    t, s = pd.concat(map(trades, BOOKS)), pd.read_csv(R439 / "symbols.csv").set_index("key")
    t = t[t.exit >= "2025-10-01"]
    legs = pd.concat([t[["coin", v]].rename(columns={v: "venue"}) for v in ("long", "short")])
    want = {v: sorted(s.loc[g.coin.unique(), v].dropna()) for v, g in legs.groupby("venue") if v != "binance"}
    with ThreadPoolExecutor(4) as ex:
        rows = [r for part in ex.map(lambda kv: one(*kv), want.items()) for r in part]
    d = pd.DataFrame(rows).round(3)
    d.insert(0, "read_utc", pd.Timestamp.now("UTC").strftime("%Y-%m-%dT%H:%MZ"))
    d.to_csv(OUT, index=False, lineterminator="\n")
    print({v: f"{(d.venue == v).sum()} of {len(n)}" for v, n in want.items()})


def legs_cost(tag):
    t, s, b = trades(tag), pd.read_csv(R439 / "symbols.csv").set_index("key"), pd.read_csv(OUT).set_index(["venue", "symbol"])
    t = t[t.exit >= "2025-10-01"]
    out = []
    for side in ("long", "short"):
        for coin, v in zip(t.coin, t[side]):
            k = (v, s.loc[coin, v])
            out.append(dict(venue=v, **({f"cost_{n}": BINANCE for n in SIZES} if v == "binance" else {f"cost_{n}": b.loc[k, "fee_bp"] + b.loc[k, f"walk_{n}"] if k in b.index else np.nan for n in SIZES}),
                            unit=b.loc[k, "unit_usd"] if k in b.index else np.nan))
    return pd.DataFrame(out)


def line(x):
    m = x.resample("MS").sum()
    return (f"{1e4 * x.mean():5.2f} bp a day = {2000 * x.mean():.2f} on 2,000 | months above zero {(m > 0).mean():.0%} | worst month {2000 * m.min():.0f}, worst day {2000 * x.min():.0f} | "
            f"best month {m.max() / m.sum():.0%} of the total | skew {x.skew():.1f}")


def yields(tag):
    c = legs_cost(tag)
    print(f"\n===== {BOOKS[tag]}\ncost of one leg, one side, bp (fee + half-spread + walk), legs of the trades since 2025-10-01")
    g = c.groupby("venue")
    print(pd.concat([g.size().rename("legs"), g.cost_50.count().rename("priced"), g[[f"cost_{n}" for n in SIZES]].mean().round(1), g.cost_50.median().round(1).rename("median_50")], axis=1).to_string())
    print("all legs, mean:", c[[f"cost_{n}" for n in SIZES]].mean().round(1).to_dict(), "| smallest order above 50 dollars:", int((c.unit > 50).sum()), "| cannot be filled at 1,000:", int((c.cost_50.notna() & c.cost_1000.isna()).sum()))
    d = pd.read_csv(R439 / "results/daily.csv", parse_dates=["date"])
    d = d[d.tag == tag].set_index("date")
    per_bp = (d.net_1x - d.net_2x) / 7                                                        # what one bp a leg-side takes from each day
    by_venue = lambda n: (g[f"cost_{n}"].mean() * g.size()).sum() / len(c)                    # a leg without a book takes its venue's mean
    for name, bp in (("7 (R439)", 7.0), *((f"{by_venue(n):.1f} (legs of {n})", by_venue(n)) for n in SIZES)):
        x = d.net_1x - per_bp * (bp - 7)
        print(f"\ncost {name}\n  all years  {line(x)}\n  last year  {line(x['2025-10-01':])}")
        print("  by year, bp a day:", (1e4 * x.groupby(x.index.year).mean()).round(2).to_dict())
    v, k = trades(tag), 40 * len(d)                                                           # 20 pairs of two legs, each fully paid
    apart = v.price_pnl.abs() > 0.5
    x = (d.net_1x - per_bp * (by_venue(50) - 7)).mean()
    gone = v[apart]
    print(f"\nwithout the {len(gone)} trades whose legs parted by more than half ({gone.price_pnl.sum() + gone.funding_pnl.sum():+.2f} legs in all, {', '.join(gone.coin)}): "
          f"{2000 * (x - (gone.price_pnl + gone.funding_pnl).sum() / k + len(gone) * 4 * by_venue(50) / 1e4 / k):.2f} on 2,000 a day at legs of 50; "
          f"check, all trades before costs: {1e4 * (v.price_pnl + v.funding_pnl).sum() / k:.2f} bp a day against {1e4 * (d.net_1x + 7 * per_bp).mean():.2f} in the daily file")
    print(f"\nbreak-even cost against cash (1.21 bp a day): {7 + (d.net_1x.mean() - 1.21e-4) / per_bp.mean():.0f} bp a leg-side over all years; turnover {per_bp.mean() * 1e4:.3f} legs per unit of capital a day")


if __name__ == "__main__":
    if sys.argv[1:] == ["books"]:
        books()
    elif sys.argv[1:] == ["yield"]:
        for tag in BOOKS:
            yields(tag)
    else:
        print(__doc__)
