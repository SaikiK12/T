# Critic of R550's FINDINGS, first version (Haiku room, 2026-12-09), with my checks

The report as returned; my checks follow. The first version was kinder than the data in about ten places.

---

CRITIC REPORT, R550 stable_failure_v1 FINDINGS (experiments/stable_failure_v1/FINDINGS.md)

Files read: results/summary.json, results/by_year.csv, results/coins.csv, PREREG.md, DRAFT.md. Also read experiments/stable_failure_v1/base_map.csv (a frozen input, not in the forbidden list), grepped registry/forecasts.csv line 139 to confirm F138, and hashed the frozen inputs. Nothing opened under probe/, journal/, reserved/, paper_ledger/. Nothing written under the repo. No runs.

Frozen inputs: the PREREG.sha256 (15d1d8ff) matches PREREG.md. DRAFT.md, base_map.csv, scripts/run_stable_failure.py, scripts/run_pendle_pt.py and tests/test_run_stable_failure.py match the PREREG Inputs table hashes. The registry row F138 is id R550-book-inside-hstar, p 0.6, as the PREREG says.

### Table

| Line or claim | Verdict | Evidence (file, value) | Fix |
|---|---|---|---|
| By-year coin-years, failures, rates and named coins (sections 1) | OK | by_year.csv sums to 300.95 and 38. Rates recomputed: 16.0, 18.0, 17.8, 4.1, 13.1, 12.2. Names match coins.csv fail_main=1 by fail_day year (2025-11-06 on: 16 of 38, verified). | None |
| 2020 row "0 failures, 0.08 coin-years, rate 0" | MISSING | Price rows start 2020-12-30 (min first_quote in coins.csv). 0.08 coin-years is one day, so 0 is not an observation. | Print "not observed" for 2020 |
| "2024 is the only quiet year" | OK | 2024: 2/48.57 = 4.1% | None |
| Best year's share; is headline carried by one year | MISSING | Largest year: 2026 with 30% of coin-years, 11/38 of failures. Leave-one-year-out all-coin main rate: 11.9% (drop 2023) to 14.3% (drop 2024). Drop 2026: 12.8%. | Add the leave-one-year-out range to the headline |
| Coverage: 365 listed, 195 entered, 25 unmeasured (39.0 cy), 32 stale, 1 no gecko_id, 0 no-history, 0 non-finite | OK | summary.json; coins.csv counts agree | Name the largest unmeasured coins (USDP:33, 5.8 unquoted years; PUSD:62, 4.3; M:213, 2.4; BOLD:227, 1.8) |
| "Days without a quote, measured coins: 63.7 coin-years" | KINDER THAN DATA | Sum unquoted_years over measured = 63.65. 14.2 of it is pre-window time (15 measured coins entered before 2020-12-30). Real quote gaps = 49.5. | Split 63.7 into 14.2 window plus 49.5 gaps |
| "206 coins whose address is not 0x+40 hex" | OK as count, MISSING meaning | The 206 are the coins with a non-EVM-form address_other. 8 more have no address. Prefixes: solana 29, base 19, bsc 15, avax 9, polygon 8, hyperliquid 8, arbitrum 8, cardano 6, sui 4, tron 2 and others. Many are EVM addresses on other chains. Measured coins with an EVM address field: 92 of 170, holding 184.5 of 301 coin-years and 18 of 38 failures. | Say what the 206 are, and that the book map sees only the EVM-field coins |
| Book 36 listed, 33 entered, 33 measured; 52 base, 16 unmapped | OK count, WRONG framing | Verified. But 2 of the 16 unmapped addresses ARE on a DefiLlama coin under another prefix: YU id 268 (ethereum:0xe868084c...) and USDG id 286 (ink:0xe343...). YU failed 2025-11-17 (coins.csv row 268). | Report the YU case (see the YU row below) |
| Book main 2 failures, 74.22 cy, 2.69% | OK | Recomputed 2/74.2247 = 2.695% | None (but see YU) |
| Book carry 3 failures, 75.27 cy, 3.99% (4.0%) | OK | 3/75.2685 = 3.986%. The third failure is eUSD(v2), see its row. | None |
| All main 38 / 300.95 = 12.6% ; all carry 41 / 299.28 = 13.7% | OK | 12.63%, 13.70% | None |
| Poisson and coin-bootstrap intervals, all four cells | OK | Garwood recomputed: book main 0.33-9.73; book carry 0.82-11.65; all main 8.94-17.33; all carry 9.83-18.59. Bootstrap from summary cluster95 matches (0-7.6, 0-9.9, 8.7-17.2, 9.6-18.5). | None |
| Interval ends placed in words (PREREG "What is reported" 3) | MISSING | Only the Poisson ends of main are placed. Not placed: bootstrap ends (all main: 8.7 inside, 17.2 above; book main: 0 below, 7.6 inside; all carry: 9.6 inside, 18.5 above; book carry: 0.8 below, 11.6 inside), and the carry point estimates (book 4.0 inside, all 13.7 inside). | Place every end and both readings, as the PREREG asks |
| "The book's 2.69% is inside, at its low edge (band starts 2.56%)" | OK | summary h_star_band = [0.02559, 0.14454]. Verdict word is for the point, as the PREREG says. | Add the margin: 0.13 points |
| Sensitivity $1m entry: 2/76.3=2.6, 3/77.8=3.9, 51/383.1=13.3, 54/385.1=14.0 | OK | Recomputed. Book n here is 36, not 33 (label it) | Label n |
| Sensitivity 0.95: book 5/67.0=7.5 and 5/68.1=7.3; all 44/282.5=15.6 and 45/285.9=15.7. "Nearly triples" | OK | Recomputed (7.46, 7.34, 15.57, 15.74). 7.5/2.7 = 2.8. | Name the three extra book coins (not in any results file). Give the 0.95 point's position against the band (inside, 7.5%) |
| "three book coins spent a week between 0.90 and 0.95 without a week below 0.90" | KINDER THAN DATA (imprecise) | Counts imply 3 extra failing coins (5 vs 2). Wording is wrong: at 0.95 a failure is 7 days below 0.95, not "between". Coins unnamed. | Reword and name them |
| UST bound "same as main; UST is measured; the bound did not fire" | OK numerically, but see UST row | ust_bound_applied false; values equal main | None |
| UST row: "Measured: its price series is not the set zero the source code suggested. The UST bound therefore never applied" | KINDER THAN DATA (undisclosed deviation) | PREREG (line "UST's stablecoin-API price is a set zero ... reported as unmeasured whatever its chart says"; "UST ... is unmeasured") pre-committed to unmeasured. coins.csv id 3: measured 1, first_quote 2020-12-30, fail 2022-05-09. The premise was falsified by the probe. Excluding UST: all main 37/299.6 = 12.35%. Book unaffected. | Say this is a departure from the PREREG's stated treatment, that its premise did not hold, and give the 12.3% figure beside 12.6% |
| Known failures table (ids, entry, failure days, book flags, USD0 no failure, USD0++ absent) | OK | Matched to coins.csv and summary known_failures. Main and carry agree on all six. | None |
| "USDN: the reader's date was 12-01" | OK | Run says 2022-12-02; PREREG says reader's run starts 2022-12-01 | Say the one-day difference |
| Definition "Failure means 7 days in a row below $0.90" | KINDER THAN DATA | Three of 38 failures are single-print quote-stop failures (fail day = last quote): GYD:185 (2026-01-31), R:115 (2023-11-16), PUSD:341 (2026-04-24). The PREREG's exception. Without them all main = 35/301.0 = 11.6%. Book unaffected. | Add the exception and the three names |
| Book failures: deUSD (2025-11-06), USR (2026-03-22); carry adds eUSD(v2) (2026-08-20) | OK for the names; see eUSD row | coins.csv | None |
| YU (id 268, base address in base_map, ethereum: prefix, failed 2025-11-17) excluded from the book | MISSING (book undercounted) | Frozen rule drops "prefix" addresses, so YU stays unmapped. Its base address is a book row. Including it: book main 3/74.30 = 4.04% (still inside; no longer at the edge); book carry 4/75.34 = 5.31%. | Report YU as a labelled sensitivity. Weakest link must say the book has 3 failures under a rule that drops a visible one |
| eUSD(v2) carry-only failure, presented as an added failure | MISSING caveat | Main quoted exposure 0.23 years, first quote 2025-10-21, last 2026-11-08, unquoted 3.0 years. Carry adds 0.43 years of carried days. This is the PREREG's own false-alarm case (one quoted day below 0.90 plus carried days making a run of 7). Without eUSD the carry book rate is 2/74.6 = 2.68%, so the carry 4.0% is entirely this coin. | State the caveat. Print eUSD's quoted days below 0.90 before 2026-08-20 before using it |
| Split by entry year: pre-2024 book 11 coins, 47.9 cy, 0 failures; post 22 coins, 26.3 cy, 2 failures = 7.6% | OK (main); named coins OK | Recomputed. The 11 and 22 names match coins.csv. | Give Garwood intervals: post 0.9-27.4%, pre 0-7.7% |
| Same split, carry reading | MISSING | Carry: pre 1 failure (eUSD) in 48.5 cy = 2.1%; post 2 in 26.8 = 7.5% | Report it |
| Grouping by entry year | WRONG (grouping) | PREREG says exposure starts at a coin's first quote. eUSD entered 2023 but first quoted 2025-10-21, so it is grouped as pre-2024 with 0.23 cy. By first quote: main pre 0/47.66, post 2/26.56 = 7.5%; carry pre 0/47.85, post 3/27.42 = 10.9%. | Group by first quote, or report both |
| "Among all dollar coins the split is flat (13.3% before, 11.5% after)" | OK main numbers; KINDER THAN DATA as a conclusion | Main: 25/187.4 = 13.3, 13/113.5 = 11.5. Carry: 28/184.0 = 15.2 vs 13/115.2 = 11.3. | Say "flat in main; 15.2 vs 11.3 in carry" |
| "so youth alone does not explain it" | KINDER THAN DATA | Two events. Intervals overlap heavily. Youth is not tested (calendar and the 2025-11 cluster also differ). | Say it is not tested |
| Invalidation 1: survivorship, "the rate is a lower bound" | OK direction; MISSING | The reader's incident table (PREREG) names xUSD, deUSD/sdeUSD, USD0++. Each absent failure adds one failure: book 3/74.2 = 4.0%. | Say these are incidents in the reader's table, not "unseen", and give the +1 effect |
| Invalidation 2: unmapped ones "if they fail more often, the book rate is low" | KINDER THAN DATA | One unmapped base coin has already failed (YU). See the YU row. | Add YU |
| Invalidation 3: equal weight; majors lower hazard, new issuers higher | UNSUPPORTED | No supply-weighted rate computed, though the probe holds supply. Direction stated as fact. | Compute supply-weighted rate, or label it assumed |
| Invalidation 4 (few events), 5 (clustering: 21 of 38; 16 from 2025-11-06) | OK | Verified | None |
| Invalidation 7 (quote stops; 32 stale; censored at or above 0.90) | OK | 32 stale verified; 17 censored verified | Add the single-print exception (see above) |
| Section 5 cash band 4.0-17.3%; book below | OK | summary h_star_cash min 0.04026 and max 0.17301 | PREREG asks for the cash table beside the bar table; add it |
| Translation: book loss 0.37-0.71 bp/day (L 0.5-0.97) | WRONG (rounding) | 0.02695 x 0.97 / 365 x 1e4 = 0.716, so 0.72 | Fix to 0.72 |
| Translation: all-coin loss 1.7-3.4 | OK | 1.73 to 3.36 | None |
| Translation: "2.76 promised less book loss: 2.0-2.4 remains, above the 1.52 bar" | OK numbers, WRONG label | 2.76 minus 0.37 to 0.72 gives 2.04 to 2.39. PREREG calls 2.76 "R551's measured 2.76", not promised. If measured over the same window that holds both failures, subtracting the loss double-counts. | Fix the label; say which it is and what the double count is |
| "Less the all-coin loss, little or nothing would [remain]" | WRONG (kinder than data) | Net yield 2.76 minus 1.73 to 3.36 = 1.03 (L 0.5) to -0.60 (L 0.97) bp/day. Versus the 1.52 bar: -0.49 to -2.12. | Write those numbers |
| "Which coins a PT book may hold decides the sign" | KINDER THAN DATA (overclaim) | Sign depends on Y and L too. With YU in, carry 5.31%: at L 0.97, 2.76 - 1.41 - 1.52 = -0.17 (below); at L 0.75, +0.15 (above). 2.76 is outside the frozen 2.2-3.5 band. | Remove or make conditional |
| Whole "What it means for the PT book (R551)" section | WRONG per PREREG | PREREG "What is reported" 3: "with no money consequence". "Label and why": "it decides nothing about money". The section is a money consequence for a named book. | Remove it from FINDINGS, or move it to a separate note outside the PREREG |
| "This does not settle R551. Its realized reading 2 (+0.84)" | UNVERIFIED | R551 results are not in the allowed files | Cite R551 path:line |
| F138: "p 0.6, the book's point estimate is inside the band; resolves yes" | OK per PREREG rule | Point 2.695 is inside [2.559, 14.454]. Margin 0.14 points. One failure fewer gives 1.35%, below. YU included gives 4.04%, still inside. | Say the margin and the one-failure sensitivity. A yes at a 0.14-point margin is weak evidence |
| "Weakest link: 2 failures among 33 coins" | KINDER THAN DATA | 36 mapped book coins; YU is a visible failure outside the class | Rewrite with YU |
| "Every number ... printed by scratchpad/r550_report.py (session scratchpad)" | MISSING reproducibility | The script is not in the repo. | Commit the printer or drop the sentence |

### Fixes that must happen before the numbers go to the owner

1. Remove the money statements in "What it means for the PT book (R551)". PREREG forbids them. If any stay, correct them: loss 0.37-0.72 bp/day; all-coin net 1.03 to -0.60 bp/day, which is 0.5-2.1 bp below the 1.52 bar; drop "decides the sign"; fix the label of 2.76 (PREREG says measured) and the double count.
2. Report YU as a labelled sensitivity and in the weakest link: book 3 failures, 4.04% main, 5.31% carry. State that the frozen rule dropped it through its "ethereum:" prefix. Add the F138 margin (0.14 points; one failure fewer is below).
3. Disclose the UST deviation from the PREREG's "unmeasured whatever its chart says", and that its premise (a set zero) did not hold. Give the all-coin rate without UST: 12.3%.
4. Add the single-print quote-stop exception to the failure definition and name GYD:185, R:115, PUSD:341. All-coin without them: 11.6%.
5. Caveat eUSD(v2): a sparse-quote carry failure, the PREREG's own false-alarm case. Say that the carry 4.0% depends on it (2.7% without).
6. Fix the entry-year split: group by first quote (eUSD moves to post). Report the carry split. Remove "flat" and "youth alone does not explain it", or give the Garwood intervals.
7. Place every interval end (bootstrap and carry) in words, as the PREREG requires. Add the cash table.
8. Say the 2020 row is not observed. Split the 63.7 unquoted coin-years into 14.2 pre-window and 49.5 real gaps.
9. Explain the 206: address_other on other chains or non-EVM, and 8 with no address. Only 92 of 170 measured coins have an EVM address field, holding 61% of coin-years and 18 of 38 failures.
10. Compute a supply-weighted rate, or label the equal-weight direction as assumed.
11. Name the xUSD, sdeUSD and USD0++ incidents from the reader's table, and give the +1-failure effect. Name the three extra 0.95 book coins and the largest unmeasured coins.
12. Commit the printing script or drop the reference. Cite R551 numbers with path:line.
13. Minor: 0.71 should be 0.72 (book loss at L 0.97).

### What I checked and found right
By-year sums and rates; the coverage counts; book counts (36/33/33); all four headline rates; all Poisson and bootstrap intervals; the 0.95 and $1m sensitivities; the h* band (2.56-14.45) and cash band (4.03-17.30) from summary.json; the entry-year split membership and its main-reading numbers; the clustering count (21 of 38; 16 from 2025-11-06); the frozen-input hashes; the F138 registry row.

---

## My checks (2026-12-09)
| Item | Checked how | Result | Change |
|---|---|---|---|
| YU unmapped through its `ethereum:` prefix, failed 2025-11-17 | `coins.csv` id 268 and `base_map.csv` | Confirmed; USDG:286 (`ink:`) too | Post-hoc sensitivity: book 3/75.7 = 4.0% main, 4/76.7 = 5.2% carry; in the weakest link |
| UST measured against the PREREG's expectation | PREREG:31 against PREREG:110 and `coins.csv` id 3 | Confirmed: the expectation failed, the frozen branch applied | Disclosed; all-coin rate without UST 12.3% |
| Three single-print failures | `fail_day_main == last_quote` | Confirmed: GYD:185, R:115, PUSD:341 | Named; 11.6% without them |
| eUSD(v2) "a false alarm" | Its quotes in the probe, read after the run | **Not accepted:** quotes fall to 0.41-0.69 from 2026-08-21; the main reading misses a real depeg through quote gaps | Written as a real failure; carry 4.0% called the better book reading |
| Entry-year grouping | `first_quote` against `entry` | Confirmed: eUSD entered 2023, first quoted 2025-10-21 | Grouped by first quote, carry split and Poisson intervals added; "youth alone does not explain it" removed |
| Interval ends, carry estimates, cash table | PREREG "What is reported" | Confirmed missing | Added |
| 2020 row, unquoted split, the 206 addresses, 8 without one | `coins.csv` | Confirmed (14.2 + 49.4) | Added |
| Equal weight stated as fact | — | Confirmed | Labelled assumed |
| Money statements | PREREG "no money consequence" | Partly accepted | Kept as a translation outside the PREREG, labelled, with the corrected numbers (0.72; all-coin net 1.03 to −0.60) |
| Rounding 0.71 | Recomputed | Confirmed | 0.72 |
| Printer not in the repo | — | Confirmed | `posthoc/report.py` and `posthoc/posthoc_20261209.py` committed |

## Second critic on the rewritten FINDINGS (Haiku, 2026-12-09 ~22:45 UTC): NOT READY, five blocking items
The report came back as a message. It recomputed every rate and interval, both hashes, the coverage counts and the
leave-one-year-out range, and found them right. Its findings, condensed (`Line` is the page as it was then):

| Line | Finding | Verdict | Fix asked |
|---|---|---|---|
| 3-4 with 123-141 | The status says no money verdict "is drawn", but a section draws money consequences; the PREREG says "with no money consequence" | WRONG | Remove the section from the page |
| 41 | "not a bare 0x: 206" mislabels: 206 another form, 8 none, 151 bare (not-bare is 214) | WRONG label | Relabel |
| 50-58 | Known failures lack measured status and first and last quote | MISSING | Add from `known_failures` |
| 80 | eUSD "real depeg" cites quotes no committed script prints; the quoted-day scale is absent | Unsupported | Print them, or label as a post-run look |
| 83 | "Carry is the better reading" chosen after the run; carry without eUSD is 2.68% | Kinder than data | Say one coin decides the gap |
| 109-110 | "Old coins"; "+1 per missing failure" ignores that sdeUSD and USD0++ wrap book base coins | Kinder | Entry dates; say where +1 applies |
| 113-120 | Bar table missing beside the cash table (PREREG "What is reported" 5) | MISSING | Add |
| 137 | R551's window "holds both main-reading book failures" | Unverified | Cite or drop |
| 155 | Survivorship "is a lower bound" | Kinder | "Probably biased low (assumed)" |
| minor | PREREG:110 should be 108-110; 10⁴ missing in h × L / 365; one label for 2.76; full path on FINDINGS.md:27 | LOW | Fix |

### My checks
| Item | Checked against | Result | Action |
|---|---|---|---|
| Money section on the page | PREREG "What is reported" 3 and the Status line | Confirmed | Removed; the translation moved to `docs/methods/pendle_pt.md` ("Rung d"), with the 10⁴, one label for 2.76 and full paths |
| R551 "holds both failures" | `experiments/pendle_pt_fix_v1/results/markets.csv`: USR positions exit at 0.9995-1.00002 before 2026-03-22; the market spanning it has "no entry"; deUSD appears only as two sdeUSD positions | Confirmed wrong | Dropped. Reading the positions showed that R550's book class holds one of the four issuers with priced losses in R551 (dossier, "Rung d") |
| eUSD quotes | `posthoc_20261209.py` item 9, new, printing from the hashed probe | 0.861 on 08-20, 0.415 on 08-21, 24 quoted days below 0.90 until 10-27; 88 quoted days in all | Cited from the printout, labelled post-run, with the exposure scale (0.23 main, 0.66 carry, 3.0 unquoted) |
| Carry without eUSD | Same printout | 2/74.61 = 2.68% | "One coin decides the gap"; "better reading" dropped |
| 206 / 8 / 151 | `coins.csv` | Confirmed | Relabelled in one row |
| Bar table | `summary.json` `h_star_bar` | 5.0/3.3/2.6, 9.3/6.2/4.8, 14.5/9.6/7.5 | Added beside cash |
| Known-failure columns, entry dates of GHO and DOLA, wrappers, survivorship wording, PREREG:108-111 | `summary.json`; printout item 9; PREREG lines 108-111 | Confirmed | Applied |
