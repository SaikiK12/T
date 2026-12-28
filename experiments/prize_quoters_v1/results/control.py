"""After the read of R1432, descriptive: addresses never paid by the prize, drawn at random among those that traded most on Lighter, same size, same twelve weeks, active the week before. Trading alone.
usage: python experiments/prize_quoters_v1/results/control.py > experiments/prize_quoters_v1/results/control.txt
       python experiments/prize_quoters_v1/results/control.py fetch ADDRESSES.txt       one address a line (pnlLeaderboard, by all-time volume); stopped at 400 on 2026-12-28"""
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_prize_quoters as t  # noqa: E402

day = lambda w, k: pd.Timestamp(w) + pd.Timedelta(days=k)


def rows(s, chosen):
    """One line an address and a week: all its money on the platform, the profit of its contracts, dollars traded."""
    s = s[(s.kind != 2) & (s.timestamp % 86400 == 0)]
    s = s.assign(day=pd.to_datetime(s.timestamp, unit="s"), perp=s.inflow - s.outflow + s.trade_pnl, spot=s.spot_inflow - s.spot_outflow + s.trade_spot_pnl, stake=s.staking_inflow - s.staking_outflow + s.staking_pnl, pool=s.pool_inflow - s.pool_outflow + s.pool_pnl)
    owner = s.groupby("account").who.first()
    cum = {c: s.pivot_table(index="day", columns="account", values=c, aggfunc="last").ffill().fillna(0.).T.groupby(owner).sum().T for c in ("perp", "spot", "stake", "pool", "trade_pnl")}
    vol = s.pivot_table(index="day", columns="account", values="volume", aggfunc="last").fillna(0.).T.groupby(owner).sum().T
    out = []
    for w in t.ASK:
        a, b = day(w, 1), day(w, 8)
        start = cum["perp"][cum["perp"].index <= a].iloc[-1]
        x = {c: v[(v.index >= a) & (v.index <= b)] for c, v in cum.items()}
        before, during = vol[(vol.index > day(w, -6)) & (vol.index <= a)].sum(), vol[(vol.index > a) & (vol.index <= b)].sum()
        for k in chosen(w, start.index):
            if t.SMALL[0] <= start[k] <= t.SMALL[1] and before[k] > 0:
                had = x["perp"][k].max() + sum(max(x[c][k].max(), 0) for c in ("spot", "stake", "pool"))
                if had <= t.SMALL[1]:
                    out.append(dict(week=w, who=k, start=start[k], had=had, made=x["trade_pnl"][k].iloc[-1] - x["trade_pnl"][k].iloc[0], prize=0., vol=during[k]))
    return pd.DataFrame(out)


def show(name, z):
    a, low = t.line(z), np.quantile(t.draws(z), [.05, .95])
    by = z.groupby("who")[["made", "had"]].sum()
    each, r = by.made / by.had / 7 * 1e4, (z.made / z.had / 7 * 1e4).clip(-300, 300)
    m = r.mean()
    print(f"{name}: {len(z)} account-weeks of {z.who.nunique()} addresses | trading {a[2]:+.1f} bp a day, bounds by address {low[0]:+.1f} to {low[1]:+.1f} | the middle address {each.median():+.1f}, {(each > 0).mean():.0%} over zero | every week the same weight, cut at 300: {m:+.1f}, error {np.sqrt(((r - m).groupby(z.who).sum() ** 2).sum()) / len(z):.1f} | for each dollar traded {z.made.sum() / z.vol.sum() * 1e4:+.2f} bp; traded a day for one owned, middle {(z.vol / z.had / 7).median():.1f}")


def fetch(path, prize, most=400):
    """Daily series of addresses never paid, in an order drawn once (seed 1432); nine sub-accounts or more are left out."""
    paid = {a for w in prize.values() for a in w}
    names = [a for a in sorted({x.strip() for x in open(path)}) if t.short(a) not in paid]
    random.Random(1432).shuffle(names)
    out, n, span = [], 0, [int(pd.Timestamp(d).timestamp()) for d in ("2026-08-20", "2026-12-23")]
    for a in names:
        subs = t.api(f"accountsByL1Address?l1_address={a}")["sub_accounts"]
        if len(subs) > 8:
            continue
        for x in subs:
            points = t.api(f"pnl?by=index&value={x['index']}&resolution=1d&start_timestamp={span[0]}&end_timestamp={span[1]}&count_back=200")["pnl"]
            out += [dict(who=a, account=str(x["index"]), kind=x.get("account_type", -1), **y) for y in points]
        n += 1
        if n == most:
            break
    pd.DataFrame(out).fillna(0.).to_parquet(t.DATA / "control.parquet")


s, prize, _ = t.load()
if sys.argv[1:2] == ["fetch"]:
    fetch(sys.argv[2], prize)
    sys.exit()
last = lambda w: prize[f"{day(w, -7):%Y-%m-%d}"]
paid = rows(s, lambda w, i: [k for k in last(w) if k in i])
never = rows(pd.read_parquet(t.DATA / "control.parquet"), lambda w, i: i)
show("paid the week before", paid)
show("NEVER PAID, active the week before", never)
for lo, hi in ((0, 5), (5, 50), (50, 1e9)):
    for n, z in (("paid", paid), ("never paid", never)):
        h = z.vol / z.had / 7
        if len(z[(h >= lo) & (h < hi)]) > 5:
            show(f"  {n}, {lo} to {hi:.0f} times their money a day", z[(h >= lo) & (h < hi)])
