# Critic report on docs/reviews/miss_audit_20261201.md (2026-12-01)

Scope: page as edited (§1 with auditor 2; §3 with the L1 coin-expiry note). Checked against the cited registry rows,
FINDINGS, DEVIATIONS, method rows, the three fail reports, the other-lane and catalogue reports, `data/`, and
`scripts/base_rates.py` (run read-only). No journal folder, no recursive grep over experiments/, no mcp__ or messaging tool.

## Verified correct (no change needed)
- §1 class counts: File 1 G12 C11 P12 M2 R4 D1 X0; File 2 G13 C7 P12 R5 M2 D2 X1; File 3 G8 C9 P16 D1 M3 R1 X4.
  Sums G33 C27 P40 D4 M7 R10 X5 = 126. I also extracted the lane names from the three class lists: 126 unique, no overlap.
  Source: `miss_fail_1.md:54`, `miss_fail_2.md:52`, `miss_fail_3.md:56`.
- §1 base rates from `scripts/base_rates.py`: carry 16/29 = 55%, carry_tradfi 2/7 = 29%, calendar 2/13 = 15%,
  xsec 3/21 = 14%, all 30/156 = 19%. Pass/fail/other 30/126/95 correct.
- §1 catalogue: `miss_151_a.md:139` "Strategies counted: 114", `miss_151_b.md:100` Total 63, so 177. Not found 67 (ch 2-7) and 29 (ch 8-20),
  sum 96 (`miss_151_a.md:143`, `miss_151_b.md:100`).
- §1 "other": `miss_other.md:111-114` states HANGING 7, DONE 35, DEAD 53, total 95. (My own re-count of the table
  flag column gave 4/36/52 over 92 rows, so I could not reproduce the split from the table; the file's own total is what the page uses.)
- §2 power table: all six rows recomputed (P = 1 − Φ(2.0 or 2.8 − S√Y)): 0.39/0.14, 0.73/0.42, 0.50/0.21, 0.93/0.75,
  0.84/0.58, 1.00/0.99. Correct under the normal approximation. Also 0.20 (screen), 0.8% vs 0.26% (FP) arithmetic is correct.
- §3 row count: 18 rows. Quotes checked exact: R204 "Holdout -6.5%/yr t-0.13 at 1x" (`rounds.csv:28`, `ctxslice_v2/FINDINGS.md:3`);
  R351 quote (`rounds.csv:158`); R193/R194 "Per-trade maker gains in raw cells are market exposure" (`rounds.csv:13`);
  "an expected t of 2 takes about 55 years of forward days" (`pitfac_v1/FINDINGS.md:103-104`); R392 "FAIL by a hair" (`rounds.csv:223`);
  R410 quote (`rounds.csv:197`); ctxslice_v1 +39.4% t 3.85 (`ctxslice_v1/FINDINGS.md:19`); montag +24 h t 3.81 (`montag_v1/FINDINGS.md:34`);
  announce fund_freq long +1 h t 3.31 (`announce_v1/FINDINGS.md:21,33`); locked carry "Untested refinements" incl. "altcoin quarterlies" (`locked_carry_v1/FINDINGS.md:123`).
- §3 L1 data: `data/coinm_1h` has quarterlies for XRP 26 files, BNB 26, LINK 22, ADA 22, LTC 21, DOT 21, BCH 21, SOL 11 (incl. one PERP each).
  R335 is Binance BTC/ETH only (`rounds.csv:151`). The new note is right: ADA, BCH, DOT, LINK and LTC end at `_250926`; BNB, XRP and SOL run to `_261225`.
  Spot for the same 8 alts is in `data/spot_1h/` (2018-2026-09-30).
- §3 liquid staking: grep over `registry/rounds.csv`, `registry/methods.csv`, `docs/reviews/open_questions.md` with stETH, Lido,
  liquid staking, LST, restaking, withdrawal, redemption, EigenLayer, Rocket Pool, cbETH, weETH, staking: no round or method row
  covers redemption queues. Near misses only: `methods.csv:74` (peg ladder with wBETH and BNSOL depeg episodes, event study),
  `methods.csv:412-413` (LIT stake for LLP), `methods.csv:388` (sUSDe yield as benchmark), `rounds.csv:234` (staking component of a Lighter book).
  So "no round, no method row" is correct for the queue itself, but the page should name `methods.csv:74` as the nearest row.
- §4 script citations: `scripts/build_daily.py:25` lists upbit_hist, bithumb_hist, coinmetrics, defillama; `pitfac_factors.py:11`
  and `run_mlrank.py:114` use upbit_rel; `scripts/README.md:27` names deribit_perp_trades for R522 (close enough).
- §5 P × mid ÷ h arithmetic: L1 151, D1 29, E1 28 (27.5), S1 17, N1 13. Correct.

## ERRORS

Each row: page line; source with exact quote; direction (F = favourable to the page's story, C = cleaner story).

**E1. §2 lines 45-48, "A modest real edge is missed by any single test … Sharpe 1 on three years clears t 2.8 one time in seven. Lowering the bar does not rescue it cheaply."** Direction: C.
The page's own table (line 34) gives P(t ≥ 2.0) = 0.39 for that same edge, against 0.14 at 2.8. The bar used to make it look invisible is 2.8,
which is not the bar most lanes use. The lab's own decision bars are t ≥ 2: `rounds.csv:170` (R371) "NW t >= 2 at 1x"; `rounds.csv:` R270 "t >= 2". At t ≥ 2 a single test on three years already has 39% power at a 2.3% false-positive rate.
The screen comparison (20% power, 0.8% FP) is worse than that single t ≥ 2 test on both counts. The sentence "lowering the bar does not rescue it" is therefore inverted: the bar was already low enough.

**E2. §2 title and line 31 "a big edge does not hide from a test"; line 43-44 "An edge that size reads t ≥ 2.8 within a year more often than not".** Direction: C (overstated).
Line 38 of the page's own table: Sharpe 3 over 1 year gives P(t ≥ 2.8) = 0.58, i.e. a Sharpe-3 year is missed 42% of the time at that bar. Sharpe 2 over 1 year is missed 79%.
§2 lines 54-55 (R275 blind spot, R516) and §6 "A big edge does not hide from a test" contradict the title: the page's own examples are big edges hidden from the tests that were run.
The power table is also iid (page §7.2 admits this), with no tail or rare-event term, so it does not cover "big but rare" or "big but short-lived" edges.

**E3. §2 lines 42-44, R525 as the breakthrough-sized example.** Direction: C.
`registry/rounds.csv:305` (R525): "RUNNING,PENDING". The 4.3 is in-sample: `experiments/gap_breadth_ext_v1/DEVIATIONS.md:7` item 1 says "What the author has seen in this window was incomplete, in the favourable direction", and item 5 (line 48) gives "Through 2026-09-29: +7.47%, Sharpe 4.34". Using the Sharpe of a book chosen on the same seen window as the power input is selection-biased upward. The page does not say so.

**E4. §2 lines 52-53, "The lab's one breakthrough came from a venue rule no one had compared (Kraken's floorless funding, R507/R508)."** Direction: C.
`rounds.csv:287` (R507): "RUNNING,PENDING". `rounds.csv:288` (R508): "RUNNING,PENDING". Neither has a result. Calling it "the breakthrough" in a page about what the lab may have missed presents an unresolved test as a finding.

**E5. §2 lines 54-55, "R516 found the listing-phase carry there."** Direction: C.
`rounds.csv:296` (R516): "RUNNING,PENDING", "M557 gate 0", "descriptive" spreads only. It has not found anything decided.

**E6. §3 line 81, "the room's 'most likely false negatives' were all followed up."** Direction: C.
Line 80 and §7.1 (line 120) say only 18 claims were checked, and about 30 ranked candidates were checked by registry search. `miss_fail_1.md` top-8 item 2 (rnfade_v1): "A resting maker entry at the level (M232) is the untested route" and item 3 (clockflow_v1): "The 2020 bars are reserved and unread". Neither is in the 18-row table. "All" is not supported.

**E7. §3 line 73, row "Crypto factors 'not found'" counted among the 14 closed.** Direction: C.
- `rounds.csv:101` (R282, PARTIAL): "pass ['age', 'vol_mcap']" and RC survivors include 'size 24h', 'size 72h', 'size 168h', 'age 24h'. So size and age were not "not found"; the row cites R282 as a negative.
- `rounds.csv:46` (R222): "Holdout unread."; `rounds.csv:61` (R238): "Holdout not read."
- The row has no status word.
So the holdouts of two of the seven cited lanes were never read. The row is not closed.

**E8. §3 line 70, "settlelit_1h_v1 t 1.64 on 30 coin-days | R364 runs it forward (`registry/rounds.csv:165`) | followed up".** Direction: C.
`rounds.csv:182` (R387): "settlelit_1h_v1", status "DONE,NULL" (Binance 1 h settlements, NULL). R364 (`rounds.csv:165`) is the forward of R363 (`rounds.csv:164`, settlelit_v1) on Binance's live predicted rate, per its own text "R363's Lighter settlement scalp forward". So the forward lane is not the NULL that the page names. The NULL is not followed up by the cited row.

**E9. §3 line 72, "deribitgap_v1 secondary book +4.52%/yr, t 7.02 | it is card A2's book | in use".** Direction: C.
`docs/strategies/STRATEGY_BOOK.md:61-69` (card A2): "Le net de 2026 est d'environ 0 une fois les jambes de prix comptées"; the current-engine evidence is "+4,4 %/an à 1x, t 6,69" (R525), and "+4,52 %, t 7,02 sur R519" is an older PREREG citation; "Décision: R521 vers le 22-12 et le 06-01 … pas de mise sur R521 seul". The page omits the 2026 result near zero and the decision date. "In use" is also not one of the three statuses the page's 14-closed count uses.

**E10. §3 line 67-68, flow72 and R198: omitted open lead.** Direction: C.
`rounds.csv:17` (R198) notes: "+104% over 457 days, Sharpe 1.05, max DD 47%; positive at 3x and every hedge. top_vs_crowd alone t2.72 (reported, not decided)." The row says only "R198 read the holdout (NULL)". The R200 forward is "REGISTERED,PENDING" (`rounds.csv:22`), and R199 was "ABANDONED" (`rounds.csv:21`). "R200 runs forward" overstates the status. The top_vs_crowd t 2.72 lead is not in the page at all.

**E11. §3 line 67, intrars / C17 row: omitted PASS in the same reserved batch.** Direction: C.
`rounds.csv:223` (R392) notes: "GLT PASS: +0.73/+0.11/-0.51 %/yr at 1x/2x/3x, NW t 2.26, p 0.012 (below cash). C17 FAIL by a hair: 128 days Jul-Dec 2020, +86.2/+52.2/+18.2 bp/day, t 3.04, p 0.0012 vs alpha 0.001; 10 best days = 94% of 1x net." The page quotes "FAIL by a hair" and omits (a) the GLT PASS on a different rule in the same row, and (b) that C17's reserved t was 3.04, with the 10 best days carrying 94% of net. "Forward R371 runs it" (`rounds.csv:170`) is "REGISTERED,PENDING", not running.

**E12. §3 line 76, M463 ex-dividend "This is a rule disagreement across venues, the breakthrough's class. Blocked … on a dividend calendar … open, blocked on a cheap fetch".** Direction: C.
`registry/methods.csv:370` (M463) note: "Seo et al. (arXiv 2610.22839; 5 Binance ex-dates, 6-22 bp) call the leg 'not an arbitrage net of fees'." and "if every lab-tradable venue credits the dividend (Binance and most MEXC events do), the trade does not exist: NULL." The page omits the published statement that the leg is not an arbitrage net of fees. `miss_151_b.md` item 1 repeats the Seo et al. issue, so the room had it. Calling it "the breakthrough's class" without it is cleaner than the source.

**E13. §3 line 78, "EEA ETP premium to NAV (M491) | queued since October, never run | open".** Direction: C (makes the queue look actionable).
`registry/methods.csv:398` (M491): status "BLOCKED", "No free intraday ETP quote or iNAV source identified", "Blocked on data: buying intraday ETP quotes needs the owner", and a Federal Reserve note of "0.1% median absolute crypto-ETP premium in 2024" (low prior). The E1 row in `open_questions.md:41` repeats "queued". The page's "open" hides the block and the low prior.

**E14. §5 line 97 and line 106, L1 "the eight altcoin quarterlies" and "Value ranges are assumed".** Direction: F (internal inconsistency favouring L1).
The new §3 note (line 75) says only BNB, XRP and SOL list through 2026-12-25; five of eight end at 2025-09-26. The table still counts eight coins and the same 200-2,000 €/yr range, and the P × mid calculation is unchanged. With three coins the capacity and value fall; the table should be recomputed or the range explicitly cut.

**E15. §5 line 101 and §5 line 108, N1 "P used 0.05" and "N1 moves down. Its P is the lowest".** Direction: F (changes the second pick).
`docs/reviews/open_questions.md:33` (N1): "Choice prior 0.05 (xsec Laplace 0.17, cut because the family's own composites failed twice on gross; assumed)." The page's method (CLAUDE.md, chain step 2, which the page cites) is "P from the family's base rate (`scripts/base_rates.py`), never my own feel". The base rate is 3/21 = 14% (Laplace 0.17). The override to 0.05 is a hand cut, labelled assumed, that the page does not disclose as an override. At 0.14 N1 scores 0.14 × 2,100 / 8 ≈ 37, above D1 (29) and E1 (28). The second pick (D1 over N1) depends on the override. The page says "its P is the lowest" as if it were a base-rate fact.

**E16. §5 line 97 and line 104, L1 P = 0.55 from the carry family, "in the family that passes most".** Direction: F (reference-class error).
The product is a dated-futures locked-to-expiry carry. The dated-futures rows are all non-passing: `rounds.csv:120` (R301) NULL; `rounds.csv:148` (R327) "PARTIAL … 0 terminal outcomes"; `rounds.csv:149` (R328) "small conditional margin, actual net unknown", PARTIAL; `methods.csv:308` (M244) PARTIAL. The 55% comes from cross-venue funding books (page §7.4 admits this). The class-appropriate base rate is nearer 0 of 4 decided dated-futures rows. L1's P is therefore set from the wrong family, and the page's "passes most" argument uses it.

**E17. §3 line 75, "R335 ran Binance BTC/ETH only … open, data held".** Direction: C (omits the 2026 result).
`rounds.csv:151` (R335): "2026 no lock: offer never 3% over T-bill". The page's value range (200-2,000 €/yr) for a lock product ignores that the lab's own measurement found zero locks in 2026. Also `rounds.csv:191` (R405, ABANDONED) and `rounds.csv:192` (R406, RUNNING) show the BTC/ETH version is already in forward paper on Deribit. The page does not mention either. That is the first thing a reader of "L1 is open" should know.

**E18. §4 line 26 "10 of 56 … 5 feed … 5 are pilots or rebuild copies", and §4 lines 87-92.** Direction: neutral (arithmetic).
The bullets list 4 names feeding the daily panel plus deribit_perp_trades = 5 feeders, and 4 pilot/rebuild names (kraken_probe, orb_index_pilot, coinm_1h_v2, mexc_hist_end18_rebuild). That is 9 items, not 10. I could not verify "10 of 56" without a recursive grep over experiments/, which I am not allowed to run.

**E19. §4 line 90, "Open question K1 … (`open_questions.md:39`)".** Direction: neutral (wrong line).
K1 is at `docs/reviews/open_questions.md:43`. Line 39 is the D1 ex-dividend row.

**E20. §3 line 54-55 and §2 line 49 "R275 could not enter … R516 found …" and §2 "The lab's one breakthrough".** Already covered in E4-E5.

## WEAK POINTS (not errors, but the reader needs them)

W1. **Auditors did not read PREREG or DEVIATIONS.** `miss_fail_1.md` (counts section, near line 64): "Not read: PREREG and DEVIATIONS files for every lane"; `miss_fail_2.md` (counts section): "No PREREG was read for any lane." The page §7 does not say this, yet the P class (40 of 126) is about power, and "Power not stated" is noted for most FINDINGS in `miss_fail_1.md` and `miss_fail_3.md`. So most P labels are the auditors' reading of a missing number, not a measured power. The page should say so.

W2. **Catalogue reading depth.** `miss_151_a.md:10`: "for the stock, ETF, bond, index and volatility chapters, I read the opening paragraphs of each strategy (about 4 lines each), not the full formula sections." The page says the catalogue was "read in the arXiv Spanish edition 1912.04492" with no depth. Under CLAUDE.md rule 6 (read in full), this is a gap the page should name.

W3. **"About 6" S/A with crypto analogue and forced payer (§1 line 25)** is not derivable from the reports. Not-found S/A counts are 16 (`miss_151_a.md` by-code: S 2, A 9; `miss_151_b.md:96-97`: S 1, A 4). The "about 6" is an unshown filter.

W4. **Power and iid.** §7.2 says serial dependence lowers the effective sample. The more important gap is that the table ignores the selection effect of choosing the book after seeing it (E3), and the rare-event case where the iid normal approximation is poor.

W5. **Stale data path and status.** `experiments/locked_carry_v1/PREREG.md:63` cites `data/binance_spot/{BTC,ETH}USDT.parquet`, which does not exist in the repo; altcoin spot is in `data/spot_1h/`. `methods.csv:308` (M244) still says "matched alt spot history incomplete" and "no matched alt history or actual expiry exit". The data are now present (checked: 2018-2026-09-30), so "data held" is right, but the registry row is stale and the page does not reconcile it.

W6. **Top pick is not robust to the stated ranges.** With the page's own ranges, L1 low = 0.55 × 200 / 4 = 27.5, D1 high = 0.29 × 1,500 / 8 = 54, E1 high = 50. L1 wins at midpoints only. The "pick" is a midpoint result and should be stated that way.

W7. **§6 proposed rule 5 "G and M close an idea".** Several G/M lanes are labelled "Maybe" by their own auditors (e.g. `miss_fail_2.md` delist_v1 "Maybe, for one logged variant only"; dvolbeta, closeclock). The rule as written closes them without the caveat.

W8. **§6 "room hygiene" claim.** It states the permission classifier denied `send_message` and `archive_session` and that nothing was sent. I did not verify the room logs; I only note that the claim is unchecked here.

W9. **Method of the 14-closed count.** The 14 includes row 72 ("in use", not closed), row 73 (unread holdouts, E7) and row 70 (wrong round, E8). Counting only rows with a clean closing observation gives about 11 of 18. The page should restate the number.

W10. **§3 "faded, not hanging" for minflow (line 62).** The quote is accurate (`minflow_v1/FINDINGS.md:15`), but the same FINDINGS line says +2.7 bp/trade net at Lighter's zero fee over 2024-2026 and that MEXC's web cost is the reason it loses. "Faded" is the right word only for the 2025-07+ window and for the MEXC cost. The page should say which.

## VERDICT

The arithmetic is largely right: the class counts (126 unique lanes, G 33 · C 27 · P 40 · D 4 · M 7 · R 10 · X 5), the base rates, the power table, the catalogue totals, the coin-by-coin COIN-M data note and the liquid-staking absence all check out against their sources. The problem is the story built on them. Several of the page's cleanest claims are contradicted by the registry rows it cites: the "breakthrough" (R507/R508, R525, R516) is RUNNING with no decided result; the 14 closed claims include an unread holdout (R222, R238), a cited negative that is partly a pass (R282), a wrong round (R364 for R387) and an in-use book with a near-zero 2026 net (card A2); and the "all false negatives were followed up" sentence is unsupported when only 18 claims were checked. The §2 argument that a big edge "does not hide from a test" is overstated by the page's own table (Sharpe 3 over one year is missed 42% at t 2.8), and the modest-edge case uses a 2.8 bar that the lab does not use, where the same table gives 39% at t 2.0. The §5 choice is not stable: the N1 P is a hand override of the base rate (0.05 against 0.14), and that override is what keeps D1 second; L1's P uses the carry family rather than the dated-futures rows, all of which are non-passing; and L1 still counts eight coins after the page itself found that five have no 2026 expiries. Before this reaches the owner I would (1) restate §2 with the t 2.0 row and drop "does not hide", (2) relabel R507/R508/R516/R525 as running, (3) remove "all followed up" or list the unchecked top-8 items, (4) correct the R364/R387, M491 and card A2 rows, (5) recompute L1 on three coins with the dated-futures base rate and show N1 at the base rate, and (6) add the auditors' PREREG non-reading and the catalogue reading depth to §7.

Scratch: no files were written under the repo except this report. Two temporary files I had created in /tmp during the first pass (/tmp/x and /tmp/null) were removed.
