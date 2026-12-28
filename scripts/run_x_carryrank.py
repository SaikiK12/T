"""R944 x_carryrank_v1. `power`: spread of random-score books (no signal read). `run`: once, after the freeze."""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import carryrank as cr, prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_carryrank_v1"
DATA = ROOT / "data" / "allvenue_funding"
DAY = 86_400_000
CUT = 1_790_812_800_000                                          # 2026-10-01: nothing at or after is read
START = {"hyperliquid": "2023-05-01", "binance": "2021-01-01"}   # 2020 Binance rows are the GATES holdout
FIRST = {"hyperliquid": "2023-06-10", "binance": "2021-01-31"}
CASH = 1.13e-4
HL_COST = 4.5e-4


def ms(day: str) -> int:
    return int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.UTC).timestamp() * 1000)


def load(venue: str):
    start = ms(START[venue])
    days = np.arange(start, CUT, DAY)
    files = sorted(f for f in (DATA / venue / "bars").glob("*.parquet") if ":" not in f.stem)
    close = np.full((days.size, len(files)), np.nan)
    volume = np.zeros((days.size, len(files)))
    for j, f in enumerate(files):
        t = pq.read_table(f, columns=["t", "close", "volume"], filters=[("t", ">=", start), ("t", "<", CUT)])
        i = ((t["t"].to_numpy() - start) // DAY).astype(int)
        close[i, j] = t["close"].to_numpy()
        volume[i, j] = t["volume"].to_numpy()
    col = {f.stem: j for j, f in enumerate(files)}
    funding = np.zeros((days.size, len(files)))
    t = pq.read_table(DATA / "panel_funding_hourly.parquet", columns=["symbol", "settle_ms", "rate_per_hour"],
                      filters=[("venue", "=", venue), ("hour", ">=", start), ("hour", "<", CUT),
                               ("settle_ms", "<", CUT)])
    sym = t["symbol"].to_numpy(zero_copy_only=False)
    i = ((t["settle_ms"].to_numpy() - 1 - start) // DAY).astype(int)   # 00:00 belongs to the day before
    j = np.array([col.get(s, -1) for s in sym])
    ok = (j >= 0) & (i >= 0)
    np.add.at(funding, (i[ok], j[ok]), t["rate_per_hour"].to_numpy()[ok])
    dollar = np.nan_to_num(close) * volume
    return days, close, volume, dollar, funding


def targets(data, venue: str, score: str, weight: str, top: int | None, seed: int = 0) -> dict:
    days, close, volume, dollar, funding = data
    first = int((ms(FIRST[venue]) - ms(START[venue])) // DAY)
    rng = np.random.default_rng(seed)
    out = {}
    for d in range(first, days.size - 1):
        mask = cr.eligible(volume, close, dollar, d, top)
        if score == "random":
            s = np.where(mask, rng.random(mask.size), np.nan)
        elif score == "carry":
            s = cr.carry_score(funding, d, mask)
        else:
            s = cr.mom_score(close, d, mask)
        out[d] = cr.quartile_weights(s) if weight == "quartile" else cr.linear_weights(s)
    return out


def mix(a: dict, b: dict) -> dict:
    return {d: cr.unit_gross(0.5 * a[d] + 0.5 * b[d]) for d in a}


def run_book(data, tg: dict, cost: float):
    _, close, _, _, funding = data
    return cr.backtest(close, funding, tg, cost)


def cut_days(data, out, lo: str | None, hi: str | None):
    days = data[0]
    d = days[out["day"]]
    keep = np.ones(d.size, bool)
    if lo:
        keep &= d >= ms(lo)
    if hi:
        keep &= d < ms(hi)
    return {k: v[keep] for k, v in out.items()}


def describe(data, out, lo=None, hi=None) -> dict:
    o = cut_days(data, out, lo, hi)
    res = cr.summary(o["price"] + o["funding"] - o["cost"], CASH)
    res["price_bp_day"] = float(o["price"].mean() * 1e4)
    res["funding_bp_day"] = float(o["funding"].mean() * 1e4)
    res["turnover_day"] = float(o["turnover"].mean())
    return res


def power():
    data = load("hyperliquid")
    sds, n = [], 0
    for seed in range(5):
        o = run_book(data, targets(data, "hyperliquid", "random", "quartile", 30, seed), 2 * HL_COST)
        net = o["price"] + o["funding"] - o["cost"]
        sds.append(float(net.std(ddof=1)))
        n = net.size
    sd = float(np.mean(sds))
    se = sd / np.sqrt(n)
    out = {"days": n, "daily_sd_pct": sd * 100, "se_annual_pct": se * 365 * 100,
           "mde80_annual_pct_t2": 2.84 * se * 365 * 100, "mde80_sharpe_t2": 2.84 * se / sd * np.sqrt(365),
           "note": "random scores only: turnover of random ranks overstates the costs, not the spread"}
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def run():
    prereg.verify(LANE / "PREREG.md")
    results = LANE / "results"
    results.mkdir(exist_ok=True)
    marker = results / ".read_started"
    if marker.exists():
        raise SystemExit("already read once")
    marker.write_text(dt.datetime.now(dt.UTC).isoformat() + "\n")
    out = {}
    hl = load("hyperliquid")
    carry = targets(hl, "hyperliquid", "carry", "quartile", 30)
    mom = targets(hl, "hyperliquid", "mom", "quartile", 30)
    books = {"carry_top30": carry, "mom_top30": mom, "mix_top30": mix(mom, carry),
             "carry_all_linear": targets(hl, "hyperliquid", "carry", "linear", None),
             "carry_top30_delay1": {d + 1: w for d, w in carry.items() if d + 1 < hl[0].size - 1}}
    for name, tg in books.items():
        costs = (2,) if name.endswith("delay1") else (1, 2, 3)
        for k in costs:
            o = run_book(hl, tg, k * HL_COST)
            out[f"hl/{name}/{k}x"] = describe(hl, o)
            for y in (2023, 2024, 2025, 2026):
                out[f"hl/{name}/{k}x"][f"bp_day_{y}"] = describe(hl, o, f"{y}-01-01", f"{y + 1}-01-01")["bp_day"]
    bn = load("binance")
    carry = targets(bn, "binance", "carry", "quartile", 30)
    mom = targets(bn, "binance", "mom", "quartile", 30)
    for name, tg in {"carry_top30": carry, "mom_top30": mom, "mix_top30": mix(mom, carry)}.items():
        for label, c in (("5bp", 5e-4), ("9bp", 9e-4)):
            o = run_book(bn, tg, c)
            out[f"bn/{name}/{label}/2021-2023"] = describe(bn, o, None, "2024-01-01")
            out[f"bn/{name}/{label}/2024-2026"] = describe(bn, o, "2024-01-01", None)
    h1 = out["hl/carry_top30/2x"]
    out["H1"] = {"rule": "HL carry_top30 at 2x: NW t of (net - cash) >= 2.0", "t_excess_cash": h1["t_excess_cash"],
                 "excess_cash_bp_day": h1["excess_cash_bp_day"], "word": "PASS" if h1["t_excess_cash"] >= 2.0 else "NULL"}
    (results / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out["H1"], indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["power", "run"])
    {"power": power, "run": run}[p.parse_args().what]()
