# FINDINGS: pendle_pt_fix_v1 (R551). OPEN: the book was promised 2.76 bp a day and kept 0.84 on its generous reading

**Not a test.** A seen-data correction of R549 (ARTIFACT, units), frozen at `9deb3449d` (PREREG sha256 3c38c6c8…)
and run once on 2026-12-09. Every number below comes from `results/summary.json`, `results/by_year.csv` and
`results/markets.csv`, or is recomputed from them with R549's own `position` (the totals reproduce to the third
decimal: −14.359 and 0.838).

## By expiry year (reading 1 is the market price at exit, or 0 when there is none; reading 2 replaces a missing price by the issuer's own accounting value)
| Expiry year | Book positions | Capital-days | Y reading 1 (bp/day) | Y reading 2 (bp/day) | Promised (bp/day) | Year's share of reading 2's total | Largest issuer's share of reading 1's loss |
|---|---|---|---|---|---|---|---|
| 2024 | 20 | 2,111 | −4.03 | +5.91 | 6.00 | +0.76 | 0.51 (karak) |
| 2025 | 114 | 10,918 | −15.94 | −0.98 | 2.42 | −0.65 | 0.10 (ethena) |
| 2026 | 69 | 6,467 | −15.06 | +2.25 | 2.26 | +0.89 | 0.18 (3jane) |
| **All** | **203** | **19,496** | **−14.36** | **+0.84** | **2.76** | 1.00 | |

- No year carries reading 2 alone: 2024 and 2026 are positive, 2025 is negative, and 2025 is the largest year.
- 2025 holds the failure wave of November 2025 (Stream xUSD, Elixir sdeUSD, YieldFi, Yala), below.

## The yield, per day (1x, the decision cost)
| Reading | bp/day | € a day on 2,000 € | Against the bar 1.52 bp | Against cash |
|---|---|---|---|---|
| 2, the generous one | **+0.84** | **+0.17** | below | below the USD T-bill (1.13 bp, 0.23 €); above the Livret A (0.47 bp, 0.09 €) |
| 1, the strict one | −14.36 | −2.87 | below | below both |

- Cost at 2x and 3x (`y_book_by_cost`): reading 2 +0.32 and −0.20; reading 1 −14.80 and −15.24.
- The window is entirely in sample (2024-2026 expiries, seen data). There are no daily marks: each position is held
  to expiry, so there is no share of positive days or worst month. Of the 203 positions, 6 lost more than 10% on a
  market price (below).

## Headline numbers (`summary.json`)
| Quantity | Value |
|---|---|
| Verdict (frozen rule) | **OPEN** (`verdict_rule` OPEN; no gate fired) |
| Positions / issuers | 203 / 52 |
| Y_book reading 1 / reading 2 (1x) | −14.36 / +0.84 bp/day |
| Null q95 on reading 1 (PROMISING needs more) | 2.755 bp/day, which equals Y_promised (below) |
| Null q05 on reading 2 (CLOSED needs less) | −1.648 bp/day |
| Y_promised / Y_loss reading 1 / Y_loss reading 2 | 2.755 / 17.11 / 1.92 bp/day |
| Top-trimmed (10 best out), both-trimmed, leave-two-issuers-out (reading 1) | −15.90, −11.00, −15.65 (issuers terminal, infinifi) |
| Without the flag-bound entries (60) / without the known failures, reading 1 | −9.40 / −13.20 |
| h_book, L_book (reading 1: share with E < 0.9, mean loss among them) | 0.172, 0.940 |
| Mean implied rate at entry; mean holding time | 13.1%; 0.263 years |
| Exit statuses in the book | ok 174, no price 29 |
| Asset price at entry missing (taken as 1.0) | 18 |
| Positions whose two readings differ | 29 (the 29 without a price) |
| Universe context, reading 1 / reading 2 (343 type-0 markets): h, L | 0.192, 0.965 / 0.020, 0.674 |

## Why the two readings are so far apart: 29 exits without a price
- R549's frozen reading 1 values an exit with no DefiLlama price for the yield token at 0. In the book, 29 exits
  have none. On all 29 the issuer's own accounting value at exit (reading 2) is 0.97-1.00 of the entry asset price:
  - 27 lie between 0.985 and 1.001;
  - mFARM (Midas) is at 0.973 and upUSDC (Upshift) at 0.985.
- They include xUSD's September 2025 expiry (Stream), which matured before Stream's collapse, so 1.00 there is
  plausible.
- So reading 1's −14.4 bp a day measures **price coverage, not failures**. It is a lower bound. Reading 2 equals
  reading 1 wherever a price exists, and uses the accounting value only on those 29.
- **The losses seen on a market price** are 6 positions on 4 issuers:

  | Asset | Issuer | Expiry | E = V / A₀ | Known failure in the frozen list |
  |---|---|---|---|---|
  | sdeUSD (×2) | Elixir | 2025-12-11 | 0.002 | yes |
  | xUSD | Stream | 2025-12-18 | 0.080 | yes |
  | YU | Yala | 2025-12-04 | 0.298 | no |
  | yUSD | YieldFi | 2025-11-27 | 0.867 | no |
  | vyUSD | YieldFi | 2025-11-27 | 0.865 | no |

- R549's stale-mark check (the yield token's price 7 days after a hit) moved sdeUSD from 0.0020 to 0.0043 and
  YU from 0.297 to 0.156. The losses did not recover within the week.

## The unit, which is what R551 changed
- **The units chosen at the run equal the table written before the freeze, market for market:**
  - no decimal gap 169 (k 0);
  - value and index agreeing 27 (k 12 on 25, k 9 on 2);
  - index only 7 (k 12 on 6, k 2 on 1).

  None was ambiguous or unread.
- **Every gate stayed silent:**
  - no book exit read a unit-sized E (`units_suspect_book` empty);
  - no dead token was counted (`n_dead_anchored_book` 0);
  - no row differed from R549's `markets.csv` (`n_diff_vs_r549_book` 0).
- **The small-gap sensitivity had nothing to flip.** Its one candidate, Flux fUSDC (gap 2), has no exit price, so its
  exit never went through W.
- **The 7 index-only positions** (E at exit, reading 1):

  | Position | E at exit |
  |---|---|
  | Midas mHYPER | 1.0002 |
  | Midas mAPOLLO | 1.0003 |
  | Almanak alUSD | 0.9994 |
  | Makina DUSD (one of two) | 0.9981 |
  | Makina DUSD (the other), Aarna atvUSDC, Flux fUSDC | no price |

- **All 28 rescaled exits read E between 0.865 and 1.0034.** The two YieldFi positions are losses, not units: both
  reads agreed on k 12 at entry, with |log10(W/A₀) − 12| ≤ 0.002.
- **New reads** (`results/new_reads.csv`, 243 requests, the archive answering everything else):
  - 139 `decimals()` calls (the PT and SY decimals of markets outside the pre-freeze cache);
  - 63 Pendle history requests that answered 404, as in R549 (its 63 `hist_status` 404; the cache keeps 200s only);
  - 11 DefiLlama blocks, 6 DefiLlama prices;
  - 8 each of `exchangeRate`, `pyIndexStored` and `previewRedeem`.

  All answered as before: the diff is empty.

## What the verdict means
- **OPEN, by the frozen truth table.** Reading 1 is not above the null's q95, and reading 2 is not below its q05.
- **The economic answer is plainer than the verdict.**
  - The agent's filter (Ethereum stablecoin PTs, liquidity proxy ≥ $2.5m, implied ≥ 8%, ≥ 30 days) promised
    2.76 bp a day.
  - On the generous reading it kept 0.84: failures took 1.92, about 70% of the promise.
  - That is below the bar and below USD cash, and it is negative at 3x cost.
  - On this seen window, the high implied rates paid for the failure risk they carried, and a little less.
- **R552 is not earned.** R549's PREREG: "PROMISING earns a forward paper lane on the recorder's markets and nothing
  else." The recorder keeps running on its own (`claude-pendle-recorder.yml`). Its snapshots stay a survivorship-free
  record for a future round, with no lane attached.

## What could invalidate this reading
1. **Reading 2 is generous in the wrong place.** A failing issuer's accounting value can lag its market. Here the
   29 unpriced exits read 0.97-1.00 by accounting, and none is a known failure at its own expiry. A second price
   source (an on-chain DEX quote or CoinGecko at each expiry) would settle them. That is the route that could move
   reading 1 by up to about 15 bp a day, and reading 2 down.
2. **The null could not have said PROMISING.**
   - The fitted issuer failure rate is small (q₀ 0.019 on reading 1, 0.027 on reading 2). So a null draw with no
     failure among 52 issuers has probability (1 − q₀)⁵² = 0.37 and 0.24.
   - The q95 is therefore the promise itself (2.755). Reading 1 could pass only with E above 1 on average.
   - This is a property of R549's frozen null, not of this data. It did not decide here: both readings are far below
     the promise.
   - A future rung needs a null whose upper tail is not a point mass at the promise.
3. **Selection.** 60 positions enter by the flag bound at an assumed 8%, and 18 have no asset price at entry (taken
   as 1.0). TVL stands in for the filter's liquidity. Without the flag-bound entries, reading 1 is −9.40.
4. **Seen data.** R549's run printed its headline before this one. R551 changed only the unit, and the frozen gates
   show nothing else moved. It is still not a test: no probability was written and none is scored.
5. **One window.** The expiries run from 2024 to 2026, and one wave (November 2025) carries most of the loss. A
   longer history (2022-2023 markets, other chains) could move the rate either way.

## Files
- `results/summary.json`, `results/by_year.csv`, `results/markets.csv` (the unit columns are `units_*`, `w_entry`,
  `w_exit` and `exit_status_r549`), `results/new_reads.csv`.
- `results/raw.tar.gz`: every cached response, R549's included (`results/raw/` is ignored by git).
- The rule: `PREREG.md`, `scripts/run_pendle_pt_fix.py`, `tests/test_run_pendle_pt_fix.py`.
