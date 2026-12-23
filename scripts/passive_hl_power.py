"""passive_hl_fwd (R882) power, computed before the freeze: how many snapshot days the Hyperliquid legs of R509 and
R512 give, and which saving the lane's rule can detect.

A proxy, stated plainly. No Hyperliquid book or candle is read here: Hyperliquid rows from 2026-10-01 are reserved,
and the lane makes no live call before its first scheduled run.
- **Leg outcomes** come from Kraken 1-hour trade candles of the same coins, 2026-01-01..2026-09-30
  (`data/deepbid_20261223/kraken_trade_1h`, read with a pyarrow filter), at the 01:00 UTC hour (the recorder
  snapshots at about 01:30 UTC):
  - a buy resting at open x (1 - hs) is filled when the hour's low is below it (a sell: the high above open x (1 + hs));
  - filled: saving = walk + hs + (taker - maker) bp;
  - unfilled: saving = -side x (close / open - 1), the drift the taker fallback pays.
- **Day structure.** It resamples the observed R509/R512 ticket days with a Hyperliquid leg (runs 2026-11-21..
  2026-12-22, replays excluded): the same legs, one common historical hour per day, legs with no trade that hour
  dropped.
- **Power.** The share of 30-day (60-day) series of daily means, centred and shifted to a true mean `delta`, with a
  mean above 0 and a Newey-West t (lag 5) of at least 2.0: the PASS rule of `scripts/forward_passive_kraken.py:read`.
- **Two designs for a next lane, not this one's:** every coin and both sides once a day at 01:00 UTC (`panel`), and
  every coin, both sides, every hour (`panel_hourly`), with the same rule on their daily means.

usage: python scripts/passive_hl_power.py   (writes experiments/passive_hl_fwd/power.json)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import kraken  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "passive_hl_fwd"
CANDLES = ROOT / "data" / "deepbid_20261223" / "kraken_trade_1h"
TICKETS = {"R509": ROOT / "experiments" / "xfund_eea_fwd" / "journal" / "tickets.csv",
           "R512": ROOT / "experiments" / "xfund_eea3_fwd" / "journal" / "tickets.csv"}
TICKET_COLS = ["run", "action", "coin", "long", "short"]      # never the price columns
FWD_START, FWD_END = "2026-11-21", "2026-12-22"                 # inclusive run dates
HIST_START, HIST_END = "2026-01-01", "2026-10-01"               # [start, end): nothing reserved is read
HOUR_UTC = 1
WALK_BP, MAKER_BP, TAKER_BP = 3.1, 1.5, 4.5                     # CAPACITY: HL leg-side 7.6 bp = walk + taker fee
HS_BP = (2.0, 10.0)                                             # fill threshold: a tight touch, a conservative one
DELTAS = (-4.0, 0.0, 1.0, 2.0, 3.0, 4.0)
NDAYS = (30, 60)
POOL, SIMS, SEED = 20_000, 4_000, 20261223
FIRST_RUN = "2026-12-24"                                        # the recorder's first scheduled day, at the earliest
LOOK2_R509 = "2027-05-18"                                       # R509's look 2 (experiments/xfund_eea_fwd/PREREG.md)


def ticket_days(tickets=TICKETS):
    """{run date: [(coin, +1 buy / -1 sell), ...]} for the Hyperliquid legs of the forward tickets."""
    days = {}
    for f in tickets.values():
        t = pd.read_csv(f, usecols=TICKET_COLS)
        t = t[t.action.ne("drop") & (t.long.eq("hyperliquid") | t.short.eq("hyperliquid"))]
        t = t[(t.run.str[:10] >= FWD_START) & (t.run.str[:10] <= FWD_END)]
        for r in t.itertuples():
            side = kraken.sides(r.action, r.long, r.short)["hyperliquid"]
            days.setdefault(r.run[:10], []).append((r.coin, 1 if side == "buy" else -1))
    return dict(sorted(days.items()))


def hours(coins):
    """{coin: DataFrame indexed by date} of the 01:00 UTC Kraken trade candles with volume > 0, before 2026-10-01."""
    lo, hi = kraken.iso_ms(HIST_START), kraken.iso_ms(HIST_END)
    out = {}
    for c in sorted(coins):
        p = CANDLES / f"PF_{c}USD.parquet"
        if not p.exists():
            continue
        df = pq.read_table(p, filters=[("time", ">=", lo), ("time", "<", hi)]).to_pandas()
        ts = pd.to_datetime(df.time, unit="ms", utc=True)
        df = df[(ts.dt.hour == HOUR_UTC) & (df.volume > 0) & (df.open > 0)].copy()
        df.index = pd.to_datetime(df.time, unit="ms", utc=True).dt.date
        out[c] = df[["open", "high", "low", "close"]]
    return out


def leg_saving(o, h, lo, c, sgn, hs):
    """(filled, saving bp) of one leg-side on one hour's candle."""
    filled = lo < o * (1 - hs / 1e4) if sgn == 1 else h > o * (1 + hs / 1e4)
    if filled:
        return True, WALK_BP + hs + TAKER_BP - MAKER_BP
    return False, -sgn * (c / o - 1) * 1e4


def day_pool(days, candles, hs, rng, n=POOL):
    structs = list(days.values())
    dates = sorted(set().union(*[set(d.index) for d in candles.values()]))
    means, legs, fills, vals = [], 0, 0, []
    while len(means) < n:
        legs_d = structs[rng.integers(len(structs))]
        d = dates[rng.integers(len(dates))]
        s = []
        for coin, sgn in legs_d:
            df = candles.get(coin)
            if df is None or d not in df.index:
                continue
            o, h, lo, c = df.loc[d].to_numpy(float)
            f, v = leg_saving(o, h, lo, c, sgn, hs)
            s.append(v)
            fills += f
            vals.append(v)
        if s:
            legs += len(s)
            means.append(float(np.mean(s)))
    vals = np.asarray(vals)
    return np.asarray(means), {"fill_rate": fills / legs, "leg_mean_bp": float(vals.mean()),
                               "leg_sd_bp": float(vals.std(ddof=1)), "legs_per_day": legs / n}


def power(pool, delta, ndays, rng, sims=SIMS):
    """P(mean > 0 and NW t (lag 5) >= 2.0) and P(mean <= 0) for `ndays` daily means with true mean `delta`."""
    centred = pool - pool.mean()
    hit = fail = 0
    for _ in range(sims):
        x = rng.choice(centred, ndays) + delta
        _, mu, t = newey_west_t(x, 5)
        hit += bool(mu > 0 and t >= 2.0)
        fail += bool(mu <= 0)
    return hit / sims, fail / sims


def mde(pool, ndays, rng, target=0.8):
    for delta in np.arange(0.5, 200.0, 0.5):
        if power(pool, delta, ndays, rng, sims=1000)[0] >= target:
            return float(delta)
    return None


def panel(candles, hs, rng):
    """Not this lane's design, for the next one: every coin, both sides, every day (one 01:00 UTC hour per date)."""
    dates = sorted(set().union(*[set(d.index) for d in candles.values()]))
    means = []
    for d in dates:
        s = [leg_saving(*df.loc[d].to_numpy(float), sgn, hs)[1] for df in candles.values() if d in df.index
             for sgn in (1, -1)]
        if s:
            means.append(float(np.mean(s)))
    pool = np.asarray(means)
    return {"days": len(pool), "day_mean_sd_bp": float(pool.std(ddof=1)), "proxy_day_mean_bp": float(pool.mean()),
            "power_30d": {str(d): power(pool, d, 30, rng)[0] for d in DELTAS},
            "mde80_30d_bp": mde(pool, 30, rng), "mde80_90d_bp": mde(pool, 90, rng)}


def panel_hourly(coins, hs, rng):
    """Not this lane's design, for the next one: every coin, both sides, every hour of the day, daily means."""
    lo, hi = kraken.iso_ms(HIST_START), kraken.iso_ms(HIST_END)
    filled = WALK_BP + hs + TAKER_BP - MAKER_BP
    parts = []
    for c in sorted(coins):
        p = CANDLES / f"PF_{c}USD.parquet"
        if not p.exists():
            continue
        df = pq.read_table(p, filters=[("time", ">=", lo), ("time", "<", hi)]).to_pandas()
        df = df[(df.volume > 0) & (df.open > 0)]
        o, h, low, cl = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        ret = (cl / o - 1) * 1e4
        buy = np.where(low < o * (1 - hs / 1e4), filled, -ret)
        sell = np.where(h > o * (1 + hs / 1e4), filled, ret)
        d = pd.to_datetime(df.time, unit="ms", utc=True).dt.date.to_numpy()
        parts.append(pd.DataFrame({"d": np.concatenate([d, d]), "s": np.concatenate([buy, sell])}))
    pool = pd.concat(parts).groupby("d").s.mean().to_numpy()
    return {"days": len(pool), "day_mean_sd_bp": float(pool.std(ddof=1)), "proxy_day_mean_bp": float(pool.mean()),
            "power_30d": {str(d): power(pool, d, 30, rng)[0] for d in DELTAS},
            "mde80_30d_bp": mde(pool, 30, rng), "mde80_90d_bp": mde(pool, 90, rng)}


def calendar(days, rng, sims=SIMS):
    n_cal = (pd.Timestamp(FWD_END) - pd.Timestamp(FWD_START)).days + 1
    rate = len(days) / n_cal
    first = pd.Timestamp(FIRST_RUN)
    horizon = (pd.Timestamp(LOOK2_R509) - first).days + 1
    by_look2 = rng.binomial(horizon, rate, sims)
    t30 = rng.negative_binomial(30, rate, sims) + 30
    t60 = rng.negative_binomial(60, rate, sims) + 60
    q = lambda a: {k: str((first + pd.Timedelta(days=int(np.quantile(a, p)) - 1)).date())
                   for k, p in (("p10", 0.1), ("p50", 0.5), ("p90", 0.9))}
    return {"ticket_days": len(days), "calendar_days": n_cal, "rate_per_day": rate,
            "legs_per_ticket_day": float(np.mean([len(v) for v in days.values()])),
            "date_30_days": q(t30), "date_60_days": q(t60),
            "p_30_days_by_r509_look2": float((by_look2 >= 30).mean()), "r509_look2": LOOK2_R509}


def main():
    rng = np.random.default_rng(SEED)
    days = ticket_days()
    coins = {c for legs in days.values() for c, _ in legs}
    candles = hours(coins)
    rep = {"proxy": "Kraken 1h trade candles of the same coins, 01:00 UTC hours 2026-01-01..2026-09-30",
           "ticket_days": {d: len(v) for d, v in days.items()}, "coins": sorted(coins),
           "coins_with_candles": sorted(candles), "calendar": calendar(days, rng), "by_hs": {}}
    for hs in HS_BP:
        pool, legs = day_pool(days, candles, hs, rng)
        r = {"legs": legs, "day_mean_sd_bp": float(pool.std(ddof=1)), "proxy_day_mean_bp": float(pool.mean())}
        for n in NDAYS:
            r[f"se_{n}d_bp"] = float(pool.std(ddof=1) / np.sqrt(n))
            r[f"power_{n}d"] = {str(d): power(pool, d, n, rng)[0] for d in DELTAS}
            r[f"p_fail_{n}d_at_2bp"] = power(pool, 2.0, n, rng)[1]
            r[f"mde80_{n}d_bp"] = mde(pool, n, rng)
        r["panel_next_lane"] = panel(candles, hs, rng)
        r["panel_hourly_next_lane"] = panel_hourly(coins, hs, rng)
        rep["by_hs"][str(hs)] = r
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
