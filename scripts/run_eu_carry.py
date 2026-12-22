"""R566 eu_carry_v1: a two-legged carry between One Trading and Bitstamp, both EU-regulated, on days never opened before.

Rule: for each coin, the mean of the last L daily gaps (Bitstamp's rate minus One Trading's) up to the day before; above
BAND go long One Trading and short Bitstamp, below -BAND the reverse, in between keep the position. PREREG:
experiments/eu_carry_v1/PREREG.md.

usage: python scripts/run_eu_carry.py power          (development days only)
       python scripts/run_eu_carry.py fetch          (after the freeze; overlaps September to check the loader)
       python scripts/run_eu_carry.py run            (once)"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.eu_perps import DAY, by_day, coin_days, history, midnight, stamp_history  # noqa: E402
from lab.events import clustered_t  # noqa: E402

COINS = ("ADA", "BTC", "DOGE", "ETH", "LINK", "SOL", "SUI", "TAO", "XRP")
L, BAND = 14, 2.0                                    # days; bp a day of one leg's notional
SIDE = 7.0                                           # bp to open or close both legs once: fees 1.5 + 1.5, half-spreads 4.0
FLOOR = 1_000.0                                      # dollars traded in the day for Bitstamp's close to count as a price
LEV, CASH = 2.0, 1.21                                # each leg's notional over its own account; the bill, bp a day of capital
T0, T1 = pd.Timestamp("2026-10-01"), pd.Timestamp("2026-12-21")
FIRST, END = pd.Timestamp("2026-09-01", tz="UTC"), pd.Timestamp("2026-12-22T01:00", tz="UTC")
DEV = {"ot": ROOT / "data/onetrading/funding", "bs": ROOT / "data/bitstamp_perp"}
NEW = ROOT / "data/eu_carry_q4"
OUT = ROOT / "experiments/eu_carry_v1/results"


def daily(ot, bs, k):
    """Daily gap (Bitstamp minus One Trading) and price leg of a long on One Trading, bp of one leg's notional."""
    k = k[k.volume * k.close >= FLOOR]
    close = pd.Series(k.close.to_numpy(float), index=pd.to_datetime(k.t // DAY * DAY, unit="ms"))
    return coin_days(ot, midnight(ot), by_day(bs.t, bs.rate), 3, close)


def tables(ot_dir, bs_dir, change=None):
    G, P = {}, {}
    for c in COINS:
        ot, bs, k = (pd.read_parquet(p) for p in (ot_dir / f"{c}.parquet", bs_dir / f"{c}.parquet", bs_dir / f"{c}_1d.parquet"))
        x = daily(change(ot) if change else ot, bs, k)
        G[c], P[c] = x.gap, x.price.astype(float)
    g = pd.concat(G, axis=1).sort_index().asfreq("D")
    return g, pd.concat(P, axis=1).reindex(g.index)


def positions(g, look=L, band=BAND):
    """+1 long One Trading and short Bitstamp, -1 the reverse, 0 before the first signal; day d uses gaps up to d-1."""
    s = g.rolling(look, min_periods=look // 2).mean().shift(1).to_numpy()
    pos = np.zeros(s.shape)
    for j in range(s.shape[1]):
        q = 0.0
        for i in range(s.shape[0]):
            if s[i, j] > band:
                q = 1.0
            elif s[i, j] < -band:
                q = -1.0
            pos[i, j] = q
    return pd.DataFrame(pos, g.index, g.columns)


def book(pos, g, p, first, last, mult=2.0, side=SIDE):
    """Net bp a day of one leg's notional by coin. The book opens on `first` and closes on `last`, both charged. A price
    change that spans days without a price counts only if the position is the one held on the last priced day."""
    held = pos.where(p.notna()).ffill().shift(1)
    p = p.mask(p.shift(1).isna() & held.notna() & (pos != held))
    pos, g, p = (x.loc[first:last] for x in (pos, g, p))
    turn = pos.diff().abs()
    turn.iloc[0] = pos.iloc[0].abs()
    turn.iloc[-1] += pos.iloc[-1].abs()
    return pos * (g.fillna(0) + p.fillna(0)) - turn * side * mult


def decide(day):
    """day: mean net of the coins, bp a day of one leg's notional. Weeks counted from the first day."""
    week = ((day.index - day.index[0]).days // 7).to_numpy()
    n = len(np.unique(week))
    _, mu, t = clustered_t(day.to_numpy(), week)
    crit = float(student.ppf(0.975, n - 1))
    v = "HARM" if t <= -crit else "PASS" if t >= crit and mu * LEV / 2 >= CASH else "NULL"
    return {"verdict": v, "mean": float(mu), "t": float(t), "crit": crit, "weeks": n}


def development(g, p, look=L, band=BAND):
    pos = positions(g, look, band)
    return book(pos, g, p, pos.index[pos.abs().sum(axis=1) > 0][0], g.index[-1]).mean(axis=1)


def coverage(g):
    return g.loc[T0:T1].notna().mean()


def halved(d):
    """One Trading's development rates as the rule of 2026-09-24 12:00 UTC would have paid them: half of what exceeds r."""
    r, new = 0.179e-4, pd.Timestamp("2026-09-24T12:00", tz="UTC").timestamp() * 1000 - 600_000
    return d.assign(rate=np.where(d.t < new, r + (d.rate - r) / 2, d.rate))


def power(draws=2000, seed=566):
    """Resample whole weeks of the development book (One Trading's rule halved throughout), its mean scaled to a share of
    what was seen; same decision code."""
    for label, f in (("as paid", None), ("halved", halved)):
        g, p = tables(DEV["ot"], DEV["bs"], f)
        for look in (3, 7, 14, 30):
            print(label, "lookback", look, "bands 0 1 2 4:", *(f"{decide(development(g, p, look, b))['mean']:.2f}" for b in (0, 1, 2, 4)))
    x = development(g, p)
    print("halved, by month", x.groupby(x.index.to_period("M")).mean().round(2).to_dict())
    d = x
    print("development, halved", {k: round(v, 2) if isinstance(v, float) else v for k, v in decide(d).items()})
    n = len(d) // 7
    W = d.to_numpy()[: n * 7].reshape(n, 7)
    rng, days = np.random.default_rng(seed), pd.date_range(T0, T1)
    for share in (1.0, 0.75, 0.5, 0.35, 0.25, 0.0):
        X = W - W.mean() * (1 - share)
        got = [decide(pd.Series(X[rng.integers(0, n, 12)].ravel()[: len(days)], days))["verdict"] for _ in range(draws)]
        print(f"mean {W.mean() * share:5.2f} bp: PASS {got.count('PASS') / draws:.2f} HARM {got.count('HARM') / draws:.3f}")


def fetch():
    (NEW / "ot").mkdir(parents=True, exist_ok=True)
    (NEW / "bs").mkdir(exist_ok=True)
    for c in COINS:
        if not (NEW / "ot" / f"{c}.parquet").exists():
            history(f"{c}_USD_P", END, str(FIRST.date())).to_parquet(NEW / "ot" / f"{c}.parquet", index=False)
        if not (NEW / "bs" / f"{c}.parquet").exists():
            f, k = stamp_history(c, END, FIRST)
            k.to_parquet(NEW / "bs" / f"{c}_1d.parquet", index=False)
            f.to_parquet(NEW / "bs" / f"{c}.parquet", index=False)
        print(c, flush=True)


def overlap(new, old):
    """Largest difference of the September gaps between the new files and the development files."""
    d = (new - old.reindex(new.index)).loc["2026-09-02":"2026-09-29"]
    return float(d.abs().max().max()), int(d.notna().sum().sum())


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with open(OUT / "attempt.txt", "x") as f:                 # one attempt, whatever happens after
            f.write(f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n")
    except FileExistsError:
        raise SystemExit("R566 was run already") from None
    g, p = tables(NEW / "ot", NEW / "bs")
    old, _ = tables(DEV["ot"], DEV["bs"])
    diff, same = overlap(g, old)
    cov = coverage(g)
    out = {"overlap_bp": diff, "overlap_days": same, "coverage": cov.round(3).to_dict()}
    if diff > 0.01 or same < 200 or (cov >= 0.9).sum() < 7:
        out["verdict"] = "INCOMPLETE"
        (OUT / "decision.json").write_text(json.dumps(out, indent=1) + "\n")
        print(json.dumps(out, indent=1))                          # no return was computed
        return
    pos = positions(g)
    pos = pos.mul((cov >= 0.9).astype(float))                     # a coin left out earns nothing on its ninth
    net = {k: book(pos, g, p, T0, T1, k) for k in (1.0, 2.0, 3.0)}
    fund = book(pos, g, p * 0, T0, T1)
    always = book((pos * 0 + 1).mul((cov >= 0.9).astype(float)), g, p, T0, T1)
    late = book(pos.shift(1).fillna(0), g, p, T0, T1)
    app = book(pos, g, p, T0, T1, 1.0, 20 + 1.5 + 4.0)        # One Trading's app fee, 20 bp a side
    main = decide(net[2.0].mean(axis=1))
    day = net[2.0].mean(axis=1)
    out |= main | {
        "yield_bp_day_of_capital": {f"{k:g}x": round(v.mean(axis=1).mean() * LEV / 2, 2) for k, v in net.items()},
        "funding_only": decide(fund.mean(axis=1)), "always_long_one_trading": decide(always.mean(axis=1)),
        "one_day_late": decide(late.mean(axis=1)), "app_fee": decide(app.mean(axis=1)),
        "share_long_one_trading": float((pos.loc[T0:T1] > 0).mean().mean()),
        "flips": int((pos.loc[T0:T1].diff().abs() > 1).sum().sum()),
        "by_month": {str(m): round(v, 2) for m, v in day.groupby(day.index.to_period("M")).mean().items()},
        "by_coin": net[2.0].mean().round(2).to_dict(),
        "without_best_coin": decide(net[2.0].drop(columns=net[2.0].mean().idxmax()).mean(axis=1)),
        "days_above_zero": float((day > 0).mean()), "skew": float(day.skew()), "worst_day": float(day.min()),
        "best_day": float(day.max()), "worst_week": float(day.resample("7D", origin="start").sum().min()),
        "price_leg_missing_days": int((p.loc[T0:T1].isna() & (pos.loc[T0:T1] != 0)).sum().sum())}
    net[2.0].round(4).to_csv(OUT / "daily_net_2x.csv")
    pos.loc[T0:T1].to_csv(OUT / "positions.csv")
    g.loc[T0:T1].round(4).to_csv(OUT / "gap.csv")
    (OUT / "decision.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"power": power, "fetch": fetch, "run": run}[sys.argv[1]]()
