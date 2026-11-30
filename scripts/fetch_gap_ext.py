"""Extend R525's Binance, Gate and Bitfinex inputs from 2026-09-30 to 2026-11-17 in a new folder (R535, plan Q2).

The held folders (`data/klines_1h`, `data/fundingRate`, `data/gate_hist/open`, `data/bitfinex_hist`) end on
2026-09-30 and are pinned by earlier rounds, so nothing here writes to them. For every coin of R525's frozen universe
(`experiments/gap_breadth_v1/symbols.csv`) that a venue lists together with at least one floorless venue, this writes
`data/gap_ext_20261117/<venue>/<kind>/<stem>.parquet`: the held rows first, then the new rows, de-duplicated on `t`
with the held row kept, cut at the end of 2026-11-17 UTC. The sources are the ones R525's data came from:
- **Binance:** data.binance.vision, the same archive and parser as `lab/data.py`: hourly klines for 2026-10 (monthly)
  and 2026-11-01..17 (daily); funding for 2026-10 and 2026-11 (monthly only; the November file appears in early
  December). Downloads go to the shared cache `data/raw`.
- **Gate:** the public S3 archive and parser of `scripts/fetch_gate_history.py`, months 2026-10 and 2026-11, each
  file checked against its listed size and MD5; cached under `data/gate_hist/raw/<type>/<month>/`.
- **Bitfinex:** `scripts/fetch_bitfinex_history.py` for 2026-09-29..2026-11-18 (exclusive) into
  `data/gap_ext_20261117/_bitfinex_fetch`, then merged.

`check` rebuilds September 2026 for a few coins from the same code paths and compares it with the held rows; it reads
nothing after 2026-09-30. `fetch` runs only after R535's PREREG is frozen. Data collection only; no statistic.

usage: python scripts/fetch_gap_ext.py check
       python scripts/fetch_gap_ext.py fetch [--venues binance,gate,bitfinex]
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import data as bdata  # noqa: E402
from scripts import fetch_bitfinex_history as fbh  # noqa: E402
from scripts import fetch_gate_history as fgh  # noqa: E402

SYMBOLS = ROOT / "experiments" / "gap_breadth_v1" / "symbols.csv"
OUT = ROOT / "data" / "gap_ext_20261117"
FLOORLESS = ("kraken", "bitfinex", "deribit")
FLOOR = ("binance", "gate", "hyperliquid", "kucoin")
HELD_END = "2026-09-30"
END = "2026-11-17"                      # last day kept (inclusive)
END_MS = int((pd.Timestamp(END, tz="UTC") + pd.Timedelta(days=1)).value // 10**6)
HELD = {  # (venue, kind) -> held folder under data/
    ("binance", "klines_1h"): "klines_1h",
    ("binance", "fundingRate"): "fundingRate",
    ("gate", "candlesticks_1h"): "gate_hist/open/candlesticks_1h",
    ("gate", "funding_applies"): "gate_hist/open/funding_applies",
    ("bitfinex", "candles_1h"): "bitfinex_hist/candles_1h",
    ("bitfinex", "funding"): "bitfinex_hist/funding",
}


def needed(venue, symbols=SYMBOLS):
    """Stems a venue lists in R525's universe together with at least one venue of the other design."""
    sym = pd.read_csv(symbols, dtype=str).fillna("")
    other = list(FLOOR if venue in FLOORLESS else FLOORLESS)
    mask = (sym[venue].str.strip() != "") & (sym[other].apply(lambda c: c.str.strip() != "").any(axis=1))
    return sorted(sym.loc[mask, venue].str.strip().unique())


def merge(held, new, end_ms=END_MS):
    """Held rows first, then new ones; duplicate `t` keeps the held row; rows at or after end_ms dropped."""
    parts = [d for d in (held, new) if d is not None and len(d)]
    if not parts:
        return pd.DataFrame()
    cols = list(parts[0].columns)
    df = pd.concat([p[[c for c in cols if c in p.columns]] for p in parts], ignore_index=True)
    df = df.drop_duplicates("t", keep="first")
    return df[df["t"] < end_ms].sort_values("t").reset_index(drop=True)


def binance_keys(stem, kind, months, days=()):
    if kind == "klines_1h":
        keys = [f"{bdata.UM}/monthly/klines/{stem}/1h/{stem}-1h-{m}.zip" for m in months]
        keys += [f"{bdata.UM}/daily/klines/{stem}/1h/{stem}-1h-{d}.zip" for d in days]
    else:
        keys = [f"{bdata.UM}/monthly/fundingRate/{stem}/{stem}-fundingRate-{m}.zip" for m in months]
    return keys


def binance_new(stem, kind, months, days=()):
    """New rows for one stem from the archive; (frame, keys found, keys missing)."""
    pk = "klines" if kind == "klines_1h" else "fundingRate"
    frames, found, missing = [], [], []
    for k in binance_keys(stem, kind, months, days):
        p = bdata.fetch(k, raw=bdata.ROOT / "raw")
        if p is None:
            missing.append(k)
            continue
        found.append(k)
        frames.append(bdata.parse(p, pk))
    return (pd.concat(frames, ignore_index=True) if frames else None), found, missing


def gate_listing(kind, month):
    return {k.rsplit("/", 1)[1]: (k, s, e) for k, s, e in fgh.listing(f"futures_usdt/{kind}/{month}/")}


def gate_new(stem, kind, listings):
    frames, missing = [], []
    for month, lst in listings.items():
        item = lst.get(f"{stem}-{month}.csv.gz")
        if item is None:
            missing.append(f"{kind}/{month}/{stem}")
            continue
        fgh.fetch_one(item)
        frames.append(fgh.parse(fgh.OUT / "raw" / item[0].split("/", 1)[1], kind))
    return (pd.concat(frames, ignore_index=True) if frames else None), missing


def write(venue, kind, stem, df, out):
    dest = out / venue / kind / f"{stem}.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False)
    return {"rows": int(len(df)), "first": int(df.t.iloc[0]), "last": int(df.t.iloc[-1]),
            "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}


def held_frame(venue, kind, stem):
    p = ROOT / "data" / HELD[(venue, kind)] / f"{stem}.parquet"
    return pd.read_parquet(p) if p.exists() else None


def fetch_binance(out, log=print):
    man = {}
    days = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-11-01", END)]
    for kind, months, ds in (("klines_1h", ["2026-10"], days), ("fundingRate", ["2026-10", "2026-11"], ())):
        stems = needed("binance")
        with ThreadPoolExecutor(16) as ex:
            got = dict(zip(stems, ex.map(lambda s: binance_new(s, kind, months, ds), stems)))
        if kind == "fundingRate" and not any(any(k.endswith("2026-11.zip") for k in g[1]) for g in got.values()):
            raise SystemExit("Binance's 2026-11 funding archive is not published yet: nothing written")
        man[kind] = {}
        for s, (new, found, missing) in got.items():
            df = merge(held_frame("binance", kind, s), new)
            if len(df):
                man[kind][s] = {**write("binance", kind, s, df, out), "missing": missing}
        log(f"binance {kind}: {len(man[kind])} files")
    return man


def fetch_gate(out, log=print):
    man = {}
    for kind in fgh.TYPES:
        listings = {m: gate_listing(kind, m) for m in ("202610", "202611")}
        if not listings["202611"]:
            raise SystemExit("Gate's 2026-11 archive is not published yet: nothing written")
        man[kind] = {}
        for s in needed("gate"):
            new, missing = gate_new(s, kind, listings)
            df = merge(held_frame("gate", kind, s), new)
            if len(df):
                man[kind][s] = {**write("gate", kind, s, df, out), "missing": missing}
        log(f"gate {kind}: {len(man[kind])} files")
    return man


def fetch_bitfinex(out, log=print, start="2026-09-29", end="2026-11-18", only=None):
    tmp = out / "_bitfinex_fetch"
    tmp.mkdir(parents=True, exist_ok=True)
    stems = only or needed("bitfinex")
    fbh.fetch(start, end, stems, tmp, 0.9, log=log, pairs_file=ROOT / "data" / "bitfinex_hist" / "pairs.csv")
    man = {"candles_1h": {}, "funding": {}}
    for kind in man:
        for s in stems:
            p = tmp / kind / f"{s}.parquet"
            new = pd.read_parquet(p) if p.exists() else None
            df = merge(held_frame("bitfinex", kind, s), new)
            if len(df):
                man[kind][s] = write("bitfinex", kind, s, df, out)
    return man


def check(log=print):
    """September 2026 rebuilt by the same code paths must equal the held rows (Binance, Gate; cached files only)."""
    lo = int(pd.Timestamp("2026-09-01", tz="UTC").value // 10**6)
    hi = int(pd.Timestamp("2026-10-01", tz="UTC").value // 10**6)
    report = {}
    for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        for kind in ("klines_1h", "fundingRate"):
            new, found, missing = binance_new(s, kind, ["2026-09"])
            held = held_frame("binance", kind, s)
            h = held[(held.t >= lo) & (held.t < hi)].reset_index(drop=True)
            n = new[(new.t >= lo) & (new.t < hi)][list(h.columns)].sort_values("t").reset_index(drop=True)
            report[f"binance:{kind}:{s}"] = bool(len(h) and h.equals(n.astype(h.dtypes.to_dict())))
    for s in ("BTC_USDT", "ETH_USDT"):
        for kind in fgh.TYPES:
            p = fgh.OUT / "raw" / kind / "202609" / f"{s}-202609.csv.gz"
            new = fgh.parse(p, kind)
            held = held_frame("gate", kind, s)
            h = held[(held.t >= lo) & (held.t < hi)].reset_index(drop=True)
            n = new[(new.t >= lo) & (new.t < hi)][list(h.columns)].sort_values("t").reset_index(drop=True)
            report[f"gate:{kind}:{s}"] = bool(len(h) and h.equals(n.astype(h.dtypes.to_dict())))
    tmp = OUT / "_bitfinex_check"
    fbh.fetch("2026-09-25", "2026-10-01", ["BTC", "ETH"], tmp, 0.9, log=lambda *a: None,
              pairs_file=ROOT / "data" / "bitfinex_hist" / "pairs.csv")
    for s in ("BTC", "ETH"):
        for kind, cols in (("candles_1h", ["t", "open", "high", "low", "close"]), ("funding", ["t", "rate"])):
            held = held_frame("bitfinex", kind, s)
            new = pd.read_parquet(tmp / kind / f"{s}.parquet")
            j = held[cols].merge(new[cols], on="t", suffixes=("_h", "_n"))
            j = j[j.t >= int(pd.Timestamp("2026-09-26", tz="UTC").value // 10**6)]  # first fetched period is partial
            same = all((j[c + "_h"] - j[c + "_n"]).abs().max() <= 1e-12 for c in cols[1:])
            report[f"bitfinex:{kind}:{s}"] = bool(len(j) >= (100 if kind == "candles_1h" else 10) and same)
    report["needed"] = {v: len(needed(v)) for v in ("binance", "gate", "bitfinex")}
    log(json.dumps(report, indent=1))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("check", "fetch"))
    ap.add_argument("--venues", default="binance,gate,bitfinex")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        r = check()
        raise SystemExit(0 if all(v for k, v in r.items() if k != "needed") else 1)
    from lab.prereg import verify
    verify(ROOT / "experiments" / "gap_breadth_ext_v1" / "PREREG.md")
    OUT.mkdir(parents=True, exist_ok=True)
    fns = {"binance": fetch_binance, "gate": fetch_gate, "bitfinex": fetch_bitfinex}
    for v in a.venues.split(","):
        man = fns[v](OUT)
        body = {"venue": v, "end": END, "files": man,
                "sha256": hashlib.sha256(json.dumps(man, sort_keys=True).encode()).hexdigest(),
                "fetched_utc": pd.Timestamp.now(tz="UTC").isoformat()}
        (OUT / f"manifest_{v}.json").write_text(json.dumps(body, indent=1, sort_keys=True))
        print(f"{v}: manifest sha {body['sha256'][:12]}")


if __name__ == "__main__":
    main()
