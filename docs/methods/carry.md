# Dossier: funding carry on perpetual futures (and its cousins)

Started 2026-12-02 (CLAUDE.md rule 16). Carry has the lab's best record: 16 of its 29 decided tests passed their
frozen rule, against 19% for all families (`scripts/base_rates.py`). Those 16 are in-sample or gate-0 passes (one is
a cost measurement), and none has yet passed forward paper (the script's own docstring). Room reports in `docs/reviews/room_20261202/`: `reader_carry_field.md`
(the field), `audit_carry_tests.md` (93 lab rounds), `m047_discovery/` (the convergence rung). The passages marked ✓
I checked myself on the PDF.

## 1. The original source and the venue's rule
- **The quantity is set by each venue's formula, not by a paper.** On Binance, funding per 8 hours is
  Φ(p) = κp + clamp(ι − κp, −γ, γ), with κ = 1, γ = 0.05% and ι = 0.01% (HMRW eq. 7, p.19; App. B ✓ PDF p.64).
  - The premium p is from impact bid and ask prices against the index, sampled every 5 seconds and averaged with
    weights that rise toward the payment (HMRW App. B, p.62-63; page labels in this dossier mix printed and PDF
    pages, as the reader's report does).
  - Inside the clamp, funding is fixed at ι: "when the premium index is close to the clamp region, the funding rate
    is fixed at the interest component" ✓ (PDF p.64). The clamp binds in 36-45% of hours (Table B.1).
  - The clamp is not a cap. The outer cap is ±3% for contracts at 25x or below (App. B, p.65).
- **Venues differ in this rule:** the floor (ι), the clamp, the interval (1, 4 or 8 hours), the outer cap. The lab's
  design-gap books are built on that difference (Kraken has no interest term; `docs/reviews/approach_20261124.md`
  §4). Each venue's rule page is read before its data (CLAUDE.md step 0, L077).
  - **Measured 2026-12-08** (`docs/archive/kraken_funding_check_20261208.md`): 1.43 million hourly Kraken prints
    (178 contracts, 2025-11 .. 2026-11-18) show no pin at Binance's interest level: the density passes through
    1.25e-5 an hour without a step, BTC and ETH included.
    - A search over every value finds 15 repeated values on 7 small contracts (≥ 2% of a contract's prints), none
      near the interest level. Each sits in 1-3 long spells (MON's longest 977 h): frozen feeds, not a recurring pin.
      At 0.5% the only recurring values are USDC's −3e-6 and −4e-6, a stablecoin perp near zero.
    - The cap regime changed from ±0.25% to ±0.5% an hour from 2026-06-02 (10 contracts switch that day, 86 of 90
      by October). No lab page had recorded the change.
    - Caps are per contract: DEXE printed up to 2% an hour in July 2026.
    - So histories that span June 2026 mix cap regimes on small coins (critic applied 2026-12-09).
  - **Measured 2026-12-09, Deribit** (`scripts/check_deribit_funding_rule.py`, prints to 2026-11-18 only; not yet read
    by a critic):
    - 848,888 hourly prints on 151 contracts (2022-03 .. 2026-11-18) show no pin at 1.25e-5: 0.001% within 1e-9, and
      the density passes through it without a step. No other value holds ≥ 2% of any contract's prints with ≥ 50
      prints (`mass_points`' defaults).
    - Many prints are exactly **zero**: 7.09% of all, 23.07% on BTC and 14.65% on ETH. By year: 3.6% (2022), 1.5%,
      6.2%, 12.5%, 8.2% (2026).
    - The zeros vary with the regime, so they are not a constant floor. BTC's monthly share runs from 8% (2026-10)
      to 52% (2026-04). 54% of zero spells last one hour. A listing artifact is ruled out: 2.8% are zeros in a
      contract's first 30 days against 7.7% after (second critic).
    - Seven BTC days are zero in all 24 hours: 2022-09-17, 10-17, 10-19, 10-24 and 11-03, then 2026-05-09 and 07-04.
      ETH has no zero on the five 2022 days, and is zero 58% and 29% of the hours on the two 2026 days. So the 2022
      days look like stale spells on one contract, not a market-wide dead zone.
    - A dead zone around zero would fit the calm-hour zeros. A search summary quotes the formula as "Maximum
      (0.025%, Premium Rate) + Minimum (-0.025%, Premium Rate)", but Deribit's own pages refuse the fetch (403). So
      the formula is unread at the source, and the zeros are not tested against it.
    - For the design gap, Deribit has no interest floor in its prints, and in calm hours it often pays exactly
      nothing. Its typical level is not zero (77% of BTC prints are not), so the floor's share of a Deribit pair is
      to be measured, not assumed.

## 2. The best papers on the mechanism
| Source | The result that matters | Where |
|---|---|---|
| He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures" (arXiv 2212.06888) | No-arbitrage price with the clamp; a cost band F ∈ [λ_L S − C, λ_U S + C] (Prop. 3, eq. 10, p.20). The convergence trade (short perp, long spot when ρ > 0; close at ρ = 0) earns net Sharpe 3.27 (BTC) to 6.63 (BNB) at the high fee tier ✓ (PDF p.44), Binance 2020-01..2024-03. That Sharpe is annualized over active hours only (Lucca-Moench, PDF p.43); the reader infers this flatters a threshold strategy next to a daily book, which the paper does not say. "After 2022, the average deviation reduces by almost 80%" ✓ (PDF p.30): the mean absolute deviation \|ρ\|, not the trade's return. The zero-cost Sharpe by year stays high (BTC 37.85 in 2022, 15.37 in 2023; Table 6), and 2024's return is mostly funding (21.44 = price 3.30 + funding 18.15; Table 8). Over the full sample, price convergence is most of the return (BTC 37.6 of 52.6 points, Table 8). Trend −0.22 a year (Table 10). Arbitrage capital compresses the deviation (portfolio margin, Table 11). Funding correlates 0.74 between Binance and Bybit; venues are segmented, with no cross-margining (printed p.12) | `reader_carry_field.md` §2; `docs/reviews/approach_20261124.md` §4b |
| Ackerer, Hugonnier, Jermann, "Perpetual Futures Pricing" (arXiv 2310.11771) | Theory only. f = (κ − ι)/(κ + r_b − r_a) · x (Prop. 3, p.19); the perp tracks spot exactly when ι equals the rate differential (Cor. 3). A venue with no interest term has a basis of order (r_a − r_b)/κ (the reader's derivation from Prop. 3, not stated in the paper) | `reader_carry_field.md` §3 |
| Schmeling, Schrimpf, Todorov, "Crypto carry" (BIS WP 1087, 2023) | Dated futures, not perps: carry about 10%/yr, up to 60%. Time effects explain 88% of its variation, exchange effects 1%. High carry predicts crashes and sell liquidations ("a rise in carry by 10% predicts 44% increase in total sell liquidations (relative to total open interest)", PDF p.24). At 10x the futures leg would have been liquidated in more than half of the months (PDF p.23) | `reader_carry_field.md` §4 |

**Corrections to the lab's older notes** (the reader's §1; I accept them, unverified items marked):
- the cost band is HMRW's Prop. 3, not AHJ's (`research/intake/library_digest_20261119.md:58-62`);
- `research/intake/library_20261119/deriv.md:9` quotes HMRW's superseded draft bound;
- "κ = 1095" (`deriv.md:7`) is the lab's annualization, not HMRW's notation;
- Binance's 2021 leverage cut is "125x to 50x" in the lab's note and "x20 (from > x100)" in BIS. The conflict is
  unresolved; Christin et al. were not read.

## 3. The field's precise variants (reader's §5 lists 24, each with paper and page)
- **The signal:**
  - realized funding;
  - the clamp-adjusted deviation ρ = κ(F − S)/F + sgn(ι − r)γ − r (HMRW eq. 17);
  - the no-clamp benchmark;
  - the interest-term fair price (AHJ);
  - predicted or displayed funding.
- **The trade:**
  - perp against spot on one venue (HMRW, the field's main object);
  - perp against perp across venues (not in these three papers; the lab's main object);
  - dated-futures term structure (SST);
  - long-only convergence (HMRW Table 7, BTC Sharpe 8.20 at zero cost).
- **Execution and costs:**
  - maker fees (HMRW uses maker fees throughout, Table 3);
  - the effective spread from trade signs (HMRW eq. 22);
  - a round trip with half spreads (eq. 23);
  - Lucca-Moench annualization over active hours (HMRW's own convention; that it flatters a threshold strategy next
    to a daily book is the reader's inference).
- **Risk:**
  - sell liquidations per open interest against carry (SST Table 6);
  - margin spikes;
  - venue solvency, which HMRW assume away (p.14).

## 4. Every lab test (93 rounds; `audit_carry_tests.md`, one row each with path:line)
- **Families:** carry 68, carry_tradfi 15, settle 10.
- **What was tried:**
  - instruments: cross-venue perp spreads 42, dated or COIN-M futures 14, tradfi perps 12, single-venue perp-spot
    11, settlement hops 8;
  - entry: threshold into K slots 60, static 17;
  - signal: realized funding 75, predicted 9;
  - costs: flat grid 33, measured 29 (book walks at $1,000-2,500 per leg), assumed 9, not stated 21;
  - execution: maker orders in 2 rounds only (R513, R514);
  - engine: v1 10, v2 9, carrylane 4, both 1, not stated 69.
- **The lab's main book** is R275's rule: 14-day realized funding, enter at 5%/yr, exit at half, 20 slots, equal
  weight, 1x. It was **chosen from 560 books**, with a reality check over all of them: 212 of 560 clear every gate,
  and the best books have RC p 0.0005 (`experiments/xfund_v1/FINDINGS.md:3`, best-book table). Its nine
  replications keep the rule fixed, so they test new venues, not a new choice of rule. Raising the threshold from 5%
  to 10% changed +0.06%/yr at 3x on 2024-26 (STRATEGY_BOOK A0; the S1 run is not in the repo).
- **Held fixed by every round:**
  - long the lower-funding venue, short the higher;
  - no reverse carry (borrowed spot);
  - 1x per leg (leverage only in R280);
  - equal weight (88 of 93);
  - no price forecast;
  - liquidation modelled twice (R280, R478).
- **Where the money question stands** (`docs/STRATEGY_BOOK.md`):

  | Book | In sample | Oct-Nov 2026 (R535) | Capacity and costs |
  |---|---|---|---|
  | A1 Kraken + Hyperliquid | +24.28%/yr, t 7.39, one year (Kraken from 2025-12) | +7.5%/yr (NW t 2.44; iid 1.20), a seen pair | 97% of the return from coins under $100k a day on Kraken; real costs 2-3x the 1x case; 20 slots need about $40-100k |
  | A2 Deribit + Hyperliquid | +4.4%/yr, t 6.69 | +7.1%/yr (NW t 3.28), a seen pair | measured books at $1,000-2,500 |
  | A3 Bitfinex + Binance | +3.5%/yr, t 2.95 | −15.4%/yr (NW t −1.64), unseen | below cash (4.13%) |
  | A4, 12 pairs | +7.77%/yr, t 11.96 | +0.82%/yr, WEAK; −0.46%/yr without the two seen pairs | LUNA day −85.9% of the book without R526's filters |
  | R439, five venues (gate 0, seen rows) | +18.46%/yr, NW t 8.71 | — | — |

  - The floor mechanism is not attributable (R533). The only ML test, a meta-label filter (R531), FAILED.
  - **MEXC legs cannot be rerun from held data (found 2026-12-03, R541's pre-check).** `data/mexc_hist` was refetched
    after R275, and MEXC's API no longer serves the early months: BTC funding now starts 2025-05-27, none of the 1,823
    recorded file hashes match, and R275's MEXC sets replay with windows 29 days later and annual nets off by up to
    8.97 points. R275's sets without MEXC reproduce to 0.000. Any MEXC number above (R439's five venues among them)
    stands as recorded, but cannot be reproduced from `data/` today.
  - The December reads are early looks (R510 about 12-19, R523, R527, R521). The decisions are in 2027: R278 on
    2027-01-20 and 04-20, R390 on 02-02 and 05-03, R509 on 02-17 and 05-18 (`registry/rounds.csv`).
  - Rounds R531, R533, R535 and R536 read REGISTERED/PENDING in the registry; their verdicts are in
    `docs/reviews/room_20261125/label_caveats.md`.
- **Registry hygiene the audit found:** nine rounds (R507, R508, R511, R515, R516, R518, R519, R525, R526) have a
  FINDINGS verdict and a registry status still RUNNING/PENDING. R412's DATA_PASS hides a falsy-zero bug its FINDINGS
  discloses (lines 9-10). R288's CONFIRMED rests on assumed costs (FINDINGS:20-21).

## 5. The ladder
| Rung | What it fixes | Data | Status |
|---|---|---|---|
| a | Perp-spot carry on one venue, trailing funding level (R190, R191; M134) | held | climbed: holdout CONFIRMED but small (R191, 2025-07..2026-09: +1.45% in total, t 2.07, 25% invested) |
| b | Cross-venue perp-perp spread, threshold into K slots, realized 14-day funding, 1x, flat costs (R275 family) | held | climbed many times; in-sample passes (R275, R439 and others); nulls and weak reads too (R281, R418, R424, R430, R436, R444, R470, R481, R519, R535: see the audit's table); forward decisions in 2027 |
| c | The design gap: floored against floorless venues (R507, R508, R525) | held | climbed; mechanism not attributable (R533) |
| d | Measured costs (book walks at $1,000-2,500 per leg), engine v2 (R437+) | held | climbed at those sizes; larger sizes not measured |
| e | The settlement hop: on the last settled rate (R223, R353, R387) and on the predicted rate (R354-R364) | held | climbed. Settle: 3 of 7 decided pass their frozen rule, all three at gate 0 and recorded PARTIAL (`settlehop_pred_v1`, `settlehop_exit_v1`, `settlelit_v1`); the last-settled-rate forms are NULL; the Lighter route runs forward (R364) |
| f | Dated futures and locked carry | held | climbed: R502 CME against the Binance perp CARRY_WEAK (+2.89%/yr, t 3.19, below the 4.13% hurdle); R505 commodity carry CARRY_NULL (−0.76%/yr); R506 432-variant grid GRID_WEAK (+2.42%/yr, t 0.79); R335 and R536 are measurements (DATA_PASS); R405 ABANDONED before any read (replaced by R406, not to be run) |
| g | **HMRW's convergence trade.** M047 is a simplified variant: hourly closes, b > entry, close at b ≤ 0, one side, taker-like cost | `data/spot_1h`, `klines_1h`, `fundingRate`, `premiumIndexKlines_1h` | **discovery read of the simplified variant, 2021-23** (`m047_discovery/`): entry 30 bp, cost 19 bp, ten liquid coins: 338 trades in 2021 at +54.4 bp net, of which the basis leg gives +16.1 bp (below cost) and funding +57.3 bp. So it was funding income, not convergence. 8 trades in 2022, none in 2023. Open: HMRW's exact form (clamp-adjusted ρ, impact premium, both sides, maker fees) and 2024-26, unread |
| h | Maker execution of the carry legs | measured fills: R513, R514 (forward, sealed), R498 | partly; 91 of 93 rounds assume taker. **R543 (FRAGILE):** R513's Kraken saving rests on the first five minutes after the decision (+0.30 bp at a five-minute lag, against +4.91); taker stays the cost model (`experiments/maker_latency_v1/FINDINGS.md`) **R544 (INCOMPLETE, 2026-12-03): R513's and R514's fill rule reads Kraken candles, which open at the previous close, so it credits trades from before the order** (136 of 259 first-candle fills show no execution through the limit). Candle-only bound: R513's decided cell +4.91 → −8.29 bp. R545 re-measures it on executions (frozen); R546 re-evaluates R514 at its read (frozen). R498 (Gate) fills from the trade tape and is not affected. **R545 (ARTIFACT, 2026-12-03): on executions, 94-98% of the open-only fills were not fills; the decided cell is −7.78 bp (t −3.46) with them as misses, at most +2.93 (t 1.79) if their orders were marketable at 00:00. At H 1 h, −0.02 to +5.51: open. Not shown at the rung measured. Next rungs: the 00:00 book from Kraken's order-event history (public), then a real resting order with its queue (N2, the owner's act)** |
| i | Re-selecting the rule out of sample: each year, the best of the 560 books on past data only (walk-forward, CPCV) | held (240 books; the MEXC sets no longer reproduce) | **climbed once, gate 0 on seen data (R541): PICK_PAYS / SELECTION_ADDS** at 2x by NW-t ranking (pick +8.29%/yr, t 3.08; pick − all books t 2.74); the iid-t ranking gives SELECTION_NEUTRAL; at 3x the pick's t is 1.89. Realized shrink 0.56 (NW) and 0.37 (iid), from four decisions; the card's fixed rule alone declined to 0.48; "keep half" erred least, empirical Bayes only slightly better than no shrink (`experiments/carry_reselect_v1/FINDINGS.md`). The K = 3-5 picks' coins and their costs at size are not measured. Open: the same on venues with measured costs, and forward |
| j | The interest-term fair value (AHJ Prop. 3) as the target: does ι − (r_a − r_b) explain each venue's basis? | held funding plus rates (`data/macro`) | open (`deriv.md:63` proposed it) |
| k | Liquidation and margin-spike risk as a sizing input (SST: carry predicts sell liquidations) | partly held (R280, R478) | open |
| l | Netting books and signals (N1; R186, R187) | held | deferred on power (`docs/reviews/open_questions.md`, N1) |
| l2 | Machine learning on the payer family: a meta-label filter (R531) | held | climbed once: FAIL (2x −0.35%/yr, t −0.97) |
| m | Reverse carry (short borrowed spot) | borrow rates partly (R412) | not tested; likely not open to a French retail client |
| n | Decay model and capacity curve per book (about −30% of the level a year, measured on R508's one-year window, cycle 8; `docs/archive/reflection_20261125_decay.md`) | held | partly |
| o | Entry and exit thresholds computed from the cost and the gap's own dynamics (arXiv 1203.5957 eq. 4-5; `lab/carry_band.py`), pair by pair, monthly fit | held | **R565 PASS, 2026-12-22** (`experiments/carry_band_v1/FINDINGS.md`): +0.23 bp a day on ten pairs (t 2.13), +1.86 on Kraken's four. The calculation adds nothing over two plain habits: a fast mean on Kraken (weight 0.3 a day), and leaving only when the gap turns against us elsewhere. CEQ5 tests those two on fresh coins |
| o3 | The two habits behind rung o, hand-set: fast mean (0.3 a day), enter from 7 bp a day, leave at −3 (`scripts/run_carry_habits.py`) | held | **R568 NULL, 2026-12-22**, on 659 coins R565 did not read: −0.14 bp a day (t −0.24). Fewer legs, more breaks. The Kraken half of rung o waits for unread months (R569) |
| o2 | The same equation for the whole book against cash | held | measured once on seen books (CEQ4, `scripts/measure_book_band.py`): not established, t 1.84 at 7 bp and 2.07 at 14; switching on last month's yield alone loses (t −2.1); the gain is the Bitfinex leg's, and a plain ±0.7 bp band on a 50-day mean does as well |
| p | What the funding formula hides: the option value of a pinned rate (CEQ3, `scripts/measure_capped_funding.py`), and the gap split into the formula's part and the premium's part (CEQ2, `scripts/measure_gap_split.py`) | held | the formula holds hour by hour. **CEQ3 meets its rule narrowly** (gain in R² 0.0140, 0.0086 without its best coin): a sorting aid. **CEQ2 no:** splitting the gap forecasts worse than its mean (−0.025) |
| q | Slots chosen for a stake that venue failure limits, not variance (SLOT1, `scripts/measure_slots.py`) | held | **SLOT1 counts, 2026-12-22:** 5 slots minus 20 at 3x costs, +1.56 bp of capital a day (t 5.53, 14 of 15 pairs), for twice the daily deviation |
| r | The two EU-regulated venues, One Trading against Bitstamp (`lab/eu_perps.py`; funding rules in `docs/reviews/venue_access_fr_20261110.md`, addendum of 2026-12-22) | held, 2026-01 to 2026-12-21 | climbed once: 7.0 bp a day in development, 3.5 with One Trading's halved rule, **0.90 on October-December (R566, NULL, under the bill)**. Both premiums had gone back inside their flat zones |
| s | The first weeks of a contract (EARLY1; `scripts/run_listing_young.py`, seven venues' listings) | held to 2026-09 | climbed once: **R570 FAIL and REVERSED, 2026-12-22**: −0.38 bp a day since 2025 at 2x. The gap of a new contract is wide, and it closes before it has repaid the round trip ([FINDINGS](../../experiments/listing_young_v1/FINDINGS.md)). The age of a venue is not tested |
| s | Price partings between venues in a crash (CB1, CB2, `scripts/run_parting.py`) | held | 100 bp partings do not pay (CB1). Those of 500 bp still open an hour later pay only while funding is calm on both venues; otherwise the gap is the funding to come. **R567 NULL** on 659 other coins (+68 bp a day of trades, t 0.35): what stays parted is often two different tokens, a migration or a delisting |
| u | Two contracts on the same thing in one margin account, side set by the written rent (R598, `experiments/one_account_v1`) | held | climbed once: **look 1 NOT, 2026-12-24**: gold, 2x, 269 days, −1.25 bp a day (error 0.94). The contract with the lower written rent was the dearer one (8.4% a year against 6.7%). Look 2 (gold) from 2027-01-20, look 3 (six shares) from 2027-04-05. Side set by the payments of the last days: open |
| v | The same books at the size of a small account (`scripts/measure_carry_small.py`, books of 2026-12-24 in `docs/reviews/carry_small_books.csv`) | held + books | measured, 0 trials, seen data. Legs of 50 dollars: Gate 24 bp a side, MEXC 6, Hyperliquid 11, KuCoin **124** (median 42), Binance 10 by hand. R439's four venues: 0.82 a day on 2,000 at 15.8 bp, **0.69 without the seven trades whose legs parted by more than half** (ALPACA alone is a fifth), 0.55 in 2026; at legs of 1,000 (40,000 of capital) 0.65 per 2,000. Five venues: 0.52, KuCoin's books take the gain it brought. One evening's books, closed coins priced at their venue's mean; three of the four venues refuse French residents |
| w | A new share contract's payment gap between Kraken and trade.xyz (Samsung, R1409, `scripts/run_kraken_samsung.py`) | held to 2026-11-10 | climbed once: **UNDECIDED, 2026-12-25:** +3.12 bp a day of capital, t 0.55 above cash; the gap was 34, then 12.5, then −1.7 bp of one leg a day in September, October and November ([FINDINGS](../../experiments/kraken_samsung_v1/FINDINGS.md)) |
| t | Yield on the margin itself (COLLAT1): Kraken Auto Earn 4.25-4.50% in the EEA since 2026-12-16, Hyperliquid's idle USDC 0.9 × U × (5% + 475% × max(0, U − 0.8)) above $10k | venues' pages | answered: at most 0.62 bp of stake a day on 2,000 €, about 0.98 above $10k, under the bill either way |

## 6. Retained (one line each)
- The funding rate is the venue's formula. Read the rule page before the data; most of the field's numbers are
  Binance's rule.
- Hyperliquid's rule, checked on 466,202 hours of 22 coins (2026-12-22): hourly rate = (P + clamp(0.01% − P, ±c)) / 8,
  with c = 0.05% from 2023-12-11 23:00 UTC and 0.03% before; a dead contract posts zeros. An older rule before about June
  2023 is not identified. Equivalent form: 0.01% plus a call minus a put on the premium.
- The book's own last 28 days predict its next 28 (slope 0.47, t 4.9; out-of-sample R² 0.38 from 2024), and hedge funds'
  short share of CME bitcoin futures adds nothing to it (CAP1, 2026-12-22).
- In HMRW's full sample the convergence trade earns mostly from price convergence (BTC 37.6 of 52.6 points); in
  2024 mostly from funding. The mean absolute deviation fell about 80% after 2022. In our simplified variant
  (2021-23, retail cost), the 2021 gain was funding income, and liquid-coin entries at 30 bp stopped after 2021.
- Cross-venue perp-perp carry, the lab's main book, is not in the three best papers. The field's evidence for it is
  the lab's own.
- The rule that pays was chosen from 560 books under a reality check (212 pass every gate). Its threshold looked
  insensitive in one 2024-26 check (A0: 10% against 5% changes +0.06%/yr at 3x; the run behind it, S1, is not in
  the repo). R541 re-chose it out of sample once (rung i): about half of the past level survived the choice (shrink
  0.37-0.56 over four decisions), on seen data and before the picks' coins were costed (R542 measures them).
- The stake is bound by the forward level at real cost and by venue-failure jumps, not by covariance or estimation
  formulas. Kraken+HL's believed level must clear a bar of 3.8-7.9%/yr at 1x real cost (5.55% at the central
  inputs) for any stake above 0. A 30-day read has an SE of about 9.5 points a year, so the December reads cannot
  settle it (`docs/archive/reading_chain_20261203.md` §8; the December page's addenda of 12-03 and 12-03b).
- Carry is a common factor (SST: time effects 88%, exchanges 1%), and high carry precedes crashes and sell
  liquidations. Size for that, not for the in-sample variance (Thorp, CLAUDE.md).
- 91 of 93 lab carry rounds assume taker fills; the field assumes maker fills. Cost is the lever the lab has used
  least.

## Corrections after the critic (`docs/reviews/room_20261202/critic_carry_dossier.md`)
All 22 items and the minor ones were checked against the files and accepted. Most ran toward a cleaner story. The
largest:
- the M047 2021 gain was funding income, not convergence (basis +16.1 bp against 19 bp of cost);
- carry's and settle's pass counts are in-sample or gate-0 passes;
- the forward decisions are in 2027, not December;
- the dated-futures, null and ML rounds were missing from the ladder.
