"""x_eueu_v1 (R924) post hoc labels (not in the frozen PREREG; reported as post hoc, decide nothing).

1. Share of the whole CARRY_KHL book kept: R877's committed daily net of R275's all-coins Kraken + Hyperliquid book
   (106 coins, K 19, 7/14/21 bp per leg-side; experiments/x_shortsel_v1/results/daily.csv) on each pair's book days,
   against the pair's gate-0 net (results/gate0_books.csv). The frozen T1.3 share uses CARRY_KHL on the pair's own
   coins, which are large coins where CARRY_KHL earns little.
2. Month by month: each pair's 2x net and its gap G (Kraken minus the venue), to see whether the One Trading gap was
   shrinking before the cut (R566 reports it closed in 2026-10..12; its result files are not opened here).
3. T2 with the whole-book share: allocator v3 (read-only, as in run_x_eueu.py tail) with CARRY_KHL's posterior mean
   times the whole-book 2x share kept, both legs C1b.

usage: python scripts/x_eueu_posthoc.py   -> experiments/x_eueu_v1/results/posthoc.json
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import eueu  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = _load("run_x_eueu", ROOT / "scripts" / "run_x_eueu.py")
RES = R.RES


def whole_book_share():
    books = pd.read_csv(RES / "gate0_books.csv", parse_dates=["date"])
    khl = pd.read_csv(ROOT / "experiments" / "x_shortsel_v1" / "results" / "daily.csv", parse_dates=["date"])
    khl = khl[khl.date < "2026-10-01"].set_index("date")
    out = {}
    for pair, g in books.groupby("pair"):
        g = g.set_index("date")
        cell = {}
        for c in ("1x", "2x", "3x"):
            a = g[f"net_{c}_bp"]
            b = khl[f"all_{c}"].reindex(a.index)
            ok = b.notna()
            d = (a[ok] - b[ok]).to_numpy()
            _, mu, t = newey_west_t(d, 10)
            cell[c] = {"days": int(ok.sum()), "pair_bp": float(a[ok].mean()), "carry_khl_all_bp": float(b[ok].mean()),
                       "share_kept": eueu.share_kept(float(a[ok].mean()), float(b[ok].mean())),
                       "pair_minus_khl_bp": float(mu), "pair_minus_khl_t": float(t)}
        out[pair] = cell
    return out


def by_month():
    books = pd.read_csv(RES / "gate0_books.csv", parse_dates=["date"])
    src = R.Seen()
    days = pd.to_datetime(R.T0 + np.arange(R.ND) * R.DAY, unit="ms")
    out = {}
    for pair, venue in R.PAIRS.items():
        coins = [c for c in R.COINS[venue] if R.E.contract("kraken", c)]
        kr = {c: R.daily(src.funding("kraken", c), R.T0, R.ND) for c in coins}
        vv = {c: R.daily(src.funding(venue, c), R.T0, R.ND) for c in coins}
        D = {c: R.E.gap(*kr[c], *vv[c], 24, R.FULL[venue]) for c in coins if kr[c] and vv[c]}
        m = R.E.day_mean_series(np.vstack([D[c] for c in sorted(D)]))
        gm = pd.Series(m, index=days).groupby(days.to_period("M")).mean()
        b = books[books.pair == pair].set_index("date")["net_2x_bp"]
        bm = b.groupby(b.index.to_period("M")).mean()
        out[pair] = {str(k): {"G_bp": float(gm.get(k, np.nan)), "net_2x_bp": float(bm.get(k, np.nan))}
                     for k in sorted(set(gm.index) | set(bm.index)) if np.isfinite(gm.get(k, np.nan))}
    return out


def tail_with_share(shares, S=20_000, stake=10_000.0):
    A = _load("allocate", ROOT / "scripts" / "allocate.py")
    from lab import eur_base as eb
    al = A.al
    pop, rates = A.load_population(), json.loads(A.RATES.read_text())
    post, checks = A.posteriors(pop), A.load_checks(None)
    o = A.v2_options(argparse.Namespace())
    orig = A.build_v2
    c1 = R.class_inputs()["C1b"]

    def run(scale, grid=None):
        def patched(*a, **kw):
            books, shocks, crash, basket, hl_yield, w_hl10k = orig(*a, **kw)
            shocks = eueu.eu_shocks(shocks, al.Shock, "CARRY_KHL", c1)
            books[0].m, books[0].v = books[0].m * scale, books[0].v * scale ** 2
            if grid:
                books[0].leverage_grid = grid
            return books, shocks, crash, basket, hl_yield, w_hl10k
        A.build_v2 = patched
        try:
            return A.run_alloc_v2(pop, post, checks, rates, stake, False, S, o)
        finally:
            A.build_v2 = orig

    t = json.loads((RES / "tail.json").read_text())
    lim100, w_ref = t["limits"]["one_in_100"], t["limits"]["weight"]
    out = {}
    for pair, s in shares.items():
        scale = float(min(max(s, 0.0), 1.0)) if np.isfinite(s) else 0.0
        fixed = run(scale, grid=(t["limits"]["leverage"],))
        R0, lad = fixed["R"][:, 0], fixed["ladder"]
        own = A.summarize_v2(run(scale), stake)["1.0"]
        w100 = eueu.weight_at_limit(R0, stake, lad, eb, lim100, 0.99)
        out[pair] = {"m_scale": scale,
                     "at_reference_weight": {"eur_yr": float(-eueu.loss_at(R0, w_ref, stake, lad, eb).mean() * stake),
                                             "one_in_20_loss_pct": 100 * eueu.quantile_loss(R0, w_ref, stake, lad, eb,
                                                                                            0.95),
                                             "one_in_100_loss_pct": 100 * eueu.quantile_loss(R0, w_ref, stake, lad,
                                                                                             eb, 0.99)},
                     "weight_at_same_one_in_100": w100,
                     "eur_yr_at_that_weight": float(-eueu.loss_at(R0, w100, stake, lad, eb).mean() * stake),
                     "allocator_own_pick": {k: own[k] for k in ("weights", "leverage", "eur_yr", "ladder_eur_yr",
                                                                "over_ladder_eur_yr", "one_in_20_loss_pct",
                                                                "one_in_100_loss_pct", "p_beat_ladder")}}
    return out


def main():
    out = {"made_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "post_hoc": True}
    out["whole_book_share"] = whole_book_share()
    out["by_month"] = by_month()
    out["tail_mean_x_whole_book_share_2x"] = tail_with_share(
        {p: out["whole_book_share"][p]["2x"]["share_kept"] for p in out["whole_book_share"]})
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
