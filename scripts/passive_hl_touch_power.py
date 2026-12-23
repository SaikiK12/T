"""passive_hl_touch_fwd (R892): the universe, the power and the skew-calibrated decision bar, computed before the
freeze.

A proxy, stated plainly. No Hyperliquid row is read: Hyperliquid rows from 2026-10-01 are reserved, and the lane makes
no live call before its first scheduled run. It is HLPASSIVE's hourly panel (`scripts/passive_hl_power.py`,
`panel_hourly`) on this lane's universe:
- **Universe.** The 39 coins R509 and R512 traded with a Hyperliquid leg (their `tickets.csv`, runs up to
  2026-12-22; columns run/action/coin/long/short only), named as in R509's symbol file
  (`experiments/xfund_eea_v1/symbols.csv`). Written to `universe.csv`.
- **Leg outcomes.** Every Kraken 1-hour trade candle of those coins with volume > 0, 2026-01-01..2026-09-30
  (`data/deepbid_20261223/kraken_trade_1h`, pyarrow filter), both sides: a buy resting at open x (1 - hs) is filled
  when the low is below it (saving = walk + hs + taker - maker), otherwise saving = -(close / open - 1); a sell is the
  mirror. HLPASSIVE's 17-coin run gave a daily-mean SD of 7.1 bp; this one uses all 39.
- **Daily means** over all coin-hour-sides of a UTC date; a sensitivity keeps 6 random hours of each date (the lane
  scores a day from at least 6 snapshot hours).
- **Decision bar.** 90-day paths of the centred daily means (moving blocks of 1 and 5 days), and the lane's
  sequential rule on each scored day d = 30..90: PASS at the first d with mean > 0 and Newey-West t (lag 5) >= bar,
  FAIL at the first d with mean <= 0, FAIL at 90. The bar is the smallest on a 0.05 grid whose false-PASS rate at
  zero saving is <= 5% in every variant (hs 2 and 10 bp, 24 or 6 hours, block 1 or 5).

usage: python scripts/passive_hl_touch_power.py   (writes experiments/passive_hl_touch_fwd/universe.csv, power.json)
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

LANE = ROOT / "experiments" / "passive_hl_touch_fwd"
CANDLES = ROOT / "data" / "deepbid_20261223" / "kraken_trade_1h"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
TICKETS = {"R509": ROOT / "experiments" / "xfund_eea_fwd" / "journal" / "tickets.csv",
           "R512": ROOT / "experiments" / "xfund_eea3_fwd" / "journal" / "tickets.csv"}
TICKET_COLS = ["run", "action", "coin", "long", "short"]      # never the price columns
LAST_RUN = "2026-12-22"                                         # inclusive: the tickets at BASE
HIST_START, HIST_END = "2026-01-01", "2026-10-01"               # [start, end): nothing reserved is read
WALK_BP, MAKER_BP, TAKER_BP = 3.1, 1.5, 4.5                     # CAPACITY: HL leg-side 7.6 bp = walk + taker fee
HS_BP = (2.0, 10.0)
HOURS_KEPT = (24, 6)
BLOCKS = (1, 5)
FIRST, LAST, LAG = 30, 90, 5
BARS = np.round(np.arange(2.0, 5.001, 0.05), 2)
ALPHA = 0.05
DELTAS = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
SIMS, SEED = 4000, 20261223


def universe():
    """[(coin, hyperliquid name, kraken symbol)] of the coins R509/R512 traded with a Hyperliquid leg."""
    sym = pd.read_csv(SYMBOLS).set_index("key")
    coins = set()
    for f in TICKETS.values():
        t = pd.read_csv(f, usecols=TICKET_COLS)
        t = t[(t.long.eq("hyperliquid") | t.short.eq("hyperliquid")) & (t.run.str[:10] <= LAST_RUN)]
        coins |= set(t.coin)
    return [(c, sym.loc[c, "hyperliquid"], sym.loc[c, "kraken"]) for c in sorted(coins)]


def hour_panel(uni, hs):
    """DataFrame (date, hour, s): each coin-hour-side saving of the proxy, Kraken 1h candles before 2026-10-01."""
    lo, hi = kraken.iso_ms(HIST_START), kraken.iso_ms(HIST_END)
    filled = WALK_BP + hs + TAKER_BP - MAKER_BP
    parts = []
    for _, _, ksym in uni:
        p = CANDLES / f"{ksym}.parquet"
        if not p.exists():
            continue
        df = pq.read_table(p, filters=[("time", ">=", lo), ("time", "<", hi)]).to_pandas()
        df = df[(df.volume > 0) & (df.open > 0)]
        o, h, low, cl = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        ret = (cl / o - 1) * 1e4
        buy = np.where(low < o * (1 - hs / 1e4), filled, -ret)
        sell = np.where(h > o * (1 + hs / 1e4), filled, ret)
        ts = pd.to_datetime(df.time.to_numpy(), unit="ms", utc=True)
        d, hr = ts.date, ts.hour
        parts.append(pd.DataFrame({"d": np.concatenate([d, d]), "hour": np.concatenate([hr, hr]),
                                   "s": np.concatenate([buy, sell]), "filled": np.concatenate(
                                       [low < o * (1 - hs / 1e4), h > o * (1 + hs / 1e4)])}))
    return pd.concat(parts, ignore_index=True)


def day_means(panel, hours, rng):
    """Daily means over all hours (24) or over `hours` random UTC hours of each date."""
    if hours >= 24:
        return panel.groupby("d").s.mean().to_numpy()
    keep = {d: set(rng.choice(24, hours, replace=False)) for d in panel.d.unique()}
    m = panel[[h in keep[d] for d, h in zip(panel.d, panel.hour)]]
    return m.groupby("d").s.mean().to_numpy()


def paths(pool, block, rng, sims=SIMS, n=LAST):
    """sims x n moving-block bootstrap paths of the centred pool."""
    c = pool - pool.mean()
    nb = -(-n // block)
    starts = rng.integers(0, len(c) - block + 1, (sims, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(sims, -1)[:, :n]
    return c[idx]


def prefix_stats(x, lag=LAG):
    """Mean and Newey-West t (lag 5, lab.stats.newey_west_t) of each prefix x[:, :d], d = FIRST..LAST."""
    mus, ts = [], []
    for d in range(FIRST, x.shape[1] + 1):
        xd = x[:, :d]
        mu = xd.mean(1)
        z = xd - mu[:, None]
        s = (z * z).sum(1)
        for l in range(1, min(lag, d - 1) + 1):
            s += 2.0 * (1.0 - l / (lag + 1.0)) * (z[:, l:] * z[:, :-l]).sum(1)
        mus.append(mu)
        ts.append(mu / (np.sqrt(s) / d))
    return np.stack(mus, 1), np.stack(ts, 1)


def decide(mu, t, bar):
    """(passed, day of the decision) of the sequential rule on each path."""
    big = 10 ** 6
    p = (mu > 0) & (t >= bar)
    f = mu <= 0
    fp = np.where(p.any(1), p.argmax(1), big)
    ff = np.where(f.any(1), f.argmax(1), big)
    passed = fp < ff
    day = np.where(passed, fp, np.minimum(ff, mu.shape[1] - 1)) + FIRST
    return passed, day


def mde(x, bar, target=0.8):
    """Smallest true saving (0.25 bp grid) with P(PASS within the paths' length) >= target."""
    for delta in np.arange(0.25, 20.01, 0.25):
        if decide(*prefix_stats(x + delta), bar)[0].mean() >= target:
            return float(delta)
    return None


def r514_rule(x):
    """R514/R882's rule on the same paths: PASS at d >= 30 with mean > 0 and t >= 2.0, FAIL at mean <= 0 or 60."""
    mu, t = prefix_stats(x[:, :60])
    return decide(mu, t, 2.0)[0].mean()


def main():
    rng = np.random.default_rng(SEED)
    uni = universe()
    LANE.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(uni, columns=["key", "hyperliquid", "kraken"]).to_csv(LANE / "universe.csv", index=False)
    x0 = rng.normal(size=(1, LAST))                               # the vectorised t equals lab.stats.newey_west_t
    for d in (FIRST, LAST):
        assert abs(prefix_stats(x0)[1][0, d - FIRST] - newey_west_t(x0[0, :d], LAG)[2]) < 1e-9
    rep = {"proxy": "Kraken 1h trade candles of the 39 universe coins, every hour 2026-01-01..2026-09-30, both sides",
           "universe": len(uni), "variants": {}}
    sims = {}
    for hs in HS_BP:
        panel = hour_panel(uni, hs)
        for hours in HOURS_KEPT:
            pool = day_means(panel, hours, rng)
            for block in BLOCKS:
                key = f"hs{hs:g}_h{hours}_b{block}"
                x = paths(pool, block, rng)
                sims[key] = x
                rep["variants"][key] = {"days": int(len(pool)), "day_mean_sd_bp": float(pool.std(ddof=1)),
                                        "proxy_day_mean_bp": float(pool.mean()),
                                        "skew": float(pd.Series(pool).skew()),
                                        "fill_rate": float(panel.filled.mean()),
                                        "leg_sd_bp": float(panel.s.std(ddof=1)),
                                        "coin_hours": int(len(panel) // 2),
                                        "r514_rule_false_pass": float(r514_rule(x))}
    null = {k: prefix_stats(x) for k, x in sims.items()}
    fpr = {str(b): {k: float(decide(*null[k], b)[0].mean()) for k in sims} for b in BARS}
    bar = next(float(b) for b in BARS if max(fpr[str(b)].values()) <= ALPHA)
    rep["bar"] = bar
    rep["false_pass_at_bar"] = fpr[str(bar)]
    rep["false_pass_at_2.0"] = fpr["2.0"]
    rep["power"] = {}
    for k, x in sims.items():
        r = {}
        for delta in DELTAS:
            passed, day = decide(*prefix_stats(x + delta), bar)
            r[str(delta)] = {"pass_by_30": float((passed & (day <= 30)).mean()),
                             "pass_by_60": float((passed & (day <= 60)).mean()),
                             "pass_by_90": float(passed.mean()), "fail": float(1 - passed.mean()),
                             "median_decision_day": float(np.median(day))}
        r["mde80_by_30_bp"] = mde(x[:1000, :FIRST], bar)
        r["mde80_by_90_bp"] = mde(x[:1000], bar)
        rep["power"][k] = r
    (LANE / "power.json").write_text(json.dumps(rep, indent=1, default=float) + "\n")
    print(json.dumps({"bar": bar, "false_pass_at_bar": rep["false_pass_at_bar"],
                      "primary": rep["power"]["hs2_h24_b5"], "variants": rep["variants"]}, indent=1, default=float))


if __name__ == "__main__":
    main()
