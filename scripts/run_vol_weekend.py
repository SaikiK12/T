"""R597: does buying the contracts on 30-day implied volatility for the week-end (Saturday to Monday, 09:00 UTC) pay after what the books really cost, on weeks nobody has read?
Protocol: experiments/vol_weekend_v1/PREREG.md. The week's helpers are R595's (scripts/run_vol_week.py).

usage: python scripts/run_vol_weekend.py design            power, from weeks already read
       python scripts/run_vol_weekend.py look 1|2          once each, not before 2027-07-05 and 2028-04-03 (fetches its own rows, three minutes)"""
import hashlib
import json
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import fetch_bitfinex_vol_perps as F  # noqa: E402
import run_vol_week as W  # noqa: E402

LANE, DATA = ROOT / "experiments/vol_weekend_v1", ROOT / "data/vol_perps_fwd"
H, FIRST = pd.Timedelta(hours=1), pd.Timestamp("2026-10-03")                       # a Saturday
LOOKS = {1: ("2027-06-26", "2027-07-05", 2.4), 2: ("2028-03-25", "2028-04-03", 2.0)}   # last Saturday, first day of the read, bar on t
PAST, EMPTY = 156, 200.                                                            # weeks of the index in the long estimate; bp charged when the book shown does not hold 1,000 dollars
t = lambda x: W.M.nw(np.asarray(x, float), 2)


def leg(d, sats, pay=True, start=9, end=57):
    """Gain before costs of a purchase from Saturday 09:00 to Monday 09:00 (hours counted from Saturday 00:00), share of the amount, less what the buyer pays. Missing without both quotes, or when the middle has not moved (a halted contract)."""
    if d.empty:
        return pd.Series(np.nan, index=sats)
    a, b = (W.at(d, sats + k * H).mid.to_numpy() for k in (start, end))
    b = np.where(a == b, np.nan, b)
    f = W.charged(d) if pay else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    return pd.Series(b / a - 1 - np.array([f[(f.index > s + start * H) & (f.index <= s + end * H)].sum() for s in sats]), index=sats)


def costs(books, contract, sats):
    """Both crossings of 1,000 dollars, share of the amount: the first book recorded from 09:00 to 10:00 on Saturday (purchase) and on Monday (sale). A week lacking one takes the mean of the weeks that have both."""
    b = books[books.contract == contract].set_index("utc").sort_index()

    def side(when, column):
        k = b.index.searchsorted(when)
        if k == len(b) or b.index[k] - when > H:
            return np.nan
        return EMPTY if pd.isna(b[column].iloc[k]) else float(b[column].iloc[k])
    c = pd.Series([side(s + 9 * H, "buy_1000_bp") + side(s + 57 * H, "sell_1000_bp") for s in sats], index=sats) / 1e4
    return c.fillna(c.mean()), int(c.notna().sum())


def long_estimate(index, short, cost):
    """The net seen through a longer past: the index's week-end over its last weeks, less what the contract gives up against it and the cost, both on the new weeks. Returns the mean and its t."""
    parts = index[-PAST:], short, cost
    mean = parts[0].mean() + parts[1].mean() - parts[2].mean()
    error = sum((x.mean() / t(x)) ** 2 if x.std() > 0 else 0. for x in parts) ** .5
    return mean, mean / error


def word(gross, net, estimate, bar):
    if t(gross) >= 2 and net.mean() > 0 and estimate[1] >= bar:
        return "PAYS"
    return "ABSENT" if net.mean() <= 0 and estimate[0] <= 0 else "UNDECIDED"


def show(lab, x):
    x = x.dropna()
    if len(x) < 6:
        return print(f"  {lab:44s} {len(x):3d} weeks, too few")
    top = x.sort_values(ascending=False)
    print(f"  {lab:44s} {len(x):3d} weeks {1e4 * x.mean():+5.0f} bp a week (t {t(x):+.2f}) = {1e4 * x.mean() / 7:+.1f} a day; above zero {(x > 0).mean():.0%}, skew {x.skew():+.1f}, worst {1e4 * x.min():+.0f}, best {1e4 * x.max():+.0f}, without the 5 best {1e4 * top[5:].mean():+.0f}")


def read():
    """R595's weeks: gross of the leg, contract less Deribit's index, and Deribit's index since April 2021; both coins, half each."""
    old = pd.date_range("2024-04-06", "2026-09-26", freq="7D")
    long = pd.date_range("2021-04-03", "2026-09-26", freq="7D")
    pair = lambda x: pd.concat(x, axis=1).mean(axis=1, skipna=False).dropna()
    q = pair([leg(W.deribit(c), long, pay=False) for c in ("BTC", "ETH")])
    g = pair([leg(W.load(n), old) for n in ("BVIV", "EVIV")])
    return g, q


def design():
    g, q = read()
    q.round(6).rename("gain").to_csv(LANE / "results/index_weeks.csv", index_label="saturday")
    show("the leg on R595's weeks, before costs", g)
    show("the contracts less Deribit's index", g - q.reindex(g.index))
    show("Deribit's index since April 2021", q)
    joint = pd.concat([q.reindex(g.index), g - q.reindex(g.index)], axis=1).dropna().to_numpy()
    joint, past, rng = joint - joint.mean(axis=0), q[-PAST:], np.random.default_rng(597)
    print("Chance of each word, 2,000 draws of four weeks in a row; the index's past weeks are the real ones, the contract gives up 39 bp, cost as said")
    for season, cost in ((330., 47.), (263., 94.), (200., 47.), (200., 94.), (133., 94.), (39., 94.), (39., 47.)):
        end = {1: [], 2: []}
        for _ in range(2000):
            k = np.concatenate([np.arange(s, s + 4) for s in rng.integers(0, len(joint) - 3, 20)])[:78]
            i, s = joint[k, 0] + season / 1e4, joint[k, 1] - 39e-4
            for look, n in ((1, 39), (2, 78)):
                x, c = pd.Series(i[:n] + s[:n]), pd.Series(np.full(n, cost / 1e4))
                end[look].append(word(x, x - c, long_estimate(pd.concat([past, pd.Series(i[:n])]), pd.Series(s[:n]), c), LOOKS[look][2]))
        both = [a if a != "UNDECIDED" else b for a, b in zip(end[1], end[2])]
        say = lambda x: ", ".join(f"{w} {x.count(w) / len(x):.0%}" for w in ("PAYS", "ABSENT", "UNDECIDED"))
        print(f"  index {season:+.0f} a week-end, cost {cost:.0f}: true net {season - 39 - cost:+.0f}; look 1 {say(end[1])}; by look 2 {say(both)}")


def fetch(last):
    DATA.mkdir(parents=True, exist_ok=True)
    out = {}
    for n in ("BVIV", "EVIV"):
        f = DATA / f"{n}_status_{last:%Y%m%d}.parquet"
        if not f.exists():
            F.START, F.END = (int(x.timestamp() * 1000) for x in (FIRST - 3 * W.D, last + 3 * W.D))
            rows = [[r[i] for i in F.FIELDS] for x in F.pages(f"/status/deriv/t{n}F0:USTF0/hist", 5000) for r in x]
            pd.DataFrame(rows, columns=list(F.FIELDS.values())).drop_duplicates("t").to_parquet(f, index=False)
        d = pd.read_parquet(f)
        d.index = pd.to_datetime(d.pop("t"), unit="ms")
        out[n] = d.sort_index()
    index = {}
    for c in ("BTC", "ETH"):
        rows, end = [], int((last + 3 * W.D).timestamp() * 1000)
        while end > FIRST.timestamp() * 1000:
            r = F.requests.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params=dict(currency=c, start_timestamp=int(FIRST.timestamp() * 1000), end_timestamp=end, resolution=3600), timeout=60).json()["result"]
            rows += r["data"]
            if not r.get("continuation"):
                break
            end = r["continuation"]
        x = pd.DataFrame(rows).drop_duplicates(0).sort_values(0)
        index[c] = pd.DataFrame({"mid": x[4].to_numpy(float)}, index=pd.to_datetime(x[0], unit="ms") + H)
    return out, index


def hyperliquid(books, sats):
    """The same week-ends on mkts:BVIV: 1,000 dollars bought and sold through the book recorded within the hour, 9 bp of fee a side."""
    b = books[books.contract == "mkts:BVIV"].set_index("utc").sort_index()
    mid = (b.bid + b.ask) / 2
    price = {9: mid * (1 + b.buy_1000_bp.fillna(EMPTY) / 1e4), 57: mid * (1 - b.sell_1000_bp.fillna(EMPTY) / 1e4)}

    def at(s, k):
        i = b.index.searchsorted(s + k * H)
        return price[k].iloc[i] if i < len(b) and b.index[i] - s - k * H <= H else np.nan
    return pd.Series([at(s, 57) / at(s, 9) - 1 - 18e-4 for s in sats], index=sats)


def look(k):
    h = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    for f, x in json.loads((LANE / "inputs.json").read_text()).items():
        assert h(ROOT / f) == x, f
    assert h(LANE / "PREREG.md") == (LANE / "PREREG.sha256").read_text().split()[0], "PREREG.md"
    last, day, bar = pd.Timestamp(LOOKS[k][0]), LOOKS[k][1], LOOKS[k][2]
    out = LANE / f"results/look{k}.txt"
    assert f"{datetime.now(timezone.utc):%Y-%m-%d}" >= day and not out.exists(), "too early, or already read"
    if k == 2:                                                                       # a second look only after an undecided first
        assert "ANSWER: UNDECIDED" in (LANE / "results/look1.txt").read_text(), "decided at look 1"
    subprocess.run(["git", "fetch", "-q", "origin", "claude/vol-books-data"], cwd=ROOT, check=True)
    books = pd.read_csv(StringIO(subprocess.run(["git", "show", "FETCH_HEAD:vol_books.csv"], cwd=ROOT, check=True, capture_output=True, text=True).stdout))
    books["utc"] = pd.to_datetime(books.utc).dt.tz_localize(None)
    sats, (con, index) = pd.date_range(FIRST, last, freq="7D"), fetch(last)
    pair = lambda x: pd.concat(x, axis=1).mean(axis=1, skipna=False)
    each = {n: (leg(d, sats), *costs(books, n, sats)) for n, d in con.items()}
    g, c = pair([v[0] for v in each.values()]), pair([v[1] for v in each.values()])
    q = pair([leg(d, sats, pay=False) for d in index.values()])
    ok = g.notna() & q.notna()
    g, c = g[ok], c[ok]
    past = pd.read_csv(LANE / "results/index_weeks.csv", index_col=0, parse_dates=True).gain
    est = long_estimate(pd.concat([past, q.dropna()]), g - q[ok], c)
    enough = [int(ok.sum()), *(v[2] for v in each.values())]
    assert min(enough) >= len(sats) // 2, f"too few weeks to read (both contracts, then recorded costs): {enough}; nothing shown"
    text = StringIO()
    with redirect_stdout(text):
        print(f"ANSWER: {word(g, g - c, est, bar)}; the week-end in the contract's price: {'LEFT' if t(g) >= 2 else 'NOT SEEN'}")
        print(f"  long estimate: {1e4 * est[0]:+.0f} bp a week (t {est[1]:+.2f}, bar {bar}); cost of the two crossings {1e4 * c.mean():.0f} bp, recorded on " + ", ".join(f"{v[2]} of {len(sats)} weeks ({n})" for n, v in each.items()))
        print("  weeks left out: " + (", ".join(f"{s:%Y-%m-%d}" for s in sats[~ok]) or "none"))
        for lab, x in (("after costs", g - c), ("before costs", g), ("costs twice", g - 2 * c), ("the contracts less Deribit's index", g - q[ok]), ("Deribit's index", q)):
            show(lab, x)
        for n, v in each.items():
            show(f"{n}, after costs", v[0] - v[1])
        show("R595's other half (sold Thursday to Saturday), before costs", pair([-leg(d, sats, start=-39, end=9) for d in con.values()]))
        show("Hyperliquid's BVIV, 1,000 $ through the book, fees, before its payments", hyperliquid(books, sats))
    with out.open("x") as f:
        f.write(text.getvalue())
    print(text.getvalue())


if __name__ == "__main__":
    {"design": design, "look": lambda: look(int(sys.argv[2]))}[sys.argv[1]]()
