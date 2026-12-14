"""Empirical checks behind card A1's proof table (docs/reviews/proofs_20261214/card_A1_axes.md).

Reads held data only up to 2026-11-18 (the sealed forward window starts after it), R508's saved trades, and two raw
records saved on 2026-12-14: Kraken's public instruments endpoint and the AMF blacklist export. Prints only.

    .venv/bin/python scripts/proof_a1_axes.py > docs/reviews/proofs_20261214/proof_a1_run.txt
"""
import glob
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "docs/reviews/proofs_20261214/raw"
CUT = pd.Timestamp("2026-11-18", tz="UTC")
FLOOR = 1.25e-5  # 0.01% per 8 h, paid hourly


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def kraken_funding():
    k = pd.concat(pd.read_parquet(f) for f in glob.glob(str(ROOT / "data/kraken_hist/open/funding/*.parquet")))
    k = k[pd.to_datetime(k.t, utc=True) < CUT]
    r = k.rate.astype(float)
    print("## 1. Kraken funding prints (data/kraken_hist/open/funding, before 2026-11-18)")
    print(f"prints {len(r):,}; max |rate| {r.abs().max():.4f}; share at exactly +-0.005: {(abs(r.abs() - 0.005) < 1e-12).mean():.4%}")
    print(f"share within 1e-9 of the floor {FLOOR}: {(abs(r - FLOOR) < 1e-9).mean():.4%} (Hyperliquid, floored, in section 2)")
    print(f"prints above 0.5%/h: {(r.abs() > 0.005 + 1e-12).sum()}; above 1%/h: {(r.abs() > 0.01 + 1e-12).sum()}")


def hl_funding():
    files = glob.glob(str(ROOT / "data/hyperliquid/funding/*.parquet"))
    h = pd.concat(pd.read_parquet(f).assign(coin=Path(f).stem) for f in files)
    h["ts"] = pd.to_datetime(h.t, utc=True, unit="ms")
    h = h[h.ts < CUT]
    r = h.rate
    print("\n## 2. Hyperliquid funding prints (data/hyperliquid/funding, before 2026-11-18)")
    print(f"prints {len(r):,} in {h.coin.nunique()} coins; share at exactly the floor {FLOOR}: {(abs(r - FLOOR) < 1e-10).mean():.2%}")
    big = h[r.abs() > 0.005 + 1e-12]
    print(f"prints above the documented 0.5%/h cap: {len(big)} in {big.coin.nunique()} coins, last {big.ts.max()}, max {big.rate.abs().max():.4f}")
    z = h[r == 0]
    print(f"prints of exactly 0: {len(z):,} ({len(z) / len(h):.1%}); with a non-zero premium: {(z.premium != 0).sum():,}")
    print("coins with the most zero prints:", z.coin.value_counts().head(5).to_dict())
    last_live = h[h.rate != 0].groupby("coin").ts.max()
    trailing = z.ts > z.coin.map(last_live).fillna(pd.Timestamp("1970-01-01", tz="UTC"))
    print(f"zero prints after the coin's last non-zero print (a dead market's tail): {trailing.sum():,} ({trailing.mean():.1%} of zeros)")
    return h


def r508_on_dead_markets(h):
    d = pd.read_csv(ROOT / "experiments/xfund_eea_v1/results/daily.csv")
    d0 = pd.to_datetime(d.date.iloc[0], utc=True) - pd.Timedelta(days=int(d.day.iloc[0]))
    tr = pd.read_csv(ROOT / "experiments/xfund_eea_v1/results/trades.csv")
    by = dict(tuple(h.groupby("coin")))
    shares = []
    for r in tr.itertuples():
        g = by.get(r.coin)
        if g is None:
            g = by.get("k" + r.coin)  # Hyperliquid lists BONK, FLOKI, NEIRO, PEPE, SHIB as kBONK etc.
        if g is None:
            shares.append(None)
            continue
        a = d0 + pd.Timedelta(days=int(r.entry_day))
        b = d0 + pd.Timedelta(days=int(r.exit_day if r.exit_day == r.exit_day else d.day.max()))
        w = g[(g.ts >= a - pd.Timedelta(days=14)) & (g.ts < b)]
        shares.append((w.rate == 0).mean() if len(w) else None)
    s = pd.Series(shares, dtype=float)
    top = s.idxmax()
    print("\n## 3. R508 trades against Hyperliquid zero-funding runs (signal window + holding)")
    print(f"trades {len(s)}; no HL file (after the k-prefix map): {s.isna().sum()}; zero share > 0.5: {(s > 0.5).sum()}; > 0.05: {(s > 0.05).sum()}; max {s.max():.3f} ({tr.coin.iloc[top]})")


def kraken_instruments():
    p = RAW / "kraken_instruments_20261214.json"
    ins = json.loads(p.read_text())["instruments"]
    by = {i["symbol"]: i for i in ins}
    sym = pd.read_csv(ROOT / "experiments/xfund_eea_v1/symbols.csv")
    print(f"\n## 4. Kraken instruments endpoint, saved 2026-12-14 (sha256 {sha(p)}…, {len(ins)} instruments)")
    banned = sorted({c for i in ins for c in i.get("countriesBanned", [])})
    print(f"countries banned on any instrument: {banned}")
    a1 = [by.get(s) for s in sym.kraken]
    print(f"A1 contracts listed today: {sum(x is not None for x in a1)} of {len(a1)}; absent: {[s for s, x in zip(sym.kraken, a1) if x is None]}")
    eu = [x for x in a1 if x and ((x.get('marginSchedules') or {}).get('europa') or {}).get('retail')]
    print(f"with an explicit 'europa' retail margin schedule: {len(eu)}; first-level maintenance margins: {sorted({x['marginSchedules']['europa']['retail'][0]['maintenanceMargin'] for x in eu})}")
    keys = [tuple(sorted((x.get("marginSchedules") or {}).keys())) for x in a1 if x]
    print(f"schedule keys of the listed A1 contracts: {pd.Series([','.join(k) or '(none)' for k in keys]).value_counts().to_dict()}")
    print(f"'europa' in platformsPermitted: {sum(1 for x in a1 if x and 'europa' in x['platformsPermitted'])}")
    caps = pd.Series([x.get("maxRelativeFundingRate") for x in a1 if x]).value_counts().to_dict()
    print(f"maxRelativeFundingRate counts on listed A1 contracts: {caps}; at 0.01: {[x['symbol'] for x in a1 if x and x.get('maxRelativeFundingRate') == 0.01]}")


def amf():
    p = RAW / "amf_listes_noires_20261214.csv"
    t = pd.read_csv(p, sep=";", encoding="utf-8-sig")
    print(f"\n## 5. AMF blacklist export of 2026-12-14 (data.gouv.fr; sha256 {sha(p)}…, {len(t):,} rows)")
    for k in ["hyperliquid", "kraken", "payward", "okx", "binance", "deribit", "bitfinex", "lighter"]:
        m = t[t.nom.str.contains(k, case=False, na=False)]
        print(f"{k}: {len(m)} rows; categories {m.categorie.value_counts().to_dict()}")


def decay():
    import numpy as np
    d = pd.read_csv(ROOT / "experiments/gap_breadth_v1/results/pair_daily_net_1x.csv", parse_dates=["day"]).set_index("day")
    y = d.groupby(d.index.year).agg(lambda s: s.mean() * 365 * 100 if s.notna().sum() >= 150 else np.nan)
    print("\n## 6. Decay by pair and year (R525 pair_daily_net_1x.csv, %/yr at 1x, years with >= 150 days)")
    print(y.round(1).T.to_string())
    rows = []
    for p in y.columns:
        s = y[p].dropna()
        if len(s) >= 3:
            b = np.polyfit(s.index.values.astype(float), s.values, 1)[0]
            rows.append((p, len(s), s.mean(), b, b / s.mean() * 100))
    r = pd.DataFrame(rows, columns=["pair", "years", "mean", "slope_pts_yr", "slope_pct_of_mean"])
    print(r.round(2).to_string(index=False))
    print(f"median slope as % of the pair's mean level: {r.slope_pct_of_mean.median():.1f}%; range {r.slope_pct_of_mean.min():.1f} to {r.slope_pct_of_mean.max():.1f}; "
          f"mean {r.slope_pct_of_mean.mean():.1f}, SD across pairs {r.slope_pct_of_mean.std():.1f}, SE {r.slope_pct_of_mean.std() / len(r) ** 0.5:.1f}; pairs with >= 3 years: {len(r)}")
    print(f"last day in the file: {d.index.max().date()} (2026 is a partial year)")
    print("Kraken pairs: one year of data, so no slope.")


if __name__ == "__main__":
    kraken_funding()
    h = hl_funding()
    r508_on_dead_markets(h)
    kraken_instruments()
    amf()
    decay()
