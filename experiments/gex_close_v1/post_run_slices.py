"""Post-run slices of R539 (decide nothing): the neg-day slope without the best year of each window, because the
by-year table showed one year carrying each window (2020 in replication; 2022 the bulk of post-publication)."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import run_gex_close as G  # noqa: E402

d = pd.read_csv(Path(__file__).parent / "results" / "days.csv", index_col=0, parse_dates=True)
r, p = G.window(d, *G.REPL), G.window(d, *G.POST)
for lab, w in [("replication, all", r), ("replication without 2020", r[r.index.year != 2020]),
               ("replication 2020 only", r[r.index.year == 2020]),
               ("post, all", p), ("post without 2022", p[p.index.year != 2022]), ("post 2022 only", p[p.index.year == 2022])]:
    n = w[w.neg]
    print(lab, {k: round(v, 3) for k, v in G.nw_ols(n.y, n.x).items()}, "rule 1bp mean", round(n.net1.mean(), 2))
