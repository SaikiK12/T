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
    return d.drop_duplicates("t").set_index(d.drop_duplicates("t").t.astype("int64"))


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
    """Minute of the exit: the first common one DELAY to WINDOW minutes past t, else the last common one before that."""
    end = (m.index + cf.M - t) / cf.M
    ok = np.flatnonzero((end >= cf.DELAY) & (end <= cf.WINDOW) & (np.arange(len(m)) > start))
    return ok[0] if len(ok) else np.flatnonzero(end <= cf.WINDOW)[-1]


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


def trade(x, names, vb):
    """One event's fills. side +1: A (Binance) was dear, so A is sold and B bought. None when no order is sent."""
    a, b = names[x.coin]
    ta, tb = cb.START + (x.e + 1) * cb.H, cb.START + (x.q + 1) * cb.H
    end = tb + 2 * cf.WINDOW * cf.M
    m = frame("binance", a, ta, end).join(frame(vb, b, ta, end), lsuffix="_a", rsuffix="_b", how="inner").sort_index()
    m = m[(m.index >= ta) & (m.index < end)]
    i = enter(m, x.sign, x.med, ta)
    if i is None:
        return None
    o = leave(m, tb, i)
    if o <= i:
        return None
    p, q = m.iloc[i], m.iloc[o]

    def pnl(sell_a, buy_a, sell_b, buy_b):                # prices when A is the dear leg: sell A, buy B, then the reverse
        return 1 - buy_a / sell_a + sell_b / buy_b - 1

    if x.sign > 0:
        close = pnl(p.close_a, q.close_a, q.close_b, p.close_b)
        worst = pnl(p.low_a, q.high_a, q.low_b, p.high_b)
    else:
        close = pnl(p.close_b, q.close_b, q.close_a, p.close_a)
        worst = pnl(p.low_b, q.high_b, q.low_a, p.high_a)
    path = m.iloc[i:o + 1]
    la, lb = -x.sign * (path.close_a / p.close_a - 1), x.sign * (path.close_b / p.close_b - 1)
    t0, t1 = m.index[i] + cf.M, m.index[o] + cf.M
    fund = x.sign * (funding("binance", a, t0, t1) - funding(vb, b, t0, t1))
    return {"in_min": (t0 - ta) / cf.M, "hours": (t1 - t0) / cb.H, "gap_in_bp": x.sign * (np.log(p.close_a / p.close_b) - x.med) * 1e4,
            "price_bp": close * 1e4, "worst_bp": worst * 1e4, "fund_bp": fund * 1e4, "leg_low": min(la.min(), lb.min()),
            "usd_a": p.v_a * p.close_a, "v_b": p.v_b * p.close_b}


def book(names, vb):
    s = series(names, vb)
    ev = cf.events(s)
    ev["med"] = usual(s, ev)
    ev["when"] = pd.to_datetime(cb.START + (ev.e + 1) * cb.H, unit="ms")
    odd = ~same_asset(ev.med)
    info = {"coins": len(s), "events": len(ev), "dropped_not_the_same_price": int(odd.sum())}
    ev = ev[~odd].reset_index(drop=True)
    with ThreadPoolExecutor(6) as pool:
        ev["funding_8h"] = list(pool.map(lambda x: calm(x, names, vb), ev.itertuples()))
        info["no_funding_record"], info["dropped_funding_not_calm"] = int(np.isinf(ev.funding_8h).sum()), int((ev.funding_8h > CALM).sum())
        ev = ev[ev.funding_8h <= CALM].reset_index(drop=True)
        got = list(pool.map(lambda x: trade(x, names, vb), ev.itertuples()))
    keep = [g is not None for g in got]
    if not any(keep):
        raise SystemExit(f"no trade: {info}")
    d = pd.concat([ev[keep].reset_index(drop=True), pd.DataFrame([g for g in got if g])], axis=1)
    return d.sort_values("when").reset_index(drop=True), info


def decide(net, day):
    """net: bp a trade after 3x costs; day: the UTC day of each trade. A day counts once, by the mean of its trades."""
    u = pd.Series(np.asarray(net, float)).groupby(np.asarray(day)).mean()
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
    out = dict(info) | decide(net, day)
    year = d.when.dt.year
    out |= {"mean_by_trade_1x": (net + 56).mean(), "mean_by_trade_2x": (net + 28).mean(), "mean_by_trade_3x": net.mean(),
            "price_only_3x": decide(d.price_bp - COST["3x"], day),
            "worst_prices_1x": decide(d.worst_bp + d.fund_bp - COST["1x"], day), "funding_bp": d.fund_bp.mean(),
            "median": net.median(), "share_above_0": (net > 0).mean(), "skew": net.skew(), "worst": net.min(), "best": net.max(),
            "best_five_share": net.nlargest(5).sum() / net.sum(), "hours": d.hours.median(), "minutes_to_fill": d.in_min.median(),
            "by_year": {int(y): [len(v), round(v.mean(), 1)] for y, v in net.groupby(year)},
            "without_2025_10_10": decide(net[day != "2025-10-10"], day[day != "2025-10-10"]),
            "cheap_leg_on_binance": (d.sign < 0).mean(), "one_trade_a_coin": decide(*(x[~d.coin.duplicated()] for x in (net, day))),
            "legs_losing_45pct": int((d.leg_low < -0.45).sum()), "legs_losing_90pct": int((d.leg_low < -0.9).sum()),
            "median_usd_minute_binance": d.usd_a.median(), "book_of_5_at_1x": slots(d, net)}
    return json.loads(json.dumps(out, default=lambda v: float(v)), parse_float=lambda v: round(float(v), 3))


def power(net, day, draws=3000, seed=567):
    """Whole days of the seen trades drawn at random, their mean shifted to a share of what was seen."""
    rng, days = np.random.default_rng(seed), np.unique(day)
    groups = [net[day == k].to_numpy() for k in days]
    mu = net.mean()
    for n in (12, 20, 40):
        for share in (1.0, 0.5, 0.33, 0.0):
            v = []
            for _ in range(draws if n == 20 else 1000):
                pick = rng.integers(0, len(days), n)
                x = np.concatenate([groups[k] - mu * (1 - share) for k in pick])
                v.append(decide(x, np.repeat(np.arange(n), [len(groups[k]) for k in pick]))["verdict"])
            print(f"{n} days, mean {mu * share:5.0f} bp: PASS {v.count('PASS') / len(v):.2f} HARM {v.count('HARM') / len(v):.3f}")


def dev(vb="gate"):
    s = pd.read_csv(cb.SYMBOLS, dtype=str).fillna("")
    d, info = book({r.key: (r.binance, getattr(r, vb)) for r in s.itertuples()}, vb)
    print(json.dumps(report(d, info), indent=1))
    d.to_csv(cf.DIR / f"parting_dev_{vb}.csv", index=False)
    if vb == "gate":
        power(d.price_bp + d.fund_bp - COST["3x"], d.when.dt.floor("D"))


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with open(OUT / "attempt.txt", "x") as f:
            f.write(f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n")
    except FileExistsError:
        raise SystemExit("R567 was run already") from None
    cb.DIRS["binance"] = ("klines_1h_fresh", "volume")
    d, info = book(fresh(), "gate")
    d.round(4).to_csv(OUT / "trades.csv", index=False)
    out = report(d, info)
    (OUT / "decision.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    dev(*sys.argv[2:3]) if sys.argv[1] == "dev" else run()
