# FINDINGS: a_wfcarry_v1 (R600). Walk-forward cross-venue funding carry over every venue pair earned 12-13% a year over the T-bill in 2021-2026 history, but no cell beat the T-bill significantly on the sealed window 2026-09-01..11-30: NULL

**Verdict: NULL** by the frozen rule (`PREREG.md`, "Gates"): none of the six cells passes on the sealed window at 2x
cost, and the lead cell (L30 K10, chosen on history) lost 2.9% a year at 2x there (excess over the T-bill -7.0%).

- **Registry row:** R600 (trials: 6; program trials after R600-R602: 9,785,988 from
  `lab.registry.program_trials('registry/rounds.csv')`). The row stays REGISTERED/PENDING as appended
  (`registry/rounds.csv` is append-only and its verdict vocabulary has no PASS/WEAK); the verdict is here and in
  `registry/methods.csv` M900.
- **Reproduce:** PREREG sha256 04fc6d527d0f7666e70e7463bda357c43bf26061479e5e8b7154dc79262117ac, frozen in commit
  137d04216 together with R601 and R602; `python scripts/run_a_wfcarry.py` (sha256 in `results/report.json`), run once
  on 2026-12-21 22:07 UTC (one start, 163 s, all 19 hashed inputs verified). Funding panel sha256 3bfa6577...,
  bars 4c0c76f6..., books 78866b34/6ec61b34/95d1c5fe/54401810.
- **Post-run diagnostics:** `scripts/check_a_wfcarry_post.py` -> `results/post_checks.json`, written after the run;
  they decide nothing.

## Numbers (`results/cells.csv`, universe `all`, 2x cost)
T-bill (DTB3, 2-day lag): 3.32% a year over the history rows, 4.02% over the sealed rows.

| Cell | History net %/yr | History excess %/yr | History NW t | Sealed net %/yr | Sealed excess %/yr | Sealed NW t | Sealed boot p | Sealed trimmed bp/day | Sealed L2PO bp/day | Sealed pass |
|---|---|---|---|---|---|---|---|---|---|---|
| L7 K10 | +10.13 | +6.81 | 2.19 | -538.2 | -542.2 | -1.04 | 0.755 | +1.42 | -153.4 | no |
| L7 K20 | +8.62 | +5.29 | 2.78 | -270.1 | -274.1 | -1.06 | 0.802 | +0.73 | -77.5 | no |
| L14 K10 | +15.25 | +11.93 | 3.91 | +16.09 | +12.07 | 1.03 | 0.136 | +0.73 | -0.67 | no |
| L14 K20 | +9.94 | +6.62 | 3.71 | +9.13 | +5.11 | 0.83 | 0.183 | +0.83 | -0.59 | no |
| **L30 K10 (lead)** | **+16.29** | **+12.97** | **5.05** | **-2.94** | **-6.96** | **-1.25** | **0.947** | **-1.38** | **-3.13** | **no** |
| L30 K20 | +12.19 | +8.87 | 4.77 | -2.16 | -6.19 | -1.48 | 0.962 | -0.38 | -2.39 | no |

- History rows: 2021-02-01..2026-08-31 (2,038 days); sealed rows 2026-09-01..11-30 (91 days). Per-cell alpha 0.05/6
  = 0.0083. On history, five of six cells pass the same four conditions (all but L7 K10, p 0.021).
- The L7 cells' sealed loss is one pair (next section). Without it they still fail: L7 K10 +10.6% excess, NW t 0.95,
  p 0.154, leave-two-pairs-out -1.98 bp/day; L7 K20 +2.3%, p 0.339 (`post_checks.json`).
- In every cell the sealed leave-two-pairs-out mean is negative: what the sealed window earned came from two assets.
- Lead cell's sealed window by month at 2x: September +3.7% a year, October -10.0%, November -2.3%.

### By year (2x net %/yr, `all`)
| Year | L7 K10 | L7 K20 | L14 K10 | L14 K20 | L30 K10 | L30 K20 |
|---|---|---|---|---|---|---|
| 2021 (from Feb) | 12.4 | 11.3 | 18.1 | 11.0 | 15.5 | 12.0 |
| 2022 | 0.5 | -0.4 | 2.6 | 1.2 | 2.6 | 1.5 |
| 2023 | 10.8 | 10.2 | 25.3 | 15.4 | 14.0 | 11.2 |
| 2024 | 18.5 | 17.2 | 15.6 | 15.1 | 39.4 | 25.6 |
| 2025 | 8.9 | 3.9 | 16.2 | 7.6 | 8.0 | 10.1 |
| 2026 to Aug | 9.7 | 10.1 | 13.3 | 9.3 | 19.2 | 12.9 |
| Sealed | -538.2 | -270.1 | 16.1 | 9.1 | -2.9 | -2.2 |

## Cost sensitivity (`all`, net %/yr)
| Cell | History 1x | 2x | 3x | Sealed 1x | 2x | 3x |
|---|---|---|---|---|---|---|
| L7 K10 | 16.09 | 10.13 | 4.18 | -524.9 | -538.2 | -551.5 |
| L7 K20 | 13.86 | 8.62 | 3.37 | -259.0 | -270.1 | -281.2 |
| L14 K10 | 18.79 | 15.25 | 11.72 | 24.42 | 16.09 | 7.76 |
| L14 K20 | 13.14 | 9.94 | 6.74 | 16.85 | 9.13 | 1.41 |
| L30 K10 | 18.22 | 16.29 | 14.36 | 2.36 | -2.94 | -8.24 |
| L30 K20 | 13.86 | 12.19 | 10.53 | 2.71 | -2.16 | -7.04 |

Median holds: 21 days (L7), 28-35 (L14), 56 (L30).

## Subsets (reported, not decided; 2x excess over the T-bill, %/yr)
| Cell | EEA history | EEA sealed | Never-tested history | Never-tested sealed (p) |
|---|---|---|---|---|
| L7 K10 | -0.48 | -3.32 | +6.27 | +10.05 (0.173) |
| L7 K20 | -1.98 | -2.91 | +1.68 | +3.76 (0.264) |
| L14 K10 | -0.28 | -1.09 | +7.88 | **+17.55 (0.068)** |
| L14 K20 | -1.10 | +0.13 | +4.07 | +7.32 (0.180) |
| L30 K10 | -0.95 | -11.04 | +10.24 | +3.96 (0.255) |
| L30 K20 | -1.34 | -8.34 | +5.07 | -6.99 (0.948) |

- **EEA-accessible pairs** (both legs on OKX EEA X-Perps, Kraken, Hyperliquid, Lighter, dYdX or Deribit; 1,665 pairs):
  net +1.3 to +3.0% a year at 2x on history, below the T-bill in every cell, history and sealed. Re-chosen weekly from
  every EEA pair at measured cost, this carry does not pay a French resident more than T-bills.
- **Never-tested pairs** (10,236 pairs with an OKX, Bitget, Deribit, Bitfinex or dYdX leg, or Binance against a venue
  other than Gate, MEXC and Hyperliquid): five of six cells pass the gate on history (not decided). On the sealed
  window five of six are positive, none passes; the best, L14 K10, has +17.6% excess, NW t 1.41, p 0.068 against the
  0.0083 bar, and leave-two-pairs-out -0.07 bp/day. Of all the subsets, this one comes closest to a fresh-sample signal.
  Most of its legs are current-survivor-only (OKX, Deribit, Bitget, dYdX).

## Where the history's money came from (lead cell L30 K10, `results/by_venue_pair.csv`)
- deribit / okx: 28 trades, 38% of the book's 2x net (22 bp per pair-day); binance / kucoin 10%; gate / mexc 8%;
  gate / hyperliquid 8%; deribit / hyperliquid 6%; kraken / okx 6%; binance / deribit 5%. Both legs of the largest
  contributor are survivor-only venues (Deribit's and OKX's delisted contracts have no bars), so the history
  overstates it.
- Top assets on history: NEAR (+4.57 units of one leg's notional), BCH, 1000PEPE, DOGE, NEIRO, LINK. On the sealed window
  the trades were small and mostly negative; HIP-3 tradfi assets (Samsung, US100, copper) appear among them.

## Placebo (lead cell, 100 within-date permutations of the asset scores, `results/placebo.csv`)
| Window | Real 2x net bp/day | Placebo mean | Placebo 95th pct | Share of placebos at or above real |
|---|---|---|---|---|
| History | +4.46 | -11.18 | -9.43 | 0.00 |
| Sealed | -0.81 | -10.02 | -5.96 | 0.00 |

Ranking by the trailing differential carries information in both windows: randomly chosen eligible pairs lose about
10 bp a day of stake to costs, blowouts and adverse funding. The ranking was not enough to clear the T-bill on the
sealed window.

## The reused-ticker loss (engine finding)
- Both L7 cells entered NUUSDT long Binance / short Gate on 2022-02-14 (NuCypher). Both contracts stopped trading
  days later. Gate then reused the ticker `NU_USDT` for a Nu Holdings stock perp (about $15) from 2026-10-19, and
  Binance relisted `NUUSDT` in 2026-11.
- lab.xfund_v2's dead exit reads a leg's last trading day in the whole file. That day is now in 2026, so the pair was
  never closed and was carried across 1,707 untraded days. When Gate's new contract printed $14.67 against an entry of
  $0.52, the short leg lost 27.5 units in one day before the blowout exit fired.
- The panel's identity guard passed both contracts because their 2021-22 overlap matched.
- Other stale holds (30 or more untraded days) are small: 1-4 trades per cell, -0.26 to -1.47 units in total.
- The verdict is NULL with or without this pair. A future engine version should close a pair after a fixed number of
  untraded days and check identity after every gap. That fix ships as a new module (lab/xfund.py and lab/xfund_v2.py
  are hashed inputs of frozen lanes). R601 and R602 inherit this rule as frozen; their FINDINGS report it.

## What this does not show
- **Power.** The PREREG's futility screen: at 1.2 bp a day of true excess, 91 days give about 9% power; 80% needs about
  910 days. A NULL here does not show that the carry stopped paying. It shows that the newest three months did not
  confirm it at this bar.
- **Seen data.** The history's venue pairs were read by R275-R541, so its pass rate is gate-0 evidence. The sealed
  window was partly read for R525's twelve pairs (R535: 2026-10-01..11-16, WEAK) and by the forward lanes.
- **Costs.** One evening's books (2026-12-21) stand in for 2021-2026, which is optimistic for early thin legs. Binance
  perp costs are proxies (OKX, Bitget, Gate); 603 legs thinner than $10k were excluded using today's books, and 622
  unlisted legs took venue 75th percentiles.
- **Survivorship.** OKX bars, and KuCoin, MEXC, Bitget, Deribit, dYdX, Kraken and Bitfinex contracts, are current
  listings only. Bybit is missing (HTTP 403).
- **Correlated observations.** Pairs share assets and venues. The bootstrap block (10 days) is shorter than the
  median hold (21-56 days).

## Next
- By the frozen rule, no forward lane is earned (FEAT-004 creates one only for a passing lane).
- R602 takes the lead cell L30 K10 as its input B1, as frozen.
- The open question is a time-power problem: the history pays (+13% excess at 2x, NW t 5.05 on the lead cell), and
  the sealed quarter is too short to confirm it. The cheapest decisive test is the never-tested L14 K10 book on
  forward days. That needs a new registered lane, since this result cannot promote a subset after the fact.
- The EEA answer is negative at the T-bill hurdle on both windows.
