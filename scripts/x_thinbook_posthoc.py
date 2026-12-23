"""THINBOOK (R927) post hoc, after T0 failed: does Kraken's own mark agree with the rebuilt public book?

Kraken's mark = index + EMA_30s(impact mid - index), capped at 1% (spec). So the mark's premium over the index is a
smoothed copy of the impact-mid premium Kraken computes. For each calibration window (fit and validation days) this
compares three hourly premiums in bp of the chart index, all over the measured hour H:
- book: trimmed mean of the rebuilt minutely premiums (frozen variant and plain mid);
- mark: ln(OHLC4 mark / OHLC4 index) of hour H from INDEXGAP's 1h candles (R920's proxy; read-only);
- published: 24 x the published Kraken rate of panel hour H + 1 h (n = 24, so 24 x rate = the average premium).
No new request; rows before 2026-06-02 only. Output: experiments/x_thinbook_v1/results/posthoc.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_thinbook as R  # noqa: E402
from lab import krakenhist as kh  # noqa: E402
from lab import thinbook as tb  # noqa: E402

IG = ROOT / "data" / "index_gap_20261223"


def main() -> int:
    from lab import prereg
    prereg.verify(R.LANE / "PREREG.md")
    des = R.design()
    _, recs = R.build(set(des["cal_days"]))
    recs = R.attach_published(des, recs, R.CAL_HI)
    ch = json.loads((R.LANE / "calibration.json").read_text())["chosen"]
    var = (int(ch["warm"]), float(ch["size_mult"]), bool(ch["partial"]))
    rows = []
    for r in recs:
        if r["prem"] is None or r.get("pub0") is None:
            continue
        m = kh.load_candles(IG / "kraken_mark_1h" / f"{r['sym']}.json", r["hour"], r["hour"] + R.H)
        s = kh.load_candles(IG / "kraken_spot_1h" / f"{r['sym']}.json", r["hour"], r["hour"] + R.H)
        mp = kh.premium(m, s, "ohlc4") if len(m) and len(s) else None
        rows.append({"sym": r["sym"], "day": r["day"], "fit": r["day"] in des["cal_fit_days"],
                     "book_frozen_bp": tb.trimmed_mean(r["prem"][var][:int(ch["measure"])]) * 1e4,
                     "book_mid_bp": tb.trimmed_mean(r["prem"][(var[0], 0.0, False)]) * 1e4,
                     "mark_bp": float(mp.p.iloc[0]) * 1e4 if mp is not None and len(mp) else None,
                     "published_bp": r["pub0"] * 24 * 1e4})
    out = {"rows": rows}
    a = lambda k: np.array([np.nan if x[k] is None else x[k] for x in rows], float)  # noqa: E731
    pairs = {"book_mid~mark": ("book_mid_bp", "mark_bp"), "book_mid~published": ("book_mid_bp", "published_bp"),
             "mark~published": ("mark_bp", "published_bp"), "book_frozen~published": ("book_frozen_bp", "published_bp")}
    for name, (x, y) in pairs.items():
        u, v = a(x), a(y)
        ok = np.isfinite(u) & np.isfinite(v)
        out[name] = {"n": int(ok.sum()), "corr": float(np.corrcoef(u[ok], v[ok])[0, 1]),
                     "median_abs_diff_bp": float(np.median(np.abs(u[ok] - v[ok]))),
                     "share_within_5bp": float(np.mean(np.abs(u[ok] - v[ok]) <= 5))}
    pub = a("published_bp")
    out["published_abs_median_bp"] = float(np.nanmedian(np.abs(pub)))
    out["book_mid_abs_median_bp"] = float(np.nanmedian(np.abs(a("book_mid_bp"))))
    (R.LANE / "results").mkdir(exist_ok=True)
    (R.LANE / "results" / "posthoc.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    for x in rows:
        print(x["sym"][3:-3], x["day"], "fit" if x["fit"] else "val",
              *(f"{k[:-3]}={x[k]:.1f}" if x[k] is not None else f"{k[:-3]}=NA"
                for k in ("book_mid_bp", "mark_bp", "published_bp")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
