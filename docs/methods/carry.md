# Dossier: funding carry on perpetual futures (and its cousins)

Started 2026-12-02 (CLAUDE.md rule 16). This is the family that pays: carry passes 16 of 29 decided tests, against
19% for all families (`scripts/base_rates.py`). Room reports in `docs/reviews/room_20261202/`: `reader_carry_field.md`
(the field), `audit_carry_tests.md` (93 lab rounds), `m047_discovery/` (the convergence rung). The passages marked ✓
I checked myself on the PDF.

## 1. The original source and the venue's rule
- **The quantity is set by each venue's formula, not by a paper.** On Binance, funding per 8 hours is
  Φ(p) = κp + clamp(ι − κp, −γ, γ), with κ = 1, γ = 0.05% and ι = 0.01% (HMRW eq. 7, p.19; App. B ✓ PDF p.64).
  - The premium p is from impact bid and ask prices against the index, sampled every 5 seconds and averaged with
    weights that rise toward the payment (HMRW App. B, p.62-63).
  - Inside the clamp, funding is fixed at ι: "when the premium index is close to the clamp region, the funding rate
    is fixed at the interest component" ✓ (PDF p.64). The clamp binds in 36-45% of hours (Table B.1).
  - The clamp is not a cap. The outer cap is ±3% for contracts at 25x or below (App. B, p.65).
- **Venues differ in this rule:** the floor (ι), the clamp, the interval (1, 4 or 8 hours), the outer cap. The lab's
  design-gap books are built on that difference (Kraken has no interest term; `docs/reviews/approach_20261124.md`
  §4). Each venue's rule page is read before its data (CLAUDE.md step 0, L077).

## 2. The best papers on the mechanism
| Source | The result that matters | Where |
|---|---|---|
| He, Manela, Ross, von Wachter, "Fundamentals of Perpetual Futures" (arXiv 2212.06888) | No-arbitrage price with the clamp; a cost band F ∈ [λ_L S − C, λ_U S + C] (Prop. 3, eq. 10, p.20). The convergence trade (short perp, long spot when ρ > 0; close at ρ = 0) earns net Sharpe 3.27 (BTC) to 6.63 (BNB) at the high fee tier ✓ (PDF p.44), Binance 2020-01..2024-03. "After 2022, the average deviation reduces by almost 80%" ✓ (PDF p.30); trend −0.22 a year (Table 10). Price convergence is most of the return (BTC 37.6 of 52.6 points, Table 8). Arbitrage capital compresses the deviation (portfolio margin, Table 11). Funding correlates 0.74 between Binance and Bybit; venues are segmented, with no cross-margining (p.11) | `reader_carry_field.md` §2; `docs/reviews/approach_20261124.md` §4b |
| Ackerer, Hugonnier, Jermann, "Perpetual Futures Pricing" (arXiv 2310.11771) | Theory only. f = (κ − ι)/(κ + r_b − r_a) · x (Prop. 3, p.19); the perp tracks spot exactly when ι equals the rate differential (Cor. 3). A venue with no interest term has a basis of order (r_a − r_b)/κ | `reader_carry_field.md` §3 |
| Schmeling, Schrimpf, Todorov, "Crypto carry" (BIS WP 1087, 2023) | Dated futures, not perps: carry about 10%/yr, up to 60%. Time effects explain 88% of its variation, exchange effects 1%. High carry predicts crashes and sell liquidations ("a rise in carry by 10% predicts 44% increase in total sell liquidations", PDF p.24). At 10x the futures leg would have been liquidated in more than half of the months (PDF p.23) | `reader_carry_field.md` §4 |

**Corrections to the lab's older notes** (the reader's §1; I accept them, unverified items marked):
- the cost band is HMRW's Prop. 3, not AHJ's (`research/intake/library_20261119/deriv.md:59-62`);
- `deriv.md:43` quotes HMRW's superseded draft bound;
- "κ = 1095" is the lab's annualization, not HMRW's notation;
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
  - Lucca-Moench annualization over active hours, which inflates a threshold strategy's Sharpe next to a daily
    book.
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
  - costs: flat grid 33, measured 29, not stated 21;
  - execution: maker orders in 2 rounds only (R513, R514);
  - engine: v1 10, v2 9, not stated 69.
- **The lab's main book** is R275's rule: 14-day realized funding, enter at 5%/yr, exit at half, 20 slots, equal
  weight, 1x. It was **chosen from 560 books**, with a reality check over all of them: 212 of 560 clear every gate,
  and the best books have RC p 0.0005 (`experiments/xfund_v1/FINDINGS.md:3`, best-book table). Its nine
  replications keep the rule fixed, so they test new venues, not a new choice of rule. Raising the threshold from 5%
  to 10% changes nothing on 2024-26 (STRATEGY_BOOK A0).
- **Held fixed by every round:**
  - long the lower-funding venue, short the higher;
  - no reverse carry (borrowed spot);
  - 1x per leg (leverage only in R280);
  - equal weight (88 of 93);
  - no price forecast;
  - liquidation modelled twice (R280, R478).
- **Where the money question stands:**
  - the design-gap books pass in sample (A1 +24%/yr on Kraken + Hyperliquid, t 7.4; A4, 12 pairs, +7.8%/yr, t 12);
  - the floor mechanism is not attributable (R533);
  - October-November 2026 was WEAK (R535);
  - the December forward reads decide (`docs/strategies/STRATEGY_BOOK.md`).
- **Registry hygiene the audit found:** nine rounds (R507, R508, R511, R515, R516, R518, R519, R525, R526) have a
  FINDINGS verdict and a registry status still RUNNING/PENDING. R412's DATA_PASS hides a falsy-zero bug its FINDINGS
  discloses (lines 9-10). R288's CONFIRMED rests on assumed costs (FINDINGS:20-21).

## 5. The ladder
| Rung | What it fixes | Data | Status |
|---|---|---|---|
| a | Perp-spot carry on one venue, trailing funding level (R190, R191; M134) | held | climbed: holdout-confirmed, economically small |
| b | Cross-venue perp-perp spread, threshold into K slots, realized 14-day funding, 1x, flat costs (R275 family) | held | climbed many times; in-sample passes; forward reads in December |
| c | The design gap: floored against floorless venues (R507, R508, R525) | held | climbed; mechanism not attributable (R533) |
| d | Measured costs at size (book costs, Q3), engine v2 (R437+) | held | climbed |
| e | Predicted funding at the settlement (settle family R353-R364) | held | climbed (settle passes 43%) |
| f | Dated futures and locked carry (R335, R405, R536) | held | climbed |
| g | **The convergence trade of HMRW** (M047: premium beyond the round trip, close at convergence) | `data/spot_1h`, `klines_1h`, `fundingRate`, `premiumIndexKlines_1h` | **discovery read 2026-12-02** (`m047_discovery/`): at 19 bp it lived in 2021 (338 trades, +54 bp each), 8 trades in 2022, none in 2023 on ten liquid coins. Open: HMRW's exact form (clamp-adjusted ρ, both sides, maker fees) on 2024-26, unread |
| h | Maker execution of the carry legs | measured fills: R498, R513, R514 | partly; 91 of 93 rounds assume taker |
| i | Re-selecting the rule out of sample: each year, the best of the 560 books on past data only (walk-forward, CPCV) | held | open. The selection's significance is covered by R275's reality check and 212 passing books; what is untested is whether choosing on the past picks a good book next year |
| j | The interest-term fair value (AHJ Prop. 3) as the target: does ι − (r_a − r_b) explain each venue's basis? | held funding plus rates (`data/macro`) | open (`deriv.md:63` proposed it) |
| k | Liquidation and margin-spike risk as a sizing input (SST: carry predicts sell liquidations) | partly held (R280, R478) | open |
| l | Netting books and signals (N1; R186, R187) | held | deferred on power (0.20) |
| m | Reverse carry (short borrowed spot) | borrow rates partly (R412) | not tested; likely not open to a French retail client |
| n | Decay model and capacity curve per book (R525: about −30% of the level a year) | held | partly |

## 6. Retained (one line each)
- The funding rate is the venue's formula. Read the rule page before the data; most of the field's numbers are
  Binance's rule.
- HMRW's convergence trade is mostly price convergence, not funding (BTC 37.6 of 52.6 points), and it decayed about
  80% after 2022. Our discovery: at retail cost its chances on liquid coins were gone after 2021.
- Cross-venue perp-perp carry, the lab's main book, is not in the three best papers. The field's evidence for it is
  the lab's own.
- The rule that pays was chosen from 560 books under a reality check (212 pass every gate), and its threshold is not
  fragile (A0). No round has re-chosen the rule out of sample (rung i).
- Carry is a common factor (SST: time effects 88%, exchanges 1%), and high carry precedes crashes and sell
  liquidations. Size for that, not for the in-sample variance (Thorp, CLAUDE.md).
- 91 of 93 lab carry rounds assume taker fills; the field assumes maker fills. Cost is the lever the lab has used
  least.
