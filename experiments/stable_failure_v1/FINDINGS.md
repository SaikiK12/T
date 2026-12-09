# FINDINGS: stable_failure_v1 (R550). How often dollar stablecoins fail, per coin-year

**Status:** run once on 2026-12-09 at 22:26 UTC, from the frozen PREREG (sha256 15d1d8ff…) and the hashed probe
(4612f60d…). A measurement (gate 0): no money verdict was set, and none is drawn. Six Haiku critics read the drafts
before the freeze; a seventh reads these numbers (`docs/reviews/room_20261209/critic_r550_findings.md`).

Every number below comes from `results/summary.json`, `results/by_year.csv` and `results/coins.csv`. They are printed
by `scratchpad/r550_report.py` (session scratchpad). "Failure" means 7 days in a row below $0.90 (PREREG, "Rule").

## 1. By year (all dollar coins, main reading, quoted coin-years)
| Year | Coin-years | Failures | Rate per coin-year | Coins that failed (symbol:id) |
|---|---|---|---|---|
| 2020 | 0.08 | 0 | 0 | |
| 2021 | 18.7 | 3 | 16.0% | FEI:9; USDX:42; VAI:28 |
| 2022 | 27.8 | 5 | 18.0% | FUSD:63; HUSD:17; USDN:12; USDS:31; USTC:3 (UST) |
| 2023 | 39.4 | 7 | 17.8% | IUSD:88; MUSD:26; R:115; TOR:29; USDK:27; USDR:85; USH:57 |
| 2024 | 48.6 | 2 | 4.1% | BEAN:67; YUSD:13 |
| 2025 | 76.3 | 10 | 13.1% | DEUSD:210; GRAI:116; PINTO:232; SUSD:22; USDJ:37; USDV:143; USDX:214; USX:44; YU:268; aSEED:45 |
| 2026 (to 11-30) | 90.1 | 11 | 12.2% | GYD:185; MIM:10; MSUSD:297; MSUSD:326; PUSD:341; USDA:405; USDz:202; USN:54; USR:197; apxUSD:354; pmUSD:332 |

- Every year from 2021 on has failures. The largest year holds 30% of the coin-years (2026). 2024 is the only quiet
  year (4.1%).

## 2. Coverage, before any rate
| Item | Value | Source |
|---|---|---|
| Dollar coins listed | 365 | `n_coins_peggedUSD` |
| Entered (supply ≥ $10m at least once) | 195 | `n_entered` |
| Entered but unmeasured (no price, or a constant one) | 25 coins, 39.0 coin-years | `n_unmeasured`, `unmeasured_coin_years` |
| Days without a quote, measured coins | 63.7 coin-years | `unquoted_coin_years_measured_coins` |
| Entered coins whose quotes stop more than 30 days before the end | 32 | `n_stale_quote_entered` |
| No gecko_id / no supply history / non-finite prices | 1 / 0 / 0 | summary |
| Coins whose listed address is not "0x" + 40 hex | 206 | `n_address_not_evm` |
| Book base addresses / unmapped | 52 / 16 (31%) | `book_base_coins`, `book_unmapped_share` |
| Book coins listed / entered / measured | 36 / 33 / 33 | `coins.csv` |

**The known failures, by id** (main and carry readings agree on every one):

| Coin | Id | Entered | Failure day | Note |
|---|---|---|---|---|
| UST (Terra) | 3 | 2020-11-26 | 2022-05-09 | Measured: its price series is not the set zero the source code suggested. The UST bound therefore never applied |
| USDN (Neutrino) | 12 | 2020-12-15 | 2022-12-02 | The reader's date was 12-01 |
| deUSD (Elixir) | 210 | 2024-07-25 | 2025-11-06 | Book class |
| USD0 (Usual) | 195 | 2024-05-25 | no failure | Never 7 days below 0.90; USD0++ is not in the list |
| USR (Resolv) | 197 | 2024-10-10 | 2026-03-22 | Book class |
| USDX (Stables Labs) | 214 | 2024-05-03 | 2025-11-06 | |
| xUSD (Stream), sdeUSD (Elixir), USD0++ | — | — | — | Not in DefiLlama's stablecoin list: unseen |

## 3. Rates per coin-year
| Class | Reading | Coins | Failures | Coin-years | Rate | Poisson 95% | Coin bootstrap 95% |
|---|---|---|---|---|---|---|---|
| Book (R549's base coins) | main | 33 | 2 | 74.2 | **2.7%** | 0.3-9.7% | 0-7.6% |
| Book | carry | 33 | 3 | 75.3 | 4.0% | 0.8-11.6% | 0-9.9% |
| All dollar coins | main | 195 | 38 | 301.0 | **12.6%** | 8.9-17.3% | 8.7-17.2% |
| All dollar coins | carry | 195 | 41 | 299.3 | 13.7% | 9.8-18.6% | 9.6-18.5% |

- The book's two failures are deUSD (2025-11-06) and USR (2026-03-22). The carry reading adds eUSD (v2, id 125,
  2026-08-20).
- **Against the h* band (2.6-14.5% per coin-year at the 1.52 bar):** the book's point estimate, 2.69%, is **inside**,
  at its low edge (the band starts at 2.56%). Its Poisson interval runs from below the band (0.3%) to inside it
  (9.7%). All dollar coins, 12.6%, are inside, near the top; their interval runs from inside (8.9%) to above (17.3%).
- The forecast F138 (p 0.6, "the book's point estimate is inside the band") resolves **yes**.

## 4. Sensitivities (trials)
| Sensitivity | Book, main | Book, carry | All, main | All, carry |
|---|---|---|---|---|
| Main rule (for reference) | 2 / 74.2 = 2.7% | 3 / 75.3 = 4.0% | 38 / 301.0 = 12.6% | 41 / 299.3 = 13.7% |
| Entry at $1m | 2 / 76.3 = 2.6% | 3 / 77.8 = 3.9% | 51 / 383.1 = 13.3% | 54 / 385.1 = 14.0% |
| Threshold 0.95 | 5 / 67.0 = 7.5% | 5 / 68.1 = 7.3% | 44 / 282.5 = 15.6% | 45 / 285.9 = 15.7% |
| UST bound | same as main (UST is measured; the bound did not fire) | | | |

The 0.95 threshold nearly triples the book's rate: three book coins spent a week between 0.90 and 0.95 without a
week below 0.90.

## 5. h* at cash (a second yardstick, not a trial)
At cash (1.13 bp a day) instead of the bar, the band is 4.0-17.3% per coin-year. The book's 2.7% is then below it.

## What it means for the PT book (R551), in words (a translation, not a verdict)
- A failure costs a PT book L of face on that coin, so a rate h costs about h × L / 365 a day. At the book's 2.7%
  that is **0.37-0.71 bp a day** (L 0.5-0.97); at all coins' 12.6% it is 1.7-3.4 bp a day.
- R551's filter promised 2.76 bp a day. Less the book-rate loss, about 2.0-2.4 bp a day would remain, above the 1.52
  bar. Less the all-coin loss, little or nothing would. **Which coins a PT book may hold decides the sign.**
- This does not settle R551. Its realized reading 2 (+0.84) was measured on the same 2024-2026 window that holds both
  book failures, and the Poisson interval on 2 failures is wide (0.3-9.7%, i.e. 0.07-2.0 bp a day of loss at L 0.75).
- **Not pre-registered, descriptive only** (for the register's row PT1): split by entry year, the book coins that
  entered before 2024 (USDT, USDC, DAI, FRAX, DOLA, OUSD, crvUSD, GHO, PYUSD, USDe, eUSD) show 0 failures in 47.9
  coin-years in the main reading; those that entered in 2024 or later show 2 in 26.3 (7.6%). Among all dollar coins
  the split is flat (13.3% before 2024, 11.5% after), so youth alone does not explain it.

## What could invalidate it
1. **Survivorship.** Coins that left DefiLlama's list before the probe are unseen; xUSD, sdeUSD and USD0++ are named
   absentees. The rate is a lower bound.
2. **The book class is the coins R549's filter happened to hold, mapped by one address per coin.** 16 of 52 base
   addresses did not map (31%). If the unmapped ones fail more often, the book rate is low.
3. **Equal weight per coin.** USDT and a $10m coin each add one coin-year per year. The rate is per coin, not per
   dollar; a PT book weighted toward the majors faces a lower hazard than this, one weighted toward new issuers a
   higher one.
4. **Few events.** Two book failures: the bootstrap's lower end is 0 and its interval undercovers with so few
   failing coins.
5. **Clustering.** 2025 and 2026 hold 21 of the 38 failures, 16 of them from 2025-11-06 on. Both intervals assume independent coins.
6. **The rule reads prices only.** A redemption halt at par is not a failure; a repricing near 0.90 can reset a run.
7. **Quote stops.** 32 entered coins stopped quoting more than 30 days before the end; those whose last quote was at
   or above 0.90 are censored, not failed.

## Weakest link
The book class's rate rests on 2 failures among 33 coins, chosen by R549's own filter. It answers "how often did the
coins under that book fail", not "how often will the next ones".
