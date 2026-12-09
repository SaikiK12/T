"""R553 post-run diagnostic (does not change the frozen verdict): every fill of the two fitted rows, and the first 40
fills of each Gemini row, checked against Binance's raw aggTrades. For each fill it measures, inside the fill minute,
the base-asset volume traded strictly through the quote (below a bid, above an ask) and the first such trade's time.

usage: python experiments/lst_discount_v1/fill_check.py AGG_DIR   (AGG_DIR outside the repo; daily aggTrades zips)
"""
import os, sys, time, urllib.request, zipfile
import numpy as np, pandas as pd
from pathlib import Path
LANE = Path(__file__).resolve().parent
URL = "https://data.binance.vision/data/spot/daily/aggTrades/{s}/{s}-aggTrades-{d}.zip"
SYM = {"WBETH/ETH": "WBETHETH", "BNSOL/SOL": "BNSOLSOL"}
_c = {}


def day(sym, d, out):
    if (sym, d) in _c:
        return _c[(sym, d)]
    f = os.path.join(out, f"{sym}-{d}.zip")
    if not os.path.exists(f):
        for k in range(4):
            try:
                with urllib.request.urlopen(URL.format(s=sym, d=d), timeout=60) as r:
                    open(f + ".part", "wb").write(r.read())
                os.replace(f + ".part", f)
                break
            except Exception:
                if k == 3:
                    raise
                time.sleep(2 ** k)
    with zipfile.ZipFile(f) as z:
        t = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[1, 2, 5, 6])
    t.columns = ["p", "q", "ts", "bm"]
    t["ts"] = np.where(t.ts > 1e14, t.ts // 1000, t.ts)
    _c[(sym, d)] = t
    return t


def main(out):
    tr = pd.read_csv(LANE / "results" / "trips.csv")
    tr = tr[tr.tail_week == 0]
    pick = pd.concat([g if r == "fitted" else g.head(40) for (p, r), g in tr.groupby(["pair", "rule"])])
    rows = []
    for _, x in pick.iterrows():
        sym = SYM[x.pair]
        for side, ms, px in (("entry", x.entry_ms, x.entry_px), ("exit", x.exit_ms, x.exit_px)):
            if side == "exit" and x.open_at_end:
                continue
            t = day(sym, pd.Timestamp(ms, unit="ms").strftime("%Y-%m-%d"), out)
            m = t[(t.ts >= ms) & (t.ts < ms + 60_000)]
            thr = m[m.p < px] if side == "entry" else m[m.p > px]
            at = m[np.isclose(m.p, px, rtol=0, atol=1e-12)]
            rows.append({"pair": x.pair, "rule": x.rule, "side": side, "ms": ms, "quote_px": px,
                         "n_through": len(thr), "qty_through": float(thr.q.sum()),
                         "qty_at_quote": float(at.q.sum()),
                         "seller_taker_share": float(thr.bm.astype(str).str.lower().eq("true").mean()) if len(thr) else np.nan})
    d = pd.DataFrame(rows)
    d.to_csv(LANE / "results" / "fill_check.csv", index=False)
    for (p, r, s), g in d.groupby(["pair", "rule", "side"]):
        q = g.qty_through
        print(f"{p} {r} {s}: fills {len(g)}, with a trade through {int((g.n_through > 0).sum())}, "
              f"qty through median {q.median():.3f}, p10 {q.quantile(0.1):.3f}, min {q.min():.3f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    os.makedirs(sys.argv[1], exist_ok=True)
    main(sys.argv[1])
