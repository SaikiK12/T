"""Cost of one side for 1,000 dollars at the market on Lighter, Monday 03:00 to 06:00 UTC, from the books recorded on `claude/xyz-books-data`. Costs only. Run from the repository's root."""
import io
import subprocess

import pandas as pd

B = "origin/claude/xyz-books-data"
u = set(pd.read_csv("experiments/ltwknd_v1/universe.csv").coin)
names = subprocess.run(["git", "ls-tree", "--name-only", B, "lighter/books/"], capture_output=True, text=True).stdout.split()
d = pd.concat(pd.read_csv(io.StringIO(subprocess.run(["git", "show", f"{B}:{x}"], capture_output=True, text=True).stdout), usecols=["ts", "symbol", "buy_1k_bp", "sell_1k_bp"]) for x in names if x < "lighter/books/2026-12-29")
d = d[d.symbol.isin(u)].reset_index(drop=True)
at = pd.to_datetime(d.ts, unit="ms", utc=True) if pd.api.types.is_numeric_dtype(d.ts) else pd.to_datetime(d.ts, utc=True)
z = d[(at.dt.dayofweek == 0) & at.dt.hour.between(3, 5)]
c = ((z.buy_1k_bp + z.sell_1k_bp) / 2).groupby(z.symbol).median()
print(f"{len(c)} contracts, {at[z.index].dt.date.nunique()} Mondays: median contract {c.median():.1f} bp a side, mean {c.mean():.1f}, tenth dearest {c.quantile(.9):.1f}")
