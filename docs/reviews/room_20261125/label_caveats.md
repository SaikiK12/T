# Registry labels that overstate, and what supersedes them (2026-11-25; the registry rows stay as written)

The registry is append-only, so its rows are not edited. When a verdict label reads stronger than the evidence,
it is listed here.

| Round | Label | What it really is | Evidence |
|---|---|---|---|
| R197 flow72_v2 | CONFIRMED | in-sample pass; its single holdout R198 is NULL (t 1.22) | registry notes of R197 and R198 |
| R185 atlas_v1 | CONFIRMED | "In-sample, gross" | registry notes |
| R192 atlas_ctx, R195 atlas_mtf | CONFIRMED | replication-rate signals in sample (SIGNAL vs placebo), not tradable net results | registry notes |
| R304 mlrank_v2 | PARTIAL | superseded by R332 (NULL): the pick nets −16.5 bp/day on complete metrics; a metrics-presence rule alone earns +50.3 | `experiments/mlrank_v3/FINDINGS.md:1-5` |
| R299 mlrank_v1 | PARTIAL | "INVALIDATED BY AUDIT" in its own notes | registry notes |
| R462, R468, R349 | PARTIAL | gate-0 PASSes recorded as PARTIAL by convention | each FINDINGS |
| R528 closing_momentum_v1 | RUNNING / PENDING | **done: NULL** (both rules FAIL), read once 2026-11-24 | `experiments/closing_momentum_v1/FINDINGS.md:1-3` |
| R529 roll_frontrun_v1 | RUNNING / PENDING | **done: FAIL (NULL)** | `experiments/roll_frontrun_v1/FINDINGS.md:1-3` |
| R531 carry_meta_v1 | prereg_sha empty | the row was appended before the freeze; the digest is `1dbea2232ef1f7b1dcc6eee3f440caad0efb4dfe6f0d61d4b58c5f94e3a4fcdb` (`experiments/carry_meta_v1/PREREG.sha256`, commit fd85d439) | integrity warning REGISTRY_SHA_MISSING |
| R531 carry_meta_v1 | REGISTERED / PENDING | **done: FAIL (NULL)**, run once 2026-11-26 | `experiments/carry_meta_v1/FINDINGS.md:1-3` |
| R532 closeclock_v2 | REGISTERED / PENDING | **done: NULL**, run once 2026-11-30 | `experiments/closeclock_v2/FINDINGS.md:1-3` |
| R533 mechanism_placebo_v1 | REGISTERED / PENDING | **done: NULL**, run once 2026-11-30 | `experiments/mechanism_placebo_v1/FINDINGS.md:1-3` |
| R534 hft_ofi_v1 | REGISTERED / PENDING | **done: BELOW_TAKER_COST**, run once 2026-11-30 | `experiments/hft_ofi_v1/FINDINGS.md:1-3` |
| R535 gap_breadth_ext_v1 | REGISTERED / PENDING | **done: WEAK** (carried by the seen pairs), run once 2026-12-01 | `experiments/gap_breadth_ext_v1/FINDINGS.md:1-8` |
| R536 locked_carry_alts_v1 | REGISTERED / PENDING | **done: DATA_PASS** (BNB, XRP, SOL USEFUL at h 3%), run once 2026-12-01; stopped on a history coin, post run per DEVIATIONS | `experiments/locked_carry_alts_v1/FINDINGS.md:1-12` |
| R537 xyz_div_premium_v1 | REGISTERED / PENDING | **done: NOT_PRICED** (median r 0.13 over 13 events), run once 2026-12-01; no P&L computed | `experiments/xyz_div_premium_v1/FINDINGS.md:1-10` |
| R538 kappa_amplify_v1 | REGISTERED / PENDING | **done: T1/T2/T3 NULL, T1m REJECTED**, run once 2026-12-02; no P&L computed; by-year table recomputed after a reporting bug (`by_year_fix.py`) | `experiments/kappa_amplify_v1/FINDINGS.md:1-20` |
| R539 gex_close_v1 | REGISTERED / PENDING | **done: T1 NULL, T2 FAIL, T1m UNDECIDED; replication flag met through 25 crash days of 2020 only**, run once 2026-12-02; post-run slices disclosed (`post_run_slices.py`) | `experiments/gex_close_v1/FINDINGS.md:1-20` |
| R540 gex_autocorr_v1 | REGISTERED / PENDING | **done: T1 NULL, T1x NULL, T1m REJECTED** (5-minute autocorrelation on dealer gamma; the mechanical size excluded above about 2%), run once 2026-12-02 | `experiments/gex_autocorr_v1/FINDINGS.md:1-20` |
| R541 carry_reselect_v1 | REGISTERED / PENDING | **done: PICK_PAYS / SELECTION_ADDS** (R275's carry book re-chosen each year from past data, from a menu of 240 books chosen with hindsight, gate 0 on seen data; at 3x cost the pick's t is 1.89, below the 2.0 bar), run once 2026-12-03 | `experiments/carry_reselect_v1/FINDINGS.md:1-20` |
| R543 maker_latency_v1 | REGISTERED / PENDING | **done: FRAGILE** (R513's maker saving without the first five-minute candle: +0.30 bp against +4.91; paired drop +4.62 bp, SE 0.48), run once 2026-12-03 | `experiments/maker_latency_v1/FINDINGS.md:1-12` |
| R544 maker_seconds_v1 | REGISTERED / PENDING | **done: INCOMPLETE** (136 of 259 first-candle fills have no execution through the limit in the first five minutes; Kraken's candles open at the previous close), run once 2026-12-03 | `experiments/maker_seconds_v1/FINDINGS.md:1-12` |
| R513 passive_kraken_v1 | PASS | **in doubt since 2026-12-03:** its fill rule counts a candle's open, which on Kraken is the last trade before the candle (477,848 of 477,848 consecutive candle pairs). With the fills that rest only on that open counted as misses, the decided cell goes from +4.91 to −8.29 bp (a bound; 91% of flags confirmed false on R544's 259). R545 re-measures it on executions | `experiments/maker_seconds_v1/FINDINGS.md` (bound table) |
| R514 passive_kraken_fwd | RUNNING | **its fill rule has the same flaw** (`scripts/forward_passive_kraken.py:159-160`: candles starting at or after the snapshot; the first opens at the last trade before it). Read it only beside R546, its re-evaluation on executions, frozen before its read. Journal not opened | `experiments/maker_seconds_v1/FINDINGS.md` (What it means) |
| R543 maker_latency_v1 (diagnostics) | FRAGILE | the verdict stands as measured on R513's rule, but its "first print of the t0 candle" is the candle's open, the last trade before 00:00; corrected in its FINDINGS 2026-12-03 | `experiments/maker_latency_v1/FINDINGS.md` (correction) |
| R513 passive_kraken_v1 | PASS | **superseded by R545 (ARTIFACT, 2026-12-03):** on Kraken's executions, 94-98% of its open-only fills had no trade through the limit after the order. Its decided cell is −7.78 bp (NW t −3.46) with those read as misses, and at most +2.93 (t 1.79) if every such order was marketable at 00:00: not reproduced either way. At H 1 h, −0.02 to +5.51 (open; the 00:00 book is unseen). Taker stays the cost model | `experiments/maker_exec_v1/FINDINGS.md:1-12` |
| R545 maker_exec_v1 | REGISTERED / PENDING | **done: ARTIFACT** (corrected decided cell −7.78 bp, t −3.46, false fills as misses; post-hoc bound +2.93, t 1.79, if they were marketable; 1,921 execution windows, none bad), run once 2026-12-03 | `experiments/maker_exec_v1/FINDINGS.md:1-12` |
| R542 pick_costs_v1 | REGISTERED / PENDING | **done: NW_GH CLEARS_CASH, R275_BEST CLEARS_ZERO** (taker cost per leg-side at $250: 16.36 and 16.92 bp; both fail at $5,000), run once 2026-12-03 | `experiments/pick_costs_v1/FINDINGS.md:1-13` |

- **From now on, every FINDINGS states which of these it is:** in sample, out of sample (with the holdout id),
  measurement, or null.

## Candidates from `scripts/lab_board.py`, 2026-11-30 (plan Q9; heuristic)

- **Method.** Rows still RUNNING, REGISTERED, ARMED or PLANNED whose folder has a FINDINGS.md. The headline is quoted as it
  stands. The "workflow" column is a substring match on `.github/workflows`, so it is a hint, not proof: R404's
  workflow, for example, still exists but its window closed on 11-18.
- **A row is closed for reading only when its FINDINGS says so.** The registry rows stay as they are (append-only).

| Round | Registry | Workflow hint | FINDINGS headline |
|---|---|---|---|
| R199 flow72_fwd | REGISTERED / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: flow72_fwd (R199) |
| R286 reserved_batch1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: reserved_batch1 (R286), the first read of the reserved samples |
| R372 orb_index_v1 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: R372 ORB index pilot — NULL within the frozen cost model |
| R374 m090_content_v2 | REGISTERED / PENDING | no workflow names it: decided | R374: signed content captured and replayed; forecast qualification remains blocked |
| R400 path_response_v1 | REGISTERED / PENDING | no workflow names it: decided | R400 — path_response_v1 |
| R404 book_costs_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: book_costs_v1 (R404). Taker cost from public order books on dYdX, KuCoin and MEXC perps |
| R417 carry_execution_v1 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: carry_execution_v1 (R417) |
| R418 kraken_carry_v1 | REGISTERED / PENDING | no workflow names it: decided | R418 findings: reachable Kraken EEA carry does not clear the capital hurdle |
| R419 eea_pair_capture_v1 | REGISTERED / PENDING | no workflow names it: decided | R419 status: bounded raw collection active; no economic result |
| R420 ops_takeover_v1 | REGISTERED / PENDING | no workflow names it: decided | R420: first durable operational cycle verified; research blockers remain |
| R421 eea_execution_v1 | REGISTERED / PENDING | no workflow names it: decided | R421: displayed depth covers the tested sizes; real carry remains unproved |
| R422 paper_priority_v1 | REGISTERED / PENDING | no workflow names it: decided | R422: priority transport activated; paper receipts verified |
| R423 cde_rate_contract_v1 | REGISTERED / PENDING | no workflow names it: decided | R423: exact sampled CDE rate-field mapping passes |
| R424 cde_carry_screen_v1 | REGISTERED / PENDING | no workflow names it: decided | R424: static CDE/Kraken carry fails this conditional cost screen |
| R425 atomic_v2_routes_v1 | REGISTERED / PENDING | no workflow names it: decided | R425: public atomic-route source blocked; economics untested |
| R426 maker_pilot_v1 | REGISTERED / PENDING | no workflow names it: decided | R426: negative conditional pilot; recorded trade roles supported by R427 |
| R427 lighter_trade_contract_v1 | REGISTERED / PENDING | no workflow names it: decided | R427: recorded position identities support the existing Lighter maker-side convention |
| R428 participant_capture_v1 | REGISTERED / PENDING | no workflow names it: decided | R428: native papers deployed; participant stream blocked by jurisdiction |
| R429 paper_quote_scope_v1 | REGISTERED / PENDING | no workflow names it: decided | R429 — source view passed; actual native paper updates resumed |
| R441 xperp_carry_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: xperp_carry_v1 (R441), gate 0 |
| R443 xperp_hl_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: xperp_hl_v1 (R443), gate 0 |
| R445 hlspot_pm_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: hlspot_pm_v1 (R445), gate 0 |
| R446 dexvault_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: dexvault_v1 (R446), gate 0 |
| R447 llpstake_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: llpstake_v1 (R447), gate 0 |
| R448 flow_hl_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: flow_hl_v1 (R448), gate 0 |
| R449 jlphedge_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: jlphedge_v1 (R449), gate 0 |
| R451 flow_hlstock_v1 | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: flow_hlstock_v1 (R451), gate 0 |
| R474 tltcarry_fwd | RUNNING / PENDING | a workflow still names this lane: likely running, FINDINGS is an earlier phase | FINDINGS: tltcarry_fwd (R474). Hedged carry on trade.xyz's TLT perp |
| R500 carrycost_hist_v2 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: carrycost_hist_v2 (R500). C14 at recorded book cost, 2021-07..2026-09 |
| R502 cmecarry_v2 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: cmecarry_v2 (R502). CME bitcoin future against the Binance perp, 2021-05..2026-09 |
| R505 cmeterm_v3 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: cmeterm_v3 (R505). Commodity carry on 13 CME roots, 2010-09..2026-10 |
| R506 cmeterm_grid_v1 | REGISTERED / PENDING | no workflow names it: decided | FINDINGS: cmeterm_grid_v1 (R506). 432 cost- and confidence-aware variants of CME commodity carry, walk-forward |
| R507 xfund_bfx_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: xfund_bfx_v1 (R507). R275's carry book passes on Binance + Bitfinex, a venue never read for carry |
| R508 xfund_eea_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: xfund_eea_v1 (R508). R275's carry book passes on Kraken + Hyperliquid, mostly on Kraken's thin perps |
| R511 xfund_kaster_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: xfund_kaster_v1 (R511). R508's mechanism replicates on 31 Kraken coins nobody here had read, against Aster |
| R513 passive_kraken_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: passive_kraken_v1 (R513). A resting order costs less than a taker order on Kraken's thin perps, most with a short wait |
| R515 xfund_kokx_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: xfund_kokx_v1 (R515). The design gap carries on the regulated pair Kraken + OKX Europe, but thinly |
| R516 xfund_listing_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: xfund_listing_v1 (R516). Listing-phase carry pays per trade, but its opportunities have dried up on Binance + Hyperliquid |
| R517 hip3list_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: hip3list_v1 (R517). Listing-phase carry between HIP-3 dexes does not pay: few entries, and the spreads turn |
| R518 hip3gap_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: hip3gap_v1 (R518). The HIP-3 funding-design gap is real but costs take it all: about zero net |
| R519 deribitgap_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: deribitgap_v1 (R519). The decided static book FAILS: it locked the wrong sign at entry. R275's book on the same pair earns +4.5%/y |
| R522 dmake_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: dmake_v1 (R522). Quoting around the index on Deribit's thin new perps is picked off: −27 bp a fill |
| R525 gap_breadth_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: gap_breadth_v1 (R525). Every floorless × floor pair pays; their portfolio earned +7.8%/yr at Sharpe 5.5 over 5.7 years |
| R526 risk_limits_v1 | RUNNING / PENDING | no workflow names it: decided | FINDINGS: risk_limits_v1 (R526). Two entry filters remove the design gap's tail for free; the hourly stop does not earn its place |

## Rows whose folder never reached the repository (plan Q9, 2026-11-30)
- **Rows:** R143 `funded`, R144 `challengeoption`, R180 `unlocks_sf`, R181 `unlocks_deep`, R182 `hypermine`,
  R183 `hypermine_expand`.
- **Checked:** `git log --all -- experiments/<name>` returns nothing for each, so no commit ever held these folders.
  `reports/Project direction from quant evidence.md:112` already recorded them as absent.
- **What it means:** their verdicts exist only as registry one-liners. R181 (the unlock short, "CONFIRMED") and R180's
  364 tickets cannot be verified from the repository. Read them as unverified claims; the verifiable unlock evidence
  is R265 and the forward lane R266 (`docs/reviews/family_ledger.md`, events row).

## R498 gatefill_fwd read on its date (2026-12-01)
- **R498:** final status read 2026-12-01 03:22 UTC; verdict MAKER_ROUTE by the frozen rule
  (`experiments/gatefill_fwd/FINDINGS.md`). The registry row stays as written (append-only); this line records that
  the lane is decided and its writer only settles from now on.

## R391 reserved_batch2: CONFIRMED in the registry, "PASS, but small" in its FINDINGS (added 2026-12-08, repo audit T1-3)
- **Row:** `registry/rounds.csv` R391 says `DONE,CONFIRMED`. Its FINDINGS opens "**Verdict: PASS, but small.**"
  (`experiments/reserved_batch2/FINDINGS.md:3`): +2.48 %/yr at 1x, top 10 days 95% of the sum, costs not measured on
  those coins.
- **Audit note in the same FINDINGS (H1, 2026-11-04):** the engine counted a dYdX or Lighter day as fresh only when the
  coin traded in the 23:00 hour, so the book read KuCoin and few dYdX or Lighter days.
- **What it means:** read R391 as a small gate-1 pass on mostly KuCoin pairs, not as a confirmation of R275 on the three
  long tails. `docs/STATUS.md` cites it as evidence; the caveat applies there too. The reads table in `docs/GATES.md`
  now lists the batch (KuCoin, dYdX and Lighter 1/4).

## R547, R549, R551, R550: decided on 2026-12-07 to 2026-12-09 (added 2026-12-09)
The registry rows stay as written (append-only). These lines record each verdict.
- **R547 stockperp_gap_v1:** FAIL (gate 1, batch 1 of 4). The Kraken-xyz stock funding gap changed sign in July 2026
  (`experiments/stockperp_gap_v1/FINDINGS.md:3`).
- **R549 pendle_pt_v1:** ARTIFACT. The exit index was read in raw units on 53 markets, so the printed PROMISING is a
  unit error. F134 and F135 are void (`experiments/pendle_pt_v1/FINDINGS.md:3`).
- **R551 pendle_pt_fix_v1:** OPEN. Promised 2.76 bp a day, kept 0.84 on reading 2, inside the noise. No forward lane is
  earned, so R552 is not opened (`experiments/pendle_pt_fix_v1/FINDINGS.md:1`).
- **R550 stable_failure_v1:** a measurement, run once 2026-12-09, with no verdict. The book class is at 2.69% per
  coin-year, inside the h* band at its floor; all dollar coins are at 12.6%. F138 resolves yes (F139)
  (`experiments/stable_failure_v1/FINDINGS.md`).
- **R553 lst_discount_v1** (a sibling session, merged 2026-12-09): PASS on the frozen rule, in sample, seen data to
  2026-11-18. Under partial fills only BNSOL/SOL -30/0 stays above the 0.39 bar (+0.47 bp a day, Poisson t 0.83). It
  earns a forward paper lane, not money (`experiments/lst_discount_v1/FINDINGS.md:3`).
- **R554 pendle_exit2_v1** (a sibling session, merged 2026-12-10): OPEN under R549's frozen rule, so R551 stays OPEN.
  On-chain DEX quotes priced 7 of R551's 29 unpriced exits. Reading 2 moves from +0.84 to −0.12 bp a day, 98% of
  it from three single-pool quotes; with R551's values kept for those three it is +0.81 (post hoc)
  (`experiments/pendle_exit2_v1/FINDINGS.md:1`).
- **R556 pendle_hazard_v1** (a sibling session, finished 2026-12-10, merged 2026-12-14): a measurement, gate 0, no
  money verdict. 12.3% per coin-year on the yield tokens Pendle's stablecoin PTs pay in, 15.0% while their markets
  were open (`experiments/pendle_hazard_v1/FINDINGS.md:1`).
- **R527 gap_combo3_fast** (look 1, read 2026-12-15): PASS at 20 common scored days, combined fund_book NW t 5.18,
  cumulative net +0.41%; no money on this look (Harvey block, addendum 2026-11-26b), and the 30-day look
  (`scripts/read_gap3_fast_30d.py`, addendum 2026-12-15) runs from 12-25 (`experiments/gap_combo3_fast/FINDINGS.md:1`).

## R750 d_macro_release_v1: decided on 2026-12-21 (added 2026-12-21)
- **R750 d_macro_release_v1** (REGISTERED / PENDING in the registry): **done: T1 PARTIAL, T2 PARTIAL** by the frozen
  rule, run once 2026-12-21. No PASS. Continuation after US CPI, payrolls and FOMC releases (16-minute delay, 4 h)
  earns +27.4 bp gross per event in 2024-2026 (t 1.33) and +3.4 bp at 2x (t 0.17); -28.6 bp (t -1.04) in 2021-2023.
  2024 holds 95% of the net sum, one FOMC 47% (`experiments/d_macro_release_v1/FINDINGS.md:1-7`).

## R751 d_event_vol_v1: decided on 2026-12-21 (added 2026-12-21)
- **R751 d_event_vol_v1** (REGISTERED / PENDING in the registry): **done: T1 NULL, T2 NULL** by the frozen rule, run
  once 2026-12-21. The Deribit BTC/ETH one-day ATM straddle on 62 US CPI, payrolls and FOMC days (2024-11..2026-11)
  earns +3.8 bp gross per event short (t 0.18), -14.1 bp at 2x; contrast against same-weekday non-event days t 0.26.
  Event-day IV is marked up about 7 vol points and that is about fair. Measured taker cost of a one-day straddle:
  BTC about 8 bp, ETH about 10 bp (`experiments/d_event_vol_v1/FINDINGS.md:1-9`).

## R752 d_defi_yield_v1: decided on 2026-12-21 (added 2026-12-21)
- **R752 d_defi_yield_v1** (REGISTERED / PENDING in the registry): **done: T1 FAIL, T2 FAIL** by the frozen rule, run
  once 2026-12-21. Blue-chip USD stablecoin lending (26 DefiLlama pools on Ethereum, Arbitrum, Base) over
  2025-12..2026-11, net of gas, swaps and a 0.5%/yr haircut on 2,000 USD: the monthly basket 1.94%/yr at 1x (excess
  over DGS3MO -0.53 bp/day, t -4.59), the weekly rotation 2.45%/yr (-0.39, t -2.54); both far under the 1.52 bp/day
  bar. Gross before costs: basket 3.47%/yr, rotation 4.64%/yr, cash 3.86%/yr. sUSDe (reference) equal to cash
  (`experiments/d_defi_yield_v1/FINDINGS.md:1-14`).

## R753 d_macro_release_fwd: superseded by R754 on 2026-12-21 (added 2026-12-21)
- **R753 d_macro_release_fwd** (REGISTERED / PENDING in the registry): **superseded by R754 d_macro_release_fwd_v2
  before its first event**, with no ticket written and no forward price read. Review v1 found failure paths in its
  frozen runner (one persistent download error stops every later event and the read; a missing Binance CHECKSUM is
  accepted unchecked; an FOMC moved into another month is traded twice; the read marker is written before the read).
  R754 keeps R753's rule, window, costs and read date (2027-12-20) with those paths fixed, and carries 0 trials.
  F242/F243 are voided by F244/F245 and re-entered as F246/F247 (`experiments/d_macro_release_fwd/NOTES.md:1`).
- **R750 d_macro_release_v1:** its FINDINGS lines "A PARTIAL here has no forward lane attached" and "This rung
  closes" were overtaken by the campaign's forward step; see the note of 2026-12-21 at the end of
  `experiments/d_macro_release_v1/FINDINGS.md`.
- **R700 c_maker_lat_v1** (read 2026-12-22): NULL; the registry row still reads REGISTERED / PENDING from
  registration. 0 of 30 decided cells eligible; all 240 cells lose before fees (best decided fee-0 mean −1.94 bp per
  fill, day-clustered t −22.3, 79,632 fills; net at 1x/2x/3x −8.94 / −15.94 / −22.94 bp); holdout not read
  (`experiments/c_maker_lat_v1/FINDINGS.md:1`).
- **R510 xfund_eea_fast** (look 1, read 2026-12-19): PASS at 30 scored days, fund_book NW t 4.54, cumulative net +1.19%;
  not blind, no proof that the stake beats cash (`experiments/xfund_eea_fast/FINDINGS.md:3`). Later looks stay sealed.
- **R557 borrow_carry_v1** (2026-12-15): (a) ALIVE on ETH on Hyperliquid only, resting on WETH's Aave supply yield and on
  July to September; (b) CLOSED for BTC and ETH (`experiments/borrow_carry_v1/FINDINGS.md:11`).
- **R558 nq_absorb_v1** (2026-12-15): WEAK, one week, t 2.12 against 2.24 (`experiments/nq_absorb_v1/FINDINGS.md:3`).
- **R559 nq_absorb_conf_v1** (2026-12-16): NULL on nine unseen weeks; closes R558's lead at this rung
  (`experiments/nq_absorb_conf_v1/FINDINGS.md:3`).
- **R560 hl_winners_v1** (2026-12-16): a description, no verdict (`experiments/hl_winners_v1/FINDINGS.md:3`).
- **R561 okx_leads_v1** (2026-12-16): a description of one crash window, no verdict
  (`experiments/okx_leads_v1/FINDINGS.md:3`).
- **R562 nq_round_v1** (2026-12-17): NULL (`experiments/nq_round_v1/FINDINGS.md:1`).
- **R563 llm_replay_v1** (2026-12-17): NULL (`experiments/llm_replay_v1/FINDINGS.md:1`).
- **R566 eu_carry_v1** (2026-12-22): NULL (`experiments/eu_carry_v1/FINDINGS.md:1`).
- **R567 parting_v1** (2026-12-22): NULL (`experiments/parting_v1/FINDINGS.md:1`).
- **R565 carry_band_v1** (2026-12-22): PASS (`experiments/carry_band_v1/FINDINGS.md:1`).
- **R568 carry_habits_v1** (2026-12-22): NULL and NO (`experiments/carry_habits_v1/FINDINGS.md:1`).
- **R702 c_zerofee_hedge_v1** (read 2026-12-22): NULL; the registry row still reads REGISTERED / PENDING from
  registration. 0 of 12 cells eligible; all 12 lose before fees in discovery and again in the holdout (read once,
  descriptive): Lighter hedged L 1 s gross −2.75 / −2.41 bp (1,426 / 1,231 fills), net at 1x/2x/3x −7.75 / −13.25 /
  −18.75 bp in discovery; MEXC hedged L 1 s net 1x −14.61; mid already −1.9 bp (Lighter) / −2.6 bp (MEXC) past the
  limit at the fill (`experiments/c_zerofee_hedge_v1/FINDINGS.md:1`).
- **R521 xfund_dhl_fast** (look 1, read 2026-12-22): FAIL (`experiments/xfund_dhl_fast/FINDINGS.md:3`).
- **R523 gap_combo_fast** (look 2, read 2026-12-22): PASS, all from the Kraken lane (`experiments/gap_combo_fast/FINDINGS.md:3`).
- **R570 listing_young_v1** (2026-12-22): T1 FAIL, T2 REVERSED (`experiments/listing_young_v1/FINDINGS.md:1`).
- **R571 squeeze_up_v1** (2026-12-22): KILLED (`experiments/squeeze_up_v1/FINDINGS.md:1`).
- **R572 noise_area_v1** (2026-12-22): NULL and AGAINST (`experiments/noise_area_v1/FINDINGS.md:1`).
- **R573 big_trend_v1** (2026-12-22): PASS on 2011-2019, not a new proof after Kiro's R800; worn since 2022 (`experiments/big_trend_v1/FINDINGS.md:1`).
- **R575 trend_age_v1** (2026-12-22): coins NOT AGE, currencies OPEN (`experiments/trend_age_v1/FINDINGS.md:1`).
- **R576 rulebook_v1** (2026-12-23): `size` and `stop` STATIC STAYS, `hold` and `retire` NO RULE (`retire` could not win by construction), `share` and `trust` OPEN (`experiments/rulebook_v1/FINDINGS.md:1`).
- **R577 market_rule_v1** (2026-12-23): OPEN; in the years that share nothing with the choice +0.015 of yearly Sharpe (`experiments/market_rule_v1/FINDINGS.md:1`).
- **R579 newest_free_model_v1** (2026-12-23): OPEN; mean originality of the newest free models −0.0002 (error 0.0015) on 349 rounds never looked at; free paper reads on 2027-04-05 and 2027-07-05 (`experiments/newest_free_model_v1/FINDINGS.md:1`).
- **R580 world_rules_v1** (2026-12-23): `trust` RULE WINS (+0.15 of yearly Sharpe, 0.03; abroad +0.13, 0.04), `share` STATIC STAYS (`experiments/world_rules_v1/FINDINGS.md:1`).
- **R581 twin_shares_v1** (2026-12-23): PAYS against half of each class (+1.83 bp a day, 0.69), not proven against the class that is easier to trade (+0.67, 0.91) (`experiments/twin_shares_v1/FINDINGS.md:1`).
- **R582 twin_brazil_v1** (2026-12-23): first look UNDECIDED, final word PAYS (+2.76 bp a day of a whole place out, 0.76); UNDECIDED when traded at any price (`experiments/twin_brazil_v1/FINDINGS.md:1`).
- **R583 twin_memory_v1** (2026-12-23): PAYS (+1.87, 0.64), no more than the average rare share (`experiments/twin_memory_v1/FINDINGS.md:1`).
- **R585 twin_korea_v1** (2026-12-24): UNDECIDED (+2.70, 2.36); joins the paper lane (`experiments/twin_korea_v1/FINDINGS.md:1`).
- **R586 twin_twice_v1** (2026-12-24): PAYS; as frozen +3.83 bp a day of all the money (1.58), a third of it one false gain (Embraer's grouping of June 1999); the number to use is +2.49 (0.85), word unchanged; for a buyer who comes with cash +2.39 (1.17) on 1995-2026, before custody: no stake (`experiments/twin_twice_v1/FINDINGS.md:1`).
- **R584** (paper lane for Brazil and Korea): stopped before its freeze on 2026-12-24, so it has no row in `registry/rounds.csv` (`docs/methods/twin_prices.md`).
- **R587 new_shares_v1** (2026-12-24): EARLY and LATE UNDECIDED (`experiments/new_shares_v1/FINDINGS.md:1`).
- **R588 token_sales_v1** (2026-12-24): refund right PAYS (t 2.18), 62% of it from two sales closed to us (`experiments/token_sales_v1/FINDINGS.md:1`).
- **R589 zero_fee_book_v1** (2026-12-24): UNDECIDED (`experiments/zero_fee_book_v1/FINDINGS.md:1`).
- **R590 leaders_fresh_v1** (2026-12-24): ABSENT (`experiments/leaders_fresh_v1/FINDINGS.md:1`).
- **R591 leaders_early_v1** (2026-12-24): ABSENT (`experiments/leaders_early_v1/FINDINGS.md:1`).
- **R592 vol_sale_v1** (2026-12-24): PAYS, mostly XRP, nothing since April 2026 (`experiments/vol_sale_v1/FINDINGS.md:1`).
- **R594 vol_slope_v1** (2026-12-24): UNDECIDED (`experiments/vol_slope_v1/FINDINGS.md:1`).
- **R595 vol_week_v1** (2026-12-24): UNDECIDED after costs (t 1.99 for a bar of 2) (`experiments/vol_week_v1/FINDINGS.md:1`).
- **R1400 xyzwinter_v1** (2026-12-25): HOLDS, fragile (`experiments/xyzwinter_v1/FINDINGS.md:1`).
- **R1401 fx_weekend_v1** (2026-12-25): UNDECIDED (`experiments/fx_weekend_v1/FINDINGS.md:1`).
- **R1402 twin_weekend_v1** (2026-12-25): UNDECIDED (`experiments/twin_weekend_v1/FINDINGS.md:1`).
- **R1405 two_clocks_v1** (2026-12-25): PAYS on a replay; R1406's first look did not repeat it (`experiments/two_clocks_v1/FINDINGS.md:1`).
- **R1407 fund_weekend_v1** (2026-12-25): PAYS, small, MEXC only (`experiments/fund_weekend_v1/FINDINGS.md:1`).
- **R1409 kraken_samsung_v1** (2026-12-25): UNDECIDED (`experiments/kraken_samsung_v1/FINDINGS.md:1`).
- **R1410 letf_close_v1** (2026-12-25): GONE (`experiments/letf_close_v1/FINDINGS.md:1`).
- **R1413 cvr_price_v1** (2026-12-25): PAYS on 23 deals of one manager's list, UNDECIDED once three weak payments are zero (`experiments/cvr_price_v1/FINDINGS.md:1`).
- **R530 xyzbal_fwd** (2026-12-25): stopped after the week-end of 4 December by its own clause (trade.xyz changed the hours of seven contracts on 11 December); no word; goes on as R1416 (`experiments/xyzbal_fwd2/PREREG.md`). Its `status.json` is void and not opened.
- **R1415 weekend_size_fwd** (2026-12-25): no word, nothing read; its question is in R1416 (`experiments/weekend_size_fwd/results/read.txt`).
- **R463 xyzwknd_fwd** (2026-12-25): stopped by the same clause, no word, not registered again.
- **R1417 copper_weekend_v1** (2026-12-25): UNDECIDED (`experiments/copper_weekend_v1/FINDINGS.md:1`); goes on as R1418 on the recorded books.
- **R1419 late_hours_v1** (2026-12-25): THERE before costs, UNDECIDED after (`experiments/late_hours_v1/FINDINGS.md:1`); mostly the bought side; same Sundays as R462.
- **R1422 resting_weekend_v1** (2026-12-28): PAYS; the word alone comes out 46% of the time when each bar's direction is drawn at random, the size does not (`experiments/resting_weekend_v1/FINDINGS.md:1`). Fills from candles, margin of waiting orders unknown.
- **R1423 resting_lighter_v1** (2026-12-28): PAYS on the same week-ends as R1422: not a second proof (`experiments/resting_lighter_v1/FINDINGS.md:1`).
- **R1424 resting_holiday_v1** (2026-12-28): PAYS on seven long week-ends, on the hedged mean a fill (`experiments/resting_holiday_v1/FINDINGS.md:1`).
- **R1421 busy_weekend_v1** (2026-12-28): NO HELP (`experiments/busy_weekend_v1/FINDINGS.md:1`); same Sundays as R1400 and R1419, another question.
- **R514 passive_kraken_fwd and R882 passive_hl_fwd** (2026-12-26): their rule (t >= 2.0 on any day from 30 to 60) passes a zero saving far more often than its 2.3%: 13.8-18.6% on R882's series (`docs/reviews/passive_hl_touch_fwd_20261223.md`), 8.5% on generic noise (R946). Read a PASS as weak.
- **R512 xfund_eea3_fwd** (2026-12-26): `lab/anytime.py` gives a huge e-value to a steadily losing stretch (R946). The error needs a mean daily loss 3 to 8 times the daily spread (day 180 to day 30); a carry book losing like that trips its -3% kill switch first. Its word is not expected to change.
- **R1426 resting_asia_v1** (2026-12-28): LOSES on 41 weekday nights (`experiments/resting_asia_v1/FINDINGS.md:1`).
- **R1427 resting_kraken_v1** (2026-12-28): UNDECIDED on 33 week-ends at real trades and books, one week-end is 59% of the total (`experiments/resting_kraken_v1/FINDINGS.md:1`).
- **R1431 token_premium_v1** (2026-12-28): GONE, no sale in eight unseen week-ends (`experiments/token_premium_v1/FINDINGS.md:1`).
- **R1432 prize_quoters_v1** (2026-12-28): PAYS as written; read it as UNDECIDED, a judgment made after the read: the page left out the money held outside the contracts accounts, one repair of it keeps PAYS and the other does not, and without its five best addresses the gain is about zero in both (`experiments/prize_quoters_v1/FINDINGS.md:1`).
- **R1434 assignee_v1** (2026-12-29): PAYS as frozen, t 2.09 against a bar of 2; the two asks were picked on the sizes of the same window's queue; BTC and ETH make 84% of it; the same resale leaves nothing on the 80 worst hours of the year before (`experiments/assignee_v1/FINDINGS.md:1`).
- **R1434 assignee_v1, correction** (2026-12-29): the stress on the 80 worst hours was run again with each lot's true size: −1.6 bp a dollar when present, −12 when absent, one day deciding (`experiments/assignee_v1/results/crash.txt:1`).
- **R1436 people_only_v1** (2026-12-29): UNDECIDED at −0.93 dollar a day by the frozen program, −0.24 by the page's own words (weights by bitcoins, not dollars); UNDECIDED both ways (`experiments/people_only_v1/FINDINGS.md:1`).
- **R1437 people_far_v1** (2026-12-29): TOO FEW; t 2.08 on ten lots is not a pass, the page asked for twenty (`experiments/people_far_v1/FINDINGS.md:1`).
- **R1439 people_patient_v1** (2026-12-29): PAYS as written, t 3.02; the price is 0 to 1 second old and the gain fades with its age; without October 2025 +1.19 (t 1.88); second word NOT CUT (`experiments/people_patient_v1/FINDINGS.md:1`).
- **R1441 people_coins_v1** (2026-12-29): PAYS as written, t 4.63; the gain fades by month (+195, +85, +8 dollars) with the people's dollars; the hedge is charged at Binance's price 2 bp worse, not at a recorded Lighter price (`experiments/people_coins_v1/FINDINGS.md:1`).
- **R1442 companion_v1** (2026-12-30): GOOD FIRST and HOLD ALL as written, a rule contest and not a gain: published factors before any cost, same years as the American pilot; whether an opposite beats chance stays undecided (`experiments/companion_v1/FINDINGS.md:1`).
