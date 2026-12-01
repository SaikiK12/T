# Room audit: lanes in "other" (95 lanes, 2026-12-01)

Scope: the 95 lanes in `audit_other.txt`. Read only each lane's `FINDINGS.md`, `PREREG.md` and `DEVIATIONS.md`, plus `registry/rounds.csv` and this list's round ids. No journal folder was opened. No experiment or script was run.

Flags: **HANGING** = a positive or promising number with a written next step that was not done. **DONE** = the next step was followed up (a later round exists, possibly still pending). **DEAD** = nothing promising, or a null, a failed input, or engineering only.

Legend for "followed up by": "pending" means the later round is registered or running, not yet decided.

## Table

| lane | round | family | kind | main number | next step written (path:line "…") | followed up by | flag |
|---|---|---|---|---|---|---|---|
| accounting_v1 | R264 | infra | DATA_PASS (measurement) | exposed share 0, 0 episodes | not stated | n/a | DEAD |
| adlstress_v1 | R487 | vaults | PARTIAL (risk bound) | S1 bound 29.35% of book capital at 2x for R278 A (`FINDINGS.md:4`) | not stated as a signal; line 100 "it would need Hyperliquid hourly data that is no longer served" | none (risk item, not a signal) | DEAD |
| atlas_tape_v1 | R386 | micro | NULL (gate 0) | best validation t 4.21 vs placebo p95 5.25 (`FINDINGS.md:3-5`) | not stated | R349 covered the same flow area | DEAD |
| atomic_v2_routes_v1 | R425 | infra | BLOCKED_ACCESS | HTTP 403 on probe (`FINDINGS.md:1-4`) | not stated | none | DEAD |
| book_costs_v1 | R404 | infra | PARTIAL (measurement) | 29 of 40 required three-venue snapshots (`FINDINGS.md:3`) | not stated | input to M469 | DEAD |
| boroslock_v1 | R412 | carry | DATA_PASS (LOCK_HOLDS, margin over T-bill thin) | 67 markets, 3,250 entries (`FINDINGS.md:3,8`) | `FINDINGS.md:40` "The forward lane must log every missed hour." | R413 boroslock_fwd RUNNING (pending) | DONE |
| carry_cost_qualification_v1 | R401 | infra | PARTIAL (source body incomplete) | 2 MiB cap reached, no metadata | not stated | R402 | DEAD |
| carry_execution_v1 | R417 | infra | ACCOUNTING_PASS (engineering) | 24 size/cost groups, 36 invented worlds | `FINDINGS.md:125` "the native completion/accounting verdict" (no economic step) | none | DEAD |
| carry_targeted_costs_v1 | R402 | infra | PARTIAL (source timeout) | 2 conditional entry-book costs | `FINDINGS.md:21` "No retry" | R404 | DEAD |
| carrycost_hist_v2 | R500 | carry | COST_OK (registry PENDING) | C14 +7.97%/yr at recorded book cost vs +9.79% at flat 7 bp (`FINDINGS.md:3-8`) | `FINDINGS.md:66` "What is still open: funding actually credited; transfers; outages; maker fills (R498 reads 2026-12-01)" | R498 gatefill_fwd (MAKER_ROUTE); R390 forward pending | DONE |
| cmecarry_v2 | R502 | carry | CARRY_WEAK (below hurdle; a fail) | +2.89%/yr, NW t 3.19, hurdle 4.13%/yr; -1.19%/yr at 2x (`FINDINGS.md:3-7`) | `FINDINGS.md:7` "No forward paper lane is earned." | R506 cmeterm_grid_v1 GRID_WEAK | DONE |
| cmelead_v1 | R370 | events | INCONCLUSIVE (lag not present) | 0 of 24 gas and 1 of 21 crude trades pass the lag filter (`FINDINGS.md:4-5`) | `FINDINGS.md:89` "a CME-side follower ... (a new row in the queue)" | not done | DEAD |
| cmeterm_grid_v1 | R506 | carry | GRID_WEAK (a fail) | +2.42%/yr at 1x, NW t 0.79, SPA p 0.133 (`FINDINGS.md:3-6`) | `FINDINGS.md:7` "No forward paper lane and no capital study are earned." | none | DEAD |
| continuation_control_v1 | R323 | infra | PARTIAL (paper accounting) | policy replays; no return number | not stated | none | DEAD |
| dated_carry_v2 | R328 | carry | PARTIAL (conditional) | 162 of 216 scenarios calculable; 54 ETH top-book failures (`FINDINGS.md:1-6`) | not stated | none | DEAD |
| delay_v1 | R213 | flow | NULL (registry DONE NULL) | A +12.10 to +11.99 bp/day at d=1 (`FINDINGS.md:` registry notes) | not stated | none | DEAD |
| depth_quotes_v1 | R314 | infra | PARTIAL (input) | 43/144 full-depth vs 9/144 top-level rows | not stated | R316 / R317 (input work) | DEAD |
| dexvault_v1 | R446 | vaults | gate 0 CONTINUE (both books) | excess +6.8 at 2026 level, sd 0.080% (`FINDINGS.md:61`) | `FINDINGS.md:61` "EARNED at 90 days ..." | R446 itself RUNNING (pending gate 1) | DONE |
| dvolvrp_v1 | R411 | options | DATA_PASS (measurement, not a trade) | DVOL minus next-30d RV: BTC +8.15 vol pts, NW t 5.50; halves +3.8 / +1.1 (registry R411) | `FINDINGS.md:41` "It is not a trade by itself." | R409 vrpsell_v2 NULL (net -12.2 bp/wk, t -1.27); R385 NULL | DONE |
| eea_execution_v1 | R421 | infra | REGISTERED / engineering | 144 fixed cost scenarios; 0 fills | `FINDINGS.md:1` "real carry remains unproved" | none | DEAD |
| eea_pair_capture_v1 | R419 | infra | REGISTERED (raw capture) | no economic result | not stated | R421 | DEAD |
| equations_v1 | R310 | infra | INCONCLUSIVE | 12 policies, zero prospective evidence (`FINDINGS.md:4-5`) | not stated | R311 | DEAD |
| equations_v2 | R311 | infra | INCONCLUSIVE | stressed net does not pass (`FINDINGS.md:1-3`) | not stated | none | DEAD |
| fee_routes_v1 | R317 | infra | PARTIAL (cost) | altcoin hurdles 44.89-56.15 bp at 1x | not stated | none | DEAD |
| flow72_fwd | R199 | flow | ABANDONED (data gate failed) | no statistic | `FINDINGS.md:2` "Superseded by flow72_fwd2 (R200)." | R200 flow72_fwd2 PENDING | DONE |
| flow_hl_v1 | R448 | flow | gate 0: book A CONTINUE, book B NULL | A 1x mean on Hyperliquid > 0 (`FINDINGS.md:3-5`) | gate 1 rules in PREREG (futility at 90, PASS at 365) | RUNNING (pending) | DONE |
| flow_hlstock_v1 | R451 | flow | gate 0: both CONTINUE | 1x mean daily net on xyz > 0 | `FINDINGS.md:13` "Whether the signal itself holds is still open: R200's own forward and this lane's gate 1 decide." | RUNNING (pending) | DONE |
| funding_prefix_v1 | R322 | infra | PARTIAL (API cash unknown) | 216 products audited | not stated | none | DEAD |
| funding_values_v1 | R315 | infra | PARTIAL (input) | 144 matched rows; 0 joint references | `FINDINGS.md:8` "No funding cash is scored." | R316 | DEAD |
| gap_breadth_ext_v1 | R535 | carry | WEAK (a fail by the frozen rule; registry PENDING) | +0.82%/yr at 1x, NW t 0.25; ten-pair row -0.46%/yr (`FINDINGS.md:15,20`) | `FINDINGS.md:68` "## What follows": WEAK, "the cards gain the numbers; no rule changes" | R527 forward from 2026-11-25 (cited at `FINDINGS.md:76-78`) | DONE |
| gatefill_fwd | R498 | infra | MAKER_ROUTE (final; registry still RUNNING) | resting order saves about a quarter of crossing both legs on Gate (`FINDINGS.md:1-2`) | `FINDINGS.md:50` "Q5 stays parked until a liquid-venue maker measurement exists." | none; Q5 (Binance top-50 maker) not done | HANGING (low) |
| gatemaker_v1 | R497 | infra | LEVER_HOLDS | resting order cost at most half a taker's on Gate (`FINDINGS.md:4-5`) | `FINDINGS.md:100` "What follows (frozen rule)" | R498 gatefill_fwd | DONE |
| hft_ofi_v1 | R534 | micro | BELOW_TAKER_COST (a fail; registry PENDING) | next-second move 10-40x below taker fee (`FINDINGS.md:1`) | not stated | none | DEAD |
| hftlead_v1 | R367 | micro | INCONCLUSIVE (1 usable day of 3 needed) | 65% coverage on 10-30 (`FINDINGS.md:1-4`) | not stated | R369 eventlag_fwd REGISTERED | DEAD |
| hlspot_carry_v1 | R444 | carry | NULL at gate 0 (registry DONE NULL) | 1x excess below the 4% hurdle (`FINDINGS.md:1-4`) | not stated | R445 | DEAD |
| hlspot_pm_v1 | R445 | carry | gate 0 CONTINUE | HYPE ~+10.9%/yr, BTC ~+5.2%/yr per slot | `FINDINGS.md:49` "EARNED at 90 days (t ≥ 2.0)" | RUNNING (pending) | DONE |
| hlvaultsel_v1 | R450 | vaults | NULL (registry DONE NULL) | 1x book -23.2%/yr, excess -27.2 pts, t -2.26 (`FINDINGS.md:1-4`) | not stated | none | DEAD |
| impact_v1 | R262 | infra | DATA_PASS | impact 0.4-1.4% of validation net at $10k | `FINDINGS.md:77` "No book has passed gate 1 ... the forward lanes are the test." | R215 / R218 pending | DONE |
| jlphedge_v1 | R449 | vaults | gate 0 CONTINUE (both books) | JLP +43.9% (2024), +16.2% (2025), +5.6% (2026 to 11-10) (`FINDINGS.md:7`) | gate 1 at 90/180 days (PREREG) | RUNNING (pending) | DONE |
| levcarry_v1 | R280 | infra | DATA_PASS (measurement) | safe leverage 1 on every book | `FINDINGS.md:4` "Pre-committed action: the forward lanes stay at 1x." | applied to R278/R279 | DONE |
| level_probability_v1 | R330 | charts | PARTIAL (NULL_INACTIVE) | declines all 178 validation opportunities; 0 PnL | not stated | R333 | DONE |
| level_probability_v2 | R333 | charts | NULL (4 of 5 checks fail; gross edge real, costs take all) | gross +18.1 bp/day, t 4.84; at 1 bp a side +16.1, t 4.30 (registry R333); 1x net V0P1 +0.19 bp/day, t 0.05 | `FINDINGS.md:111` "No follow-up lane has been started."; `FINDINGS.md:113` "a frozen forward paper lane on a zero-fee API venue ... That needs the owner's go, and an API route the owner does not have today." | R336 (forward dropped); R337 NULL | HANGING |
| levels_lighter_v1 | R337 | charts | NULL (4 of 5 checks fail) | gross +12.2 bp/trade; 1x +6.0; break-even 6.1 bp a side | `FINDINGS.md:74` "R336's forward lane (task 130) is dropped." | none | DEAD |
| levels_mexc0_v1 | R336 | charts | PARTIAL in registry; effectively NULL after audit | PZ_SUM 1x +147.8 bp/day t 2.85; at the API fee (8 bp a side) t 0.12 (audit F3, `FINDINGS.md:~112-115`) | `FINDINGS.md:99` "A frozen forward paper lane on MEXC's zero-fee perps"; `FINDINGS.md:117` "The 'Next' section above is withdrawn." | forward dropped (`FINDINGS.md:118`); R337 NULL | DEAD |
| lighter_roll_fwd | R389 | carry_tradfi | ABANDONED (0 steps traded) | none | not stated | none | DEAD |
| lighter_trade_contract_v1 | R427 | infra | SAMPLED_ROLE_CONTRACT_PASS | 219/219 transitions match | `FINDINGS.md:29` "M441's untested participant-flow work can use this sampled qualification" | R433 lighter_flow_v1 NULL (M441) | DONE |
| linstart_v1 | R485 | events | INSUFFICIENT (4 priced events, floor 20) | mean short +7.35% over 21 days, null explains most of it (`FINDINGS.md:35`) | not stated | none | DEAD |
| litpoolsel_v1 | R452 | vaults | NULL (registry DONE NULL) | excess +3.2 pts/yr, NW t 0.33 (`FINDINGS.md:` header) | not stated | none | DEAD |
| llpstake_v1 | R447 | vaults | gate 0 CONTINUE | excess +6.0; expected t 2.6 at 90 days | `FINDINGS.md:50` "EARNED at 90 days then has ..." | RUNNING (pending) | DONE |
| locked_carry_mechanics_v1 | R407 | carry | DATA_PASS (mechanics on invented inputs) | 81 exact cash-ledger matches; 9 unknown exit cash | not stated | none | DEAD |
| locked_carry_v1 | R335 | carry | USEFUL (registry DATA_PASS) | BTC 9.47%/yr vs T-bill 3.39%; excess +6.08 at 1x, +5.08 at 3x; positive 5 of 6 years at 2x (`FINDINGS.md:3-4`) | `FINDINGS.md:123` "Untested refinements: early exits ..., rolls before expiry, and altcoin quarterlies."; `FINDINGS.md:130` "Proposed, not started (the owner decides): 1. A live offer board ..." | R405 ABANDONED (FRED User-Agent bug); R406 lockcarry_fwd2 RUNNING (Deribit only); R412 boroslock DATA_PASS. Refinements and offer board not done | HANGING |
| ltwknd_v1 | R465 | calendar | PARTIAL | A +41.3 bp net 1x (p 0.005); B p 0.53; C -1.3 bp (`FINDINGS.md:3-5`) | `FINDINGS.md:53` "R463 (xyz) and a Lighter forward lane, on fresh weekends, decide." | R467 ltwknd_fwd RUNNING; R530 xyzbal_fwd RUNNING | DONE |
| m090_content_v2 | R374 | infra | DATA_PASS (engineering) | 0 eligible forecasts | not stated | none | DEAD |
| m090_publication_v1 | R373 | infra | ABANDONED | none | not stated | R374 | DEAD |
| maker_pilot_v1 | R426 | micro | negative conditional pilot (registry PENDING) | 219/219 role matches (R427) | not stated | R427 | DEAD |
| metrics_archive_qualification_v1 | R403 | infra | DATA_PASS (source) | 4 HTTP 200; checksums match | not stated | none | DEAD |
| minflow_v1 | R349 | micro | PASS at gate 0 on seen years (registry PARTIAL; misrecorded) | pick flow_fade_k5_h5: stat 4.80 vs null p95 3.28, SPA 0.001; validation 1x net +2.69 bp/trade (`FINDINGS.md:3`; registry R349 notes) | `FINDINGS.md:17-18` "What the pass earns (frozen in the PREREG): a forward paper lane on Lighter's own recorded quotes, with a new id frozen before its first day"; `FINDINGS.md:109` "Lighter's own quotes ... are the forward lane's first measurement" | no Lighter forward lane is registered (no registry row). R351 widened to nine coins: all 1x -2.14 bp/trade, t -2.88; 2025-07..2026-09 gross -0.57 bp/trade | HANGING |
| mlaudit_v1 | R305 | xsec | NULL (registry) / label "unexplained" | GBM h7 no-age +56.1 bp, t 4.06 | `FINDINGS.md:94` "Audit, still open: missingness of OI and positioning as a feature" | R332 mlrank_v3 NULL: pick nets -16.5 bp/day, t -1.02 on complete metrics | DONE |
| mlrank_v1 | R299 | xsec | PARTIAL (leak; invalidated) | +55.4 bp/day, t 4.02 on leaky inputs | `FINDINGS.md:97` "R304 measures it." | R304 | DONE |
| mlrank_v2 | R304 | xsec | PARTIAL (pick passes all checks) | valid +58.9 bp/day, t 4.21; 2x +56.8 | `FINDINGS.md:4-6` "needs an explanation before it gets a batch slot or a forward ticket" (approximate line) | R305 (unexplained); R332 refutes on complete metrics (NULL) | DONE |
| ops_takeover_v1 | R420 | infra | engineering | none | not stated | none | DEAD |
| owner_acceptance_v1 | R320 | infra | PARTIAL | variance-only; dependent-null 12/10% vs 5% nominal | `FINDINGS.md:48` "net-profit forecasts remain untested" | none | DEAD |
| pair_quotes_v1 | R312 | infra | PARTIAL (input) | 12/12 rows | not stated | R313 / R314 | DEAD |
| paired_execution_v1 | R319 | infra | PARTIAL | 132 cost tiers; 44 eligible | not stated | R415 (paper) | DEAD |
| paper_account_v1 | R318 | infra | PARTIAL | 72 held deadlines, 432 size cases | not stated | R415 paperacct_fwd RUNNING | DEAD |
| paper_priority_v1 | R422 | infra | engineering | none | not stated | none | DEAD |
| participant_capture_v1 | R428 | infra | REGISTERED (blocked by jurisdiction) | stream did not collect | `FINDINGS.md:111` "M441 remains UNTESTED" | R433 lighter_flow_v1 NULL | DONE |
| path_response_v1 | R400 | micro | REGISTERED / BLOCKED (prepare) | none | `FINDINGS.md:94` "A follow-up would be a new lane id with its own frozen coverage rule." | none | DEAD |
| pitfac_v1 | R282 | xsec | PARTIAL (age and vol_mcap pass gate 0) | age net 1x +3.9 bp/day, book t 0.68; rank IC 18 of 27 beat RC (`FINDINGS.md:4-9`) | `FINDINGS.md:102` "1. Forward paper lane: earned, not built yet."; `FINDINGS.md:15` "A pass earns a forward paper lane ... and age and vol_mcap become eligible for the reserved 2020 batch" | none; reserved batch 3 (R392) used C17, M319 and GLT only | HANGING |
| propfirm_v1 | R202 | portfolio | PARTIAL (descriptive) | top-vs-crowd 88% pass in model (real rate 7% paid) (registry R202) | `FINDINGS.md:6` "The forward test (R200) decides." | R200 PENDING | DONE |
| reserved_batch1 | R286 | reserved | 1 PASS (C14), 5 FAIL, 4 UNREADABLE (registry RUNNING/PENDING; misrecorded) | C14 binance+gate carry PASS | `FINDINGS.md:125` "The forward lane C14 earns. It is not built or registered yet; that is the next step." | R390 xfund_bg_fwd RUNNING; R498; R500 | DONE |
| reserved_batch3 | R392 | reserved | GLT PASS (+0.73%/yr, below cash); C17 FAIL (p 0.0012 vs 0.001); M319 FAIL | C17 t 3.04 on 2020 (`FINDINGS.md:5`) | `FINDINGS.md:99` "C17 at today's costs remains unproven." ; `FINDINGS.md:100` R371 "is the decider" | R371 usopen_fwd REGISTERED (pending) | DONE |
| rollcarry_v1 | R478 | carry_tradfi | PARTIAL | +10.52 pts/yr over 13-week bill, NW t 1.68; +10.16 at 2x (`FINDINGS.md:12`) | `FINDINGS.md:12` "a PARTIAL with a positive 2x excess earns a forward paper lane under a new id" | R480 futroll_fwd RUNNING | DONE |
| seesaw_v1 | R219 | xsec | NULL (registry DONE NULL) | next-hour quintile spread +1.45 bp/h (2021-23), +0.93 (2024-25H1), gross; costs eat it (`FINDINGS.md:23`) | `FINDINGS.md:31-33` "Maker entries on MEXC ... It needs a paper test with queue-aware fills" | not done (R498 is Gate-only maker) | HANGING (low) |
| settle_v1 | R223 | settle | NULL (registry DONE NULL) | LONG_NEG -38.5 bp/event, t -0.69 | `FINDINGS.md:39-40` "The reverse trade ... +25 bp gross ... +11 net, with t well under 1 ... Not worth registering." | none (explicitly declined) | DEAD |
| spot_perp_costs_v1 | R325 | infra | PARTIAL (inputs) | 0 cost tiers computed | not stated | R326 | DEAD |
| spot_perp_costs_v2 | R326 | infra | PARTIAL | 72 of 108 cost tiers; WIF full-depth 25.18 bp at 1x | `FINDINGS.md:49` "full NAV/net remains unknown" | none | DEAD |
| spot_perp_inputs_v1 | R324 | infra | PARTIAL | 24 constructed cases match | not stated | none | DEAD |
| stream_quotes_v1 | R313 | infra | PARTIAL | 7/144 cost-eligible | not stated | R314 | DEAD |
| tapelag_lighter_v2 | R348 | micro | NULL (registry DONE NULL) | 1x -0.77 bp/trade, t -3.43 (`FINDINGS.md:3-6`) | not stated | none | DEAD |
| tltcarry_fwd | R474 | carry_tradfi | PENDING (forward) | 2.19% of 2.95% gross from funding (`FINDINGS.md:35`) | `FINDINGS.md:35` "Funding is the whole case" | RUNNING (futility 2027-02-13) | DONE |
| tlteom_v1 | R473 | calendar | PARTIAL (registry); fails at trade.xyz cost | R gross +39.1 bp; R net 1x +27.3 bp; U net 1x +13.0 bp, t 0.95 (`FINDINGS.md:24-30`) | `FINDINGS.md:10` "No forward lane is earned."; `FINDINGS.md:72` "Either would be decided forward." | none | DEAD |
| unlocks_daily_v1 | R258 | events | PARTIAL (price screen) | 3.26% mean at 1x, t 3.20; 421 of 530 priceable | `FINDINGS.md:41` "It remains a price-return diagnostic, not an executed hedge/account." | R266 unlocks_fwd RUNNING; R180 unlocks_sf ARMED | DONE |
| unlocks_funding_bounds_v1 | R259 | events | PARTIAL (407 of 421 conditional) | 2.63%/yr at 1x conditional, t 2.38; 14 unknown incl. largest loss | `FINDINGS.md:109` "Nothing passes gates 1-3 ... The unresolved next work" | R266 | DONE |
| venue_gap_v1 | R216 | flow | DATA_PASS | B crypto archive holdout +18.3 bp/day, t 2.74 (registry R216) | `FINDINGS.md:61` "R215 is that book on MEXC prices, so R215 is the forward test to watch" | R215 mexc_fwd RUNNING (pending) | DONE |
| warm_values_v1 | R316 | infra | PARTIAL (latency) | cold 1,194.7 ms to warm 217.3 ms | `FINDINGS.md:12` "R311 remains INCONCLUSIVE" | none | DEAD |
| xfund_kd_v1 | R277 | carry | PARTIAL (2 of 4 replicate) | gate+kucoin +11.76%/yr, NW t 11.41 (registry R277) | `FINDINGS.md:79` dYdX needs oracle prices | R279; R384; R437/R438 CONFIRMED | DONE |
| xfund_v1 | R275 | carry | PARTIAL (gate 0; 212 of 560 books clear) | ~9-10%/yr on capital, every year positive (`FINDINGS.md:3-4`) | `FINDINGS.md:5` "Confirmation comes from the venue replication (R277 ...), forward paper days and the first reserved batch." | R277; R288 CONFIRMED; R391 CONFIRMED; R278 forward RUNNING | DONE |
| xfundint_v1 | R384 | carry | label robust | post-scaling +10.0 to +10.5%/yr, NW t 3.1 to 3.7 (`FINDINGS.md:3-5`) | not stated beyond the audit | R437 / R438 CONFIRMED | DONE |
| xperp_carry_v1 | R441 | carry | RUNNING gate 0 (reported, decides nothing) | gate 0 net +5.37/+3.75/+2.14 %/yr at 1x/2x/3x (registry R441) | `FINDINGS.md:4-5` "The lane runs on to gate 1, forward from 2026-11-11" | RUNNING (pending) | DONE |
| xperp_hl_v1 | R443 | carry | RUNNING gate 0 (reported) | not stated | `FINDINGS.md:4-5` "runs on to gate 1" | RUNNING (pending) | DONE |
| xsalt_v1 | R222 | xsec | NULL | best MOM +7.7 bp/day, t 1.23 (registry R222) | not stated | none | DEAD |
| xvfac_v1 | R276 | xsec | PARTIAL by rule, NULL on the question | bn_fund_3d 168h rank IC -0.0381, t -6.14 (registry R276) | `FINDINGS.md:5` "nothing from this family goes further" | none | DEAD |
| xvwknd_v1 | R466 | calendar | INCONCLUSIVE (registry PENDING) | |G| >= 25 bp decision cell n = 55 (floor 100); +50.1 bp, hit 84% (`FINDINGS.md:4`) | `FINDINGS.md:55` "Book walks on both venues at Sunday 19:00 would settle it." | R463 / R467 / R530 use the same venues but not this walk | HANGING (low) |
| xyztwin_v1 | R477 | carry_tradfi | PARTIAL (weak) | A +1.62 pts/yr over bill, NW t 0.50; +0.37 at 3x (`FINDINGS.md:4`) | `FINDINGS.md:4` "A (2026-01-16..07-22) decides; B reported" | R479 hip3carry_fwd RUNNING | DONE |

## Counts by flag

- HANGING: 7 (minflow_v1, locked_carry_v1, pitfac_v1, level_probability_v2, seesaw_v1, gatefill_fwd, xvwknd_v1). Of these, seesaw_v1, gatefill_fwd and xvwknd_v1 are low-promise.
- DONE: 35
- DEAD: 53
- Total: 95

## Top HANGING lanes, ranked by how promising the number is

1. **locked_carry_v1 (R335).** Excess +6.08%/yr over the 3-month T-bill at 1x, positive in 5 of 6 years at 2x, no forecast needed. Cheapest next step: the hourly live offer board (`FINDINGS.md:130`, item 1) on public quotes, which costs no money and gives the forward evidence. Then the untested early-exit and roll refinements (`FINDINGS.md:123`), replayed on data already held.
2. **minflow_v1 (R349).** Pass at gate 0, 1x net +2.69 bp/trade, stat 4.80 against null p95 3.28. Its own next step (a Lighter-quote forward lane, `FINDINGS.md:17-18`) was never registered. The decay is a warning: 2025-07..2026-09 gross is -0.57 bp/trade on the nine-coin widening (R351). Cheapest next step: freeze the Lighter forward lane with a recent-window gate before its first day.
3. **pitfac_v1 (R282).** Age net +3.9 bp/day at 1x, but the book t is only 0.68. The rank IC is strong (18 of 27 beat the reality check). Cheapest next step: test age on the reserved 2020 batch, which is pending and needs a new batch PREREG (`FINDINGS.md:102-108`), or set up the live twin of the daily panel.
4. **level_probability_v2 (R333).** Gross edge t 4.84 and at 1 bp a side +16.1 bp/day, t 4.30, but the costs take all of it at the real taker fee. Next step needs a zero-fee API venue the owner does not have. Cheapest step: none that is not already spent (R336 forward dropped, R337 NULL).
5. **gatefill_fwd (R498).** MAKER_ROUTE on Gate, a real saving over crossing both legs. Cheapest next step: a maker-markout measurement on a liquid venue's book (Binance top-50, the Q5 cells), per `FINDINGS.md:50`. Whether the book data for that is held is not stated.
6. **seesaw_v1 (R219).** Next-hour spread +1.45 bp/h in 2021-23, gross, costs eat it. Maker entries on MEXC need a queue-aware paper test (`FINDINGS.md:31-33`). Cheapest next step: a queue-aware fill simulation on the recorded MEXC tape, if held (not stated).
7. **xvwknd_v1 (R466).** +50.1 bp, hit 84%, but on n = 55 (floor 100). Cheapest next step: the book walks on both venues at Sunday 19:00 (`FINDINGS.md:55`), from recordings already held in R463's xyz data (not stated whether the Lighter side is held).

Ranks 8 to 10 are empty: the audit found 7 HANGING lanes, and the other promising ones (C17, C14, venue_gap B, ltwknd, rollcarry) have a forward lane registered and running, so they are DONE (pending), not HANGING.

## Lanes the script misclassified

- **minflow_v1 (R349):** FINDINGS says "Verdict: PASS (gate 0, on seen years)" (`FINDINGS.md:3`); the registry says PARTIAL. It is a PASS at gate 0, not a partial.
- **reserved_batch1 (R286):** FINDINGS says "1 PASS (C14), 5 FAIL, 4 UNREADABLE" (`FINDINGS.md:` header); the registry says RUNNING/PENDING. The read is finished, with one PASS.
- **reserved_batch3 (R392):** GLT PASS (+0.73%/yr, below cash) is a PASS; C17 and M319 are FAILs. Registry says PARTIAL.
- **hft_ofi_v1 (R534):** "BELOW_TAKER_COST" is a FAIL (`FINDINGS.md:1`). The registry says PENDING.
- **cmecarry_v2 (R502), cmeterm_grid_v1 (R506), gap_breadth_ext_v1 (R535):** CARRY_WEAK, GRID_WEAK and WEAK are fails by their frozen rules. The registry says PENDING.
- **carrycost_hist_v2 (R500):** COST_OK is a finished measurement. The registry says PENDING.
- **gatefill_fwd (R498):** MAKER_ROUTE is final (`FINDINGS.md:1-4`). The registry says RUNNING.
- **levels_mexc0_v1 (R336):** registry PARTIAL, but the audit (F3) gives t 0.12 at the API fee, and the "Next" section is withdrawn (`FINDINGS.md:117`). Effectively NULL.
- **tlteom_v1 (R473):** registry PARTIAL, but the trade.xyz cost leaves U at t 0.95 and "No forward lane is earned" (`FINDINGS.md:10`). Effectively a fail.
- **Registry NULLs the script put in "other" (no verdict word in FINDINGS):** settle_v1 (R223), delay_v1 (R213), hlvaultsel_v1 (R450), litpoolsel_v1 (R452), hlspot_carry_v1 (R444), levels_lighter_v1 (R337), tapelag_lighter_v2 (R348), atlas_tape_v1 (R386), seesaw_v1 (R219). All are NULL.
- **mlrank_v2 (R304):** "PARTIAL" is right on its own gate, but the pick did not replicate on complete metrics (R332 NULL, pick -16.5 bp/day, t -1.02). Treated as DONE (refuted).

## Limits

- "Not stated" is used where the page names no next step. Several engineering lanes (infra) had no economic result to follow up.
- Some line numbers are approximate where the grep output did not pin them (mlrank_v2 `FINDINGS.md:4-6`, levels_mexc0_v1 F3 audit line `~112-115`); the quoted text is exact.
- Registry follow-up status is read from the title and notes columns; a forward lane counts as "followed up" only when a registry row exists. No journal was opened, so forward results are not known.
- R527 is cited from the gap_breadth_ext_v1 FINDINGS and was not re-checked in the registry.
