# What the lab may have missed (2026-12-01)

- **Why.** The owner, 2026-12-01 10:34: "Moi jveux juste rien rater si on rate qqch alors on rate peut être un break
  through".
- **How.**
  - A room of seven Haiku agents:
    - three auditors classified the 126 lanes counted as failed by `scripts/base_rates.py`;
    - one read the 95 lanes in "other";
    - two readers took an external catalogue (Kakushadze and Serur, *151 Trading Strategies*, read in the arXiv
      Spanish edition 1912.04492);
    - one read the crypto factor literature and the venue rules the mechanism map does not cover.
  - I measured the power of the lab's bars and the data no test cites.
  - I checked 18 room claims against the registry and the pages they cite (§3).
  - A Haiku critic read this page; §8 lists its corrections.
- **Reports:** `docs/reviews/room_20261201/miss_*.md` and `critic_miss_audit.md`.

## 1. Numbers
| Quantity | Value | Source |
|---|---|---|
| Lanes with a FINDINGS: pass / fail / other | 30 / 126 / 95 | `scripts/base_rates.py` |
| The 126 failed lanes, by why they failed (three auditors' judgment from the FINDINGS only) | G 33 (no gross) · C 27 (costs) · P 40 (power) · D 4 (design) · M 7 (mechanism disproven) · R 10 (faded) · X 5 (not a test) | `miss_fail_1.md:54-62`, `miss_fail_2.md`, `miss_fail_3.md:56-64` |
| "Other" lanes (95) | HANGING 7 · DONE 35 · DEAD 53 as the report counts; 4 / 36 / 52 by the critic's recount of its table | `miss_other.md`, `critic_miss_audit.md` |
| Room's ranked candidate misses | 31 (8 + 8 + 8 from the fail audits, 7 HANGING), plus the catalogue and crypto lists | the reports |
| Room claims I checked | 18: 11 already followed up, answered for their class, or not worth a lane; 3 partly open; 4 open | §3 |
| Catalogue sections with no lab round or method row | 96 of 177 (67 in chapters 2-7, 29 in 8-20); 16 of them are S- or A-type, and the readers ranked 10 (6 + 4) as having a crypto analogue | `miss_151_a.md`, `miss_151_b.md` |
| Entries in `data/` that no PREREG or FINDINGS cites by path | 11 of 56: 6 feed the daily panel, a library loader or a named round; 4 are pilots or rebuild copies; 1 is `universe.json` | §4 |
| P(t ≥ 2.0) / P(t ≥ 2.8) for a real edge of Sharpe 3 over 1 year | 0.84 / 0.58 | §2, computed |
| P(t ≥ 2.0) / P(t ≥ 2.8) for a real edge of Sharpe 1 over 3 years | 0.39 / 0.14 | §2, computed |

## 2. Big edges rarely hide for long; the misses that matter are the tests not run
| Real edge, annual Sharpe | Years | P(t ≥ 2.0) | P(t ≥ 2.8) |
|---|---|---|---|
| 1.0 | 3 | 0.39 | 0.14 |
| 1.5 | 3 | 0.73 | 0.42 |
| 2.0 | 1 | 0.50 | 0.21 |
| 2.0 | 3 | 0.93 | 0.75 |
| 3.0 | 1 | 0.84 | 0.58 |
| 3.0 | 3 | 1.00 | 0.99 |

- **Normal approximation:** expected t = Sharpe × √years, iid days.
- **A large edge is caught within a few years.**
  - Sharpe 3 clears the lab's bars (t 2.0 to 2.8) in one year 58-84% of the time, and in three years almost surely.
  - It can still be missed by a single short test, 16-42% of the time in one year. That is a reason to re-run a short
    test on more data, not to re-open every null.
  - For scale: R525's design-gap portfolio showed Sharpe 4.3 on its last year (`experiments/gap_breadth_ext_v1/DEVIATIONS.md`
    item 5). That number is in sample, on a window I had seen, and the forward reads are pending.
- **A modest real edge is often missed by a single test.**
  - Sharpe 1 over three years clears t 2.0 39% of the time and t 2.8 14% of the time.
  - A looser screen helps little: t ≥ 1 on three years, then t ≥ 1.64 on one fresh year, finds it 20% of the time, at
    three times the false-positive rate (0.8% against 0.26%).
  - Modest edges pay only pooled or across many coins, and only if each is real. That is the netting question (N1).
- **So "miss nothing" is mostly coverage work.**
  - The lab's best lead came from a venue rule no one had compared (Kraken's floorless funding, R507/R508), not from a
    bar. It is in sample; its forward reads are pending (`registry/rounds.csv:287-288`).
  - Another lead came from an engine blind spot. R275 could not enter in a coin's first three weeks, and R516 measured
    the listing-phase carry there. R516 is also pending forward (`registry/rounds.csv:296`).
  - The misses most worth hunting are mechanisms never tested and designs that could not see an effect. Short tests
    of large effects come second. Single P-class nulls come last.

## 3. What the room claimed, and what the pages say
| Room claim | Check | Status |
|---|---|---|
| ctxslice_v1: 12-24 h sub-book +39.4%/yr, t 3.85, "holdout unread" (`miss_fail_3.md`) | R204 ctxslice_v2 read that sub-book's holdout: "Holdout -6.5%/yr t-0.13 at 1x" (`registry/rounds.csv:28`) | already failed |
| minflow_v1: gate-0 PASS, forward lane never registered (`miss_other.md`) | R351 ran the frozen pick on nine more coins: "NW t -2.88", recent gross "-0.57 bp/trade" (`registry/rounds.csv:158`); its own page: "about 0 in 2026" (`experiments/minflow_v1/FINDINGS.md:15`) | faded |
| pitfac_v1: age factor forward lane "earned, not built" | "an expected t of 2 takes about 55 years of forward days" (`experiments/pitfac_v1/FINDINGS.md:103-104`) | not worth a lane |
| Cost-killed fades "could flip with maker entries" (rnfade, liq, posimpulse_v2, seesaw, ictlevels) | Maker entries on the replicated edges were tested: R193 (24,782 trials) and R194: "Per-trade maker gains in raw cells are market exposure" (`registry/rounds.csv:12-13`). rnfade's own resting-order design at round levels (M232) was not tested | answered for the class; rnfade's M232 not checked |
| montag_v1 +24 h short t 3.81; announce_v1 fund-frequency long t 3.31 | forward lanes R270 and R272 run those variants (`registry/rounds.csv:89`, `:92`) | followed up, pending |
| vrpsell_v2: gross t 4.66, killed by the hourly hedge fee (`miss_fail_2.md`) | R410 tested the levers: "band+maker hedge fee 39->9 bp/wk", best secondary "+15.6 t 1.30", "2x negative" (`registry/rounds.csv:197`) | followed up, NULL |
| intrars_v1 us10 n3 follow, validation t 1.28 | the same rule is C17. R392 read it on reserved 2020: "FAIL by a hair" (t 3.04; its 10 best days are 94% of the net); in the same batch GLT passed below cash (`registry/rounds.csv:223`). Forward R371 runs C17 (`:170`) | followed up, pending |
| flow72_v1 overlapping slices "never run" | R197 flow72_v2 ran them; R198 read the holdout, book NULL, with "top_vs_crowd alone t2.72 (reported, not decided)"; R200 is registered to run that book forward (`registry/rounds.csv:16-22`) | followed up, pending |
| listings_v1 net short t 1.56 / 1.17 | R189 one-shot holdout, NULL (`registry/rounds.csv:9`) | followed up |
| posimpulse_v1 validation never read | R240 posimpulse_v2 is its follow-up (`registry/rounds.csv:63`) | followed up |
| USDe supply against funding "not found" | R488 usdeflow_v1, NULL (`registry/rounds.csv:275`) | already tested |
| settlelit_1h_v1 (R387) t 1.64 on 30 coin-days | R364 is the forward of R363, the Lighter route, not of R387 (`registry/rounds.csv:164-165`) | partly open: its parent runs forward |
| deribitgap_v1 secondary book +4.52%/yr, t 7.02 | card A2's book; "Le net de 2026 est d'environ 0 une fois les jambes de prix comptées", and its decision is pending (`docs/strategies/STRATEGY_BOOK.md:66`) | partly open: pending card |
| Crypto factors "not found": size, momentum, beta, skew, max return | tested under other words: R222 (low beta), R238 (weekly mom/rev, skew), R282 (size, age), R298 (lottery), R230, R245, R380. R222's and R238's holdouts are unread; R282 is PARTIAL (age and vol_mcap pass gate 0) | partly open: tested, holdouts unread |
| **Locked carry on altcoin quarterlies: "untested refinement"** (`experiments/locked_carry_v1/FINDINGS.md:123`) | R335 ran BTC/ETH only, with no BTC lock in 2026 ("offer never 3% over T-bill", `registry/rounds.csv:151`); R406 runs BTC/ETH forward on Deribit. `data/coinm_1h` holds eight altcoins; ADA, BCH, DOT, LINK and LTC end at the 2025-09-26 expiry, and only BNB, XRP and SOL list through 2026-12-25 | **open, data held** (three coins still tradable) |
| **Ex-dividend mismatch across equity-perp venues** (M463, `registry/methods.csv:370`) | Binance credits the dividend as a funding atom; Hyperliquid and OKX standard legs post none, per the method row's source. That is a rule disagreement across venues. But Seo et al. "call the leg 'not an arbitrage net of fees'", and "if every lab-tradable venue credits the dividend … the trade does not exist". Blocked since 11-03 on a dividend calendar and HIP-3 funding history | **open, blocked on a fetch; low size** |
| **Liquid-staking redemption queue** (stETH and peers trade below the ETH they redeem for after a queue) | no round and no method row on the queue. The nearest is M073, a cascade bid ladder that names wBETH and BNSOL depegs, BLOCKED (`registry/methods.csv:74`) | **open, never registered** |
| **Spot-ETF fixing hour** (M304) and **EEA ETP premium to NAV** (M491) | M304 queued since October. M491 is BLOCKED on intraday ETP quotes, with a low prior written in its row (`registry/methods.csv:398`) | **open** (M304); blocked (M491) |

- Of the 18 claims I checked, 11 were followed up, answered for their class, or not worth a lane; 3 are partly open;
  4 are open.
- The room's top-ranked false negatives that I checked were all followed up or partly open. Two items in
  `miss_fail_1.md`'s top 8 were not checked: rnfade's resting-order design (M232) and clockflow's unread 2020 bars.
- Per-lane audits overstate misses. Each auditor read one lane's FINDINGS at a time and never saw its follow-up rounds.
- The four open items sit in the lab's own queue or outside the registry: an "untested refinement" line, a blocked
  method row, a queued row, and a mechanism never registered. None came from the nulls.

## 4. Data no test cites by path
- `upbit_hist`, `bithumb_hist`, `coinmetrics`, `defillama`: feed the daily panel (`scripts/build_daily.py:24-26`).
  They were used as features by cross-sectional and ML rounds (`scripts/pitfac_factors.py:11`,
  `scripts/run_mlrank.py:114`). They were never tested as their own mechanism, except USDe supply (R488). Open
  question K1, the Upbit/Bithumb delisting clock (`open_questions.md:43`), would be the first.
- `markPriceKlines_1h`: read through `lab/markbars.py` and `lab/daily.py`.
- `deribit_perp_trades`: fetched for R522 (`scripts/README.md:27`).
- `kraken_probe`, `orb_index_pilot`, `coinm_1h_v2`, `mexc_hist_end18_rebuild`: pilots and rebuild copies.
- `universe.json`: a file, not a dataset.

## 5. Choice (CLAUDE.md step 2), corrected after the critic
| Option | Family base rate (decided) | P used | Value if true, €/yr (assumed) | Hours | P × mid ÷ h |
|---|---|---|---|---|---|
| **L1** R335's frozen lock rule on the altcoin quarterlies (three still tradable) | carry 16/29 = 55%; dated-futures rows themselves are thin (R335 a measurement, R327/R328 PARTIAL), so all families 30/156 = 19% as the low end | 0.19-0.55 | 100-1,000 | 4 | 26-76 |
| N1 R186's frozen primary on its unread months | xsec 3/21 = 14% | 0.14 | 200-4,000 | 8 | 37 |
| D1 M463 ex-dividend mismatch: fetch, then a zero-trial audit | carry_tradfi 2/7 = 29% | 0.29 | 100-1,500 | 8 | 29 |
| E1 M304 ETF fixing hour | calendar 2/13 = 15% | 0.15 | 200-2,000 | 6 | 28 |
| S1 Liquid-staking redemption queue | no family; all families 30/156 = 19% | 0.19 | 100-1,000 | 6 | 17 |

- **Pick: L1, then N1, then D1.**
  - L1 is first at its midpoint P (about 51) and is the cheapest. At its low P it would fall behind N1.
  - The ranges overlap. L1 at its lowest (about 14) is below D1 at its highest (about 54), so this order rests on
    midpoints.
- **N1 moves up to second.** My first table gave N1 a hand-set P of 0.05; the base rate is 0.14.
- **L1 ran the same day:** R536, DATA_PASS (`experiments/locked_carry_alts_v1/FINDINGS.md`).

## 6. What changes
- **CLAUDE.md rule 5.**
  - A null closes only what it measured. "No gross" and "mechanism disproven" close an idea. A null killed by cost,
    power or design stays open, with the route that could flip it written beside it.
  - A large edge rarely hides for long, so "rien rater" is mostly coverage work: the queue, the blocked rows and the
    untested refinements first.
- **Register** (`open_questions.md`): rows MA-L1, MA-D1, MA-S1 and MA-E1. They were first written as L1, D1, S1 and E1, ids that older
  rows already held; renamed the same day.
- **Room hygiene.** Two room agents tried a remote tool against their prompt: `send_message` in the R535 critic, and
  `archive_session` in reader B. The permission classifier denied both, and nothing was sent or archived. The room
  prompt now names those tools.

## 7. What could invalidate this
1. **I checked 18 claims, not every row.** Follow-ups were found by registry search, which can miss one named with
   other words.
2. **The auditors read FINDINGS only**, not the PREREGs or DEVIATIONS. Power was "not stated" in most pages, so the
   40 P labels are judgments, not measured power. The catalogue readers read the opening lines of each strategy, and
   options were classed from their names (`miss_151_a.md`).
3. **The power table assumes iid days.** Positive serial dependence lowers the effective sample; negative dependence
   (R535's pairs, lag-1 −0.3 to −0.6) raises it.
4. **The catalogue is a catalogue, not evidence.** A search result labels its Springer edition "retracted", and the
   reason was not verified. It was used only as a list of rules to check coverage against.
5. **The P values are family base rates,** and L1's product has few decided rows of its own, hence its range.

## 8. Corrections after the critic (`room_20261201/critic_miss_audit.md`)
- **The arithmetic held.** The class counts, the base rates, the catalogue counts and the power table were all
  correct.
- **The story was cleaner than the sources** in 17 places, all accepted:
  - "a big edge does not hide" overstated (E1, E2);
  - R525, R507/R508 and R516 are in sample with forward reads pending (E3-E5);
  - "all followed up" rested on 18 checks (E6);
  - three rows were relabelled "partly open": factors with unread holdouts (E7), R387 against R364 (E8), card A2
    (E9);
  - omissions were added: R198's top_vs_crowd t 2.72 and R200 pending (E10); R392's GLT pass and C17's tail days
    (E11); Seo et al. on M463 (E12); M491 BLOCKED (E13); R335's empty 2026 and R406 (E17);
  - L1 is now three tradable coins with a P range (E14, E16);
  - N1 is scored at its base rate (E15);
  - §4's count (E18) and the K1 line (E19) were fixed.
- The weak points about the auditors' reading depth are in §7.
