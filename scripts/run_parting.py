"""R567 parting_v1: buy the cheap perp and sell the dear one when two venues part by 500 bp and the gap is still 200 bp an
hour later AND at the minute of the order, while funding is calm on both. Binance and Gate, 659 coins whose hourly prices
this lab has not read together.
PREREG: experiments/parting_v1/PREREG.md. Signal: scripts/measure_crash_basis.py; events: scripts/measure_crash_fill.py.

usage: python scripts/run_parting.py dev [gate|kraken]     (the 203 coins of R565's list, already seen; power)
       python scripts/run_parting.py run                   (the fresh coins, once)"""
import io
import json
import sys
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import measure_crash_basis as cb  # noqa: E402
from scripts import measure_crash_fill as cf  # noqa: E402

COST = {"1x": 28.0, "2x": 56.0, "3x": 84.0}              # bp of one leg's notional, both legs in and out
MARGIN, MIN_DAYS = 100.0, 10                             # bp the mean must keep after 3x costs; event days needed
UNIT = 0.05                                             # the two prices agree within 5%, up to a power of ten
CALM = 30e-4                                            # largest last settled funding rate on either venue, per 8 hours
SLOTS = 5
STEP = np.log(2)                                         # a gap this wide an hour later is another contract, not a parting
WAIT = 24 * 60                                           # minutes an exit waits for both venues to trade before "halted"
STRESS = 5000.0                                          # bp of one leg charged on a halted trade in the stressed mean
MAX_HOLES = 0.1                                          # share of orders whose minute files may be missing
TABLE = ROOT / "experiments/gap_breadth_v1/symbols.csv"
OUT = ROOT / "experiments/parting_v1/results"
FUND = {"gate": ROOT / "data/gate_hist/open/funding_applies", "kraken": ROOT / "data/kraken_hist/open/funding"}


def fresh():
    """Names on both venues of the coins in R525's table that are not in R565's list."""
    s, seen = (pd.read_csv(p, dtype=str).fillna("") for p in (TABLE, cb.SYMBOLS))
    s = s[(s.binance != "") & (s.gate != "") & ~s.binance.isin(seen.binance)]
    return {r.key: (r.binance, r.gate) for r in s.itertuples()}


def series(names, vb):
    out = {}
    for k, (a, b) in names.items():
        x, y = cb.load("binance", a), cb.load(vb, b)
        if x is not None and y is not None:
            out[k] = (x, y)
    return out


def same_asset(med):
    """The usual log ratio of the two prices is a power of ten within UNIT."""
    return abs(med - np.log(10) * np.round(med / np.log(10))) <= UNIT


def usual(s, ev):
    """The prior weekly median of the log ratio at each event's signal hour."""
    med = {c: cb.prior_median(np.log(s[c][0][0]) - np.log(s[c][1][0])) for c in ev.coin.unique()}
    return np.array([med[x.coin][x.e - 1] for x in ev.itertuples()])


def frame(venue, sym, t0, t1):
    days = pd.date_range(pd.Timestamp(t0, unit="ms").floor("D"), pd.Timestamp(t1, unit="ms").floor("D"))
    if venue == "gate":
        days = sorted({d.replace(day=1) for d in days})
    d = pd.concat([cf.bars(venue, sym, x.tz_localize("UTC")) for x in days])
    d = d.drop_duplicates("t", keep="last")
    return d.set_index(d.t.astype("int64")).sort_index()


def enter(m, side, med, t):
    """Minute of the fill: the first common minute after one, DELAY to WINDOW minutes past t, that still shows the gap."""
    end = (m.index + cf.M - t) / cf.M
    gap = side * (np.log(m.close_a / m.close_b) - med)
    seen = np.flatnonzero((end >= cf.DELAY) & (end <= cf.WINDOW) & (gap >= cf.STILL))
    if not len(seen):
        return None
    k = seen[0] + 1
    return k if k < len(m) and end[k] <= end[seen[0]] + cf.WINDOW else None


def leave(m, t, start):
    """Minute of the exit: the first common one DELAY to WAIT minutes past t, None when the two never trade together."""
    end = (m.index + cf.M - t) / cf.M
    ok = np.flatnonzero((end >= cf.DELAY) & (end <= WAIT) & (np.arange(len(m)) > start))
    return ok[0] if len(ok) else None


def silent(s, q):
    """No trade at all on one of the two venues in the WAIT after the exit hour q, by the hourly bars."""
    return any(not s[k][1][q + 1:q + 1 + WAIT // 60].any() for k in (0, 1))


def unit_step(gap):
    """A gap within UNIT of a power of ten other than one: the contract's unit changed on one venue."""
    k = np.round(gap / np.log(10))
    return k != 0 and abs(gap - k * np.log(10)) <= UNIT


def rates(venue, sym, t0, t1):
    """Settled funding (t, rate) of the days from t0 to t1."""
    if venue != "binance":
        f = FUND[venue] / f"{sym}.parquet"
        d = pd.read_parquet(f) if f.exists() else pd.DataFrame({"t": [], "rate": []})
        return d[(d.t >= t0) & (d.t <= t1)]
    parts = []
    for m in pd.period_range(pd.Timestamp(t0, unit="ms"), pd.Timestamp(t1, unit="ms"), freq="M"):
        p = cf.DIR / "binance_funding" / f"{sym}-{m}.parquet"
        if not p.exists():
            b = cf.raw(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{m}.zip")
            z = zipfile.ZipFile(io.BytesIO(b)) if b else None
            d = pd.read_csv(z.open(z.namelist()[0])).iloc[:, [0, 2]] if z else pd.DataFrame(columns=[0, 1])
            d.columns = ["t", "rate"]
            own = p.with_suffix(f".{threading.get_ident()}")
            p.parent.mkdir(parents=True, exist_ok=True)
            d.astype(float).to_parquet(own, index=False)
            own.rename(p)
        parts.append(pd.read_parquet(p))
    d = pd.concat(parts)
    return d[(d.t >= t0) & (d.t <= t1)]


def funding(venue, sym, t0, t1):
    """Sum of the rates settled in (t0, t1]."""
    d = rates(venue, sym, t0, t1)
    return float(d.rate[d.t > t0].sum())


def last_rate(d, t):
    """Size of the last rate settled by t, per 8 hours; infinite when the last three days hold fewer than two."""
    d = d[d.t <= t].sort_values("t").tail(2)
    if len(d) < 2:
        return np.inf
    hours = max(1.0, round((d.t.iloc[1] - d.t.iloc[0]) / cb.H))
    return abs(d.rate.iloc[1]) * 8 / hours


def calm(x, names, vb):
    t = cb.START + (x.e + 1) * cb.H
    a, b = names[x.coin]
    return max(last_rate(rates(v, s, t - 72 * cb.H, t), t) for v, s in (("binance", a), (vb, b)))


def pnl(side, p, q, px="close", other="close"):
    """Return of one unit a leg from bar p to bar q. side +1 sells A and buys B, -1 the reverse. Sold at px, bought at other."""
    s, b = ("a", "b") if side > 0 else ("b", "a")
    return 1 - q[f"{other}_{s}"] / p[f"{px}_{s}"] + q[f"{px}_{b}"] / p[f"{other}_{b}"] - 1


def trade(x, names, vb, s):
    """One event's fills, side +1 when A (Binance) was dear. A string says why there is none: "no order" (no fill in
    time), "hole" (minutes missing where
    the hourly bar shows trades), "unit" (a contract's unit changed inside the hold)."""
    a, b = names[x.coin]
    ta, tb = cb.START + (x.e + 1) * cb.H, cb.START + (x.q + 1) * cb.H
    end = min(tb + WAIT * cf.M, cb.END)
    A, B = (frame(v, y, ta - cb.H, end) for v, y in (("binance", a), (vb, b)))
    if not all(((k.index >= ta - cb.H) & (k.index < ta)).any() for k in (A, B)):
        return "hole"                                       # both venues traded in the decision hour, says the hourly bar
    A, B = (k[(k.index >= ta) & (k.index < end)] for k in (A, B))
    m = A.join(B, lsuffix="_a", rsuffix="_b", how="inner")
    i = enter(m, x.sign, x.med, ta)
    if i is None:
        return "no order"
    p, t0, o = m.iloc[i], m.index[i] + cf.M, leave(m, tb, i)
    halted = o is None and silent(s[x.coin], x.q)

    def apart(la, lb):
        return pd.concat([la.add_suffix("_a"), lb.add_suffix("_b")])

    if o is not None:
        q, t1 = m.iloc[o], m.index[o] + cf.M
    elif halted:                                            # each leg at its own last print by the planned exit, or both at
        t1 = max(tb + cf.WINDOW * cf.M, t0)                 # the last common one: the worse of the two
        o = int(np.searchsorted(m.index, t1)) - 1
        q = min(m.iloc[o], apart(*(k[k.index < t1].iloc[-1] for k in (A, B))), key=lambda k: pnl(x.sign, p, k))
    else:                                                   # both trade, never in the same minute: each at its own next print
        o, own = len(m) - 1, [k[k.index + cf.M >= max(tb, t0) + cf.DELAY * cf.M] for k in (A, B)]
        if any(k.empty for k in own):
            return "hole"
        q, t1 = apart(*(k.iloc[0] for k in own)), max(k.index[0] for k in own) + cf.M
    if unit_step(np.log(q.close_a / q.close_b) - x.med):
        return "unit"
    path = m.iloc[i:o + 1]
    la, lb = -x.sign * (path.close_a / p.close_a - 1), x.sign * (path.close_b / p.close_b - 1)
    fund = x.sign * (funding("binance", a, t0, t1) - funding(vb, b, t0, t1))
    return {"in_min": (t0 - ta) / cf.M, "hours": (t1 - t0) / cb.H, "gap_in_bp": x.sign * (np.log(p.close_a / p.close_b) - x.med) * 1e4,
            "price_bp": pnl(x.sign, p, q) * 1e4, "worst_bp": pnl(x.sign, p, q, "low", "high") * 1e4, "fund_bp": fund * 1e4,
            "halted": halted, "leg_low": min(la.min(), lb.min()), "usd_a": p.v_a * p.close_a, "v_b": p.v_b * p.close_b}


def book(names, vb):
    s = series(names, vb)
    ev = cf.events(s)
    ev["med"] = usual(s, ev)
    ev["when"] = pd.to_datetime(cb.START + (ev.e + 1) * cb.H, unit="ms")
    odd, wide, late = ~same_asset(ev.med), ev.still_bp > STEP * 1e4, ev.q + WAIT // 60 + 1 >= (cb.END - cb.START) // cb.H
    info = {"coins": len(s), "events": len(ev), "dropped_not_the_same_price": int(odd.sum()),
            "dropped_gap_of_two_or_more": int((wide & ~odd).sum()), "dropped_last_days": int((late & ~odd & ~wide).sum())}
    ev = ev[~(odd | wide | late)].reset_index(drop=True)
    with ThreadPoolExecutor(6) as pool:
        ev["funding_8h"] = list(pool.map(lambda x: calm(x, names, vb), ev.itertuples()))
        info["no_funding_record"], info["dropped_funding_not_calm"] = int(np.isinf(ev.funding_8h).sum()), int((ev.funding_8h > CALM).sum())
        ev = ev[ev.funding_8h <= CALM].reset_index(drop=True)
        got = list(pool.map(lambda x: trade(x, names, vb, s), ev.itertuples()))
    keep = [isinstance(g, dict) for g in got]
    info |= {f"no_trade_{k.replace(' ', '_')}": got.count(k) for k in ("no order", "hole", "unit")}
    if not any(keep):
        raise SystemExit(f"no trade: {info}")
    d = pd.concat([ev[keep].reset_index(drop=True), pd.DataFrame([g for g in got if isinstance(g, dict)])], axis=1)
    return d.sort_values("when").reset_index(drop=True), info


def by_day(net, day):
    return pd.Series(np.asarray(net, float)).groupby(np.asarray(day)).mean()


def verdict(d, holes=0):
    """The decision of the PREREG. d: price_bp, worst_bp, fund_bp, halted, day of each trade; holes: orders left out for a
    missing file."""
    out = decide(d.price_bp + d.fund_bp - COST["3x"], d.day)
    out["worst_prices_mean_1x"] = float(by_day(d.worst_bp + d.fund_bp - COST["1x"], d.day).mean())
    out["stressed_mean_3x"] = float(by_day(d.price_bp + d.fund_bp - COST["3x"] - STRESS * d.halted, d.day).mean())
    if holes > MAX_HOLES * (holes + len(d)):
        out["verdict"] = "INCOMPLETE"
    elif out["verdict"] == "PASS" and (out["worst_prices_mean_1x"] < MARGIN or out["stressed_mean_3x"] <= 0):
        out["verdict"] = "NULL"
    return out


def decide(net, day):
    """net: bp a trade after costs; day: the UTC day of each trade. A day counts once, by the mean of its trades."""
    u = by_day(net, day)
    n = len(u)
    if n < MIN_DAYS:
        return {"verdict": "INCOMPLETE", "trades": len(net), "days": n}
    mu, t, crit = u.mean(), u.mean() / (u.std() / n ** 0.5), float(student.ppf(0.975, n - 1))
    rest = float(u.drop(u.idxmax()).mean())
    v = "HARM" if t <= -crit else "PASS" if t >= crit and mu >= MARGIN and rest > 0 else "NULL"
    return {"verdict": v, "mean": float(mu), "t": float(t), "crit": crit, "without_best_day": rest, "trades": len(net), "days": n}


def slots(d, net):
    """Trades taken by a book of SLOTS equal places, first come first served, widest first within an hour."""
    free, take = [], []
    for i in d.assign(g=-d.still_bp).sort_values(["when", "g"]).index:
        t = d.when[i]
        free = [u for u in free if u > t]
        if len(free) < SLOTS:
            free.append(t + pd.Timedelta(hours=d.hours[i] + d.in_min[i] / 60))
            take.append(i)
    n = net.loc[take] / (2 * SLOTS)                          # each place: 1/SLOTS of the capital, half on each venue, 1x
    span = (cb.END - cb.START) / 86_400_000
    day = n.groupby(d.when.loc[take].dt.floor("D")).sum()
    return {"trades": len(take), "bp_day_of_capital": n.sum() / span, "worst_day_bp": day.min(), "best_day_bp": day.max(),
            "best_day_share": day.max() / day.sum()}


def report(d, info):
    day = d.when.dt.floor("D")
    net = d.price_bp + d.fund_bp - COST["3x"]
    out = dict(info) | verdict(d.assign(day=day), info.get("no_trade_hole", 0))
    year = d.when.dt.year
    out |= {"mean_by_trade_1x": (net + 56).mean(), "mean_by_trade_2x": (net + 28).mean(), "mean_by_trade_3x": net.mean(),
            "price_only_3x": decide(d.price_bp - COST["3x"], day),
            "worst_prices_1x": decide(d.worst_bp + d.fund_bp - COST["1x"], day), "halted": int(d.halted.sum()), "funding_bp": d.fund_bp.mean(),
            "median": net.median(), "share_above_0": (net > 0).mean(), "skew": net.skew(), "worst": net.min(), "best": net.max(),
            "best_five_share": net.nlargest(5).sum() / net.sum(), "hours": d.hours.median(), "minutes_to_fill": d.in_min.median(),
            "by_year": {int(y): [len(v), round(v.mean(), 1)] for y, v in net.groupby(year)},
            "without_2025_10_10": decide(net[day != "2025-10-10"], day[day != "2025-10-10"]),
            "cheap_leg_on_binance": (d.sign < 0).mean(), "one_trade_a_coin": decide(*(x[~d.coin.duplicated()] for x in (net, day))),
            "legs_losing_45pct": int((d.leg_low < -0.45).sum()), "legs_losing_90pct": int((d.leg_low < -0.9).sum()),
            "median_usd_minute_binance": d.usd_a.median(), "book_of_5_at_1x": slots(d, net + 56), "book_of_5_at_3x": slots(d, net)}
    return json.loads(json.dumps(out, default=lambda v: float(v)), parse_float=lambda v: round(float(v), 3))


def power(d, draws=1000, seed=567):
    """Whole days of the seen trades drawn at random, every price shifted so that the mean of the days is a share of what
    was seen. 0.65 is one standard error under the seen mean."""
    rng, days = np.random.default_rng(seed), np.unique(d.day)
    mu = by_day(d.price_bp + d.fund_bp - COST["3x"], d.day).mean()
    groups = [d[d.day == k] for k in days]
    for n in (10, 14, 20, 40):
        for share in (1.0, 0.65, 0.5, 0.0):
            v = []
            for _ in range(draws):
                pick = rng.integers(0, len(days), n)
                x = pd.concat([groups[k] for k in pick])
                cut = mu * (1 - share)
                x = x.assign(day=np.repeat(np.arange(n), [len(groups[k]) for k in pick]), price_bp=x.price_bp - cut, worst_bp=x.worst_bp - cut)
                v.append(verdict(x)["verdict"])
            print(f"{n} days, mean {mu * share:5.0f} bp: PASS {v.count('PASS') / len(v):.2f} HARM {v.count('HARM') / len(v):.3f}")


def dev(vb="gate"):
    s = pd.read_csv(cb.SYMBOLS, dtype=str).fillna("")
    d, info = book({r.key: (r.binance, getattr(r, vb)) for r in s.itertuples()}, vb)
    print(json.dumps(report(d, info), indent=1))
    d.to_csv(cf.DIR / f"parting_dev_{vb}.csv", index=False)
    if vb == "gate":
        power(d.assign(day=d.when.dt.floor("D")))


def run():
    """Nothing is printed or written before the whole book is priced, so a download that fails can be started again."""
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "attempt.txt").exists():
        raise SystemExit("R567 was run already")
    cb.DIRS["binance"] = ("klines_1h_fresh", "volume")
    d, info = book(fresh(), "gate")
    with open(OUT / "attempt.txt", "x") as f:
        f.write(f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n")
    d.round(4).to_csv(OUT / "trades.csv", index=False)
    out = report(d, info)
    (OUT / "decision.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    dev(*sys.argv[2:3]) if sys.argv[1] == "dev" else run()
