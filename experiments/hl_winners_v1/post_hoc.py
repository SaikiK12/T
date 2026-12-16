"""R560 post-hoc checks, written after the run and labelled so (not in the PREREG). Two questions the run raised:
1. Part A's sanity flag: do idle accounts' allTime PnL changes match their equity changes (mark-to-market of held
   exposure, no transfers), or is the PnL field broken?
2. The equity cross-check (E / leaderboard AV median 0.24): leverage on the leaderboard's equity instead of the perp
   margin account. Writes results/post_hoc.txt.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
D = HERE.parents[1] / "experiments" / "copylead_data" / "hyperliquid" / "leaderboard"
out = []
a, b = pd.read_csv(D / "2026-10-19.csv.gz"), pd.read_csv(D / "2026-11-06.csv.gz")
A = a[a.accountValue >= 1e6].merge(b[["ethAddress", "allTime_pnl", "accountValue", "month_vlm"]], on="ethAddress",
                                   suffixes=("", "_06"))
idle = A[(A.month_vlm == 0) & (A.month_vlm_06 == 0)].copy()
idle["dp"] = idle.allTime_pnl_06 - idle.allTime_pnl
idle["dav"] = idle.accountValue_06 - idle.accountValue
mv = idle[(idle.dp / idle.accountValue).abs() > 0.01]
out.append(f"idle accounts (no volume on either date) that moved by more than 1% of equity: {len(mv)} of {len(idle)}")
out.append(f"  corr(change in equity, change in allTime PnL) {mv.dav.corr(mv.dp):.3f}; share with |dAV - dPnL| < 1% of "
           f"equity {((mv.dav - mv.dp).abs() < 0.01 * mv.accountValue).mean():.3f}")
out.append(f"  median dPnL / equity {(mv.dp / mv.accountValue).median():.4f}; share with dPnL < 0 {(mv.dp < 0).mean():.3f}")
p = pd.read_csv(HERE / "results" / "part_b_picks.csv")
lev = p.G / p.av_lb
out.append(f"picks: gross / leaderboard equity median {lev.median():.3f} (p25 {lev.quantile(.25):.3f}, p75 "
           f"{lev.quantile(.75):.3f}); gross / perp-account equity median {p.lev.median():.3f}")
w = p[p.month_pnl > 0]
out.append(f"picks with month PnL > 0: {len(w)}; share net short among those holding a position "
           f"{(w[w.G > 0].net_share < 0).mean():.3f}; month PnL / leaderboard equity median {(w.month_pnl / w.av_lb).median():.4f}")
(HERE / "results" / "post_hoc.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
