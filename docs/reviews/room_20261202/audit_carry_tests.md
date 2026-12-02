# Audit: every carry and settle test in the lab (room 2026-12-02)

Auditor report for the method dossier `docs/methods/carry.md`. Paths are under `/home/user/T`.

## Scope and sources

- **Rows in scope: 93** (one round per lane, 93 lanes). Families in scope, all containing "carry" or "settle":
  - `carry` (68 rounds), from `registry/lane_families.csv`;
  - `carry_tradfi` (15 rounds);
  - `settle` (10 rounds).
- **Excluded by the family rule:** `carry_execution_v1`, `carry_cost_qualification_v1`, `carry_targeted_costs_v1` (family `infra`, `lane_families.csv` lines 187, 188, 203) and `carrycrash_v1` (family `options`, line 31). They are out of scope.
- **Registry:** `registry/rounds.csv` (line numbers are the file's own lines).
- **Corrected verdicts:** `docs/reviews/room_20261125/label_caveats.md`, rows R529 to R537 (lines 15 to 23), and the pending lists at lines 47 and 53.
- **FINDINGS read:** the head of each `experiments/<lane>/FINDINGS.md` that exists (66 lanes), plus a grep of the first 60 lines of each for engine and cost terms. Numbers tables were read in part, not in full.
- **No FINDINGS file at its path (27 lanes):** `carry_fwd`, `boroslock_fwd`, `carrycost_hist_v1`, `cmecarry_v1`, `cmeterm_v1`, `cmeterm_v2`, `futroll_fwd`, `gap_combo_fast`, `gap_combo3_fast`, `hip3carry_fwd`, `lockcarry_fwd`, `lockcarry_fwd2`, `passive_kraken_fwd`, `settlehop_fwd`, `settlelit_fwd`, `xfund5_fwd`, `xfund_bfx_fwd`, `xfund_bg_fwd`, `xfund_dhl_fast`, `xfund_dhl_fwd`, `xfund_eea3_fwd`, `xfund_eea_fast`, `xfund_eea_fwd`, `xfund_fwd`, `xfund_kc_fwd`, `xfund_lt_fwd`, `xvroll_fwd`. For these the row uses the registry text (`rounds.csv` notes).
- **Strategy and reflection pages:** `docs/strategies/STRATEGY_BOOK.md` (card A1 at line 44, A2 at line 61, A4 at line 85) and `docs/reviews/approach_20261124.md` (line 62, the venue-mechanism map row for funding formula).
- **Not opened:** no `experiments/*/journal/` folder. No recursive grep over `experiments/`.

## Conventions

- `NS` means not stated in the registry row or the FINDINGS head read.
- Costs "7/14/21" are bp per leg per side at 1x/2x/3x.
- "R391 rule" is the gate-1 test (`experiments/reserved_batch2/FINDINGS.md:3`, rounds.csv:186): one-sided Newey-West p at alpha 0.05, plus a positive 2x mean, a positive 10% trimmed mean and a positive mean without the two best coins.
- Engine: "V1" is `lab.xfund` (`scripts/qx_run.py`, `lab/xfund.py`); "V2" is `lab/xfund_v2.py` (engine M468, from R437); "CARRYLANE" is `lab/carrylane.py`.
- Verdict column: the registry verdict. A second label follows after a semicolon when the FINDINGS or `label_caveats.md` gives a different one.
- Path:line in the last column is the FINDINGS verdict line when a FINDINGS file exists, else the registry row.

## Round table

| id | lane | held | signal and rule | engine | costs | window | verdict (registry / other) | path:line |
|---|---|---|---|---|---|---|---|---|
| R190 | carry_v1 | Binance perps and spot (`data/spot_pairs.json`) | enter trailing 72 h funding above 20% APR, exit below 10% (FINDINGS:9) | NS | spot 10 bp, 1x tier; 2x shown (FINDINGS:9, 19) | IS: discovery 2021-23, validation 2024-25H1 | CONFIRMED (in-sample) | experiments/carry_v1/FINDINGS.md:3; rounds.csv:10 |
| R191 | carry_holdout | as R190, one shot | same rule (prereg 132c120c) | NS | spot 10 bp; 5 bp and 2x shown (FINDINGS:12-14) | holdout 2025-07..2026-09, 457 days (FINDINGS:9) | CONFIRMED (t 2.07) | experiments/carry_holdout/FINDINGS.md:3; rounds.csv:11 |
| R220 | carry_fwd | Binance and MEXC perp plus spot | R191 rule, one bar late | NS | NS | forward from 2026-10-20, decision at 90 days | RUNNING / PENDING; no FINDINGS file | rounds.csv:44 |
| R223 | settle_v1 | crypto perps, top 50 and 51-100 by rank, at settlement | enter 1 h before if last rate at or below -0.20% (LONG_NEG) or at or above +0.20% (SHORT_POS); exit 1 h after | NS | bp per event, 1x/2x/3x shown; flat rate NS (FINDINGS:14-19) | IS discovery 2021-01..2023-12 (FINDINGS:11) | NULL; holdout unread | experiments/settle_v1/FINDINGS.md:8; rounds.csv:47 |
| R275 | xfund_v1 | Binance, Gate, Hyperliquid, MEXC perps; 867 coins on at least 2 venues | funding spread over L days; enter at or above threshold, widest first, K slots; exit below half the threshold; correlation at least 0.9 guard | V1 | 7/14/21 (FINDINGS:9) | IS 2021-01..2026-09 (FINDINGS:7); best of 560 books | PARTIAL (560 trials; gate 0) | experiments/xfund_v1/FINDINGS.md:3; rounds.csv:94 |
| R277 | xfund_kd_v1 | KuCoin and dYdX sets: gate+kucoin, binance+kucoin, kucoin+dydx, binance+dydx | R275 best book unchanged (L14d th5% K20); replication gate NW t above 2.5, both halves, 2x above 0 | V1 | 7/14/21 (FINDINGS:11) | IS: KuCoin from 2021-01-22; dYdX from 2023-12-06 (FINDINGS:16-19) | PARTIAL (2 of 4 sets replicate) | experiments/xfund_kd_v1/FINDINGS.md:3; rounds.csv:97 |
| R278 | xfund_fwd | A Gate+Hyperliquid L14 th5% K20; B Binance+MEXC; C Gate+MEXC L7 th10% | R275 rule | V1 (lab/xfund.py, parity with R275) | fill-accounted paper, 1x net (notes) | forward from 2026-10-22; 90 and 180 days | RUNNING / PENDING | rounds.csv:96 |
| R279 | xfund_kc_fwd | A Gate+KuCoin; B Binance+KuCoin (L14 th5% K20) | R278 rule; blocks delisted contracts | CARRYLANE | fill-accounted paper, 1x net | forward from 2026-10-22 | RUNNING / PENDING | rounds.csv:98 |
| R280 | levcarry_v1 | the five forward books (R278 A/B/C, R279 A/B) | same books; leverage 1-10 on isolated and cross margin; liquidation count | V1 (parity 1e-9) | 1x/2x/3x (FINDINGS:20-29) | IS 2021..2026 (FINDINGS:6) | DATA_PASS (measurement, 0 trials); lanes stay at 1x | experiments/levcarry_v1/FINDINGS.md:3; rounds.csv:99 |
| R281 | sizecarry_v1 | six carry books (R278 x3, R279 x2, batch binance+gate) | equal weight vs confidence tilt (spread, spread_persist, spread_vol); SPA test | V1 | decision at 2x; 1x and 3x shown (FINDINGS:21-28) | IS, book windows | NULL (30 trials) | experiments/sizecarry_v1/FINDINGS.md:3; rounds.csv:100 |
| R288 | xfund_lt_v1 | Lighter vs MEXC, KuCoin, Gate, Binance, Hyperliquid, dYdX | R275 book L14d th5% K20 | V1 (R294's carrylane parity 305/305, rounds.csv:113) | 5.5/11/16.5 (mean of 7 bp and 4 bp; FINDINGS:20-21) | from 2025-02-07 (MEXC 2025-05-12) to 2026-09-30 (FINDINGS:22) | CONFIRMED (5 of 6 sets) | experiments/xfund_lt_v1/FINDINGS.md:3; rounds.csv:111 |
| R294 | xfund_lt_fwd | MEXC+Lighter paper | R288 rule | CARRYLANE | 5.5/11/16.5 bp per leg (notes) | forward from 2026-10-23 | RUNNING / PENDING | rounds.csv:113 |
| R309 | capital_mix_v1 | MEXC+Lighter carry plus spot trend, fixed 50/50 initial capital | fixed allocation; 5 gates | NS | parent models' fees plus inventory charge (FINDINGS:12-17) | IS 2025-07-01..2026-09-30, 457 days (FINDINGS:14) | NULL (fails 3 of 5 gates) | experiments/capital_mix_v1/FINDINGS.md:3; rounds.csv:130 |
| R327 | dated_carry_v1 | inverse BTC/ETH dated futures vs MEXC spot (source component) | static carry to delivery; driver failed | NS | not computed (1x/2x/3x uncomputed) | source only, no economic window | PARTIAL (no economic result; 0 trials) | experiments/dated_carry_v1/FINDINGS.md:3; rounds.csv:148 |
| R328 | dated_carry_v2 | BTC-25DEC26 and ETH-25DEC26 vs MEXC spot; 250 USD face on 10,000 USDT | static to delivery; 162 of 216 scenarios calculable | NS (Fraction oracle) | assumed 3.5 bp inverse entry, 2.5 bp delivery, spot commission (FINDINGS:20-22) | one snapshot 2026-10-26 | PARTIAL (no net return established; 0 trials) | experiments/dated_carry_v2/FINDINGS.md:3; rounds.csv:149 |
| R335 | locked_carry_v1 | BTC and ETH coin-margined quarterly vs coin spot, held to expiry | enter if locked yield beats 3-month T-bill by a hurdle (2 coins x 3 hurdles, 6 trials) | NS | 1x/2x/3x (FINDINGS:4) | IS 2021-01..2026-09 (FINDINGS:4) | DATA_PASS (USEFUL) | experiments/locked_carry_v1/FINDINGS.md:3-4; rounds.csv:151 |
| R353 | settlehop_v1 | MEXC + Lighter, 12 books, 29 coins | hop around settlement, T-1h to T+1h, when last settled rate at or above 0.5% | NS | 20.1 bp round trip, measured (FINDINGS:10) | IS 2025-04-28..2026-09-30 (FINDINGS:5) | NULL (12 trials) | experiments/settlehop_v1/FINDINGS.md:3; rounds.csv:159 |
| R354 | settlehop_pred_v1 | Binance + Lighter, 26 coins | hop on a predicted rate (Binance premium formula) at or above 0.5%; exit T+1h | NS | 20.45 bp round trip (FINDINGS:14) | IS 2025-01-17..2026-09-30 (FINDINGS:5) | PASS by rule, recorded PARTIAL (6 trials) | experiments/settlehop_pred_v1/FINDINGS.md:3; rounds.csv:160 |
| R355 | settlehop_fwd | MEXC + Lighter, displayed rate at T-1h | M267 displayed-rate form; on-time hops | NS | measured books plus MEXC taker (notes) | forward from 2026-10-28 | RUNNING / PENDING; no FINDINGS file | rounds.csv:161 |
| R356 | settlehop_exit_v1 | Binance + Lighter, R354's 87 hops | R354 entry; exit at T+5 min (1-minute close) | NS | as R354 (FINDINGS:14-18) | IS as R354 | PASS by rule, recorded PARTIAL (5 trials) | experiments/settlehop_exit_v1/FINDINGS.md:3; rounds.csv:162 |
| R362 | settleticks_v1 | Binance aggTrades around 221 R354 hops (34 coins) | Binance taker enters T+15 s, against side receiving lump; exit T+60 s | NS | 8.5 bp per side (FINDINGS:28) | IS 2025-02-22..2026-08-13 (FINDINGS:5) | NULL (7 trials, 4 decided) | experiments/settleticks_v1/FINDINGS.md:3; rounds.csv:163 |
| R363 | settlelit_v1 | Lighter, 134 hops outside R356 (27 coins) | position on Lighter vs side receiving Binance lump; enter last trade before T, exit before T+1 min | NS | Lighter band, $1k order (FINDINGS:29; 3.8 bp round trip) | IS 2025-02..2026-08 (FINDINGS:7) | PASS by rule, recorded PARTIAL (6 trials; hops seen by R362) | experiments/settlelit_v1/FINDINGS.md:3; rounds.csv:164 |
| R364 | settlelit_fwd | Lighter scalp, \|e\| at or above 0.3% | forward, decision at T-1h+20 s | NS | walked Lighter book, listed taker (notes) | forward from 2026-10-28 | RUNNING / PENDING; no FINDINGS file | rounds.csv:165 |
| R382 | fundvol_v1 | R277 gate+kucoin saved daily series | vol-scaling or gating (6 variants); chosen on first half, tested on second | V1 (saved series) | 7/14/21 (FINDINGS:4) | split: choice 2021-05-03..2024-01-16; test 2024-01-17..2026-10-01 (FINDINGS:9-11) | NULL (6 trials) | experiments/fundvol_v1/FINDINGS.md:1; rounds.csv:174 |
| R384 | xfundint_v1 | R277 KuCoin books (gate+kucoin, binance+kucoin) | audit of settlement-interval effect; no new rule | V1 (replay identical to R277) | 7/14/21 | IS; post-scaling 69 days from 2026-07-25 (FINDINGS:21) | PARTIAL (registry); FINDINGS label robust | experiments/xfundint_v1/FINDINGS.md:3; rounds.csv:177 |
| R387 | settlelit_1h_v1 | Lighter; 222 Binance hourly-cycle settlements, previous rate at least 0.3% | R363 position; enter before T, cover T+1 min | NS | band 2.9 bp round trip (FINDINGS:18) | IS 2025-10..2026-09 (FINDINGS:8) | NULL (6 trials, t 1.64) | experiments/settlelit_1h_v1/FINDINGS.md:3; rounds.csv:182 |
| R388 | forcedswitch_v1 | Binance perps around forced hourly switch | enter T+1 h; exits 4, 8, 24 h; pre vs post era | NS | 40/80/120 bp round trip (FINDINGS:15) | IS pre/post switch (FINDINGS:9-13) | NULL (checks 2, 3 and 6 pass; 1, 4 and 5 fail) | experiments/forcedswitch_v1/FINDINGS.md:3; rounds.csv:185 |
| R389 | lighter_roll_fwd | Lighter BRENTOIL index roll steps | trade the step against documented roll | NS | NS | forward from 2026-11-06; window missed | ABANDONED (0 traded steps) | rounds.csv:184; experiments/lighter_roll_fwd/FINDINGS.md:3 |
| R390 | xfund_bg_fwd | Binance + Gate (C14, L14 th10% K20) paper | R279 rule, carrylane | CARRYLANE (parity 1402/1402 with R275) | fill-accounted 1x net | forward from 2026-11-04 | RUNNING / PENDING; no FINDINGS file | rounds.csv:181 |
| R391 | reserved_batch2 | KuCoin, dYdX, Lighter reserved long tail, paired with MEXC; R275 book | R275 rule; R391 gate-1 test | NS (qx_run_verified) | 7/14/21; not measured on these coins (notes) | 526 days from 2025-05-12 (notes) | PASS (recorded CONFIRMED) | experiments/reserved_batch2/FINDINGS.md:3; rounds.csv:186 |
| R405 | lockcarry_fwd | Deribit BTC/ETH locked cash-and-carry | paper lock, H0 | NS | NS | forward; never recorded (FRED user-agent failure) | ABANDONED (registry NULL, 0 trials) | rounds.csv:191 |
| R406 | lockcarry_fwd2 | Deribit BTC/ETH locked carry (R405 rerun) | same rule, paper | NS | NS | forward; first read at 4 settled locks or 2027-10-01 | RUNNING / PENDING; no FINDINGS file | rounds.csv:192 |
| R407 | locked_carry_mechanics_v1 | 12 invented inverse-coin cases, 90 fee/price worlds | fee-aware sizing and grid-exit cash mechanics | NS (lab/locked_carry.py) | declared 3x fees (FINDINGS:3-4) | synthetic; 0 trials | DATA_PASS (mechanics only) | experiments/locked_carry_mechanics_v1/FINDINGS.md:3; rounds.csv:193 |
| R412 | boroslock_v1 | Boros (Pendle) funding locks, BTC/ETH on Binance and Hyperliquid (67 markets) | lock at best bid; realized vs locked | NS | order-book bids, $10k (FINDINGS:5-6) | IS maturities 2025-09-26..2026-09-25 (FINDINGS:7) | DATA_PASS (LOCK_HOLDS on both venues; runner label bug disclosed, FINDINGS:9-10) | experiments/boroslock_v1/FINDINGS.md:3; rounds.csv:198 |
| R413 | boroslock_fwd | Boros locks on Binance and Hyperliquid, live bids | forward mechanics check | NS | live order-book bids | forward; first read at 4 settled locks | RUNNING / PENDING; no FINDINGS file | rounds.csv:199 |
| R418 | kraken_carry_v1 | Kraken EEA BTC/ETH fixed-quantity spot/perp carry | static, Dec 1 to Nov 1 continuous hold; 24 cost/capital cases | NS (offline model) | current Tier 1 fees (FINDINGS:17-22) | IS (historical) | REGISTERED / PENDING; native verdict DOES_NOT_CLEAR for all 8 cases | experiments/kraken_carry_v1/FINDINGS.md:3; rounds.csv:204 |
| R424 | cde_carry_screen_v1 | CDE/Kraken opposing linear perps, BTC and ETH, $5,000 per venue | static fixed quantity, 28 days | NS | current fees, recorded depth drag (conditional) | IS 2026-08-10..2026-09-07 (FINDINGS:9) | REGISTERED / PENDING; native PARTIAL_PROXY, all 4 arms negative | experiments/cde_carry_screen_v1/FINDINGS.md:1-4; rounds.csv:210 |
| R430 | okxcarry_v1 | OKX Europe X-Perp short, spot long, BTC and ETH | static, notional x1.5 (L=2) | NS | 0.30% round trip (FINDINGS:17) | 95 days, 2026-08-06..2026-11-09 (FINDINGS:6) | NULL (2 trials) | experiments/okxcarry_v1/FINDINGS.md:1; rounds.csv:216 |
| R436 | stock_carry_v1 | MEXC US-stock/ETF perps shorted, hedged with cash stock | weekly selection of top trailing funding; L in {7,14}, K in {3,5,10}, entry 10 or 20%/yr | NS | API fee, 1x/2x/3x (FINDINGS:1-8) | NS in head | NULL (12 trials) | experiments/stock_carry_v1/FINDINGS.md:1; rounds.csv:222 |
| R437 | carry_v2_audit_v1 | R275's 7 headline books (incl. R278 A/B/C, R390 A) | same rule, rerun on corrected engine | V2 (M468, lab/xfund_v2.py) | 7/14/21 | IS 2021..2026-09 | CONFIRMED (all 7 survive; gate 0) | experiments/carry_v2_audit_v1/FINDINGS.md:3; rounds.csv:224 |
| R438 | carry_v2_audit_kc_v1 | R279 A (gate+kucoin), B (binance+kucoin), KuCoin archive | same rule on V2 | V2 | 7/14/21 | IS on R277 archive | CONFIRMED (both survive) | experiments/carry_v2_audit_kc_v1/FINDINGS.md:3; rounds.csv:225 |
| R439 | carry5_v1 | binance+gate+hyperliquid+mexc+kucoin | L14d th10% K20, one book over five venues | V2 | 7/14/21 (FINDINGS:21) | IS 2021..2026 (2,078 days) | CONFIRMED (+18.46%/yr, t 8.71; gate 0) | experiments/carry5_v1/FINDINGS.md:3; rounds.csv:226 |
| R440 | xfund5_fwd | five-venue book (R439) paper | R279 rule | CARRYLANE (v1) | fill-accounted 1x | forward from 2026-11-11 | RUNNING / PENDING | rounds.csv:227 |
| R441 | xperp_carry_v1 | OKX Europe crypto X-Perps, short those with highest trailing 7-day realized funding | gate 0 reported, decides nothing | NS | 1x/2x/3x (FINDINGS:14-23) | gate 0, 83 days, 2026-08-20..11-10 (FINDINGS:13) | RUNNING / PENDING; no verdict at gate 0 | experiments/xperp_carry_v1/FINDINGS.md:3; rounds.csv:228 |
| R442 | xperp_stock_v1 | OKX Europe 62 US-stock X-Perps | short high-funding stock X-Perps; 50 bp round trip both legs (FINDINGS:31) | NS | 50 bp round trip, 1x/2x/3x | gate 0, 83 days, unseen (FINDINGS:11) | NULL (stop) | experiments/xperp_stock_v1/FINDINGS.md:3; rounds.csv:229 |
| R443 | xperp_hl_v1 | OKX Europe crypto X-Perps vs Hyperliquid perps | cross-venue spread, gate 0 | NS | 1x/2x/3x (turnover drives cost, FINDINGS:24) | gate 0, 2026-08-20..11-10 | RUNNING / PENDING; reported, decides nothing | experiments/xperp_hl_v1/FINDINGS.md:3; rounds.csv:230 |
| R444 | hlspot_carry_v1 | Hyperliquid spot vs perp, 12 pairs (HYPE, UBTC, UETH, ...) | spot-against-perp carry, all days | NS | 1x/2x/3x (FINDINGS:16-19) | gate 0, 2025-01-01..2026-11-10, 679 days (FINDINGS:14) | NULL (stop) | experiments/hlspot_carry_v1/FINDINGS.md:3; rounds.csv:231 |
| R445 | hlspot_pm_v1 | Hyperliquid spot vs perp, HYPE and BTC only | same, capital N x 1.1 decides | NS | 1x/2x/3x (FINDINGS:16-18) | gate 0, 2025-01-01..2026-11-10 | CONTINUE to gate 1 (registry RUNNING / PENDING) | experiments/hlspot_pm_v1/FINDINGS.md:3; rounds.csv:232 |
| R470 | xvfund_v1 | trade.xyz vs Lighter, same US-stock perp | cross-venue funding carry; bar 3 pts and t at least 2 | NS | cost -2.91%/yr on A (rounds.csv notes) | A 2025-12-03..2026-08-31, 272 days (FINDINGS:4) | NULL | experiments/xvfund_v1/FINDINGS.md:3; rounds.csv:257 |
| R474 | tltcarry_fwd | trade.xyz TLT perp hedged with DTLA (iShares 20+yr UCITS ETF) | long/hedged carry, weekly, London closes | NS | assumed 5 bp ETF, 2.9 bp perp, 10 bp transfer (FINDINGS:37) | forward; held read 2026-09-24..11-10 is not evidence (FINDINGS:6-7) | PENDING (futility read 2027-02-13) | experiments/tltcarry_fwd/FINDINGS.md:3; rounds.csv:261 |
| R475 | hip3stock_v1 | trade.xyz US-stock perps hedged with stock; up to 5 slots | weekly: enter at or above 12%/yr trailing funding; 3 configs | NS | 1x/2x/3x (FINDINGS:17-20) | A 2026-01-16..07-17, 27 weeks (FINDINGS:4) | PASS by rule, recorded PARTIAL (3 trials) | experiments/hip3stock_v1/FINDINGS.md:3; rounds.csv:262 |
| R476 | hip3other_v1 | other HIP-3 deployers' stock perps (9 dexes, 75 US equities) | R475 rule on other deployers | NS | 1x/2x/3x | A 2026-01-16..07-17 (FINDINGS:5) | PASS by rule, recorded PARTIAL (3 trials) | experiments/hip3other_v1/FINDINGS.md:3; rounds.csv:263 |
| R477 | xyztwin_v1 | xyz index/ETF/metal perps hedged with London twins (11 pairs) | R475 rule | NS | 1x/2x/3x (FINDINGS:5-6) | A 2026-01-16..07-17 (FINDINGS:5) | PARTIAL (3 trials) | experiments/xyztwin_v1/FINDINGS.md:3; rounds.csv:264 |
| R478 | rollcarry_v1 | trade.xyz futures-priced perps: NATGAS (decides), CL, BRENTOIL; UNG hedge | weekly short perp, roll vs funding | NS | 1x/2x/3x; cost 0.36 (FINDINGS:6) | A 25 weeks, 2026-01-30..07-17 (FINDINGS:4) | PARTIAL (3 trials) | experiments/rollcarry_v1/FINDINGS.md:3; rounds.csv:265 |
| R479 | hip3carry_fwd | trade.xyz stock perps, R475 rule, two books | weekly rule forward | NS | measured by recorder (notes) | forward from 2026-11-16 | RUNNING / PENDING; no FINDINGS file | rounds.csv:266 |
| R480 | futroll_fwd | trade.xyz NATGAS perp short hedged (CL, BRENTOIL reported) | forward roll-carry, cycles 1-12 | NS | NS | forward from 2026-11-13 | RUNNING / PENDING; no FINDINGS file | rounds.csv:267 |
| R481 | ltroll_v1 | Lighter NATGAS (WTI, BRENTOIL, XCU) futures-priced perps | funding vs roll, 7 cycles | NS | 1x/2x/3x (FINDINGS:4) | 2026-03-24..10-14, 7 cycles (FINDINGS:4) | NULL (4 trials) | experiments/ltroll_v1/FINDINGS.md:3; rounds.csv:268 |
| R482 | xvroll_fwd | trade.xyz NATGAS short and Lighter long, equal notional | cross-venue roll carry, forward | NS | NS | forward from 2026-11-16 | RUNNING / PENDING; no FINDINGS file | rounds.csv:269 |
| R483 | carryhurdle_v1 | six forward carry books (R278 A/B/C, R390 A, R279 A/B) vs sUSDe | beat passive hurdle; 2 engines x 3 costs x 4 benchmarks x 3 windows | BOTH | 1x/2x/3x | 2024-02-17..2026-09-30 (FINDINGS:14) | CONFIRMED (3 beat, none lose) | experiments/carryhurdle_v1/FINDINGS.md:3; rounds.csv:270 |
| R499 | carrycost_hist_v1 | R390 C14 book, binance+gate | cost-only read of real entries and exits | NS | recorded book cost | 2021-07..2026-09 (superseded by R500) | REGISTERED / PENDING; 0 trials; no FINDINGS file | rounds.csv:279 |
| R500 | carrycost_hist_v2 | R390 C14 book, binance+gate | recorded book cost at $1,000 per leg, each real entry and exit | NS | recorded cost; flat 7 bp gives +9.79%/yr (FINDINGS:5-6) | 2021-07-01..2026-09-30 (FINDINGS:16) | COST_OK; registry REGISTERED / PENDING | experiments/carrycost_hist_v2/FINDINGS.md:3; rounds.csv:280 |
| R501 | cmecarry_v1 | CME bitcoin future (MBT) vs Binance perp | basis carry, 7-day signal (PREREG) | NS | CME fees, NS | 2021-05..2026-09 | REGISTERED / PENDING; crashed; superseded by R502; no FINDINGS file | rounds.csv:281 |
| R502 | cmecarry_v2 | CME BTC future (MBT) vs Binance perp | basis carry; 1x | NS | mean CME cost 10.9 bp per side (FINDINGS:20) | 2021-05-03..2026-09-30 (FINDINGS:5) | CARRY_WEAK (+2.89%/yr, t 3.19); registry REGISTERED / PENDING | experiments/cmecarry_v2/FINDINGS.md:3; rounds.csv:282 |
| R503 | cmeterm_v1 | 13 CME commodity roots | term-structure carry, inverse-volatility rank (superseded) | NS | NS | superseded; no statistic (rounds.csv:284) | REGISTERED / PENDING; no FINDINGS file | rounds.csv:283 |
| R504 | cmeterm_v2 | as R503 | plumbing only | NS | NS | superseded; no statistic | REGISTERED / PENDING; no FINDINGS file | rounds.csv:284 |
| R505 | cmeterm_v3 | 13 CME roots, 2010-09..2026-10 | inverse-volatility, k = a third of valid roots, entry next settlement day (FINDINGS:35) | NS | 0.44%/yr at 1x (FINDINGS:5) | 2010-09..2026-10 (FINDINGS:4) | CARRY_NULL (-0.76%/yr); registry REGISTERED / PENDING | experiments/cmeterm_v3/FINDINGS.md:3; rounds.csv:285 |
| R506 | cmeterm_grid_v1 | 13 CME roots | 432 cost- and confidence-aware variants, walk-forward | NS | 1x/2x/3x (FINDINGS:19-20) | walk-forward 2014-01..2026-10 (FINDINGS:4) | GRID_WEAK (SPA p 0.133); registry REGISTERED / PENDING | experiments/cmeterm_grid_v1/FINDINGS.md:3; rounds.csv:286 |
| R507 | xfund_bfx_v1 | Binance + Bitfinex (69 coins) | R275 book, gate 1 | V1 (lab.xfund) | 7/14/21 (FINDINGS:12, 19-20) | IS 2021-01-22..2026-09-30 (FINDINGS:16) | PASS (gate 1, another venue); registry RUNNING / PENDING, no caveat row | experiments/xfund_bfx_v1/FINDINGS.md:3; rounds.csv:287 |
| R508 | xfund_eea_v1 | Kraken + Hyperliquid (111 coins) | R275 book, R391 gate 1 | V1 (lab.xfund) | 7/14/21 | IS 2025-12-08..2026-11-15 (FINDINGS:16) | PASS; registry RUNNING / PENDING; 97% of return from coins under $100k/day on Kraken (FINDINGS:12-13) | experiments/xfund_eea_v1/FINDINGS.md:3; rounds.csv:288 |
| R509 | xfund_eea_fwd | Kraken + Hyperliquid paper | R508 rule | NS | doubled measured costs (notes) | forward; 90 and 180 scored days | RUNNING / PENDING; no FINDINGS file | rounds.csv:289 |
| R510 | xfund_eea_fast | R509 journal, early read | R508 rule | NS | measured | early read about 2026-12-19 | RUNNING / PENDING; no FINDINGS file | rounds.csv:290 |
| R511 | xfund_kaster_v1 | Kraken + Aster, 31 never-read Kraken coins | R275 book, R391 gate 1 | NS | 7/14/21 (FINDINGS:17-19) | 2025-12-31..2026-11-15 (FINDINGS:14) | PASS; registry RUNNING / PENDING | experiments/xfund_kaster_v1/FINDINGS.md:3; rounds.csv:291 |
| R512 | xfund_eea3_fwd | Kraken + Hyperliquid + Aster paper | R511 three-venue book; anytime-valid rule | NS | measured | forward | RUNNING / PENDING; no FINDINGS file | rounds.csv:292 |
| R513 | passive_kraken_v1 | Kraken 68 thin perps (132 contracts) | resting maker order at decision time, taker fallback at 6 h, vs immediate taker | NS | maker 2 bp, taker 5 bp; $1k walk (FINDINGS:4, 14-16) | 2026-08-17..2026-11-15 (notes) | PASS (gate 0, cost measurement); registry RUNNING / PENDING | experiments/passive_kraken_v1/FINDINGS.md:3; rounds.csv:293 |
| R514 | passive_kraken_fwd | Kraken thin perps, forward | R513 measure, forward | NS | measured | forward | RUNNING / PENDING; no FINDINGS file | rounds.csv:294 |
| R515 | xfund_kokx_v1 | Kraken + OKX Europe X-Perps (91 coins) | R275 book, R391 gate 1 | NS | 7/14/21 (FINDINGS:13-17) | 2026-08-31..2026-11-15 (FINDINGS:12) | PASS (gate 0); registry RUNNING / PENDING | experiments/xfund_kokx_v1/FINDINGS.md:3; rounds.csv:295 |
| R516 | xfund_listing_v1 | Binance + Hyperliquid, younger venue aged 3-21 days | listing phase; primary enter at 20%/yr, K=10; 10% and 50% reported | NS | 7 bp per leg (FINDINGS:19) | 2023-06-01..2026-09-30 (FINDINGS:16) | PASS (gate 0); registry RUNNING / PENDING | experiments/xfund_listing_v1/FINDINGS.md:3; rounds.csv:296 |
| R517 | hip3list_v1 | HIP-3 dexes, 160 markets on 10 dexes | listing phase; 20%/yr, K=10 | NS | 1x 7 bp (FINDINGS:17) | 2025-11-15..2026-11-20 (FINDINGS:14) | FAIL (gate 0); registry RUNNING / PENDING | experiments/hip3list_v1/FINDINGS.md:3; rounds.csv:297 |
| R518 | hip3gap_v1 | HIP-3 dexes, same ticker on different dexes | R275 book on xfund_v2, L14d th5% K20 | V2 (FINDINGS:10) | 7/14/21 (FINDINGS:13-15) | 2025-12-04..2026-11-20 (FINDINGS:10) | FAIL (gate 0); registry RUNNING / PENDING | experiments/hip3gap_v1/FINDINGS.md:3; rounds.csv:298 |
| R519 | deribitgap_v1 | Deribit linear USDC perps vs Hyperliquid, 89 coins | static long Deribit, enter at spread at or above 0 (StaticBook), held | NS (own runner) | 1x 7 bp per leg; 2x, 3x (FINDINGS:16-20) | 2023-06-10..2026-11-17 (FINDINGS:15) | FAIL (wrong sign at entry; t -1.81); registry RUNNING / PENDING | experiments/deribitgap_v1/FINDINGS.md:3; rounds.csv:299 |
| R520 | xfund_dhl_fwd | Deribit + Hyperliquid, 89 coins, paper | R275 book L14d th5% K20, hourly bars | NS (lab/deribit.py) | measured books (STRATEGY_BOOK A2, line 61) | forward from 2026-11-21 | RUNNING / PENDING; no FINDINGS file | rounds.csv:300 |
| R521 | xfund_dhl_fast | R520 early read, net of measured costs | R520 rule | NS | measured | forward; power 0.67 at 30 days | RUNNING / PENDING; no FINDINGS file | rounds.csv:301 |
| R523 | gap_combo_fast | pooled R509 (Kraken+HL) and R520 (Deribit+HL), equal weight | pooled fast read | NS | measured | forward; calibrated power | RUNNING / PENDING; no FINDINGS file | rounds.csv:303 |
| R524 | xfund_bfx_fwd | Binance + Bitfinex, 69 coins, paper | R507 book | NS (lab/bitfinex.py) | NS | forward | RUNNING / PENDING; no FINDINGS file | rounds.csv:304 |
| R525 | gap_breadth_v1 | 12 pairs: Kraken, Bitfinex, Deribit x Binance, Gate, Hyperliquid, KuCoin | R275 book per pair; equal-weight portfolio of live pairs | V2 (FINDINGS:25) | 7 bp (1x), 2x (FINDINGS:5-14) | IS 2021-01-22..2026-09-30 (FINDINGS:14) | PASS (Sharpe 5.5, t 11.96); registry RUNNING / PENDING, no caveat row | experiments/gap_breadth_v1/FINDINGS.md:3; rounds.csv:305 |
| R526 | risk_limits_v1 | R525 book with entry filters (agree, active) and hourly stop | filters: legs within 2% at entry; each leg quoted in at least 20 of the last 24 h (docs/strategies/STRATEGY_BOOK.md:28-29); hourly stop; delay 1 day | V2 (base reproduces R525) | 7 bp plus 1% per leg on stopped trades (FINDINGS:17) | IS 2021-01..2026-09 (FINDINGS:13) | PASS by rule (all limits adopted); registry RUNNING / PENDING | experiments/risk_limits_v1/FINDINGS.md:3; rounds.csv:306 |
| R527 | gap_combo3_fast | pooled R509, R520, R524, equal weight | pooled fast read | NS | measured | forward | RUNNING / PENDING; no FINDINGS file | rounds.csv:307 |
| R529 | roll_frontrun_v1 | CME calendar spreads, 2010-2026 (energy, metals, grains) | long next contract, short expiring; entry last settlement before m, exit 9th settlement day | NS | 2, 4, 6 bp per event (FINDINGS:11-14) | IS 2010-2026 (FINDINGS:11) | FAIL (NULL, +0.97 bp at 2 bp, t 0.24); registry RUNNING / PENDING; label_caveats line 15 gives FAIL | experiments/roll_frontrun_v1/FINDINGS.md:3; label_caveats.md:15; rounds.csv:309 |
| R531 | carry_meta_v1 | R525's 12 pairs, equal weight | ML logistic meta-label (7 variables), purged quarterly walk-forward, skip if p below 0.5 | V2 (equivalence checked, rounds.csv:311 notes) | 1x/2x/3x, 7 bp per leg (FINDINGS:9) | test 2024-01..2026-09 (FINDINGS:8) | FAIL (2x: -0.35%/yr, t -0.97); registry REGISTERED / PENDING, prereg sha empty; label_caveats lines 16-17 give FAIL | experiments/carry_meta_v1/FINDINGS.md:3; label_caveats.md:16-17; rounds.csv:311 |
| R533 | mechanism_placebo_v1 | R525's pairs over 7 venues (21 pairs) | placebo: rank of the true floor labeling among 35 labelings | V2 (reproduces R525 within 0.01) | 7 bp per leg | common window 2025-12-01..2026-09-30 (FINDINGS:10) | NULL (rank 4 of 35); label_caveats line 19 gives NULL | experiments/mechanism_placebo_v1/FINDINGS.md:3; label_caveats.md:19; rounds.csv:313 |
| R535 | gap_breadth_ext_v1 | R525's 12 books extended to 2026-11-16 | same books, unchanged; Binance, Gate, Bitfinex extended | V2 (reproduces R525 to 1e-16) | 1x/2x/3x; 2x called realistic | forward extension, 47 days 2026-10-01..11-16 (FINDINGS:15) | WEAK (+0.82%/yr, t 0.25); label_caveats line 21 gives WEAK | experiments/gap_breadth_ext_v1/FINDINGS.md:3; label_caveats.md:21; rounds.csv:315 |
| R536 | locked_carry_alts_v1 | COIN-M quarterlies on 8 altcoins (BNB, XRP, SOL decided) | R335 locked cash-and-carry rule at 3% hurdle | NS (R335 rule) | 25 bp round trip at 1x (FINDINGS:30) | own coin windows; 2026 offer rare (FINDINGS:3) | DATA_PASS (3 coins useful); label_caveats line 22 gives DATA_PASS | experiments/locked_carry_alts_v1/FINDINGS.md:3; label_caveats.md:22; rounds.csv:316 |
| R537 | xyz_div_premium_v1 | trade.xyz equity perps around 13 dividend ex-dates | premium before ex-date vs dividend, last 4 session hours | NS | no P&L computed | events, median r 0.13 (FINDINGS:5) | NOT_PRICED; label_caveats line 23 gives NOT_PRICED | experiments/xyz_div_premium_v1/FINDINGS.md:3; label_caveats.md:23; rounds.csv:317 |

## Design dimensions seen

Counts are over the 93 rounds. They come from my tags in the table above, so they are as accurate as the rows.

- **Instrument class:**
  - cross-venue funding spread (XV): 42;
  - tradfi or commodity perp or futures (TF): 12;
  - dated or CME futures, or COIN-M quarterlies (DQ): 14;
  - single-venue funding carry with a spot or stock hedge (SV): 11;
  - settlement-window hop (SH): 8;
  - Boros lock (LK): 2;
  - settlement-event study (EVT, SET): 2;
  - execution measurement (ORDER): 2.
- **Entry rule:**
  - threshold, widest first into K slots (THR): 60;
  - always on or static book (ALL): 17;
  - settlement or roll event (EVT): 5;
  - lock at a rate (LOCK): 4;
  - inverse-volatility ranking (RNK): 3;
  - order placement (ORDER): 2;
  - pooled read of other rounds (POOL): 2.
  - Ranking alone, without a threshold, is only in the three CME term-structure rounds.
- **Funding signal:** realized or settled funding (REAL): 75; predicted or displayed rate, Boros fixed rate or premium (PRED): 9; not applicable (NA): 9. The predicted-rate rounds are all settlement hops (R354, R355, R356, R362, R363, R364) plus R412, R413 and R537.
- **Costs:**
  - flat grid (FLAT): 33;
  - measured from books, fees or recorder (MEAS): 29;
  - assumed or stated fee schedule (ASSUMED): 9;
  - not stated (NS): 21;
  - not applicable (NA): 1.
- **Maker vs taker:** a resting (maker) order is tested in 2 rounds only (R513, R514). The other 91 assume taker fills or do not say.
- **Exit and holding:**
  - exit when the spread falls below the threshold or half of it (EXIT_THR): 46;
  - fixed period, weeks, cycles or days (FIXED): 27;
  - held to expiry (EXPIRY): 9;
  - exit at a fixed time after entry (EXIT_TIME): 5;
  - event window around settlement (EVENT_WIN): 3;
  - stop-loss (EXIT_STOP): 1;
  - other (OTHER): 1;
  - exit at ex-date (EVT_EXDATE): 1.
- **Engine:**
  - V1 (`lab.xfund`): 10 (R275, R277, R278, R280, R281, R288, R382, R384, R507, R508);
  - V2 (`lab/xfund_v2.py`, M468): 9 (R437, R438, R439, R518, R525, R526, R531, R533, R535);
  - CARRYLANE (`lab/carrylane.py`): 4 (R279, R294, R390, R440);
  - both engines: 1 (R483);
  - not stated: 69.
  - The R275 book is on V1 until R437, when the engine was corrected (`experiments/carry_v2_audit_v1/FINDINGS.md:4-7`).
- **Window:** in-sample (IS) 56; forward on paper (FWD) 26; gate-0 read of a 2026-08 window (GATE0) 5; holdout 1 (R191); snapshot 1 (R328); synthetic 1 (R407); benchmark 1 (R483); walk-forward 1 (R506); not applicable 1 (R504).
- **Sizing:** equal weight across slots (EQ): 88; confidence tilt (CONF): 2 (R281, R506); volatility scaling (VOL): 1 (R382); fixed capital mix (MIX): 1 (R309); ML filter (ML): 1 (R531).
- **Venue pair choice:**
  - one pair set picked by search: R275 (560 books, best of the set, `experiments/xfund_v1/FINDINGS.md:3`). Every later round replicates its rule on a new pair set, so the selection carries over.
  - Pair sets are then chosen in turn: KuCoin, dYdX, Lighter, Bitfinex, Kraken, OKX Europe, Deribit, HIP-3, trade.xyz, Hyperliquid spot. Each is one or a few rounds.
  - Venues the lab had not read for carry before (per rounds.csv notes): KuCoin and dYdX (R277), Lighter (R288), Bitfinex (R507), Aster (R511), Deribit (R519). Kraken (R508) and OKX Europe (R515) were partly seen (rounds.csv:288, 295 notes).
- **Coin universe:**
  - the full set of coins on both venues, filtered by a rule: most XV rounds;
  - a named set (BTC and ETH, or fewer): about 12 rounds, e.g. R335, R406, R412, R413, R418, R424, R430, R445, R502, R536;
  - stocks or commodity roots: TF 12 and CME or commodity DQ 14 (these two overlap with the lists above).
- **Threshold level (approximate counts, from the rule text in the table):**
  - 5%/yr with L14d and K=20: the R275 family, about 25 rounds;
  - 10%/yr: R278 C, R390, R439, R440;
  - 20%/yr: R516 primary, R517;
  - 12%/yr: the R475 family (TF).
- **Gate or decision rule:** the R391 gate-1 test (four checks) is used in R507 to R535. Earlier forward rules (R278 and others) use NW t at least 2.5 at 90 and 180 days.

## Dimensions never varied (what every round held fixed)

- **Hedge structure:** every cross-venue round goes long the venue that pays less funding and short the venue that pays more. No round uses a reverse carry (short perp, long borrowed spot). The lab's own note: "no reverse carry (needs borrowed spot)" (`experiments/carry_v1/FINDINGS.md:24`).
- **Leverage:** all paper and forward rounds run at 1x per leg. Leverage is varied only in R280 (a measurement, `experiments/levcarry_v1/FINDINGS.md:4-5`).
- **Price exposure:** no round forecasts price. The carry books are funding minus cost; their price legs are reported as residual risk.
- **Liquidation:** modelled in R280 and in R478 (isolated margin, rounds.csv:265 notes). The other rounds do not state it (NS).
- **Equal weight:** 88 of 93 rounds weight their slots equally.
- **Frozen before the read:** nearly all rounds write a PREREG and freeze it before any statistic. Forward rounds are paper only; the registry notes say no real money without `lab.gate.go_real` (rounds.csv:44).
- **Signal horizon:** trailing realized funding over 14 days in the R275 family (L14d). Some rows use 7 days (R278 C, L7 inside R281's six books) or 3 days (some R275 survivors, `experiments/xfund_v1/FINDINGS.md:1-3` and rounds.csv:94 notes). Settlement-window rounds use only the last settled rate or a predicted rate, not a multi-day window.
- **Universe start:** IS windows start in 2021 or later, by venue history. Most IS windows end 2026-09-30. Forward paper starts in Oct or Nov 2026.
- **Exit at the threshold:** in the R275 family the spread exit is half the entry threshold. Across all rounds 46 use a threshold-based exit (EXIT_THR).
- **Gate 0 on seen data:** several rounds re-read data earlier rounds had already read (R288, R384, R525, R535; R508 and R515 partly, per their notes). R391, R507 and R519 were on data the lab had not read for carry (R507 fetched after its freeze, `experiments/xfund_bfx_v1/FINDINGS.md:9-11`). The unseen-data test is the forward paper lane.

## Notes for the dossier

- Verdict conflicts to check: R507, R508, R511, R515, R516, R518, R519, R525 and R526 have a FINDINGS verdict but registry status RUNNING / PENDING. `label_caveats.md` lists them only as heuristic lab-board candidates (section at line 31 and its table below it), not as corrected verdicts. R500, R502, R505, R506 have FINDINGS verdicts but registry REGISTERED / PENDING. R391 is PASS in FINDINGS and CONFIRMED in the registry, as recorded.
- R412 is DATA_PASS in the registry. Its runner printed LOCK_DEVIATES for Binance because of a falsy-zero bug, which FINDINGS:9-10 discloses. The four-check verdict on the runner's own numbers is LOCK_HOLDS.
- R275's best book (L14d th5% K20) is chosen from 560 books. Its replications (R277, R288, R507, R508, R511, R515, R516, R518, R525) keep the rule fixed, so they test the venue, not the selection of the rule.
- Costs in R288 and R294 are assumed (the mean of 7 bp and 4 bp, `experiments/xfund_lt_v1/FINDINGS.md:20-21`). R288's CONFIRMED label is therefore at assumed costs.
