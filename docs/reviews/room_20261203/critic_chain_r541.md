# Critic report: reading_chain_20261203.md and carry_reselect_v1 (R541), 2026-12-03

Critic: Haiku room subagent. Read the chain page and the PREREG as they stood at 09:12 and 09:10 (both changed during
the review: the PREREG moved to a 240-book universe with MEXC dropped; I re-read both). Checked the run script, tests,
the five reader reports and their corpora, and the cited sources. Scratch only in the session scratchpad.

Checks I ran: unit tests (`tests/test_carry_reselect.py`): 7 OK. `scripts/base_rates.py` (read-only): carry 16 pass,
13 fail, 55% of decided; flow 1/14; options 0/14, as the chain says. 240-book statistics recomputed from
`experiments/xfund_v1/results/strategies.csv`. The replay output in the scratchpad
(`.../scratchpad/repro275/out/strategies.csv`) compared with the frozen table.

## Findings

| # | path:line | quote | problem | fix | direction |
|---|---|---|---|---|---|
| 1 | reading_chain_20261203.md:17 | "−0.04 in normal months, about 0.35 in crash months" | STRATEGY_BOOK.md:19 gives "−0,04" for one pair (R508 vs R519, 343 days). No "normal months" in the source. The same card's :20 gives "la médiane des corrélations des 12 paires … est de 0,17" and the chain leaves it out | central rho = 0.17 (median of 12 pairs), with the range; quote −0.04 as one pair | cleaner-story |
| 2 | reading_chain_20261203.md:72 | "a filled maker order saves the fee gap less about 0.8 bp" | reader_maker.md:48: the −0.8 bp is "a negative expected return" over all orders, "all terminal states (fill or cancel)". The paper says negative-return orders are "highly likely to fill", so the fill-conditional markout is more negative than −0.8. The chain's number is the unconditional one | use the fill-conditional markout, or state the figure is unconditional | cleaner-story (maker saving overstated) |
| 3 | reading_chain_20261203.md:72 | "at Binance's 5 bp taker and 2 bp maker" | the 2 bp maker fee has no source in the room; recost_20261130.md:12-13 gives Binance "5 bp" only | cite, or mark assumed | cleaner-story |
| 4 | reading_chain_20261203.md:39 | "the books' capacity is $40-100k" | STRATEGY_BOOK.md:56 "20 cases ≈ 40-100 k$ de capital" is the card's capital at 20 slots. The same row says "97 % du rendement vient de pièces à moins de 100 k$ de volume par jour". That is a capacity fact, not the capital | call it card A1 capital; take capacity from the volume measurement | cleaner-story |
| 5 | reading_chain_20261203.md:71 | "a two-venue carry pair gets no margin netting" | BP 2009 (corpus p.10) says joint financing is impractical because "a large hedge fund finances its trades using several brokers". Applying it to a two-venue pair is the chain's inference, stated as fact | mark as inference | cleaner-story |
| 6 | reading_chain_20261203.md:71 | "Prop. 2: margins rise with volatility and illiquidity shocks" | bp2009 Prop. 2 holds "When the financier is uninformed … as a → 0"; the chain drops the condition | add the condition | cleaner-story (minor) |
| 7 | reading_chain_20261203.md:43 vs experiments/carry_reselect_v1/PREREG.md:135 | "| 1 re-selection | 0.55 (carry) |" vs "P(T1) = 0.90" | the same test has two probabilities. 16/29 is the pass share of carry rounds, mostly replications of R275, not of re-selection tests. The chain says P comes from the base rate "never my own feel" | one P, with its reference class stated | cleaner-story |
| 8 | reading_chain_20261203.md:24, :55 vs PREREG.md:65-66 | "pick among R275's 560 books" / "the portfolio of 560 replications" | the PREREG now uses 240 books (MEXC dropped) | update the chain and state the 560 to 240 exclusion | neutral |
| 9 | PREREG.md:66 | "the MEXC books are dropped before any daily row is read" | scripts/run_carry_reselect.py:75-77 reads the whole daily file (`usecols`) and filters after. Wording is wrong; no effect on results | fix the wording, or filter in the engine | neutral |
| 10 | PREREG.md:10 and :152-154 | "It verifies this file and every input hash" / "```inputs" then "```" | the inputs block is empty. scripts/run_clockflow.py:40-46 then matches zero files without complaint. lab/prereg.py:31-32 needs a sidecar, and experiments/carry_reselect_v1/ has none. So the run stops at `prereg.verify`, and the file is not frozen | fill the block (sha256 of spec, engine, data digests) and write the sidecar before the freeze | neutral (blocker) |
| 11 | PREREG.md:75-76 | "Measured real costs are 2-3x the 7 bp line" | recost_20261130.md:9-10: Kraken thin 15-20 bp (2-3x); KuCoin "26-30 bp before fees" and "79-104 bp at $5k" (4x to 15x). Binance, Gate, Hyperliquid, Bitfinex, Deribit "not measured" (:12-13) | state venue by venue; add a 3x line and a cost-at-size line | cleaner-story |
| 12 | PREREG.md:125-126 | "its 2x mean is about" / "1.5 bp a day" | strategies.csv, gate+hyperliquid L14d th5% K20: ann_2x 8.509 → 2.33 bp/day; × 0.468 = 1.09 bp. Not 1.5 | recompute: pooled t ≈ 5 on the iid sd | cleaner-story |
| 13 | PREREG.md:127 | "**Power of T1 ≈ 1.**" | uses the iid sd (7.4 bp). The top book's NW SE is 1.47× its iid SE (t_1x 12.70, t_nw_1x 8.63), and the rule is NW. With NW, T1 (mean ≥ 2 × SE ≈ 0.6 bp) has 50% power at s ≈ 0.25. At s = 0 the power is α ≈ 0.02 | report power against s = 0, 0.25, 0.5 | cleaner-story |
| 14 | PREREG.md:129 | "Assumed sd of the daily difference 5 bp" | the pick's own daily sd is 7.4 bp (PREREG.md:126). sd(pick1 − ew) can be measured on past data now | measure it on past data before the freeze | cleaner-story |
| 15 | PREREG.md:81 and :106-107 | "the iid t of the book's daily 2x net" | strategies.csv: top-10 books have t_1x/t_nw_1x 1.32-1.59 (mean 1.48); all 240 median 1.27. The iid t rewards the autocorrelated books that NW later discounts | rank on NW t (lag ≥ 20), and show both rankings | cleaner-story |
| 16 | PREREG.md:86-87 | "Newey-West t with" / "lag 10 (R275's)" | the top-10 books hold about 20 days (avg_held 15.5-19.9). A lag of 10 is shorter than the holding period of the books selected | lag 20, with 10 and 40 as sensitivity | cleaner-story |
| 17 | PREREG.md:96-97; run_carry_reselect.py:163-169 | "else SELECTION_HURTS if either" | HURTS needs T1 (code line 164 returns FAILS first). ADDS is checked before HURTS (line 166), so pick1 at t ≤ −2.24 with top10 at t ≥ 2.24 gives ADDS. A pick that loses money (T1 fails) gives FAILS, though it may be far below ew. "Choosing is worse than holding" is never tested | add rows for "pick below ew" independent of T1; order HURTS before ADDS, or report both | cleaner-story |
| 18 | PREREG.md:93 | "NW t ≥ 2.24 (one side; Bonferroni over T2 and T2b)" | 2.24 is one-sided p ≈ 0.0125 per test. HURTS uses the same bar on two more tests (code :163). T1 at 2.0 is unadjusted. The family's α is never written | write α per family (four tests, one-sided), and the bar it implies | neutral |
| 19 | PREREG.md:114-115 | "the stake's shrink s is measured, not" | s is measured on R275's seen data, with a universe picked after R275 was read and the MEXC exclusion made after the replay (PREREG.md:12, :40-43). That is contamination in the universe, which a walk-forward cannot remove | say "measured on seen data, universe chosen with hindsight"; drop "not assumed" | cleaner-story |
| 20 | PREREG.md:117-118 | "a portfolio of rules is preferred to one rule" | not a trial outcome. NEUTRAL does not test a portfolio | delete, or make it a separate trial | cleaner-story |
| 21 | PREREG.md:147-148 | "The eligible set changes in 2024 (the Hyperliquid sets join), so ew changes too." / "Each comparison is within one year's eligible set, so it stays fair." | the pooled T2 subtracts ew of 80 books (2023, binance+gate only) from pick1 and then ew of 240 books (2024-26). The pooled difference mixes universes | report per-year differences; pool only within one universe | cleaner-story |
| 22 | PREREG.md:135-137 | "P(T1) = 0.90" / "π = 0.4 (assumed)" / "raised to 0.30 for T2b" | π has no base rate and the bump to 0.30 has no formula. T1's 0.90 comes from data R275 already read (PREREG.md:12). The chain's own rule (§3) is "P from the base rate, never my own feel" | π from base_rates.py with its reference class; drop the bump or give its formula | cleaner-story |
| 23 | PREREG.md:134 | "**Forecasts** (`registry/forecasts.csv`):" | registry/forecasts.csv has no R541 row. CLAUDE.md requires same-hour entries | write the rows before the freeze | neutral |
| 24 | tests/test_carry_reselect.py:21-30 (load_net at run_carry_reselect.py:73-77) | "test_selection_uses_only_past_days" | the look-ahead test covers only the 2023 decision and pick1. Nothing covers the 2024-26 decisions, the EB posterior or the ew universe change | add the future-shift test at 2024 and 2026, and for top10 and ew | neutral |
| 25 | scripts/run_carry_reselect.py:110-119 and :72-82 | "hold[p1].fillna(0.0)" vs "trailing_t" drops NaN | the PREREG does not say whether the engine writes flat days as 0 or NaN. If NaN, selection t and hold ew use different days | state the engine's convention; assert it | neutral |
| 26 | reading_chain_20261203.md:73 and PREREG.md:58-59 | "which is what `lab.inference.eb_shrink` computes" / "Shrinkage estimators work against cases that are genuinely outstanding" | eb_shrink is a normal-normal posterior with a method-of-moments prior over 560 correlated estimates (lab/inference.py:221-227). Its form matches James-Stein; "computes" the Tweedie result is too strong. The CASI sentence is two reader fragments joined across a bracket (reader_selection.md) | say "same form as"; check the full sentence in the corpus | neutral |
| 27 | reading_chain_20261203.md:70 and :52-53 | "(`BASES`, line 25)" / "the one walk-forward window is R506" | BASES is at stake_kelly.py:24. The same paragraph says R531 is a purged walk-forward (audit_carry_tests.md:120) | fix the line; say "the one walk-forward test of a CME rule" | neutral |
| 28 | reading_chain_20261203.md:69 | "a single scenario (the historical path), which can be easily overfit" | corpus lopez.txt: "a single scenario is tested (the historical path), which can be easily overfit". The quote drops "is tested" | restore the words | neutral |
| 29 | reading_chain_20261203.md:70 | "A size is chosen by its drawdown odds … not by waiting for it to prove itself" | Thorp p.394-395 gives P = x^(2m/s²) (Brownian approximation). "not by waiting" is the chain's inference | label as inference | neutral |

## A. Numbers

Verified (matches the cited source):
- chain:14 passive_kraken FINDINGS:26 (+4.91 at 6 h); gatefill FINDINGS:18-19 (34.9 and 141.8 bp).
- chain:15 SIZING_EVIDENCE:73 (c* = t²/(t²+1)) and :75 (plug-in estimator).
- chain:16 STRATEGY_BOOK:92 (LUNA −85.9%).
- chain:37 base rates (run the script): carry 16 of 29 (55%), flow 1 of 14 (7%), options 0 of 14.
- chain:44-48 table products (121, 55, 41, 29, 6, 2.5) recompute with the stated mid P and value.
- chain:52-53 audit_carry_tests.md:120 and :172; carry.md:111 (rung i); gex.md:35 (arXiv 2109.02776).
- PREREG:17 FINDINGS:3 (212 of 560) and :50 (t 4.27).
- PREREG:27-31 on the 240 kept books: mean 2x +5.26% (median +6.38%); 115 pass; top-10 by 1x t all
  Hyperliquid, K = 20; top-10 half ratio 0.468; ratio of mean halves 0.855; binance+gate mean 2x 3.74%;
  best binance+gate by 1x t L14d th10% K20 (t 5.73, +8.33%); windows 80 (2021-01-22) and 160 (2023-05).
- PREREG:32-43 pre-check: replay vs frozen gives 0.0 difference on 1x, 2x, t, NW t, halves and trades for the three
  kept sets; three pass flags differ (p_rc 0.048-0.050 frozen, 0.051-0.053 replay); MEXC sets off by up to 8.97
  points (1x) and windows 29 days later; docs/provenance/mexc_hist.json lists 1,823 files. All confirmed.
- PREREG:79-80 about 220 rows at 2024-01-01 (221 observed).
- PREREG:106-108 CSCV blocks: 1,225 days / 16 = 76; 2,078 / 16 = 130. Confirmed.
- PREREG:9 "7 OK": 7 tests run, OK.

Not verified:
- chain:69 López 75/75; chain:70 Thorp 58/63; chain:71 BP 62/63; chain:72 maker 68/70; chain:73 ESL/CASI 137/140.
  I did not recount them.
- PREREG:41-42 "1,659 changed, 164 missing" (I did not rehash the files).
- PREREG:69-70 digests: they appear in docs/provenance (klines_1h.json, fundingRate.json), but I did not compare values.

Mismatches: chain:17 (row 1); chain:39 (row 4); chain:72 (rows 2-3); chain:70 "line 25" (row 27);
PREREG:75 (row 11); PREREG:125-126 (row 12); PREREG:127 (row 13 — "≈ 1" holds only at s ≥ ~0.4).

## B. Quotes from papers

- López de Prado: "which can be easily overfit" and "the initial decisions are made on a smaller portion of the total
  sample" are in the corpus (lopez.txt) but not in the reader's quote list. Both verified. Row 28 covers the dropped
  words in the first.
- Brunnermeier-Pedersen: "a large hedge fund finances its trades using several brokers" (corpus 2009, p.10),
  "others also sell and subsequently buy back the asset" (corpus 2005), and Prop. 3 "decreasing in the number of
  predators" (2005) all verified. The chain's Prop. 3 reading is correct. Prop. 2 is missing its condition (row 6).
- Albers et al.: the quoted words exist, but the reader placed the numbers outside the quote marks. The figure is
  unconditional (row 2). "The Market Maker's Dilemma" title: "Dilemma" present in corpus.
- Guéant et al.: "In practice, one should not use a liquidation model that only involves limit orders" (reader_maker.md:100,
  p.6) matches the chain's paraphrase.
- Thorp: "We would expect returns in the future to regress towards the mean" (reader_thorp_rest.md:104) and the
  "fractional Kelly" sentence (split across two reader fragments, :105) are accurate. The inference "the realized
  shrink measures that regression" is the lab's, not Thorp's.
- ESL and CASI: quotes match the reader's list (I did not re-grep the PDFs). The "James-Stein" link (row 26) and the
  spliced "genuinely outstanding" sentence are stretched.
- Stretched in general: the chain uses Thorp (p.394) and BP (Prop. 2) as if their conditions held here.

## C. Design

- Look-ahead in the selection path: none. walk_forward uses `past = net[net.index <= D]` (run_carry_reselect.py:110),
  eligibility, t, EB and the pick all use `past`, and the hold starts after D (:111). CSCV (:188-204) runs on the full
  window but is reported, not used for the verdict. The universe (560 grid, sets, 240 kept after MEXC exclusion) was
  chosen with R275's full data, which is a look-ahead the code cannot test (row 19).
- Eligibility: 180 non-NaN rows (:80-90). Consistent with the PREREG. The 2024 join is correct (221 rows).
- NaN: pre-window NaN is dropped in trailing_t and handled by newey_west_t's calendar gaps (lab/stats.py:12-19). Flat-day
  convention in the engine is unknown (row 25).
- Equal-weight benchmark: ew averages 80 books in 2023 and 240 later (row 21). top10 is ten books of the two Hyperliquid
  sets with K = 20 (the top ten by 1x t all come from the 2023-05 sets), so top10 is close to ten near-copies. T2b
  therefore tests a small difference between near-duplicates.
- Newey-West lag 10: shorter than the top books' hold (about 20 days) (row 16).
- Bonferroni: see row 18. The bar's family and α are not written.
- SELECTION_HURTS reachability: reachable only when T1 passes, and T2 or T2b ≤ −2.24, and neither is ≥ 2.24.
  It is not reachable when the pick loses money (FAILS). ADDS overrides HURTS (row 17).
- T1 power: not supported as written (row 13). At s = 0 power is α; at s ≈ 0.25 it is about 0.5 with NW.
- Four decision dates: the pooled NW t treats 1,369 days as the sample. The independent evidence is four hold years,
  one of which (2023) has only 80 books. Report a by-year sign and a year block bootstrap beside T1.
- CSCV window: from 2023-05-25 for the 240 books (about 1,225 days, blocks ≈ 76) and from 2021-01-22 for binance+gate
  (2,078 days, blocks ≈ 130). The "blocks of about 32 days" in the earlier draft is gone. Confirmed. CSCV ranks by
  in-sample Sharpe (lab/inference.py:54-75). On equal-length windows that matches iid t, so PBO is about the iid
  criterion; if the rule changes to NW t, PBO must be recomputed on the same criterion.
- Reproduction: now strict (2x, halves, trades at tolerance 0 or 0.01). The replay confirms it. Pass flags are reported,
  not required. This is good. The reproduction covers the 1x/2x annual and t, but not the daily rows; R275's daily file
  is not in the repo (results/ holds strategies.csv only), so a daily check is not possible from R275.
- iid t for selection: yes, a problem (row 15). Rank on NW t, or on mean/NW-SE, and show both.

## D. Overclaims

- chain:17 "−0.04 in normal months" (row 1): the source is one pair, and the chain drops the 12-pair median 0.17.
- chain:39 "the books' capacity is $40-100k" (row 4).
- chain:71 "a two-venue carry pair gets no margin netting" (row 5).
- chain:72 "a filled maker order saves the fee gap less about 0.8 bp" (row 2); "2 bp maker" (row 3).
- chain:43 and PREREG:135 P(T1) = 0.55 vs 0.90 (row 7).
- chain:52-53 "the one walk-forward window" while R531 is also walk-forward (row 27).
- PREREG:75 "Measured real costs are 2-3x the 7 bp line" (row 11).
- PREREG:125-127 "1.5 bp" and "Power of T1 ≈ 1" (rows 12, 13).
- PREREG:114 "s is measured, not assumed" (row 19); :117 "a portfolio of rules is preferred" (row 20).
- PREREG:122 "sizes with s = 0 on in-sample evidence" (s = 0 is a zero stake, not an in-sample result).
- PREREG:10 "verifies … every input hash" (row 10); PREREG:66 "dropped before any daily row is read" (row 9).
- PREREG:137 "raised to 0.30 for T2b" (row 22).
- Probabilities presented as forecasts from the base rate when they are assumed: P(T1), π = 0.4, P(s < 0.5) = 0.50 and
  P(PBO < 0.5) = 0.60 (no derivation; PREREG:139-140). Mark them "assumed".

## E. Add before the freeze (most important first)

1. Fill the inputs block, write the sidecar, and only then freeze. Without it the run stops at prereg.verify, and the
   PREREG says it checks hashes it does not check (row 10).
2. Rank on NW t with lag 20 (sensitivity 10 and 40); report both rankings, and recompute PBO on the same criterion (rows 15-16).
3. Fix the verdict: a pick significantly below ew, whatever T1 says, must return HURTS. Set the α of each family and of the
   verdict (rows 17-18).
4. Correct the size arithmetic (1.09 bp, not 1.5). Make power a function of s at 0, 0.25 and 0.5, and measure sd(pick1 − ew)
   on past data now (rows 12-14).
5. A placebo on the same walk-forward: block-permute or sign-flip the daily rows of the 240 books and run the walk-forward
   on them. The null distribution of T1, T2 and s addresses the universe chosen with hindsight (row 19).
6. Add a 3x line and cost-at-size, with the unmeasured venues named as unmeasured (row 11).
7. Report per-year pick1 − ew and top10 − ew, and a year-block bootstrap beside T1. Do not pool T2 across the 80 and 240
   universes (rows 21 and the C section).
8. Write the forecast rows to registry/forecasts.csv with π from base_rates.py and a stated reference class. Drop the
   0.30 bump and the "measured, not assumed" wording (rows 22-23).

Also before the freeze, in the chain page: use 240 books in step 1 and the Section 3 capacity line (rows 4, 8).
