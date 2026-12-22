# FINDINGS: a_levbook_v1 (R602). Leverage and shrunk-Kelly sizing do not rescue R600's and R601's carry books: every levered variant either liquidates on the sealed window 2026-09-01..11-30 or fails the T-bill test, and sizing never lifts leverage much above 1: LEVER_NONE

**Verdict: LEVER_NONE** by the frozen rule (`PREREG.md`, "Gates"). None of the 12 variants (3 books x {2x, 3x, 5x
leverage, sizing}) counts. Every fixed-leverage variant of the perp-perp and spot-perp books had at least two
liquidations in the sealed window. No variant beat the T-bill at p <= 0.05/12 (best p 0.127). The sized variants had no
sealed liquidation but stayed near 1x leverage and lost to their own 1x book or to cash.

- **Registry row:** R602 (trials: 12; program trials after R600-R602: 9,785,988 from
  `lab.registry.program_trials('registry/rounds.csv')`). The row stays REGISTERED/PENDING as appended
  (`registry/rounds.csv` is append-only); the verdict is here and in `registry/methods.csv` M902, as R600 did.
- **Reproduce:** PREREG sha256 ec3168d39e2c177916b3d4c85492f2eb1166a0b2fc9f140b8c67c725ad48786d, frozen in commit
  137d04216 with R600 and R601. `python scripts/run_a_levbook.py` (sha256 5952d01e... in `results/report.json`;
  written after the freeze, committed with these results), run once on 2026-12-21 (one start, 121 s, all 12 hashed
  inputs verified).
- **Input books** (frozen rule, read from the R600 and R601 reports): B1 = R600 lead L30 K10 (perp-perp, all venues);
  B2 = R601 book A lead L30 K10 (long spot, short perp); B3 = R601 book B lead L30 K5 (dated against perp). Each was
  rebuilt by its lane's own code. At $10k and 1x the rebuilt 2x net equals the published one to the last digit: B1
  history +16.29% / sealed -2.94% a year, B2 +26.61% / +1.95%, B3 +2.52% / -0.54%.
- **Tests:** `tests/test_run_a_levbook.py` (8): liquidation when the adverse move plus the funding paid exhausts a
  leg's margin (and not before), no margin shared across venues (the other leg's gain never saves a leg; both legs
  can be lost on one day), spot legs never liquidated, a liquidated pair closing at the next instant and paying only
  the surviving leg's cost, walk-the-book cost by stake ($1M = 2 x the $250k impact; thin books untradeable), the
  sizing no-trade band and the schedule's 180-row minimum and [1, 5] clip.

## (a) Capacity (descriptive, `results/capacity.csv`, 1x leverage, 2x cost)
| Book | Stake per leg | Untradeable pairs | History net %/yr | History excess | Sealed net %/yr | Sealed excess | Sealed trades |
|---|---|---|---|---|---|---|---|
| B1 perp-perp | $10k | 17% | +16.29 | +12.97 | -2.94 | -6.96 | 18 |
| B1 | $50k | 44% | +12.94 | +9.61 | +3.24 | -0.78 | 16 |
| B1 | $250k | 72% | +13.81 | +10.49 | +3.46 | -0.57 | 12 |
| B1 | $1M | 72% | +9.17 | +5.85 | -2.97 | -6.99 | 10 |
| B2 spot-perp | $10k | 13% | +26.61 | +23.28 | +1.95 | -2.08 | 8 |
| B2 | $50k | 53% | +24.52 | +21.19 | +7.15 | +3.12 | 2 |
| B2 | $250k | 81% | +20.50 | +17.18 | -1.96 | -5.99 | 3 |
| B2 | $1M | 81% | +21.04 | +17.72 | -3.67 | -7.69 | 3 |
| B3 dated-perp | $10k | 0% | +2.52 | -0.80 | -0.54 | -4.57 | 3 |
| B3 | $50k | 0% | +1.75 | -1.58 | -0.69 | -4.72 | 3 |
| B3 | $250k | 0% | +0.47 | -2.86 | -1.17 | -5.20 | 2 |
| B3 | $1M | 0% | +1.09 | -2.24 | -1.17 | -5.20 | 2 |

- **Capacity S\*** (largest stake whose sealed 2x excess is > 0): B1 none, B2 $50k (2 sealed trades, so this is
  noise, not capacity), B3 none.
- On history the carry survives larger stakes: B1 still makes +9.2% a year at $1M per leg and B2 +21.0%, because
  the rule re-selects among the pairs that stay tradeable (72-81% of pairs are untradeable at $250k on today's
  books). The books thin out: B2 holds 4.8 of 10 slots at $1M against 8.3 at $10k.
- Today's books are deeper than 2021-2023 books, so these history capacities are upper bounds.

## (b) Leverage (`results/leverage.csv`, $10k, 2x cost)
ROE is the book's P&L over its margin plus paid spot (2/L per perp-perp or dated pair, 1 + 1/L per spot-perp pair).
`iso_daily` (equity reset to notional / L every 00:00 UTC) decides; `iso_hold` (never topped up) is reported.

| Book | L | History ROE %/yr | History liquidations | History worst DD % | Sealed ROE %/yr | Sealed excess | Sealed boot p | Sealed liquidations | Counts |
|---|---|---|---|---|---|---|---|---|---|
| B1 | 1 | +15.19 | 4 | 10.6 | -2.91 | -6.93 | 0.951 | 0 | (base) |
| B1 | 2 | +3.22 | 63 | 73.7 | +2.30 | -1.73 | 0.557 | 2 | no |
| B1 | 3 | -12.63 | 172 | 107.3 | +38.81 | +34.78 | 0.127 | 6 | no |
| B1 | 5 | -52.06 | 480 | 295.3 | +68.97 | +64.95 | 0.225 | 18 | no |
| B1 | sized | +18.49 | 9 | 10.6 | -7.25 | -11.27 | 0.976 | 0 | no |
| B2 | 1 | +24.84 | 3 | 8.9 | -0.85 | -4.87 | 0.757 | 0 | (base) |
| B2 | 2 | +16.62 | 24 | 18.3 | +4.36 | +0.33 | 0.478 | 4 | no |
| B2 | 3 | +22.54 | 60 | 10.1 | +7.37 | +3.35 | 0.346 | 2 | no |
| B2 | 5 | +11.89 | 214 | 15.9 | -6.15 | -10.18 | 0.818 | 16 | no |
| B2 | sized | +26.13 | 5 | 8.9 | -0.94 | -4.97 | 0.738 | 0 | no |
| B3 | 1 | +2.52 | 0 | 3.9 | -0.54 | -4.57 | 0.999 | 0 | (base) |
| B3 | 2 | +1.11 | 9 | 23.7 | -1.09 | -5.11 | 0.972 | 0 | no |
| B3 | 3 | -14.10 | 24 | 88.8 | -1.63 | -5.65 | 0.929 | 0 | no |
| B3 | 5 | -15.18 | 55 | 93.4 | -2.71 | -6.74 | 0.861 | 0 | no |
| B3 | sized | +2.42 | 0 | 3.9 | -0.79 | -4.81 | 0.994 | 0 | no |

- The 1x rows differ slightly from the capacity table (B1 sealed -2.91 against -2.94; B2 history +24.84 against
  +26.61) because a 1x isolated leg can still be liquidated by a daily move of 99% or more (B1: 4 legs on history,
  Gate BCH short +120% on the 2021-02-21 range, Gate DOGE short +160% on 2021-04-17, Gate TRX short +104% on
  2024-12-04, MEXC PORTAL short +187% on 2026-06-01).
- Leverage ruins every book on history. At 2x the perp-perp book has 63 liquidations and a 74% drawdown of
  cumulative ROE; at 3x and 5x it loses money (-13% and -52% a year). Crash days do it: 2021-05-20 liquidated 9 legs at
  2x and 2025-10-11 liquidated 7; alt wicks do the rest.
- The high sealed ROE of B1 at 3x and 5x (+39%, +69% a year) is not an edge. Liquidations cut losing pairs early,
  and three months of a 5x book carry very large noise (p 0.225 with 18 liquidations). The rule excludes such a
  variant by its zero-liquidation condition.
- The spot-perp book (B2) tolerates leverage best, since only the short perp leg is margined: at 3x its history ROE
  is +22.5% a year with a 10% worst drawdown, but it still has 60 history and 2 sealed liquidations.
- `iso_hold` (never topping up) is worse everywhere: B1 at 1x already loses 46 legs on history and -12.4% a year
  sealed.
- Day ranges were missing for 0.1-0.6% of leg-days (close-to-close used, a lower bound).

## (c) Sizing (M476, `results/sizing.csv`)
- The shrunk-Kelly target stayed between 1.0 and 1.3 for B1 and B2 (the cap from the 99th-percentile adverse move,
  1.4-1.8, bound on most Mondays for B1 and B2, then the 0.5 fraction halved it) and reached 2.07 for B3 in quiet stretches. Mean
  leverage on history 1.14-1.15 (all three books); sealed 1.30 (B1), 1.26 (B2), 1.55 (B3).
- Sized history ROE beats the 1x book slightly (B1 +18.5% against +15.2%, B2 +26.1% against +24.8%) with the same
  worst drawdown. On the sealed window it lost more than 1x on all three books because the books lost money there.
- The no-trade band held leverage at 1.295 for B1 through the sealed window while the target had fallen to 1.0
  (a 23% change, inside the 25% band).

## Engine notes
- The reused-ticker flaw of lab.xfund_v2's dead exit (R600 FINDINGS) is inherited as frozen in B1 and B2. B1 is
  R600's L30 K10 cell, which R600's post-run checks found unaffected by the NUUSDT case (that case hit the L7 cells).
- Liquidation uses the venues' daily high and low as printed. Wick prints are not cleaned; a bad print liquidates a
  leg here as it would on the venue only if the venue's mark price followed it, so liquidation counts are an upper
  bound for venues whose mark price ignores trade wicks.
- `run_a_cashbasis.replay` carries the liquidation hook. When both legs of a pair are liquidated on one day, both
  equities are lost and one leg's exit cost is still charged (conservative).

## What this does not show
- **Real margin.** Venues liquidate on mark prices, with tiered maintenance margins and liquidation fees; this lane
  uses trade highs and lows and a flat 1% maintenance. Cross margin and intraday collateral moves are not modelled.
- **Capacity on history.** One evening's books (2026-12-21) stand in for 2021-2026; depth was thinner in early years.
  Books were walked to $250k only; $1M is extrapolated by square-root impact.
- **Power.** 91 sealed days; the T-bill test needed p <= 0.0042.

## Next
- No sizing rule is earned for a forward lane. The carry books stay at 1x with daily collateral moves, and the
  1x isolated leg still needs a stop for 100%-a-day alt moves (B1 lost 4 legs that way in history).
- If a later carry lane passes, its sizing should start from 1x to 1.3x: that is where the risk-constrained Kelly
  rule with a liquidation cap lands on these books.
