"""Rebuild, at a 2027 forward read, the inputs a GitHub runner lacks (FWDREADS, wave 12; kiro-forward-reads.yml).

The frozen read scripts of R877, R923, R924 and R926 read two folders that live only on the lab host or in another
workflow's cache:
- `data/xfund_eea_fwd/` (R509's forward root, carrylane layout {kraken,hyperliquid}/{prices,funding}/<sym>.parquet),
  saved in the Actions cache of claude-carry-paper.yml (key carry-eea-data-<run id>). The workflow restores it
  read-only; `root` then extends each file to the window's end, or builds it from R509's warm day 2026-10-01 when the
  restore missed, with lab.carrylane's merge and the venue fetchers R509 itself uses (lab.kraken, lab.carrylane);
- `data/allvenue_funding/` (the lab's archive, gitignored): R877's and R923's forward reads splice its rows
  2026-08-15..2026-09-30 (lookback and identity guard) in front of R509's root, and R924's fetch and read map coins
  to Kraken symbols through its kraken/contracts.csv. `warm` writes those rows in the archive layout
  {kraken,hyperliquid}/{bars,funding}/<sym>.parquet (t, close, volume / t, rate); `contracts` writes the 10 coins of
  R924's frozen pair (Kraken - One Trading) from experiments/xfund_eea_v1/symbols.csv (asset = key + USDT), which is
  the pool's own mapping for all 10 (tests/test_kiro_forward_reads.py checks it where the pool exists).

Bounds. `root` asks each venue for rows from max(2026-10-01, last row - 2 days) to 2027-06-30 00:00 and keeps
closed daily bars opened before that instant and settlements at or before it; a file that already reaches the end is
not requested. `warm` asks for rows from 2026-08-15 to 2026-09-30 23:59:59.999 and keeps only rows before
2026-10-01. Kraken's historicalfundingrates takes no time bounds (it serves the last year), so its rows outside the
window are dropped in memory; this runs only at the read, after R569's reservation of Kraken rows ends (2027-06-30).

Paper only: public endpoints, no key, no order. Exit 1 when less than 75% of the table's symbols are covered.

usage: python scripts/kiro_forward_rebuild.py root [--out data/xfund_eea_fwd]
       python scripts/kiro_forward_rebuild.py warm [--out data/allvenue_funding]
       python scripts/kiro_forward_rebuild.py contracts [--out data/allvenue_funding]
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import kiro_forward_reads as fr  # noqa: E402

H, DAY = fr.H, fr.DAY
R509_WARM_MS = fr.utc_ms(2026, 10, 1)            # scripts/forward_xfund_eea.py: warm="2026-10-01"
VENUES = ("kraken", "hyperliquid")
OT_COINS = ["BTC", "ETH", "XRP", "SOL", "LTC", "SUI", "TAO", "DOGE", "LINK", "ADA"]   # scripts/eueu_fetch.py OT_COINS


def venue_fns():
    """R509's own fetchers: lab.kraken's "kraken" venue and lab.carrylane's "hyperliquid" venue."""
    from lab import carrylane, kraken
    kraken.register()
    return {v: carrylane.VENUES[v] for v in VENUES}


def table(root=ROOT):
    return pd.read_csv(Path(root) / fr.SYMBOLS, dtype=str).fillna("")


def _read(p):
    return pd.read_parquet(p) if p.exists() else None


def _hour(df):
    df = df.astype({"t": np.int64})
    return df.assign(t=df.t - df.t % H).drop_duplicates("t", keep="last")


def build_root(out, end=fr.END_MS, warm=R509_WARM_MS, venues=None, root=ROOT, log=print):
    """Extend (or build) R509's carrylane root to `end`. Returns {venue: {"files", "requested", "failed"}}."""
    from lab import carrylane
    venues = venues or venue_fns()
    out, t = Path(out), table(root)
    stats = {v: {"files": 0, "requested": 0, "failed": []} for v in VENUES}

    def one(v, s):
        ven = venues[v]
        pf, ff = out / v / "prices" / f"{s}.parquet", out / v / "funding" / f"{s}.parquet"
        old_p, old_f = _read(pf), _read(ff)
        asked = 0
        try:
            last_p = int(old_p.t.max()) if old_p is not None and len(old_p) else None
            if last_p is None or last_p < end - ven.bar_h * H:
                start = warm if last_p is None else max(warm, last_p - 2 * DAY)
                new = ven.prices(s, start, end)
                new = new[new.t.astype(np.int64) < end]
                old_p, _ = carrylane.merge(old_p, new, end, ven.bar_h * H)
                asked += 1
            last_f = int(old_f.t.max()) if old_f is not None and len(old_f) else None
            if last_f is None or last_f < end:
                start = warm if last_f is None else max(warm, last_f - 2 * DAY)
                new = _hour(ven.funding(s, start, end)[["t", "rate"]])
                new = new[(new.t >= start) & (new.t <= end)]
                old_f, _ = carrylane.merge(old_f, new, end)
                asked += 1
            for p, df in ((pf, old_p), (ff, old_f)):
                if df is not None and len(df):
                    p.parent.mkdir(parents=True, exist_ok=True)
                    df.to_parquet(p, index=False)
            return v, s, asked, None
        except Exception as e:  # noqa: BLE001 - one symbol's failure leaves its files as they were
            return v, s, asked, f"{type(e).__name__}: {str(e)[:160]}"

    def venue(v):
        syms = [s for s in t[v] if s]
        with ThreadPoolExecutor(max(1, getattr(venues[v], "workers", 1))) as ex:
            return list(ex.map(lambda s: one(v, s), syms))

    with ThreadPoolExecutor(len(VENUES)) as outer:
        for res in outer.map(venue, VENUES):
            for v, s, asked, err in res:
                stats[v]["files"] += 1
                stats[v]["requested"] += asked
                if err:
                    stats[v]["failed"].append(f"{s} {err}")
    return stats


def build_warm(out, lo=fr.WARM_MS, cut=fr.CUT_MS, venues=None, root=ROOT):
    """Archive-layout rows lo <= t < cut for the table's Kraken and Hyperliquid symbols (R877/R923 warm-up)."""
    venues = venues or venue_fns()
    out, t = Path(out), table(root)
    stats = {v: {"files": 0, "requested": 0, "failed": []} for v in VENUES}
    last = cut - 1                                   # every request ends before 2026-10-01 00:00

    def one(v, s):
        ven = venues[v]
        pb, pf = out / v / "bars" / f"{s}.parquet", out / v / "funding" / f"{s}.parquet"
        try:
            b = ven.prices(s, lo, last)
            b = b.astype({"t": np.int64})
            b = b[(b.t >= lo) & (b.t + ven.bar_h * H <= cut)][["t", "close", ven.vol]]
            b = b.rename(columns={ven.vol: "volume"}).drop_duplicates("t").sort_values("t", ignore_index=True)
            f = _hour(ven.funding(s, lo, last)[["t", "rate"]])
            f = f[(f.t >= lo) & (f.t < cut)].sort_values("t", ignore_index=True)
            assert (not len(b) or b.t.max() < cut) and (not len(f) or f.t.max() < cut)
            for p, df in ((pb, b), (pf, f)):
                if len(df):
                    p.parent.mkdir(parents=True, exist_ok=True)
                    df.to_parquet(p, index=False)
            return v, s, None
        except Exception as e:  # noqa: BLE001
            return v, s, f"{type(e).__name__}: {str(e)[:160]}"

    def venue(v):
        syms = [s for s in t[v] if s]
        with ThreadPoolExecutor(max(1, getattr(venues[v], "workers", 1))) as ex:
            return list(ex.map(lambda s: one(v, s), syms))

    with ThreadPoolExecutor(len(VENUES)) as outer:
        for res in outer.map(venue, VENUES):
            for v, s, err in res:
                stats[v]["files"] += 1
                stats[v]["requested"] += 2
                if err:
                    stats[v]["failed"].append(f"{s} {err}")
    return stats


def contracts(out, root=ROOT, coins=OT_COINS):
    """kraken/contracts.csv for R924's frozen pair: symbol, asset (the two columns its loaders read)."""
    t = table(root).set_index("key")
    rows = [{"symbol": t.loc[c, "kraken"], "asset": f"{c}USDT"} for c in coins if c in t.index and t.loc[c, "kraken"]]
    p = Path(out) / "kraken" / "contracts.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["symbol", "asset"]).to_csv(p, index=False)
    return p, len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["root", "warm", "contracts"])
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.what == "contracts":
        p, n = contracts(a.out or ROOT / fr.ARCHIVE_DIR)
        print(f"{p}: {n} coins")
        return 0 if n == len(OT_COINS) else 1
    if a.what == "root":
        out = Path(a.out or ROOT / fr.ROOT_DIR)
        print(f"R509 root {out}: {'extending the restored copy' if out.exists() else 'building from 2026-10-01'}")
        stats = build_root(out)
        cov = fr.coverage(out, "carrylane")
    else:
        out = Path(a.out or ROOT / fr.ARCHIVE_DIR)
        stats = build_warm(out)
        cov = fr.coverage(out, "archive", lo=fr.WARM_MS, hi=fr.CUT_MS)
    for v, s in stats.items():
        print(f"{v}: {s['files']} symbols, {s['requested']} requests, {len(s['failed'])} failed "
              f"{s['failed'][:5]}")
    print(f"coverage {cov} in {time.time() - t0:.0f} s")
    return 0 if min(cov.values()) >= fr.MIN_SHARE else 1


if __name__ == "__main__":
    sys.exit(main())
