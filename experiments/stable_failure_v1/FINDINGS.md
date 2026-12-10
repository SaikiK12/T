# FINDINGS: stable_failure_v1 (R550). How often dollar stablecoins fail, per coin-year

**Status:** run once on 2026-12-09 at 22:26 UTC, from the frozen PREREG (sha256 15d1d8ff…) and the hashed probe
(4612f60d…). A measurement (gate 0): no money verdict was set, and none is drawn here. Its translation into a PT
book's loss per day is outside this page, in `docs/methods/pendle_pt.md` (register row PT1). Six Haiku critics read
the drafts before the freeze. Two more read this page after the run (`docs/reviews/room_20261209/critic_r550_findings.md`).
The first found it kinder than the data in about ten places. The second found five blocking items, among them a money
section the PREREG keeps off this page. This version answers both.

- **Sources.** Every number in sections 1-5 comes from `results/summary.json`, `results/by_year.csv` and
  `results/coins.csv`, printed by `posthoc/report.py`.
- **Post-hoc numbers.** The rows marked "post hoc" were computed after the run by
  `posthoc/posthoc_20261209.py` (output `posthoc/posthoc_20261209.txt`). They are descriptive.
- **Failure.** A failure is 7 days in a row below $0.90, or a last quote below $0.90 more than 30 days before the
  end (the PREREG's one exception, a single print). Three of the 38 main-reading failures are single prints: GYD:185,
  R:115 and PUSD:341.

## 1. By year (all dollar coins, main reading, quoted coin-years)
| Year | Coin-years | Failures | Rate per coin-year | Coins that failed (symbol:id) |
|---|---|---|---|---|
| 2020 | 0.08 | 0 | not observed (the price rows start 2020-12-30) | |
| 2021 | 18.7 | 3 | 16.0% | FEI:9; USDX:42; VAI:28 |
| 2022 | 27.8 | 5 | 18.0% | FUSD:63; HUSD:17; USDN:12; USDS:31; USTC:3 (UST) |
| 2023 | 39.4 | 7 | 17.8% | IUSD:88; MUSD:26; R:115; TOR:29; USDK:27; USDR:85; USH:57 |
| 2024 | 48.6 | 2 | 4.1% | BEAN:67; YUSD:13 |
| 2025 | 76.3 | 10 | 13.1% | DEUSD:210; GRAI:116; PINTO:232; SUSD:22; USDJ:37; USDV:143; USDX:214; USX:44; YU:268; aSEED:45 |
| 2026 (to 11-30) | 90.1 | 11 | 12.2% | GYD:185; MIM:10; MSUSD:297; MSUSD:326; PUSD:341; USDA:405; USDz:202; USN:54; USR:197; apxUSD:354; pmUSD:332 |

- **Every year from 2021 on has failures.** The largest year, 2026, holds 30% of the coin-years and 11 of the 38
  failures. Leaving one year out moves the all-coin main rate between 11.9% (without 2023) and 14.3% (without
  2024), post hoc. No single year carries it.
- **Not one by-year table for the book class.** It has only 2 main-reading failures (section 3).

## 2. Coverage, before any rate
| Item | Value | Source |
|---|---|---|
| Dollar coins listed | 365 | `n_coins_peggedUSD` |
| Entered (supply ≥ $10m at least once) | 195 | `n_entered` |
| Entered but unmeasured (no price, or a constant one) | 25 coins, 39.0 coin-years | `n_unmeasured`, `unmeasured_coin_years` |
| Days without a quote, measured coins | 63.7 coin-years: 14.2 before the first price row (15 coins entered before 2020-12-30), 49.4 gaps (post hoc) | `unquoted_coin_years_measured_coins` |
| Entered coins whose quotes stop more than 30 days before the end | 32 | `n_stale_quote_entered` |
| No gecko_id / no supply history / non-finite prices | 1 / 0 / 0 | summary |
| Listed coins by address form: in another form / none / a bare "0x" + 40 hex | 206 / 8 / 151 | `n_address_not_evm`; `coins.csv` |
| Book base addresses / unmapped | 52 / 16 (31%) | `book_base_coins`, `book_unmapped_share` |
| Book coins listed / entered / measured | 36 / 33 / 33 | `coins.csv` |

- **What the 206 are** (post hoc). DefiLlama writes most addresses with a chain prefix (`solana:` 29, `base:` 19,
  `bsc:` 15, `avax:` 9 and so on). Some of these are Ethereum addresses written `ethereum:0x…`.
  - The frozen rule used only bare `0x` addresses, so the book class could map only those coins.
  - 92 of the 170 measured coins have one. They hold 184.5 of the 301.0 coin-years and 18 of the 38 failures.
  - Two of the 16 unmapped book addresses are on a listed coin under a prefix: YU:268 (`ethereum:`) and USDG:286
    (`ink:`). **YU failed on 2025-11-17** (section 4, post hoc).

**The known failures, by id** (main and carry readings agree on every one):

| Coin | Id | Entered | Measured | First / last quote in the window | Failure day (main = carry) | Note |
|---|---|---|---|---|---|---|
| UST (Terra) | 3 | 2020-11-26 | yes | 2020-12-30 / 2026-11-30 | 2022-05-09 | **Measured, against the PREREG's expectation** (below) |
| USDN (Neutrino) | 12 | 2020-12-15 | yes | 2020-12-30 / 2026-11-29 | 2022-12-02 | One day after the reader's 2022-12-01 |
| deUSD (Elixir) | 210 | 2024-07-25 | yes | 2024-09-20 / 2026-11-30 | 2025-11-06 | Book class |
| USD0 (Usual) | 195 | 2024-05-25 | yes | 2024-06-26 / 2026-11-30 | no failure | Never 7 days below 0.90; USD0++ is not in the list |
| USR (Resolv) | 197 | 2024-10-10 | yes | 2024-10-10 / 2026-11-30 | 2026-03-22 | Book class |
| USDX (Stables Labs) | 214 | 2024-05-03 | yes | 2024-10-15 / 2026-11-30 | 2025-11-06 | |
| xUSD (Stream), sdeUSD (Elixir), USD0++ | — | — | — | — | — | Incidents in the reader's table, not in DefiLlama's stablecoin list |

Source: `summary.json` `known_failures`.

**UST.** The PREREG's disclosure expected UST's stablecoin-API price to be a set zero, "reported as unmeasured whatever
its chart says" (PREREG:31). That premise did not hold: the series is not constant in the window (`coins.csv` id 3:
measured 1, first quote 2020-12-30). The frozen rule for that case applied (PREREG:108-111): UST is measured, and it
fails on its zero run's start, 2022-05-09.
So the UST bound never fired. Without UST, the all-coin main rate is 12.3% (37/299.6), against 12.6% with it (post
hoc). The book class does not hold UST.

## 3. Rates per coin-year
| Class | Reading | Coins | Failures | Coin-years | Rate | Poisson 95% | Coin bootstrap 95% |
|---|---|---|---|---|---|---|---|
| Book (R549's base coins) | main | 33 | 2 | 74.2 | **2.7%** | 0.3-9.7% | 0-7.6% |
| Book | carry | 33 | 3 | 75.3 | 4.0% | 0.8-11.6% | 0-9.9% |
| All dollar coins | main | 195 | 38 | 301.0 | **12.6%** | 8.9-17.3% | 8.7-17.2% |
| All dollar coins | carry | 195 | 41 | 299.3 | 13.7% | 9.8-18.6% | 9.6-18.5% |

- **Who failed in the book.** The two main-reading failures are deUSD (2025-11-06) and USR (2026-03-22).
- **The carry reading adds eUSD (v2, id 125, 2026-08-20).** A post-run look at its quotes in the hashed probe,
  outside the frozen rule (`posthoc_20261209.txt` item 9):
  - 0.861 on 2026-08-20, 0.415 on 08-21, then 0.49-0.69 into September; 24 quoted days below 0.90 before its
    first quote back at or above 0.90, on 2026-10-27;
  - the coin is sparsely quoted: 88 quoted days in all, from 2025-10-21. Its exposure is 0.23 coin-years in the main
    reading and 0.66 in the carry reading, beside 3.0 unquoted coin-years (`coins.csv`);
  - the main reading misses it because gaps break the run, one of the PREREG's blind zones.
- **One coin decides the gap between the two readings** (post hoc). Without eUSD the book's carry rate is 2/74.6 =
  2.68%, the main rate's level. Both readings were frozen with no verdict, and neither is preferred here.
- **Against the h* band (2.6-14.5% per coin-year at the 1.52 bar).** The verdict word is for the point estimate;
  each interval end is placed beside it.

| Class, reading | Point | Poisson ends | Bootstrap ends |
|---|---|---|---|
| Book, main | 2.69%: **inside**, 0.14 points above the band's floor | 0.3% below; 9.7% inside | 0% below; 7.6% inside |
| Book, carry | 4.0%: inside | 0.8% below; 11.6% inside | 0% below; 9.9% inside |
| All, main | 12.6%: inside | 8.9% inside; 17.3% above | 8.7% inside; 17.2% above |
| All, carry | 13.7%: inside | 9.8% inside; 18.6% above | 9.6% inside; 18.5% above |

- **The forecast F138** (p 0.6: "the book's point estimate is inside the band") **resolves yes, on a thin margin.**
  One failure fewer would put the book at 1.35%, below the band.

## 4. Sensitivities
| Sensitivity | Book, main | Book, carry | All, main | All, carry |
|---|---|---|---|---|
| Main rule (for reference) | 2 / 74.2 = 2.7% | 3 / 75.3 = 4.0% | 38 / 301.0 = 12.6% | 41 / 299.3 = 13.7% |
| Entry at $1m (book: 36 coins enter) | 2 / 76.3 = 2.6% | 3 / 77.8 = 3.9% | 51 / 383.1 = 13.3% | 54 / 385.1 = 14.0% |
| Threshold 0.95 | 5 / 67.0 = 7.5% (inside) | 5 / 68.1 = 7.3% | 44 / 282.5 = 15.6% | 45 / 285.9 = 15.7% |
| UST bound | same as main (UST is measured) | | | |
| **Post hoc:** YU and USDG mapped through their prefixes | 3 / 75.7 = 4.0% | 4 / 76.7 = 5.2% | — | — |
| **Post hoc:** single-print failures not counted | — | — | 35 / 301.0 = 11.6% | — |
| **Post hoc:** without UST | — | — | 37 / 299.6 = 12.3% | — |

- **At 0.95,** three more book coins fail: GHO (2024-12-17), DOLA (2021-09-16) and eUSD (2026-10-23). Each spent 7
  days below $0.95 without 7 days below $0.90 (post hoc). GHO entered on 2023-08-02 and DOLA on 2021-03-10.
- **Failures missing from the list** (xUSD, sdeUSD, USD0++ are in the reader's incident table) count differently.
  - sdeUSD and USD0++ wrap book base coins (deUSD, USD0), so under the coin unit they add no book coin.
  - A missing base coin, such as xUSD, would add one to the all-coin count. On the book, one more failure makes 3
    in 74.2 coin-years, 4.0%.

## 5. h* at the bar and at cash (cash is a second yardstick, not a trial)
| Y_promised \ L | Bar 1.52: 0.5 | 0.75 | 0.97 | Cash 1.13: 0.5 | 0.75 | 0.97 |
|---|---|---|---|---|---|---|
| 2.2 | 5.0% | 3.3% | 2.6% | 7.8% | 5.2% | 4.0% |
| 2.8 | 9.3% | 6.2% | 4.8% | 12.2% | 8.1% | 6.3% |
| 3.5 | 14.5% | 9.6% | 7.5% | 17.3% | 11.5% | 8.9% |

Source: `summary.json` `h_star_bar`, `h_star_cash`. At the bar the band is 2.6-14.5% per coin-year (section 3). At
cash it is 4.0-17.3%: the book's main 2.7% is below it, its carry 4.0% just below its floor (3.99% against 4.03%).

**By first quote, book coins** (post hoc; two events, so this is a lead, not a finding):

| | Main | Carry |
|---|---|---|
| First quoted before 2024 (10 coins) | 0 / 47.7, Poisson 0-7.7% | 0 / 47.9, 0-7.7% |
| First quoted 2024 on (23 coins) | 2 / 26.6 = 7.5%, 0.9-27.2% | 3 / 27.4 = 10.9%, 2.3-32.0% |
| All coins, before 2024 / from 2024 | 12.9% / 12.2% | 14.3% / 12.8% |

The older book coins show no failure at 0.90, but GHO and DOLA fail at 0.95. Age is not tested here: the calendar and
the 2025-11 cluster differ too.

## What could invalidate it
1. **Survivorship.** Coins that left DefiLlama's list before the probe are unseen. The rate is probably biased low
   (assumed: nothing here measures it).
2. **The book class is the coins R549's filter held, mapped by one bare address per coin.**
   - 16 of 52 base addresses did not map.
   - One of them, YU, failed.
   - With YU and USDG mapped through their prefixes, the book has 3 main failures (4.0%) and 4 carry ones (5.2%).
3. **Equal weight per coin.** USDT and a $10m coin each add one coin-year per year. A PT book's weight by underlying
   is neither equal nor by market supply. That a book weighted toward the majors faces a lower hazard is **assumed**:
   no weighted rate was computed.
4. **Few events.** Two book failures: the bootstrap's lower end is 0, and it undercovers with so few failing coins.
5. **Clustering.** 2025 and 2026 hold 21 of the 38 failures, 16 of them from 2025-11-06 on. Both intervals assume
   independent coins.
6. **The rule reads prices only.**
   - A redemption halt at par is not a failure.
   - A repricing near 0.90 can reset a run.
   - Gaps in the quotes break main-reading runs, as eUSD shows.
7. **Quote stops.** 32 entered coins stopped quoting more than 30 days before the end. Those whose last quote was at
   or above 0.90 are censored, not failed. Three failures are single prints.

## Weakest link
The book class's rate rests on 2 main-reading failures (3 in carry) among 33 coins, chosen by R549's own filter. A
third visible failure, YU, sits outside the class only because its address carries a chain prefix. The page answers
"how often did the coins under that book fail", not "how often will the next ones".
