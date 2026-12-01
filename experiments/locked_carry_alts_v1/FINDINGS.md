# FINDINGS: locked_carry_alts_v1 (R536). Altcoin quarterlies offered locked returns over the T-bill like BTC's, but mostly in 2021 and 2024; in 2026 the offer has nearly closed

**Verdict: DATA_PASS** by the frozen rule (`PREREG.md`, "Decision"). BNB, XRP and SOL, the three coins that still list
quarterlies, are each USEFUL at the 3% hurdle. Gate 0, on seen COIN-M hours (R301); a measurement, as R335 was.
- **The run.** One run on 2026-12-01 at 13:09:40 UTC; PREREG `0a0bb704`, all 170 inputs matched.
- **The stop.** It stopped on ADA, a history coin, after BNB, XRP and SOL were complete. The cause was an empty 2026
  calendar year in R335's summary code (`DEVIATIONS.md` item 1).
- **The post run.** A post run with that one fix (`scripts/run_locked_carry_alts_post.py`) reproduced the three
  decided coins line for line and added the five history coins (`DEVIATIONS.md` item 2).
- **Baseline.** Before the freeze, R335's six BTC/ETH rules reproduced exactly from the same spot source and the
  refetched T-bill (`PREREG.md`, "What the author has seen").

## Numbers at the 3% hurdle (`results/summary.json`; excess over the 3-month T-bill, %/yr, at 1x / 2x / 3x costs)
| Coin | Own window from | Years | Locks | Share of hours locked | Excess 1x / 2x / 3x | Years ahead at 2x | Locks below the T-bill paid, 2x | Entry-bar trades, median | Entries under 50 trades | Check |
|---|---|---|---|---|---|---|---|---|---|---|
| **BNB** | 2021-01-01 | 6 | 10 | 49% | **+5.78 / +5.32 / +4.86** | 6 of 6 | 0 | 819 | 1 of 10 | USEFUL |
| **XRP** | 2021-01-01 | 6 | 16 | 70% | **+4.48 / +3.78 / +3.08** | 6 of 6 | 0 | 198 | 5 of 16 | USEFUL |
| **SOL** | 2024-08-14 | 3 | 4 | 47% | **+2.49 / +2.00 / +1.51** | 3 of 3 | 0 | 46 | 2 of 4 | USEFUL |
| ADA (history) | 2021-01-01 | 6 | 10 | 57% | +3.85 / +3.40 / +2.95 | 5 of 6 | 1 | 421 | 0 of 10 | USEFUL |
| LINK (history) | 2021-01-01 | 6 | 14 | 75% | +5.82 / +5.17 / +4.53 | 5 of 6 | 0 | 177 | 3 of 14 | USEFUL |
| LTC (history) | 2021-01-01 | 6 | 12 | 65% | +5.63 / +5.08 / +4.53 | 5 of 6 | 0 | 799 | 1 of 12 | USEFUL |
| DOT (history) | 2021-01-01 | 6 | 10 | 55% | +5.27 / +4.81 / +4.36 | 5 of 6 | 0 | 742 | 2 of 10 | USEFUL |
| BCH (history) | 2021-01-01 | 6 | 12 | 55% | +5.01 / +4.46 / +3.92 | 5 of 6 | 0 | 207 | 2 of 12 | USEFUL |
| *BTC (R335, reference)* | 2021-01-01 | 6 | 11 | 68% | +6.08 / +5.58 / +5.08 | 5 of 6 | 0 | — | — | USEFUL |

- **T-bill over the window:** 3.39%/yr (4.16% over SOL's window). The history coins earn 0 in 2026, because they
  had no contract.
- **The 0% and 6% hurdles** are in `summary.json`. Every coin's excess at 2x is positive at all three hurdles.

### Excess over the T-bill by year, 2x costs (%; 2026 to September)
| Coin | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| BNB | +17.46 | +1.89 | +0.11 | +2.19 | +6.37 | +2.94 |
| XRP | +2.42 | +2.41 | +0.72 | +11.55 | +4.12 | +0.96 |
| SOL | — | — | — | +2.21 (from 08-14) | +1.93 | +0.07 |

### How often the offer beat the T-bill by 3%/yr at 1x (share of hours, `results/calendar.csv`)
| Coin | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| BNB | 66% | 0% | 0% | 19% | 1.5% | 0.7% |
| XRP | 77% | 25% | 10% | 86% | 18% | 0.1% |
| SOL | — | — | — | 46% | 3.8% | under 0.1% |

## What it says (my reading; only the verdict line above is decided)
- **The altcoin quarterlies paid the same kind of locked premium as BTC's,** at a similar size.
  - Over the window, the excess at 2x was +3.4% to +5.3% a year on the coins with six years. BTC's was +5.6%.
  - No lock on the three decided coins earned less than the T-bill it gave up.
- **The offer is episodic, and it has nearly closed in 2026.**
  - It was rich in 2021 and 2024, the years of strong leverage demand, and thin in 2022-2023.
  - In 2026 to September it beat the T-bill by 3% in under 1% of hours on all three coins. BTC had no lock at all in
    2026 (`registry/rounds.csv:151`).
  - BNB's 2026 excess (+2.94%) comes mostly from a lock entered in September 2025, at +12.7%/yr over the T-bill.
- **This is a product to watch, not one to hold now.**
  - What it adds is breadth: when leverage demand returns, five coins offer locks instead of two.
  - The premium is the same leverage-demand premium that pays the funding carry, so I assume it would not diversify
    the carry books. That is assumed, not measured.
- **SOL's case is the weakest.**
  - It rests on four locks in two years, half of them entered on bars under 50 trades.
  - Its 2026 lock was entered on a 14-trade bar, in an hour when the offer was almost never there (under 0.1% of 2026
    hours). That looks like a stale futures print, not an executable offer (pre-mortem 1).

## What follows
- **Frozen in the PREREG.** BNB, XRP and SOL join R335's proposed live offer board: an hourly alert when a lock beats
  the T-bill by 3%/yr at 1x. It authorizes no order. A forward paper design needs its own PREREG.
- **My reading beside it, deciding nothing.**
  - The offer board is the useful object. It costs public quotes only and catches the rich episodes when they come.
    It is still "proposed, not started" (`experiments/locked_carry_v1/FINDINGS.md:130`).
  - R406 runs BTC/ETH forward on Deribit, and its reads are due when its locks settle.
  - Building the board is the next step for this product. It needs no order and no money.

## Forecast (`registry/forecasts.csv`)
- F059, P(DATA_PASS) 0.55: resolved 1.

## What could invalidate it
1. **Stale closes on thin bars.** The hourly close of a thin quarterly can be minutes older than spot's.
   - 5 of XRP's 16 locks and 2 of SOL's 4 entered on bars under 50 trades.
   - The 10-trade floor is R335's. A stricter floor was not tested; that would be a new lane.
2. **Costs.** The 2x row assumes 50 bp for the round trip. Slippage on thin quarterlies was not measured. At 3x every
   coin is still positive, and SOL is at +1.5%.
3. **Seen data, gate 0.** R301 read these hours as a signal. This is a measurement of offers that existed, not a test
   against noise, and it does not say the offers will come back.
4. **Not measured:**
   - the settlement index against the spot sale after expiry;
   - USDT against the dollar;
   - Binance's solvency and withdrawal risk;
   - whether a French account can trade COIN-M quarterlies.
5. **The run's stop.** The decided rows come from the frozen run as printed; the post run equals them (`DEVIATIONS.md`).

## Trials
- 24 (8 coins × 3 hurdles). Program trials 9,785,821 after.
