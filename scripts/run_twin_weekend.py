"""R1402 (M630), `experiments/twin_weekend_v1/PREREG.md`: two contracts on near-twin markets (S&P 500 and Nasdaq, the two oils, gold and silver...) that trade while their markets are shut.
Their common move is news; is the gap between them noise, given back when the markets reopen on Sunday evening?

usage: python scripts/run_twin_weekend.py fetch | design | read"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_fx_perps import get  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA, LANE = ROOT / "data/twin_perps", ROOT / "experiments/twin_weekend_v1"
HOUR = 3_600_000
ENOUGH, BAR = 15, 2                                                           # week-ends needed for a word; a gap trades from BAR times its cost
# pair: venue, contracts, amounts per dollar of the pair (each leg weighs the same risk), sign of the second (-1 when it is quoted the other way round), cost in and out, bp of the amount, hour of the reopening in New York
PAIRS = {
    "S&P / Nasdaq": ("xyz", ("SP500", "XYZ100"), (.63, .37), 1, 2.2, 18),
    "WTI / Brent": ("xyz", ("CL", "BRENTOIL"), (.48, .52), 1, 2.6, 18),
    "gold / silver": ("lighter", ("XAU", "XAG"), (.67, .33), 1, 1.2, 18),
    "platinum / palladium": ("xyz", ("PLATINUM", "PALLADIUM"), (.51, .49), 1, 10.7, 18),
    "euro / yen": ("xyz", ("EUR", "JPY"), (.61, .39), -1, 4.2, 17),
}
BESIDE = {
    "WTI / Brent on Lighter": ("lighter", ("WTI", "BRENTOIL"), (.48, .52), 1, 1.2, 18),
    "platinum / palladium on Lighter": ("lighter", ("XPT", "XPD"), (.51, .49), 1, 9.8, 18),
    "gold / silver on trade.xyz": ("xyz", ("GOLD", "SILVER"), (.67, .33), 1, 13.0, 18),
}
MARKETS = {"XAU": 92, "XAG": 93, "WTI": 145, "BRENTOIL": 159, "XPT": 147, "XPD": 146}
EARLY, SUMMER, AUTUMN = (pd.date_range(a, b, freq="W-FRI") for a, b in (("2025-10-31", "2026-04-10"), ("2026-04-17", "2026-09-25"), ("2026-10-02", "2026-11-06")))
FRESH = EARLY.union(AUTUMN)
COUNTED = {"euro / yen": AUTUMN, "gold / silver": EARLY}                      # R1401 read the euro and the yen this way before; gold and silver are no longer shut at the week-end since 24 July and 11 September 2026 (CME)
END = "2026-11-09 04:00"


def ms(x):
    return int(pd.Timestamp(x).value // 10 ** 6)


def table(venue, coin):
    return pd.read_parquet(DATA / f"{venue}_{coin}.parquet")


def marks(d, venue, friday, reopen, shift=0):
    """Last trade before Saturday 00:00 UTC and before the entry (Sunday 20:00 UTC), next trade after it, last trade before the exit four hours later; None when one is missing.
    Hourly candles (Lighter) tell more: the entry must come before the market reopens and the exit after."""
    n = (4 if venue == "xyz" else 1) * HOUR
    a, e = ms(friday + pd.Timedelta(days=1)), ms(friday + pd.Timedelta(days=2 - shift, hours=20))
    x, r = e + 4 * HOUR, ms((friday + pd.Timedelta(days=2, hours=reopen)).tz_localize("America/New_York"))
    d = d[d.v > 0]

    def last(since, mark):
        k = d[(d.t >= since) & (d.t + n <= mark)]
        return k.c.iloc[-1] if len(k) else None

    exact = venue == "lighter" and not shift
    first = d[(d.t >= e) & (d.t + n <= (r if exact else x))]
    out = [last(a - 4 * HOUR, a), last(e - 4 * HOUR, e), first.o.iloc[0] if len(first) else None, last(r if exact else e, x)]
    return None if None in out else out


def pair_rows(name, spec, fridays, shift=0):
    """gap: what the pair's two legs did apart from each other since Saturday, bp of the pair's amount; back, back_last: the same gap's fall from the entry to the exit; common: the move they shared."""
    venue, coins, share, sign, cost, reopen = spec
    data, rows = [table(venue, c) for c in coins], []
    for f in fridays:
        m = [marks(d, venue, f, reopen, shift) for d in data]
        if None in m:
            continue
        drift = [1e4 * np.log(k[1] / k[0]) for k in m]
        after, after_last = [1e4 * (k[3] / k[2] - 1) for k in m], [1e4 * (k[3] / k[1] - 1) for k in m]
        apart = lambda v: share[0] * v[0] - sign * share[1] * v[1]
        shared = lambda v: share[0] * v[0] + sign * share[1] * v[1]
        rows.append((f, name, apart(drift), -apart(after), -apart(after_last), shared(drift), -shared(after), cost))
    return pd.DataFrame(rows, columns=["friday", "pair", "gap", "back", "back_last", "common", "common_back", "cost"])


def trades(rows, bar=BAR):
    """Every gap of `bar` times its cost or more is traded: buy the leg that lags, sell the leg that leads."""
    k = rows[rows.gap.abs() >= bar * rows.cost]
    s = np.sign(k.gap)
    return k.assign(gross=s * k.back, last=s * k.back_last, net=s * k.back - k.cost)


def weeks(k, col):
    return k.groupby("friday")[col].mean()


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


def word(gross, net):
    """One-sided 5% bars of Student's law. PAYS: above zero after costs; RETURNS: above zero before costs only; ABSENT: under zero after costs."""
    if len(gross) < ENOUGH:
        return "UNDECIDED"
    bar = student.ppf(.95, len(gross) - 1)
    if tstat(gross) >= bar:
        return "PAYS" if tstat(net) >= bar else "RETURNS"
    return "ABSENT" if tstat(net) <= -bar else "UNDECIDED"


def line(name, x):
    if len(x) < 3:
        return f"{name:52s} {len(x)} week-ends"
    return f"{name:52s} {len(x):3d} week-ends: {x.mean():+6.1f} bp (t {tstat(x):+.2f}, deviation {x.std(ddof=1):.0f}), above zero {np.mean(x > 0):.0%}, worst {x.min():+.0f}, best {x.max():+.0f}, without the best {np.sort(x)[:-1].mean():+.1f}"


def share_back(name, x, y):
    if len(x) < 5:
        return f"{name:52s} {len(x)} week-ends"
    b, c = np.polyfit(x, y, 1, cov=True)
    return f"{name:52s} {len(x):3d} week-ends, deviation {x.std():4.0f} bp, share given back {b[0]:+.2f} (error {np.sqrt(c[0, 0]):.2f})"


def fresh():
    """Only what nobody has read as pairs, and only while the markets were shut."""
    return pd.concat([pair_rows(k, v, COUNTED.get(k, FRESH)) for k, v in PAIRS.items()], ignore_index=True)


def report(rows):
    k = trades(rows)
    gross, net = weeks(k, "gross"), weeks(k, "net")
    w = word(gross, net)
    out = [f"word: {w}", line("after costs, from the next trade (decides)", net), line("before costs, from the next trade (decides)", gross), line("before costs, from the last trade", weeks(k, "last")), line("costs twice", net * 2 - gross)]
    out.append(f"skew of the week-ends after costs {net.skew():+.2f}, best share of the total {net.max() / net.sum():.0%}")
    early = net.index < "2026-05-01"
    out += [line("  October 2025 to April 2026, after costs", net[early]) + f"; alone it would say {word(gross[early], net[early])}", line("  October and November 2026, after costs", net[~early])]
    for p in PAIRS:
        out += [line(f"  {p}, after costs", k[k.pair == p].set_index("friday").net), share_back(f"    {p}: the gap", *(rows[rows.pair == p][c] for c in ("gap", "back"))), share_back(f"    {p}: the common move", *(rows[rows.pair == p][c] for c in ("common", "common_back")))]
    out.append(line("without one pair, the lowest mean after costs", min((weeks(k[k.pair != p], "net") for p in PAIRS), key=lambda x: x.mean())))
    return w, out, k


def beside():
    out = [line(f"{k}, all weeks but the summer, after costs", trades(pair_rows(k, v, FRESH)).set_index("friday").net) for k, v in BESIDE.items()]
    out.append(line("gold / silver in October and November, after costs", trades(pair_rows("gold / silver", PAIRS["gold / silver"], AUTUMN)).set_index("friday").net))
    out += [line(f"{k}, the summer, after costs", trades(pair_rows(k, v, SUMMER)).set_index("friday").net) for k, v in {**{"gold / silver": PAIRS["gold / silver"]}, **BESIDE}.items() if v[0] == "lighter"]
    early = pd.concat([pair_rows(k, v, COUNTED.get(k, FRESH), 1) for k, v in PAIRS.items()])
    return out + [line("control: the same a day earlier, before costs", weeks(trades(early), "gross"))]


def fetch():
    DATA.mkdir(parents=True, exist_ok=True)
    for venue, coins, *_ in {**PAIRS, **BESIDE}.values():
        for c in coins:
            path, rows = DATA / f"{venue}_{c}.parquet", []
            if path.exists():
                continue
            if venue == "xyz":
                rows = [(x["t"], *(float(x[k]) for k in "ohlcv")) for x in get("https://api.hyperliquid.xyz/info", {"type": "candleSnapshot", "req": {"coin": f"xyz:{c}", "interval": "4h", "startTime": ms("2025-10-01"), "endTime": ms(END) - 1}})]
            else:
                for a in range(ms("2025-10-30"), ms(END), 480 * HOUR):
                    r = get(f"https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={MARKETS[c]}&resolution=1h&start_timestamp={a}&end_timestamp={min(a + 480 * HOUR, ms(END))}&count_back=500&set_timestamp_to_end=false")
                    rows += [(x["t"], *(float(x[k]) for k in ("o", "h", "l", "c", "v"))) for x in r["c"]]
                    time.sleep(.8)
            d = pd.DataFrame(rows, columns="t o h l c v".split()).drop_duplicates("t").sort_values("t")
            d[d.t < ms(END)].to_parquet(path, index=False)
            time.sleep(1)
            print(venue, c, len(d), "candles from", pd.Timestamp(d.t.min(), unit="ms"), "to", pd.Timestamp(d.t.max(), unit="ms"), flush=True)


def frozen():
    want = (LANE / "PREREG.sha256").read_text().split()[0]
    if hashlib.sha256((LANE / "PREREG.md").read_bytes()).hexdigest() != want:
        sys.exit("the page is not the frozen one")
    for name, h in json.loads((LANE / "inputs.json").read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            sys.exit(f"{name} is not the frozen one")


def design():
    """The summer, on trade.xyz's candles only, gold and silver at Lighter's cost. Of the unread week-ends: which pairs have their prices, and nothing else."""
    spec = {**PAIRS, "gold / silver": ("xyz", ("GOLD", "SILVER"), (.67, .33), 1, 1.2, 18)}
    rows = pd.concat([pair_rows(k, v, SUMMER) for k, v in spec.items()], ignore_index=True)
    _, out, k = report(rows)
    print("\n".join(["THE SUMMER, 24 week-ends (the look that wrote the rule)"] + [x for x in out[1:] if "October" not in x]))
    net = weeks(k, "net")
    print(line("  to 3 July", net[net.index < "2026-07-06"]) + "\n" + line("  from 10 July", net[net.index > "2026-07-06"]))
    for name, (venue, coins, *_) in spec.items():
        d = [table(venue, c) for c in coins]
        d = [(x.v * x.c)[x.t.isin([ms(f + pd.Timedelta(days=2, hours=20)) for f in SUMMER])].median() / 1e6 for x in d]
        print(f"  {name}: traded from Sunday 20:00 to Monday 00:00 UTC, median, million dollars: " + ", ".join(f"{c} {x:.2f}" for c, x in zip(coins, d)))
    print(line("control: the same a day earlier, before costs", weeks(trades(pd.concat([pair_rows(k, v, SUMMER, 1) for k, v in spec.items()])), "gross")))
    have = fresh()[["friday", "pair"]]
    print(f"\nunread: {have.friday.nunique()} week-ends with prices, " + ", ".join(f"{a} {b}" for a, b in have.pair.value_counts().items()))
    slots, rng, days = [set(g.pair) for _, g in have.groupby("friday")], np.random.default_rng(1402), rows.friday.unique()
    by = {f: g.set_index("pair") for f, g in rows.groupby("friday")}
    mean = k.groupby("pair").gross.mean()
    for share in (1, .5, .25, 0):
        cell = {}
        for i, f in enumerate(days):
            q = by[f][by[f].gap.abs() >= BAR * by[f].cost]
            v = np.sign(q.gap) * q.back - (1 - share) * mean.reindex(q.index)
            for s in set(map(frozenset, slots)):
                k = q.index.isin(s)
                cell[i, s] = (v[k].mean(), (v - q.cost)[k].mean()) if k.any() else None
        got = []
        for _ in range(4000):
            x = [y for y in (cell[i, frozenset(s)] for i, s in zip(rng.integers(len(days), size=len(slots)), slots)) if y]
            got.append(word(pd.Series([y[0] for y in x]), pd.Series([y[1] for y in x])))
        got = pd.Series(got).value_counts(normalize=True)
        print(f"{share:.0%} of the return is real: " + ", ".join(f"{k} {got.get(k, 0):.0%}" for k in ("PAYS", "RETURNS", "UNDECIDED", "ABSENT")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["fetch"]:
        fetch()
    elif a == ["design"]:
        design()
    elif a == ["read"]:
        frozen()
        path = LANE / "results/read.txt"
        if path.exists():
            sys.exit("already read")
        _, out, k = report(fresh())
        out += beside() + [f"  {r.friday:%Y-%m-%d} {r.pair:22s} gap {r.gap:+7.1f}, before costs {r.gross:+6.1f}, after {r.net:+6.1f}" for r in k.sort_values(["friday", "pair"]).itertuples()]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out) + "\n")
        print("\n".join(out))
    else:
        print(__doc__)
