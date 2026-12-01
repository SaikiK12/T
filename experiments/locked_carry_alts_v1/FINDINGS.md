# FINDINGS: locked_carry_alts_v1 (R536). Altcoin quarterlies offered locked returns over the T-bill, mostly in one rich year per coin; in 2026 the offer was rare

**Verdict: DATA_PASS** by the frozen rule (`PREREG.md`, "Decision"). BNB, XRP and SOL, the three coins that still list
quarterlies, are each USEFUL at the 3% hurdle. Gate 0, on seen COIN-M hours (R301); a measurement, as R335 was.
- **The run.** One frozen run on 2026-12-01 at 13:09:40 UTC; PREREG `0a0bb704`, all 170 inputs matched.
- **The stop.** It stopped on ADA, a history coin, after BNB, XRP and SOL were complete. The cause was an empty 2026
  calendar year in R335's summary code (`DEVIATIONS.md` item 1).
- **The post run.** A post run with that one fix (`scripts/run_locked_carry_alts_post.py`) reproduced the three
  decided coins line for line and added the five history coins (`DEVIATIONS.md` item 2). The fix is a process-wide
  patch of `np.percentile`, so it can touch only the calendar summary; the decided rows are identical.
- **Baseline.** Before the freeze, R335's six BTC/ETH rules reproduced exactly from the same spot source and the
  refetched T-bill (`PREREG.md`, "What the author has seen"). That reproduction left no output file in this lane.
- **How lenient the rule is.** DATA_PASS needs any one of three coins at +1%/yr over half its years, with no test
  statistic. F059 put it at 0.55, so the pass was expected. No t-statistic exists, so the Harvey floor of CLAUDE.md
  cannot be computed here.

## Numbers at the 3% hurdle (`results/summary.json`; excess over the 3-month T-bill, %/yr, at 1x / 2x / 3x costs)
| Coin | Own window from | Years | Locks | Share of hours locked | Excess 1x / 2x / 3x | Years ahead at 2x | Locks below the T-bill paid, 1x / 2x / 3x | Entry-bar trades, median | Entries under 50 trades | Check |
|---|---|---|---|---|---|---|---|---|---|---|
| **BNB** | 2021-01-01 | 6 | 10 | 49% | **+5.78 / +5.32 / +4.86** | 6 of 6 | 0 / 0 / 4 | 819 | 1 of 10 | USEFUL |
| **XRP** | 2021-01-01 | 6 | 16 | 70% | **+4.48 / +3.78 / +3.08** | 6 of 6 | 0 / 0 / 3 | 198 | 5 of 16 | USEFUL |
| **SOL** | 2024-08-14 | 3 | 4 | 47% | **+2.49 / +2.00 / +1.51** | 3 of 3 | 0 / 0 / 2 | 46 | 2 of 4 | USEFUL |
| ADA (history) | 2021-01-01 | 6 | 10 | 57% | +3.85 / +3.40 / +2.95 | 5 of 6 | 0 / 1 / 2 | 421 | 0 of 10 | USEFUL |
| LINK (history) | 2021-01-01 | 6 | 14 | 75% | +5.82 / +5.17 / +4.53 | 5 of 6 | 0 / 0 / 1 | 177 | 3 of 14 | USEFUL |
| LTC (history) | 2021-01-01 | 6 | 12 | 65% | +5.63 / +5.08 / +4.53 | 5 of 6 | 0 / 0 / 1 | 799 | 1 of 12 | USEFUL |
| DOT (history) | 2021-01-01 | 6 | 10 | 55% | +5.27 / +4.81 / +4.36 | 5 of 6 | 0 / 0 / 0 | 742 | 2 of 10 | USEFUL |
| BCH (history) | 2021-01-01 | 6 | 12 | 55% | +5.01 / +4.46 / +3.92 | 5 of 6 | 0 / 0 / 1 | 207 | 2 of 12 | USEFUL |
| *BTC (R335, reference)* | 2021-01-01 | 6 | 11 | 68% | +6.08 / +5.58 / +5.08 | 5 of 6 | — / 0 / — | — | — | USEFUL |

- **Costs.** At 1x the round trip is 25 bp: spot taker 10 bp in and 10 bp out, futures taker 5 bp in. The futures leg
  is assumed to settle at expiry for free (`PREREG.md:45-46`). 2x is 50 bp and 3x is 75 bp.
- **T-bill over the window:** 3.39%/yr (4.16% over SOL's window). The history coins earn 0 in 2026 because they had
  no contract.
- **The 0% and 6% hurdles.** They are in `summary.json`. Every coin's total excess at 2x is positive at all three
  hurdles. This is a total only: at h = 0, XRP has 8 of 17 locks below the T-bill at 2x, is ahead in only 4 of 6
  years, and is negative in 2023 (−0.72) and 2026 (−0.05).

### Excess over the T-bill in each calendar year, 2x costs (% of capital over that year, not annualized; 2026 is January to September)
| Coin | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Share of the total from the best year |
|---|---|---|---|---|---|---|---|
| BNB | +17.46 | +1.89 | +0.11 | +2.19 | +6.37 | +2.94 | 56% (2021) |
| XRP | +2.42 | +2.41 | +0.72 | +11.55 | +4.12 | +0.96 | 52% (2024) |
| SOL | — | — | — | +2.21 (from 08-14) | +1.93 | +0.07 | 52% (2024) |

- **Without its best year,** the other years' sum over their length is about +2.8%/yr for BNB (13.50 over 4.75
  years) and about +2.2%/yr for XRP (10.63 over 4.75 years). That is half the full-window figure, still above the
  1%/yr bar. This is my arithmetic on the rows above, not an engine run.
- **Pre-mortem 2 promised a guard against one year carrying a coin.** The half-of-years count does not measure size.
  The concentration column is that missing measure.
- **At 3x,** 2023 is negative for BNB (−0.15) and XRP (−0.34), and 2026 is negative for SOL (−0.18). SOL's "3 of 3
  years ahead" at 2x counts 2026 at +0.07.

### How often the offer beat the T-bill by 3%/yr at 1x (share of all eligible hours, `results/calendar.csv`)
| Coin | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| BNB | 66% | 0% | 0% | 19% | 1.5% | 0.7% |
| XRP | 77% | 25% | 10% | 86% | 18% | 0.1% |
| SOL | — | — | — | 46% | 3.8% | under 0.1% |

This is an unconditional share of hours. It is not the chance that an offer exists at a given entry hour.

## What it says (my reading; only the verdict line above is decided)
- **The altcoin quarterlies paid a locked premium over the T-bill, as BTC's did.**
  - On the coins with six years, the excess at 2x was +3.4% to +5.3% a year. BTC's was +5.6%. SOL's, over its
    shorter window, was +2.0%, under half of BTC's.
  - At 1x and 2x, no lock on the three decided coins earned less than the T-bill it gave up. At 3x, 4 of BNB's,
    3 of XRP's and 2 of SOL's did.
- **The offer comes in episodes, and each coin had one rich year.**
  - BNB was rich in 2021 (66% of hours over 3%) and moderate in 2024 (19%). It was close to zero in 2022-2023.
  - XRP was rich in 2021 and 2024 (77%, 86%), with some offer in every year to 2025 (10-25%).
  - My reading is that these are the years of strong leverage demand. That is assumed: no file here measures leverage
    demand.
- **In 2026 to September the offer was rare, not gone.**
  - It beat the T-bill by 3% in under 1% of hours on all three coins.
  - 2026 still had locks on two bars with 100 or more trades:
    - XRP on 02-05 (106 trades, +6.15%/yr at entry, at 1x);
    - BNB on 08-22 (668 trades, +3.02%).
  - It also had two locks on thin bars:
    - XRP on 08-20 (16 trades);
    - SOL on 06-09 (14 trades).
  - BTC had no lock at all in 2026 (`registry/rounds.csv:151`).
  - BNB's 2026 excess (+2.94%) includes a lock entered on 2025-09-26 at +12.69%/yr over the T-bill at 1x (the entry
    rate, not its realized return). About 86 of its 182 days fall in 2026.
- **This is a product to watch, not one to hold now.**
  - What it adds is breadth: in a rich year, five coins offer locks instead of two.
  - I assume the premium is the same leverage-demand premium that pays the funding carry, so it would not diversify
    the carry books. That is assumed, not measured.
- **SOL's case is the weakest.**
  - It rests on four locks in about two years. Two entered on bars under 50 trades.
  - Its largest contributor entered on 2024-12-27 on a 37-trade bar. Without that lock, a rough recount puts SOL
    near the 1%/yr bar:
    - mine: about 1.1, that is 2.00 − (4.535 − 0.50 − 2.19)/2.13 (gross, 2x cost, the T-bill over 182 days, over
      2.13 years);
    - the critic's: about 0.95.

    This is not a rerun, because the engine might have entered another lock in its place. The lane verdict does not
    need SOL: BNB and XRP stay above 3%/yr on the same recount without their thin-bar locks.

### A check added after the run (post hoc, reported, decides nothing)
- **The question.** Did the thin-bar offers last? I looked at the 8 locks on BNB, XRP and SOL entered on bars under
  50 trades, and read the gross F/S − 1 at the entry bar and over the next three hours. The source is
  `data/coinm_1h` (the lane's own input files). The critic could not open that folder, so these numbers are mine and
  unverified by a second reader.
- **The window is short.** Three hours after entry says little about whether the offer was executable at the entry
  bar.
- **4 persisted** at a similar size:
  - BNB 2024-12-27: 5.64% → 5.46%;
  - XRP 2025-03-28: 4.10% → 3.39%;
  - XRP 2025-09-26: 2.02% → 1.87%;
  - SOL 2024-12-27: 4.54% → 6.48%. The entry bar had 37 trades; the 6.48% is from the next hour's bar, which had
    177 trades.
- **4 did not:**
  - XRP 2023-08-16: 1.32% → 0.45%;
  - XRP 2023-06-08: 0.84% → 0.52%;
  - XRP 2026-08-20: 2.92% → 1.44% → 0.13%;
  - SOL 2026-06-09: 0.74% → −0.23% two hours later.
- **The reading, leaning.** The two thin 2026 locks look more like stale prints than offers, but no file here measures
  how old a close is. Dropping them leaves the 2026 reading above unchanged: XRP's February lock and BNB's August lock
  are on thick bars. The SOL 2026 lock adds about 0.07 points to SOL's 2x excess, so the stale-print question barely
  moves the numbers.

## What follows
- **Frozen in the PREREG.** BNB, XRP and SOL join R335's proposed live offer board: an hourly alert when a lock beats
  the T-bill by 3%/yr at 1x. It authorizes no order. A forward paper design needs its own PREREG.
- **My reading beside it, deciding nothing.**
  - The offer board is the useful object. It costs public quotes only and catches the rich episodes when they come.
    It is still "proposed, not started" (`experiments/locked_carry_v1/FINDINGS.md:130`).
  - R406 runs BTC/ETH forward on Deribit, and its reads are due when its locks settle.
  - Building the board is the next step for this product. It needs no order and no money.

## Forecast (`registry/forecasts.csv`)
- F059, P(DATA_PASS) 0.55: resolved 1. The forecast row carries a date, not a time.

## What could invalidate it
1. **Stale closes on thin bars.** The hourly close of a thin quarterly can be minutes older than spot's.
   - 5 of XRP's 16 locks and 2 of SOL's 4 entered on bars under 50 trades.
   - The 10-trade floor is R335's. A stricter floor was not tested; that would be a new lane.
2. **One rich year per coin.** Half or more of each decided coin's excess comes from one calendar year (BNB 2021,
   XRP 2024, SOL 2024).
3. **Costs.** The 2x row assumes 50 bp for the round trip and free settlement. Slippage on thin quarterlies was not
   measured. At 3x every coin's total is still positive, and SOL's is +1.5%.
4. **Seen data, gate 0.** R301 read these hours as a signal. This is a measurement of offers that existed, not a test
   against noise, and it does not say the offers will come back.
5. **Not measured:**
   - the settlement index against the spot sale after expiry;
   - USDT against the dollar;
   - Binance's solvency and withdrawal risk;
   - whether a French account can trade COIN-M quarterlies.
6. **The run's stop.** The decided rows come from the frozen run as printed; the post run equals them (`DEVIATIONS.md`).
7. **Registry label.** `registry/rounds.csv` still reads REGISTERED / PENDING (it is append-only). The done label is in
   `docs/reviews/room_20261125/label_caveats.md:22`.

## Reported as the PREREG promised (`PREREG.md:63-72`)
### Excess by calendar year at 1x and 3x, h = 3% (%)
| Coin | Cost | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| BNB | 1x | 18.16 | 2.01 | 0.38 | 3.00 | 6.76 | 3.32 |
| BNB | 3x | 16.76 | 1.78 | −0.15 | 1.40 | 5.98 | 2.57 |
| XRP | 1x | 2.93 | 2.92 | 1.79 | 12.39 | 4.89 | 1.30 |
| XRP | 3x | 1.91 | 1.89 | −0.34 | 10.71 | 3.34 | 0.63 |
| SOL | 1x | — | — | — | 2.46 | 2.45 | 0.33 |
| SOL | 3x | — | — | — | 1.95 | 1.42 | −0.18 |

### The 0% and 6% hurdles (excess %/yr at 1x / 2x / 3x; years ahead at 2x; locks below the T-bill at 1x / 2x / 3x)
| Coin | h | Locks | Excess | Years ahead, 2x | Below the T-bill |
|---|---|---|---|---|---|
| BNB | 0% | 14 | 5.39 / 4.79 / 4.19 | 6 of 6 | 0 / 6 / 7 |
| BNB | 6% | 10 | 5.91 / 5.45 / 5.00 | 6 of 6 | 0 / 0 / 3 |
| XRP | 0% | 17 | 3.62 / 2.87 / 2.12 | 4 of 6 | 1 / 8 / 9 |
| XRP | 6% | 11 | 4.78 / 4.28 / 3.78 | 6 of 6 | 0 / 0 / 0 |
| SOL | 0% | 5 | 1.95 / 1.42 / 0.90 | 2 of 3 | 0 / 2 / 2 |
| SOL | 6% | 3 | 2.54 / 2.17 / 1.80 | 3 of 3 | 0 / 0 / 1 |

### Locks per coin and entry year, h = 3% (`results/locks.csv`)
| Coin | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| BNB | 3 | 0 | 1 | 4 | 1 | 1 |
| XRP | 3 | 1 | 5 | 3 | 2 | 2 |
| SOL | — | — | — | 2 | 1 | 1 |

### Calendar of the best offer over the T-bill at 1x (%/yr; `results/calendar.csv`)
| Coin | Year | p10 | p50 | p90 | Hours ≥ 0% | ≥ 3% | ≥ 6% | ≥ 10% |
|---|---|---|---|---|---|---|---|---|
| BNB | 2021 | −2.06 | 7.71 | 30.14 | 81% | 66% | 55% | 44% |
| BNB | 2022 | −13.10 | −10.21 | −6.00 | 1.5% | 0% | 0% | 0% |
| BNB | 2023 | −13.81 | −10.00 | −4.86 | 0.4% | 0% | 0% | 0% |
| BNB | 2024 | −15.44 | −7.72 | 6.80 | 23% | 19% | 12% | 5.0% |
| BNB | 2025 | −10.01 | −3.81 | 0.03 | 10% | 1.5% | 0% | 0% |
| BNB | 2026 | −3.97 | −2.69 | 0.02 | 10% | 0.7% | 0.1% | 0% |
| XRP | 2021 | 0.76 | 9.16 | 23.46 | 93% | 77% | 66% | 44% |
| XRP | 2022 | −6.74 | −3.75 | 4.75 | 36% | 25% | 3.4% | 0% |
| XRP | 2023 | −3.74 | −1.71 | 3.00 | 28% | 10% | 3.2% | 0.5% |
| XRP | 2024 | 2.43 | 5.75 | 18.83 | 98% | 86% | 47% | 19% |
| XRP | 2025 | −1.92 | 0.58 | 4.98 | 60% | 18% | 9.5% | 0.7% |
| XRP | 2026 | −5.71 | −3.78 | −1.62 | 1.8% | 0.1% | 0% | 0% |
| SOL | 2024 | −1.45 | 2.72 | 12.84 | 80% | 46% | 29% | 15% |
| SOL | 2025 | −4.99 | −1.34 | 1.47 | 28% | 3.8% | 0.2% | 0% |
| SOL | 2026 | −7.81 | −5.04 | −3.14 | 0.2% | 0% | 0% | 0% |

The history coins' rows are in the same files.

## Corrections after the critic (`docs/reviews/room_20261201/critic_r536.md`)
Each item was checked against `results/summary.json`, `locks.csv`, `calendar.csv` or `data/coinm_1h`. All were
accepted. All but the process items ran in the direction of a cleaner story.

| # | The critic's finding | What I changed |
|---|---|---|
| E1 | "No lock below the T-bill" held only at 1x and 2x; at 3x, BNB 4, XRP 3, SOL 2 | Qualified; the counts are in the table |
| E2 | Year concentration omitted: BNB 2021 56%, XRP 2024 52% | Concentration column, ex-best-year rates, invalidation item 2 |
| E3 | Post-hoc section: "177 trades" was the next bar (entry bar 37); 3-hour window; 2026 reading dropped the thick-bar locks; data unverified | Corrected; the thick 2026 locks are named; status marked |
| E4 | "+12.7%/yr" is the 1x entry rate, not realized | Labelled as the entry rate; 86 of 182 days in 2026 |
| E5 | "Rich in 2021 and 2024, thin 2022-23" true for BNB only; leverage demand has no file | Per-coin wording; leverage demand marked assumed |
| E6 | "Positive at all three hurdles" is a total only | XRP at h 0 named |
| E7 | "Similar size" while SOL is under half of BTC | SOL named |
| E8 | PREREG-promised tables missing | Section "Reported as the PREREG promised" |
| E9 | DEVIATIONS heading time later than its commit | Already disclosed in DEVIATIONS item 2; no change |
| E10 | The post fix is a process-wide patch | Stated in the header |
| E11 | Registry row still PENDING | Pointer to `label_caveats.md:22` |
| W | SOL fragile without its 37-trade lock; 2026 +0.07; share unconditional; stale-print unmeasured; lenient rule; no Harvey floor; free settlement; no baseline file; header units; "one run" | All stated where they apply |

## Trials
- 24 (8 coins × 3 hurdles). Program trials 9,785,821 after.
