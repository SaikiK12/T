"""R1435, forward: R1434's volunteer on BTC and ETH alone, with an ask that follows the competition. Every Monday 00:00 UTC the
ask is the one of ASKS that would have left most over the 28 days before: dollars left to it while present x (ask - fees - 5 bp).
Everything else is R1434's frozen program (scripts/run_assignee.py), imported unchanged.

usage: python scripts/run_assignee_fwd.py fetch [seconds]     public trades of Kraken Futures, any time after the window
                                          count               lots and dollars by week, never a price after a lot
                                          rehearsal           the same rule on 28 September to 27 December 2026 (spent days)
                                          look                once, from 2 April 2027"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
import run_assignee as a  # noqa: E402

LANE, DATA, SPENT = R / "experiments/assignee_fwd", R / "data/kraken_assign_fwd", [R / "data/kraken_assign_sept", R / "data/kraken_assign"]
DAY = 86400; START, END = 1798588800, 1806537600                             # 30 December 2026 to 31 March 2027, 92 days
WARM = START - 30 * DAY                                                      # the ask of the first weeks needs the four before
ASKS, HOLD, BACK = (20.0, 23.0, 26.0, 30.0, 35.0, 40.0, 50.0, 60.0), 5.0, 28
PX = {"PF_XBTUSD": 83613.0, "PF_ETHUSD": 2688.4}                              # R1434's own prices, only to turn contracts into dollars


HELD = a.cap_open                                                           # R1434's own limit on dollars held


def monday(day): d = pd.Timestamp(day); return (d - pd.Timedelta(days=d.weekday())).strftime("%Y-%m-%d")


def best_ask(q, week):
    """The ask of the week that starts on `week`, from the present lots of the 28 days before; the dearest one when none had any."""
    first = (pd.Timestamp(week) - pd.Timedelta(days=BACK)).strftime("%Y-%m-%d"); x = q[(q.day >= first) & (q.day < week)]
    worth = (x.part * (x.ask - a.FEE - HOLD)).groupby(x.ask).sum().reindex(ASKS, fill_value=0.0)
    return float(worth.idxmax()) if worth.max() > 0 else ASKS[-1]


def lots(rows, trades, cap=a.CAP, unwinds=True):
    """Every lot at every ask, with the gap just before it."""
    o = []
    for k in ASKS: q = a.queue(rows, k, cap, unwinds); o.append(q[q.left > 0])
    q = pd.concat(o, ignore_index=True); q["day"] = pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d")
    q["before"] = [a.gap_before(trades(e), e.t0, e.side) for e in q.itertuples()]; return q


def follow(q, first, last, present=a.GAP):
    """The lots of each week at the ask of that week, and the list of asks. `present`: the asks are always chosen on present lots."""
    seen = q[q.before <= a.GAP]; o, asks = [], {}
    for w in sorted({monday(d) for d in pd.date_range(first, last)}):
        k = asks[w] = best_ask(seen, w); end = (pd.Timestamp(w) + pd.Timedelta(days=7)).strftime("%Y-%m-%d")
        o.append(q[(q.ask == k) & (q.day >= max(w, first)) & (q.day < end) & (q.day <= last) & (q.before <= present)])
    return pd.concat(o, ignore_index=True), asks


def sell(q, trades):
    """Adds the gap after each lot and the end of its sale, at the four delays."""
    for w in (1, a.WAIT, 30, 120): q[[f"after{w}", f"end{w}"]] = [a.gap_after(trades(e), e.t1, e.side, e.mark, a.COVER * e.part, w) for e in q.itertuples()] if len(q) else 0.0
    return q


def store(folders):
    """All rows of BTC and ETH in these folders, and a function that gives the trades around a lot (kept once read)."""
    o, kept = [], {}
    for d, A, B in folders: a.DATA, a.A, a.B = d, A, B; r = a.rows(); o.append(r[r.coin.isin(a.DEEP)])
    def trades(e):
        k = (e.coin, e.side, e.t0)
        if k not in kept: kept[k] = pd.read_parquet(next(p for p in (d / "around" / f"{e.coin}_{e.side}_{e.t0}.parquet" for d, _, _ in folders) if p.exists()))
        return kept[k]
    return pd.concat(o, ignore_index=True), trades


def plain(q, trades, first, last):
    if not len(q): return "no lot"
    x = sell(q.copy(), trades); x = a.cap_open(x.assign(after=x[f"after{a.WAIT}"], end=x[f"end{a.WAIT}"])); d, mean, t = a.score(x.day, a.money(x), pd.Timestamp(first), pd.Timestamp(last))
    return f"{len(x)} lots, {x.part.sum():,.0f} $ taken, {mean:+.2f} $ a day (t {t:+.2f}), worst day {d.min():+.2f}"


def answer(folders, first, last):
    rows, trades = store(folders); a.A, a.B = first, last; f, z = (pd.Timestamp(t, unit="s").strftime("%Y-%m-%d") for t in (first, last - 1)); out = []
    for cap in (a.CAP, 5000.0):
        q = lots(rows, trades, cap); every, asks = follow(q, f, z, 1e9); every = sell(every, trades); limit = 2 * cap
        a.cap_open = lambda x, limit=limit: HELD(x, limit); bare = sell(follow(lots(rows, trades, cap, False), f, z, 1e9)[0], trades)
        s = [x for x in a.report(len(every), every, bare).split("\n") if cap == a.CAP or not x.startswith("WORD")]
        if cap == a.CAP and not any(x.startswith("WORD") for x in s): s.append("WORD: TOO FEW")
        s += ["the rival, 23 bp all along: " + plain(q[(q.ask == 23) & (q.before <= a.GAP) & (q.day >= f) & (q.day <= z)], trades, f, z)]
        out.append(f"== up to {cap:,.0f} dollars a lot, {limit:,.0f} held{'' if cap == a.CAP else ' (beside, no word)'}\nasks: " + " ".join(f"{w[5:]}:{k:.0f}" for w, k in asks.items()) + "\n" + "\n".join(s))
    return "\n".join(out)


def fetch(limit):
    """Hourly liquidated volume of BTC and ETH valued at R1434's own prices, then R1434's fetch, at every ask. An hour is asked
    two hours after it ends, so that no file is kept half full."""
    full = dt.datetime.now(dt.timezone.utc).timestamp() - 3 * 3600
    DATA.mkdir(parents=True, exist_ok=True); o = []
    for c in a.DEEP:
        for t in range(WARM, END, 30 * DAY):
            v = a.ask_json(f"{a.API}/charts/v1/analytics/{c}/liquidation-volume?since={t}&to={min(t + 30 * DAY, END) - 3600}&interval=3600")["result"]
            o += [(c, int(s), float(x), float(x) * PX[c]) for s, x in zip(v["timestamp"], v["data"]) if WARM <= s < END and s <= full]
    pd.DataFrame(o, columns=["coin", "t", "q", "usd"]).drop_duplicates(["coin", "t"]).to_parquet(DATA / "hours.parquet", index=False)
    a.DATA, a.A, a.B = DATA, WARM, END
    for k in ASKS: a.LOWEST = k; a.fetch(limit)                               # a lot can be left at 23 and not at 20
    print("last hour asked:", dt.datetime.fromtimestamp(max(t for _, t, _, _ in o), dt.timezone.utc).strftime("%Y-%m-%d %H:00"))


def count():
    rows, trades = store([(DATA, WARM, END)]); q = lots(rows, trades); f, z = (pd.Timestamp(t, unit="s").strftime("%Y-%m-%d") for t in (START, END - 1)); x, asks = follow(q, f, z); now = pd.Timestamp(pd.read_parquet(DATA / "hours.parquet").t.max(), unit="s").strftime("%Y-%m-%d")
    return "\n".join(f"{w}: ask {k:.0f}, {int((x.day.map(monday) == w).sum())} lots, {x.part[x.day.map(monday) == w].sum():,.0f} $" for w, k in asks.items() if w <= now)


def last_day(path=LANE / "change.csv"):
    """End of the window: Kraken's first change of the rules, if one is written, else END. No word under 45 days."""
    end = min([END, *(int(pd.Timestamp(d).timestamp()) for d in pd.read_csv(path).date)]) if path.exists() else END
    if end < START + 45 * DAY: sys.exit("no word: Kraken changed the rule before 45 days")
    return end


def frozen(lane=LANE):
    """Stops when the page or a file it was frozen with has changed."""
    seal = {"PREREG.md": (lane / "PREREG.sha256").read_text().split()[0]}; bad = [n for n, h in seal.items() if hashlib.sha256((lane / n).read_bytes()).hexdigest() != h]
    bad += [n for n, h in json.loads((lane / "inputs.json").read_text()).items() if hashlib.sha256((R / n).read_bytes()).hexdigest() != h]
    if bad: sys.exit("changed since the freeze: " + ", ".join(bad))
    return seal["PREREG.md"]


def look():
    if dt.datetime.now(dt.timezone.utc).timestamp() < END + DAY: sys.exit("not before 2 April 2027")
    sha, out = frozen(), LANE / "results/look.txt"
    if out.exists(): sys.exit("already read: " + out.read_text())
    h = pd.read_parquet(DATA / "hours.parquet"); absent = 2 * (END - WARM) // 3600 - len(h)
    if h.t.max() < END - 3600: sys.exit("the last hours are missing: run fetch")
    s = f"page {sha[:12]}; hours absent from Kraken's record: {absent} of {2 * (END - WARM) // 3600}\n" + answer([(DATA, WARM, END)], START, last_day()); out.write_text(s + "\n"); return s


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "fetch": fetch(float(sys.argv[2]) if len(sys.argv) > 2 else 3000)
    elif what == "count": print(count())
    elif what == "rehearsal": print(answer([(SPENT[0], 1787814000, 1790812800), (SPENT[1], 1790812800, 1798416000)], 1790553600, 1798416000))
    elif what == "look": print(look())
    else: sys.exit(__doc__)
