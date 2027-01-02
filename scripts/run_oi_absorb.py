"""R1455: buy BTC/ETH perpetuals after sellers fail inside an outsized option-OI strike zone.

Reel 36 (docs/REELS_TRANSCRIPT.md). The runner verifies the frozen page first. Fetch writes only under data/oi_absorb/.
Read builds 5-minute bars from aggTrades, fills on the next trade, and writes experiments/oi_absorb_v1/results/.

usage:
  python scripts/run_oi_absorb.py fetch
  python scripts/run_oi_absorb.py read
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab import data, prereg  # noqa: E402

LANE = ROOT / "experiments" / "oi_absorb_v1"
PREREG = LANE / "PREREG.md"
OUT = ROOT / "data" / "oi_absorb"
START, END = "2023-05-18", "2023-10-23"
COINS = ("BTCUSDT", "ETHUSDT")
BAR_MS = 5 * 60_000
HOLD_MS = 30 * 60_000
LOOKBACK_MS = 4 * 60_000
WALL_MULT = 20.0
STOP_UNDER = 0.001  # 10 bp under the zone bottom
FEE_BP = 5.0  # Binance USD-M regular taker, one side
CAPITAL_EUR = 2000.0
EURUSD = 1.08  # assumed, frozen
NOTIONAL = CAPITAL_EUR * EURUSD  # leverage 1, cash account


def days():
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(START, END, freq="D")]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def walls_from_oi(strikes, oi, mult=WALL_MULT):
    """Interior strikes whose open interest is at least `mult` times each neighbour's."""
    strikes = np.asarray(strikes, float)
    oi = np.asarray(oi, float)
    order = np.argsort(strikes)
    strikes, oi = strikes[order], oi[order]
    out = []
    for i in range(1, len(strikes) - 1):
        left, right = oi[i - 1], oi[i + 1]
        if left <= 0 or right <= 0:
            continue
        if oi[i] >= mult * left and oi[i] >= mult * right:
            lo = 0.5 * (strikes[i - 1] + strikes[i])
            hi = 0.5 * (strikes[i] + strikes[i + 1])
            out.append({"strike": float(strikes[i]), "lo": float(lo), "hi": float(hi), "oi": float(oi[i])})
    return out


def hour_walls(eoh):
    """One wall list per hour-end. eoh columns: t (hour start ms), strike, openinterest_contracts."""
    rows = []
    g = eoh.groupby(["t", "strike"], as_index=False)["openinterest_contracts"].sum()
    for t, part in g.groupby("t"):
        known = int(t) + 3_600_000  # EOH row is the hour's end snapshot
        for w in walls_from_oi(part["strike"].to_numpy(), part["openinterest_contracts"].to_numpy()):
            rows.append({"known": known, **w})
    return pd.DataFrame(rows)


def load_aggtrades(path):
    raw = Path(path).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        blob = z.read(z.namelist()[0])
    first = blob.split(b"\n", 1)[0].decode("utf-8", "replace")
    if first.lower().startswith("agg"):
        df = pd.read_csv(io.BytesIO(blob))
        df.columns = [c.strip() for c in df.columns]
        tcol = "transact_time" if "transact_time" in df.columns else df.columns[5]
        pcol = "price" if "price" in df.columns else df.columns[1]
        qcol = "quantity" if "quantity" in df.columns else df.columns[2]
        mcol = "is_buyer_maker" if "is_buyer_maker" in df.columns else df.columns[6]
        out = pd.DataFrame({
            "t": df[tcol].astype("int64"),
            "p": df[pcol].astype(float),
            "q": df[qcol].astype(float),
            "sell": df[mcol].astype(str).str.lower().isin(("true", "1")),
        })
    else:
        df = pd.read_csv(io.BytesIO(blob), header=None)
        out = pd.DataFrame({
            "t": df.iloc[:, 5].astype("int64"),
            "p": df.iloc[:, 1].astype(float),
            "q": df.iloc[:, 2].astype(float),
            "sell": df.iloc[:, 6].astype(str).str.lower().isin(("true", "1")),
        })
    return out.sort_values("t").reset_index(drop=True)


def bars_from_trades(tr):
    t = tr["t"].to_numpy()
    p = tr["p"].to_numpy()
    bucket = t // BAR_MS * BAR_MS
    rows = []
    for b in np.unique(bucket):
        m = bucket == b
        px = p[m]
        rows.append({"t0": int(b), "t1": int(b + BAR_MS), "o": float(px[0]), "h": float(px.max()),
                     "l": float(px.min()), "c": float(px[-1])})
    return pd.DataFrame(rows)


def _node(prices, qty):
    if len(prices) == 0:
        return None
    s = pd.Series(qty, index=np.round(prices, 8)).groupby(level=0).sum()
    return float(s.idxmax())


def signal_on_bar(bar, trades, walls):
    """Long signal at bar close, or None. Uses only trades inside the bar and walls known by bar close."""
    known = walls[walls["known"] <= bar["t1"]]
    if known.empty:
        return None
    last = known["known"].max()
    zone_rows = known[known["known"] == last]
    sl = trades[(trades["t"] >= bar["t0"]) & (trades["t"] < bar["t1"])]
    if sl.empty:
        return None
    for z in zone_rows.itertuples(index=False):
        if not (bar["o"] > z.hi and bar["l"] <= z.hi and bar["l"] >= z.lo):
            continue
        inside = sl[(sl["p"] >= z.lo) & (sl["p"] <= z.hi)]
        sells = inside[inside["sell"]]
        buys = inside[~inside["sell"]]
        sell_q, buy_q = float(sells["q"].sum()), float(buys["q"].sum())
        if sell_q <= 0 or sell_q < 2.0 * buy_q:
            continue
        node = _node(sells["p"].to_numpy(), sells["q"].to_numpy())
        if node is None or not (z.lo <= node <= z.hi) or bar["c"] <= node:
            continue
        return {"strike": z.strike, "lo": z.lo, "hi": z.hi, "node": node, "sell_q": sell_q}
    return None


def target_price(trades, entry_t, entry_p):
    prev = trades[(trades["t"] >= entry_t - LOOKBACK_MS) & (trades["t"] < entry_t) & (~trades["sell"])]
    if prev.empty:
        return None
    node = _node(prev["p"].to_numpy(), prev["q"].to_numpy())
    if node is None or node <= entry_p:
        return None
    return node


def simulate_trade(trades, entry_t, stop, target):
    after = trades[trades["t"] >= entry_t]
    if after.empty:
        return None
    entry = after.iloc[0]
    deadline = int(entry["t"]) + HOLD_MS
    exit_p, exit_t, reason = float(entry["p"]), int(entry["t"]), "time"
    for row in after.iloc[1:].itertuples(index=False):
        if row.t > deadline:
            break
        if row.p <= stop:
            exit_p, exit_t, reason = float(row.p), int(row.t), "stop"
            break
        if row.p >= target:
            exit_p, exit_t, reason = float(row.p), int(row.t), "target"
            break
        exit_p, exit_t = float(row.p), int(row.t)
    ret_bp = 1e4 * (exit_p / float(entry["p"]) - 1.0)
    return {"entry_t": int(entry["t"]), "entry_p": float(entry["p"]), "exit_t": exit_t, "exit_p": exit_p,
            "reason": reason, "gross_bp": ret_bp}


def run_coin(trades, eoh, fee_bp=FEE_BP):
    walls = hour_walls(eoh)
    bars = bars_from_trades(trades)
    busy_until = -1
    rows = []
    for bar in bars.itertuples(index=False):
        if bar.t1 <= busy_until:
            continue
        sig = signal_on_bar(bar._asdict(), trades, walls)
        if sig is None:
            continue
        after = trades[trades["t"] >= bar.t1]
        if after.empty:
            continue
        entry_t = int(after.iloc[0]["t"])
        entry_p = float(after.iloc[0]["p"])
        tgt = target_price(trades, entry_t, entry_p)
        if tgt is None:
            continue
        stop = sig["lo"] * (1.0 - STOP_UNDER)
        fill = simulate_trade(trades, entry_t, stop, tgt)
        if fill is None:
            continue
        net = fill["gross_bp"] - 2.0 * fee_bp
        rows.append({**sig, **fill, "stop": stop, "target": tgt, "net_bp": net,
                     "net_bp_2x": fill["gross_bp"] - 4.0 * fee_bp,
                     "net_bp_3x": fill["gross_bp"] - 6.0 * fee_bp})
        busy_until = fill["exit_t"]
    return pd.DataFrame(rows)


def summarise(trades_df, n_days):
    if trades_df.empty:
        return {"n": 0, "n_days": n_days, "eur_day": 0.0, "mean_bp": 0.0, "t": 0.0}
    # one number a day: sum of trade bp that day, 0 on days with no trade; capital = NOTIONAL
    day = pd.to_datetime(trades_df["entry_t"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    daily = trades_df.groupby(day)["net_bp"].sum()
    idx = pd.Index(days()[:n_days] if n_days == len(days()) else sorted(set(days()) | set(daily.index)))
    # use every calendar day of the frozen window
    daily = daily.reindex(days(), fill_value=0.0)
    mu, sd, n = float(daily.mean()), float(daily.std(ddof=1)), len(daily)
    tstat = mu / (sd / np.sqrt(n)) if sd > 0 else 0.0
    eur_day = (mu / 1e4) * NOTIONAL / EURUSD
    best = trades_df["net_bp"].nlargest(min(5, len(trades_df))).sum()
    without = trades_df["net_bp"].sum() - best
    return {
        "n": int(len(trades_df)),
        "n_days": int(n),
        "mean_bp_day": mu,
        "t": tstat,
        "eur_day": eur_day,
        "hit": float((trades_df["net_bp"] > 0).mean()),
        "net_sum_bp": float(trades_df["net_bp"].sum()),
        "without_best5_bp": float(without),
        "eur_day_2x": float(((trades_df.groupby(day)["net_bp_2x"].sum()).reindex(days(), fill_value=0.0).mean()
                             / 1e4) * NOTIONAL / EURUSD),
        "eur_day_3x": float(((trades_df.groupby(day)["net_bp_3x"].sum()).reindex(days(), fill_value=0.0).mean()
                             / 1e4) * NOTIONAL / EURUSD),
        "worst_day_bp": float(daily.min()),
        "best_day_bp": float(daily.max()),
        "share_pos_days": float((daily > 0).mean()),
    }


def fetch():
    prereg.verify(PREREG)
    OUT.mkdir(parents=True, exist_ok=True)
    man = {"eoh": {}, "agg": {}}
    for coin in COINS:
        keys = [k for k in data.list_zips(f"data/option/daily/EOHSummary/{coin}/")
                if START <= k[-14:-4] <= END]
        frames = []
        for k in keys:
            path = data.fetch(k, strict=True)
            df = pd.read_csv(zipfile.ZipFile(path).open(zipfile.ZipFile(path).namelist()[0]))
            frames.append(df)
        eoh = pd.concat(frames, ignore_index=True)
        dest = OUT / "eoh" / f"{coin}.parquet"
        dest.parent.mkdir(parents=True, exist_ok=True)
        eoh.to_parquet(dest, index=False)
        man["eoh"][coin] = {"files": len(keys), "rows": int(len(eoh)), "sha256": sha256(dest)}
        agg_dir = OUT / "agg" / coin
        agg_dir.mkdir(parents=True, exist_ok=True)
        n = 0
        for day in days():
            key = f"data/futures/um/daily/aggTrades/{coin}/{coin}-aggTrades-{day}.zip"
            path = data.fetch(key, strict=True)
            if path is None:
                continue
            (agg_dir / path.name).write_bytes(path.read_bytes())
            n += 1
        man["agg"][coin] = {"files": n}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps(man, indent=1))


def read():
    digest = prereg.verify(PREREG)
    results = LANE / "results"
    results.mkdir(parents=True, exist_ok=True)
    all_trades = []
    summaries = {}
    for coin in COINS:
        eoh = pd.read_parquet(OUT / "eoh" / f"{coin}.parquet")
        eoh = eoh.rename(columns={c: c.strip() for c in eoh.columns})
        if "openinterest_contracts" not in eoh.columns:
            raise SystemExit(f"{coin}: EOH missing openinterest_contracts")
        # hour start ms
        if "t" not in eoh.columns:
            eoh["t"] = (pd.to_datetime(eoh["date"].astype(str) + " " +
                                       eoh["hour"].astype(str).str.zfill(2) + ":00", utc=True)
                        .astype("int64") // 10**6)
        parts = []
        for day in days():
            z = OUT / "agg" / coin / f"{coin}-aggTrades-{day}.zip"
            if z.exists():
                parts.append(load_aggtrades(z))
        trades = pd.concat(parts, ignore_index=True)
        got = run_coin(trades, eoh)
        got["coin"] = coin
        got.to_csv(results / f"trades_{coin}.csv", index=False, lineterminator="\n")
        summaries[coin] = summarise(got, len(days()))
        all_trades.append(got)
        print(coin, json.dumps(summaries[coin]))
    primary = summaries["BTCUSDT"]
    verdict = "LOSES" if primary["eur_day"] <= 0 else (
        "PAYS" if primary["t"] >= 1.65 and primary["without_best5_bp"] > 0 else "UNDECIDED")
    report = {"prereg_sha": digest, "verdict": verdict, "primary": "BTCUSDT", "summaries": summaries,
              "fee_bp_side": FEE_BP, "capital_eur": CAPITAL_EUR, "eurusd": EURUSD, "n_days": len(days())}
    (results / "summary.json").write_text(json.dumps(report, indent=1) + "\n")
    print("VERDICT", verdict)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["fetch"]:
        fetch()
    elif argv == ["read"]:
        read()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
