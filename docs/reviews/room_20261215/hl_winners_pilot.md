# Who wins on Hyperliquid: a descriptive pilot (2026-12-16, unregistered, not a test)

**The owner, 2026-12-16:** "les gens qui font du pnl de 1k etc c'est quoi leurs meilleures stratégies". This pilot reads
the lab's own held leaderboard snapshots:
- path: `experiments/copylead_data/hyperliquid/leaderboard/`;
- dates: 10-19 to 11-06, all before the 11-18 seal;
- filter (`scripts/scrape_hyperliquid.py:8`, `:66`): accountValue ≥ 1 M$, or |allTime pnl| ≥ 1 M$, or month volume
  ≥ 10 M$.

It describes who won, not how. It is not a strategy, and it is not a sample of small traders.

## Numbers (the critic reproduced every line; caveats are the critic's, checked by me)
| Claim | Value | Caveat |
|---|---|---|
| Accounts (11-06), month PnL > 0 / = 0 | 6,703; 23% / 39% | 243 accounts with zero equity are dropped (7% positive); 92% of the zero-PnL accounts traded no volume |
| Highest-turnover fifth | median equity 6,427 $, turnover 3,627x a month; 18.5% positive in the month, 31% all-time; −159 M$ in the month | 96% of this group entered through the volume filter; a construction of the filter, not a sample of small traders |
| Middle fifth by turnover | median equity 1.57 M$, turnover 1.5x a month; 40% positive; 61% of gross positive month PnL (+857 of +1,409 M$) | two accounts (218 M$ and 195 M$ of equity) supply 259 of its +433 M$ net |
| Accounts with month PnL ≥ 30 k$ (about 1 k$ a day if the month window is 30 days, not checked) | 888; median equity 1.30 M$; 10.7% under 100 k$, 4.7% under 10 k$ | chosen by the result |
| Week-to-week persistence (windows ending 10-19 and 11-03, assumed trailing 7 days, 8 days apart) | n 2,878; Spearman 0.35; P(win \| won) 0.67, P(win \| lost) 0.40, base 0.52 | the market changed between the windows (23% then 58% of accounts positive), so common direction explains part; the sample is accounts that pass the filter twice |

## Not checked
- The leaderboard's own definitions of the week and the month.
- Which accounts are vaults, protocol wallets or market makers. The three largest by equity (1.5-15 B$) show zero
  volume and zero PnL.
- Sub-account aggregation.

## Script (`python -I`, read-only; output reproduced by the critic in its scratchpad)
```python
"""Unregistered descriptive pilot (2026-12-16): who wins on Hyperliquid, from the lab's held leaderboard snapshots
(experiments/copylead_data/hyperliquid/leaderboard/, filtered by scripts/scrape_hyperliquid.py:8 and :66 to accounts with
accountValue >= 1M USD OR |allTime pnl| >= 1M OR month volume >= 10M). All snapshots predate the 2026-11-18 seal."""
import pandas as pd, numpy as np
D = "/home/user/T/experiments/copylead_data/hyperliquid/leaderboard/"
s = pd.read_csv(D + "2026-11-06.csv.gz")
s = s[s.accountValue > 0].copy()
print("accounts kept:", len(s))
print("share month pnl>0: %.3f; allTime pnl>0: %.3f; month pnl==0: %.3f" % ((s.month_pnl > 0).mean(), (s.allTime_pnl > 0).mean(), (s.month_pnl == 0).mean()))
s["turn"] = s.month_vlm / s.accountValue
s["tb"] = pd.qcut(s.turn.rank(method="first"), 5, labels=["T1 low", "T2", "T3", "T4", "T5 high"])
g = s.groupby("tb", observed=True).agg(n=("turn", "size"), turn_med=("turn", "median"), av_med=("accountValue", "median"),
     month_pos=("month_pnl", lambda x: (x > 0).mean()), month_zero=("month_pnl", lambda x: (x == 0).mean()),
     month_pnl_sum_musd=("month_pnl", lambda x: x.sum() / 1e6),
     alltime_pos=("allTime_pnl", lambda x: (x > 0).mean()), alltime_sum_musd=("allTime_pnl", lambda x: x.sum() / 1e6))
print(g.round(3).to_string())
w = s[s.month_pnl >= 30000]
print("\nmonth pnl >= 30k USD:", len(w), "median AV %.0f, median turnover %.1f, share AV < 100k %.3f, share AV < 10k %.3f"
      % (w.accountValue.median(), w.turn.median(), (w.accountValue < 1e5).mean(), (w.accountValue < 1e4).mean()))
a = pd.read_csv(D + "2026-10-19.csv.gz")[["ethAddress", "week_pnl"]]
b = pd.read_csv(D + "2026-11-03.csv.gz")[["ethAddress", "week_pnl"]]
m = a.merge(b, on="ethAddress", suffixes=("_a", "_b"))
m = m[(m.week_pnl_a != 0) & (m.week_pnl_b != 0)]
print("\npersistence, week to 10-19 vs week to 11-03: n", len(m), "spearman %.3f" % m.week_pnl_a.rank().corr(m.week_pnl_b.rank()),
      "P(win2|win1) %.3f, P(win2|lose1) %.3f, P(win2) %.3f" % ((m[m.week_pnl_a > 0].week_pnl_b > 0).mean(),
      (m[m.week_pnl_a < 0].week_pnl_b > 0).mean(), (m.week_pnl_b > 0).mean()))
for d in ("2026-10-19", "2026-11-03"):
    x = pd.read_csv(D + d + ".csv.gz"); print(d, "snapshot_utc", x.snapshot_utc.iloc[0], "source_modified", x.source_modified_utc.iloc[0])
```

## Next (register row WIN1)
- **What:** decompose the winners' PnL by source, from the public `userFills` and `userFunding` of each account:
  - maker rebates against taker fees;
  - funding received;
  - directional P&L;
  - holding time.
- **Who:** the top accounts and the bottom accounts, side by side.
- **When:** after the December reads, because these fills carry Hyperliquid prices and funding after the 11-18 seal.
- **Why it matters:** it is the empirical answer to "what do the people who make money do".
