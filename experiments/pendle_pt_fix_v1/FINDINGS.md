# FINDINGS: pendle_pt_fix_v1 (R551). OPEN: promised 2.76 bp a day, kept 0.84 on reading 2, which cannot be told from cash or the bar

**Not a test.** A seen-data correction of R549 (ARTIFACT, units), frozen at `9deb3449d` (PREREG sha256 3c38c6c8…)
and run once on 2026-12-09. Every number below comes from `results/summary.json`, `results/by_year.csv` and
`results/markets.csv`, or is recomputed from them with R549's own `position`, `y_bp` and `boot` (the totals reproduce
to the third decimal: −14.359 and 0.838). A Haiku critic reproduced every printed number and found the first draft of
this page kinder than the data in five places (`docs/reviews/room_20261209/critic_r551_findings.md`). This version
answers it.

## By expiry year
Reading 1 is the yield token's market price at exit, or 0 when there is none. Reading 2 replaces a missing exit price
by the underlying's market price × the SY's exchange-rate ratio, and by par when the underlying has no price either.

| Expiry year | Book positions | Capital-days | Y reading 1 (bp/day) | Y reading 2 (bp/day) | Promised (bp/day) | Year's share of reading 2's total | Largest issuer's share of reading 1's loss |
|---|---|---|---|---|---|---|---|
| 2024 | 20 | 2,111 | −4.03 | +5.91 | 6.00 | +0.76 | 0.51 (karak) |
| 2025 | 114 | 10,918 | −15.94 | −0.98 | 2.42 | −0.65 | 0.10 (ethena) |
| 2026 | 69 | 6,467 | −15.06 | +2.25 | 2.26 | +0.89 | 0.18 (3jane) |
| **All** | **203** | **19,497** | **−14.36** | **+0.84** | **2.76** | 1.00 | |

- No year carries reading 2 alone: 2024 and 2026 are positive, 2025 is negative, and 2025 is the largest year.
- 2025 holds the failure wave of November 2025 (Stream xUSD, Elixir sdeUSD, YieldFi, Yala), below.

## The yield, per day (1x, the decision cost)
| Book | Positions | Reading 2 (bp/day) | € a day on 2,000 € | Promised | Reading 1 |
|---|---|---|---|---|---|
| **All** (the frozen book) | 203 | **+0.84**; bootstrap by issuer 90% −1.88 to +2.71, 95% −2.55 to +2.93 | +0.17 | 2.76 | −14.36 |
| Entered on the filter (history read) | 143 | +2.03 | +0.41 | 3.19 | −9.40 |
| Entered by the flag bound (no history: the API answers 404 today) | 60 | −2.55 | −0.51 | 1.53 | −28.46 |
| Priced exits only | 174 | +0.59 | +0.12 | 2.75 | +0.59 |

- **Against the lines:** the bar is 1.52 bp a day. Cash is 1.13 bp (0.23 €) for the USD T-bill and 0.47 bp (0.09 €)
  for the Livret A (both from `docs/reviews/breadth_sweep_20261209.md:17-21`).
- **The whole book's 0.84 cannot be told from either.** Across the bootstrap's draws, 55% lie below cash and 67%
  below the bar.
- **The sign rests on the 60 flag-bound markets.** The 143 entered on the filter keep +2.03, above the bar, on seen
  data. The 60 entered by the bound keep −2.55: both sdeUSD positions are there, and the bound itself sets a low
  promise (8% implied, 90 days before expiry).
- **Dropping the flagged markets would be survivorship.** They are flagged because Pendle's API no longer lists
  their history, which can follow a failure (R549's PREREG). So +2.03 is an upper view, not the book.
- **Cost at 2x and 3x** (`y_book_by_cost`): reading 2 +0.32 and −0.20; reading 1 −14.80 and −15.24.
- **The window is entirely in sample** (2024-2026 expiries, seen data). There are no daily marks: each position is
  held to expiry, so there is no share of positive days or worst month.

## Headline numbers (`summary.json`)
| Quantity | Value |
|---|---|
| Verdict (frozen rule) | **OPEN** (`verdict_rule` OPEN; no gate fired) |
| Positions / issuers | 203 / 52 |
| Y_book reading 1 / reading 2 (1x) | −14.36 / +0.84 bp/day |
| Null q95 on reading 1 (PROMISING needs more) | 2.755 bp/day, equal to Y_promised (below) |
| Null q05 on reading 2 (CLOSED needs less) | −1.648 bp/day |
| Y_promised; shortfall on reading 2, net / gross | 2.755; 1.92 net (2.23 of losses less 0.31 of gains above par) |
| Shortfall on reading 1 | 17.11: 15.22 from the 29 exits valued at 0, 2.04 from the six priced failures |
| Top-trimmed (10 best out), both-trimmed, leave-two-issuers-out (reading 1) | −15.90, −11.00, −15.65 (issuers terminal, infinifi) |
| Without the flag-bound entries (60) / without the known failures, reading 1 | −9.40 / −13.20 |
| h_book, L_book (reading 1: share with E < 0.9, mean loss among them) | 0.172, 0.940 |
| Mean implied rate at entry; mean holding time | 13.1%; 0.263 years |
| Exit statuses in the book | ok 174, no price 29 |
| Asset price at entry missing (taken as 1.0) | 18 |
| Universe context, reading 1 / reading 2 (343 type-0 markets): h, L | 0.192, 0.965 / 0.020, 0.674 |

## The 29 exits without a price
- R549's frozen reading 1 values an exit with no DefiLlama price for the yield token at 0. 29 book exits have none.
- **Reading 2 on them is not observed redemption value.** It is the underlying's market price × the SY's
  exchange-rate ratio:
  - 0.973 to 1.001 of the entry asset price, 27 of them in 0.985-1.001 (mFARM 0.973, upUSDC 0.985);
  - on **11 of the 29 the underlying has no price either**, and R549's `exit_value` sets it to 1.0, so reading 2 is
    par by default. These are sUSDa, ysyBOLD, slpUSDC, sUSDaf, USDaf, wstUSDN, USD3 (2026-01-29), loAZND, sNUSD
    (2026-09-24), USDe (2026-09-24) and USDG. `positions_v2_at_par` (0) does not count them, since their value is
    not missing.
- **13 of the 29 are flagged markets** (the API answers 404 for their history), and 7 of those 13 are among the par
  defaults. They include Asymmetry's USDaf and sUSDaf (expiry 2025-11-13), inside the November 2025 wave.
- Reading 2 equals reading 1 on all 174 priced exits. Reading 1 is a valid lower bound (E ≥ 0 on the 29). Reading 2 is
  not an upper bound: it assumes par on 11 exits, and priced E reaches 1.21.
- **So reading 1's −14.4 is mostly price coverage** (15.2 of its 17.1 bp of shortfall). The six priced failures
  account for about 2.0.
- **The losses seen on a market price** are 6 positions on 4 issuers:

  | Asset | Issuer | Expiry | Entry | E = V / A₀ | Known failure in the frozen list |
  |---|---|---|---|---|---|
  | sdeUSD (×2) | Elixir | 2025-12-11 | flag bound | 0.002 | yes |
  | xUSD | Stream | 2025-12-18 | filter | 0.080 | yes |
  | YU | Yala | 2025-12-04 | filter | 0.298 | no |
  | yUSD | YieldFi | 2025-11-27 | filter | 0.867 | no |
  | vyUSD | YieldFi | 2025-11-27 | filter | 0.865 | no |

- **R549's stale-mark check** (the yield token's price 7 days after a hit): sdeUSD 0.0020 → 0.0043, YU 0.297 → 0.156,
  xUSD 0.101 → 0.054. No loss recovered within the week.

## What R551 changed, and what it did not
- **The unit** (the one intended change). The units chosen at the run equal the table written before the freeze,
  market for market:
  - no decimal gap 169 (k 0);
  - value and index agreeing 27 (k 12 on 25, k 9 on 2);
  - index only 7 (k 12 on 6, k 2 on 1).

  None was ambiguous or unread.
- **A second change, declared in the PREREG.** The entry block comes from DefiLlama, not Blockscout, which answered
  429 under load. On 90 entry times held by both caches the two blocks agree exactly (PREREG, "What was seen").
- **Every gate stayed silent:**
  - no book exit read a unit-sized E (`units_suspect_book` empty);
  - no dead token was counted (`n_dead_anchored_book` 0);
  - `markets.csv` equals R549's on history status, entry time, entry how and exit status (`n_diff_vs_r549_book` 0).
- **The small-gap sensitivity had nothing to flip.** Its one candidate, Flux fUSDC (gap 2), has no exit price.
- **The 7 index-only positions:** E at exit 1.0002 (mHYPER), 1.0003 (mAPOLLO), 0.9994 (alUSD) and 0.9981 (DUSD).
  The other DUSD, atvUSDC and fUSDC have no exit price.
- **All 28 rescaled priced exits read E between 0.865 and 1.0034.** The two YieldFi positions are losses, not units:
  both reads agreed on k 12 at entry, with |log10(W/A₀) − 12| ≤ 0.002.
- **New reads** (`results/new_reads.csv`, 243 requests, the archive answering everything else):
  - 139 `decimals()` calls;
  - 63 Pendle history requests answering 404 (R549's 63 `hist_status` 404; the cache keeps 200s only);
  - 11 DefiLlama blocks, 6 DefiLlama prices;
  - 8 each of `exchangeRate`, `pyIndexStored` and `previewRedeem`.

  They have no R549 counterpart to compare with. What can be compared, the market rows, is identical.

## What the verdict means
- **OPEN, by the frozen truth table.** Reading 1 is not above the null's q95, and reading 2 is not below its q05.
- **The plain reading.**
  - The agent's filter (Ethereum stablecoin PTs, TVL ≥ $2.5m standing in for liquidity, implied ≥ 8%, ≥ 30 days)
    promised 2.76 bp a day.
  - The book kept 0.84 on reading 2, 30% of the promise, with par assumed on 11 exits.
  - That point lies under the bar and under USD cash, but its 90% band (−1.88 to +2.71) contains both.
  - The markets with a history kept +2.03 and the flagged ones −2.55, so the answer turns on how the flagged markets
    are treated.
  - The data do not separate "the rates paid for their risk" from "the rates overpaid it".
- **R552 is not earned.** R549's PREREG: "PROMISING earns a forward paper lane on the recorder's markets and nothing
  else." The recorder keeps running on its own (`claude-pendle-recorder.yml`) as a survivorship-free record, with no
  lane attached.

## What could invalidate this reading
1. **Reading 2 assumes par on 11 exits** whose underlying has no price, 7 of them on flagged markets. A failing
   issuer's token is exactly the one that loses its price feed, so reading 2 can be high there.
2. **The flagged markets carry the sign.** The bound's entry (8% implied, 90 days before expiry) is an assumption, not
   a fill, and flagged membership is today's API answer (404), not a dated event.
3. **Not distinguishable from cash or the bar.** The bootstrap by issuer gives 90% −1.88 to +2.71 on reading 2.
   Failures came in one wave, so independent resampling understates the width.
4. **The null could not return PROMISING here.**
   - The fitted failure rate is small (q₀ 0.019 on reading 1, 0.027 on reading 2). So a null draw with no failure
     among 52 issuers has probability (1 − q₀)⁵² = 0.37 and 0.24.
   - 42% of reading 1's null draws sit exactly at the promise, and none exceeds it, so the q95 is the promise itself
     (2.755).
   - PROMISING then needed reading 1 to beat its own promise: an average E above 1, weighted by the book. That is not
     impossible (priced E reaches 1.21), but the null cannot place its q95 below the promise.
   - A future rung needs a null whose upper tail is not a point mass at the promise (L104).
5. **CLOSED had little power.** Reading 2's q05 is −1.65, 3.2 bp under the bar. R549's power table gives CLOSED about
   0.2 when the truth is 0, so OPEN is partly a power outcome.
6. **The entry is not a fill.** It is Pendle's daily historical implied rate, with a flat 50 bp cost at 1x
   (`run_pendle_pt.py`, `COST_1X`). TVL stands in for the filter's liquidity, and 18 positions have no asset price at
   entry (taken as 1.0).
7. **Census survivorship.** Markets that left Pendle's factories' lists before the census are absent. The flagged
   ones are the part of that loss the census could still see.
8. **Seen data.** R549's run printed its headline before this one. R551 changed the unit and the entry block's
   source, and the frozen gates show nothing else moved. It is still not a test: no probability was written and none
   is scored.
9. **One window.** The expiries run from 2024 to 2026, and one wave (November 2025) carries most of the loss. Older
   markets (2022-2023) and other chains could move the rate either way.

## What would decide it
- **A second exit price** for the 29 unpriced exits: an on-chain DEX quote of the yield token or the PT at each
  expiry. It replaces both the zeros of reading 1 and the par defaults of reading 2.
- **The issuer failure rate on hundreds of coins** (R550, rung d), and a selection by issuer hazard fitted there and
  replayed here (register row PT1).

## Files
- `results/summary.json`, `results/by_year.csv`, `results/markets.csv` (the unit columns are `units_*`, `w_entry`,
  `w_exit` and `exit_status_r549`), `results/new_reads.csv`.
- `results/raw.tar.gz`: every cached response, R549's included (`results/raw/` is ignored by git).
- The rule: `PREREG.md`, `scripts/run_pendle_pt_fix.py`, `tests/test_run_pendle_pt_fix.py`.
