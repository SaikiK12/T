# FINDINGS: a_cashbasis_v1 (R601). Walk-forward cash-and-carry (long spot, short perp) earned 16-23% a year over the T-bill in 2021-2026 history but lost to the T-bill on the sealed window 2026-09-01..11-30; the dated-basis book never beat the T-bill: book A NULL, book B NULL

**Verdict: book A NULL, book B NULL** by the frozen rule (`PREREG.md`, "Gates"). No cell of either book passes on the
sealed window at 2x cost. Book A's lead cell (L30 K10, chosen on history) made +1.9% a year at 2x there, 2.1% a year
below the T-bill. Book B's lead cell (L30 K5) lost 0.5% a year, 4.6% a year below the T-bill.

- **Registry row:** R601 (trials: 6; program trials after R600-R602: 9,785,988 from
  `lab.registry.program_trials('registry/rounds.csv')`). The row stays REGISTERED/PENDING as appended
  (`registry/rounds.csv` is append-only); the verdict is here and in `registry/methods.csv` M901, as R600 did.
- **Reproduce:** PREREG sha256 3961e5e1caa4cc1da96b37e4f98dbca28bc58d14526bb1d790893a971fa44a74, frozen in commit
  137d04216 with R600 and R602. `python scripts/run_a_cashbasis.py` (sha256 3c319267... in `results/report.json`;
  written after the freeze, committed with these results), run once on 2026-12-21 22:57 UTC (one start, 253 s, all
  22 hashed inputs verified). `results/report.json` records HEAD at run time (6960fe726) because the script was
  committed with its results.
- **Post-run diagnostics:** `scripts/check_a_cashbasis_post.py` -> `results/post_checks.json`, written after the run;
  they decide nothing.
- **Tests:** `tests/test_run_a_cashbasis.py` (12): no look-ahead in either book, positive-funding direction only in
  book A, spot leg never paid funding and fully paid, dated expiry exit at the first instant with tau <= 2 days, dead
  dated contract exits, tau window, orientation, cost rules equal to R600's at $10k, and the generic replay
  reproducing R600's `run_book` exactly.

## Book A: cash-and-carry (`results/cells.csv`, decided universe, 2x cost)
T-bill (DTB3, 2-day lag): 3.32% a year over the history rows, 4.02% over the sealed rows.

| Cell | History net %/yr | History excess %/yr | History NW t | Sealed net %/yr | Sealed excess %/yr | Sealed NW t | Sealed boot p | Sealed trimmed bp/day | Sealed L2AO bp/day | Sealed pass |
|---|---|---|---|---|---|---|---|---|---|---|
| L7 K10 | +16.33 | +13.00 | 4.18 | -13.92 | -17.94 | -1.44 | 0.942 | -1.17 | -6.46 | no |
| L7 K20 | +14.23 | +10.91 | 4.35 | -5.70 | -9.72 | -1.46 | 0.946 | -0.45 | -3.88 | no |
| **L30 K10 (lead)** | **+26.61** | **+23.28** | **6.81** | **+1.95** | **-2.08** | **-0.39** | **0.657** | **+0.35** | **-1.45** | **no** |
| L30 K20 | +19.46 | +16.13 | 5.82 | -3.96 | -7.99 | -2.01 | 0.986 | -1.37 | -2.56 | no |

- Per-cell alpha 0.05/6 = 0.0083. On history all four cells pass the same four conditions (p <= 0.0007).
- Sealed trades: 33, 48, 8 and 15. The lead cell held about 10 pairs every sealed day.
- Lead cell's sealed window by month at 2x: September +18.6% a year, October +0.1%, November -12.8%.
- Median hold: 28 days (L7), 112-126 days (L30).

### Cost sensitivity (decided universe, net %/yr)
| Cell | History 1x | 2x | 3x | Sealed 1x | 2x | 3x |
|---|---|---|---|---|---|---|
| L7 K10 | 18.95 | 16.33 | 13.70 | 2.70 | -13.92 | -30.53 |
| L7 K20 | 16.40 | 14.23 | 12.07 | 5.97 | -5.70 | -17.37 |
| L30 K10 | 27.25 | 26.61 | 25.96 | 6.29 | 1.95 | -2.40 |
| L30 K20 | 20.19 | 19.46 | 18.73 | 0.03 | -3.96 | -7.95 |

### By year (2x net %/yr, `post_checks.json`)
| Year | L7 K10 | L7 K20 | L30 K10 | L30 K20 |
|---|---|---|---|---|
| 2021 (from Feb) | 37.2 | 39.8 | 41.9 | 41.9 |
| 2022 | -1.7 | -0.8 | 0.1 | -0.6 |
| 2023 | 17.7 | 12.3 | 21.8 | 12.4 |
| 2024 | 37.4 | 29.1 | 68.9 | 46.3 |
| 2025 | 5.1 | 4.1 | 12.4 | 8.8 |
| 2026 to Aug | -2.2 | -2.7 | 10.3 | 4.9 |
| Sealed | -13.9 | -5.7 | 1.9 | -4.0 |

The history pays in the bull-market funding years (2021, 2024) and fades from 2025. The sealed quarter follows that
decline.

### Where the history's money came from (lead cell, `results/by_venue.csv`, `post_checks.json`)
- By spot leg: Binance spot 84 trades, +23.3 units of one leg's notional at 2x; OKX spot 5 trades, +5.9; Kraken spot
  9 trades, +0.8.
- By short perp: Deribit +11.8 units (26 trades, 31 bp per pair-day), Hyperliquid +8.3, Binance +3.6, KuCoin +2.9,
  Gate +1.5, Kraken +1.3. Deribit's delisted perps have no bars, so the history overstates its share.
- Top assets: NEAR +5.3, 1000PEPE +5.0 (OKX spot against Hyperliquid kPEPE, 637 days), SOL, LINK, AVAX, BCH. The
  leave-two-assets-out mean stays positive on history (+3.85 bp/day).
- Sealed window: 8 trades, all small; the rows that dropped out of leave-two-assets-out were 1000000MOG and XMR.

### EEA subset (Kraken spot against perps on OKX EEA X-Perps, Kraken, Hyperliquid, Lighter, dYdX, Deribit; reported)
| Cell | History net %/yr | History excess | Sealed net %/yr | Sealed excess |
|---|---|---|---|---|
| L7 K10 | -2.89 | -6.22 | -12.72 | -16.74 |
| L7 K20 | -1.30 | -4.62 | -8.78 | -12.80 |
| L30 K10 | +0.62 | -2.70 | +3.80 | -0.22 |
| L30 K20 | +0.22 | -3.10 | -1.32 | -5.34 |

Kraken's 40 bp spot taker fee and its 720-day spot history leave the EEA book below the T-bill in every cell on both
windows. Kraken spot history starts 2024-12-31, so the EEA rows cover 2025-2026 only (575-582 history days).

### Placebo (lead cell, 100 within-date permutations of the asset scores, `results/placebo.csv`)
| Window | Real 2x net bp/day | Placebo mean | Placebo 95th pct | Share at or above real |
|---|---|---|---|---|
| History | +7.29 | -1.52 | -0.22 | 0.00 |
| Sealed | +0.53 | -4.40 | -0.08 | 0.01 |

The ranking by trailing funding carries information in both windows, as in R600. On the sealed window it did not
clear the T-bill.

## Book B: dated basis against same-venue perp funding (decided universe: Binance USD-M and coin-margined, Deribit, Kraken)
| Cell | History net %/yr | History excess | History NW t | Sealed net %/yr | Sealed excess | Sealed boot p | Sealed trades | Sealed pass |
|---|---|---|---|---|---|---|---|---|
| L7 K5 | +1.99 | -1.33 | -1.01 | -0.63 | -4.65 | 1.000 | 4 | no |
| **L30 K5 (lead)** | **+2.52** | **-0.80** | **-0.51** | **-0.54** | **-4.57** | **0.998** | **3** | **no** |

- Cost sensitivity, net %/yr, history 1x/2x/3x: L7 3.08/1.99/0.90, L30 3.13/2.52/1.91; sealed L7 -0.07/-0.63/-1.19,
  L30 -0.18/-0.54/-0.91.
- The book is mostly empty: about 2 of 5 slots held on history and 0.6-0.8 on the sealed window. Gaps above the
  round trip are rare. Most history trades are Binance coin-margined quarterlies against the Binance perp (76 of 106
  lead-cell trades, +1.34 units at 2x); Deribit 26 trades (+0.06), Kraken 4 (-0.01). Binance USD-M quarterlies never
  entered.
- Lead-cell exits on history: 81 on the gap, 22 at expiry. By year the book earned 13.8% a year in 2021 (L30) and
  between -0.9% and +2.1% a year after.
- EEA subset (Deribit and Kraken): history +0.1 to +0.3% a year, sealed -0.5 to -0.6%; the sealed trades of the
  decided book were all on Kraken and Deribit, so the two universes coincide there.
- OKX dated (live contracts only, diagnostic): one trade, +0.5% a year on the sealed window.
- Placebo (gap signs flipped at random, 100 replicas): history real +0.69 bp/day against a placebo mean of -0.84
  (none at or above); sealed real -0.15 against -0.36 (17% at or above). The direction carries information on
  history, not enough to beat cash.

## Book A against book B
Book A is the stronger structure: on history its lead cell made 26.6% a year at 2x against 2.5% for book B, and its
ranking beat the placebo on both windows. Neither book beat the T-bill on the sealed quarter. Book B is a near-cash
book: it holds little and earns basis gaps of a few per cent a year that the round trip mostly consumes.

## Deviations and engine notes
- `contracts.csv` of binance_cm keys BNBUSD_ contracts as `X:BN` (its fetcher read base BN with quote BUSD). The
  run matches them to the BNBUSDT perp, the same asset, as the PREREG's "same venue's perp of the same asset" asks
  (`dated_asset`). BNB contributed +0.29 units to book B's history.
- "Exit at the close of the last day with tau <= 2" is run as the first daily instant with tau <= 2 days: a contract
  expiring at 08:00 UTC on day E is closed at 00:00 UTC on day E - 1 (tau 1.33 days).
- The reused-ticker flaw of lab.xfund_v2's dead exit (R600 FINDINGS) is inherited as frozen. Its effect here is
  small: one stale hold of 30 or more untraded days (CAKE, Binance spot against dYdX, 2025-03..06, -0.25 units in
  the L30 cells' history), none on the sealed window.
- Book A's spot legs are R600 legs with zero funding and full funding coverage, so R600's `run_book` replays book A
  unchanged. Book B uses `replay`, R600's `run_book` with hooks for the gap exit and the expiry exit; the tests check
  that `replay` with R600's hooks gives R600's output exactly.

## What this does not show
- **Power.** As R600: 91 sealed days give little power at 1-2 bp a day of true excess; the NULL says the newest
  quarter did not confirm the carry at this bar, not that it stopped.
- **Seen data.** Binance spot-perp carry was read in sample by R190, R191 and R220; dated BTC/ETH carry by R335, R536
  and dated_carry_v1/v2. The history results are gate-0 evidence.
- **Costs.** One evening's books (2026-12-21) stand in for 2021-2026; 13% of spot-perp pairs were untradeable at
  $10k on today's books; 230 spot legs without a book row took their venue's 75th percentile. Dated books were not
  recorded; their cost is a perp proxy.
- **Survivorship.** OKX spot and Kraken spot are current listings; Deribit, KuCoin, Bitget, dYdX and Kraken perps
  are current listings. Bybit is missing.
- **Inverse contracts** (Binance coin-margined, Deribit, Kraken FI_) are marked as linear in USD.

## Next
- By the frozen rule no forward lane is earned for either book.
- R602 takes book A's lead cell L30 K10 (B2) and book B's lead cell L30 K5 (B3) as frozen inputs.
- The EEA answer is negative for spot-perp carry at Kraken's spot fee, on both windows.
