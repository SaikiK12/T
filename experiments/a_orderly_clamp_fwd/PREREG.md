# PREREG: a_orderly_clamp_fwd. Long Orderly / short Extended on Orderly's narrow funding clamp, read forward

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R620
- **Owner (single writer):** the ORDERLYFWD unit of the Kiro edge campaign (branch `kiro/w3-radar`). After the owner
  merges PR #107, `.github/workflows/kiro-radar.yml` runs the reads and writes `results/` of this folder, nothing else
  of it.
- **Date registered (UTC):** 2026-12-22
- **Method:** M920 (live queue row written at registration). Family: carry (`registry/lane_families.csv`).
- **Parent:** the radar run 2026-12-22b (NEWVENUES unit, no round id), section "PROPOSAL (not frozen): forward paper
  lane a_orderly_clamp_fwd" of `research/discovery/radar/2026-12-22b.md` (commits 2ce52d8ba and 0933fd851 on
  `kiro/w3-radar`). This PREREG freezes that proposal with the changes listed under Rule.
- **Label:** a confirmatory forward test of one pre-specified rule. The mechanism was found by a scan (3,023 pairs, 178
  clamp-gap pairs), so the in-sample numbers carry selection. The forward window is unseen.

Frozen inputs (sha256):
- runner: scripts/forward_a_orderly_clamp.py 0bed73d49b18351be24304c56ce5a7f976a8cd265503ef4549ea2ce6c9293c39
- basket: experiments/a_orderly_clamp_fwd/basket.csv b374edf148c51c9e1862cb360aedac11d7afcb832d119fe2b8c8d25760271ac7
- basket builder (ran once before the freeze): experiments/a_orderly_clamp_fwd/build_basket.py d7dc5e9a7885328a8c5b6bfd090c9756186feef028728d89d978b3cc4ab3e6d0
- in-sample basket: experiments/a_orderly_clamp_fwd/in_sample/history_orderly_extended.json d0e9d8b0c25836c39e445d277901cb02af1708aa50f5974588535cbde34396a8
- its reproduction: experiments/a_orderly_clamp_fwd/in_sample/history_orderly_extended_repro_20261222.json 1be6866f85c6693db0ff4734a3da6114a7f84ba29f4a888c248b68edd6a189ee
- secondary in-sample basket: experiments/a_orderly_clamp_fwd/in_sample/history_orderly_pacifica.json 91ea859fdd4288ea2013dd97fd1dddaab6624697d36e3d05a608712597105312
- access evidence: experiments/a_orderly_clamp_fwd/access/orderly_restricted_areas_20261222.json 36fe648880923c3f86bdd6b060c5a9577c1f8f94dadda010231800d53d099b7a
- freeze helper: lab/prereg.py 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508
- gates in force: docs/GATES.md e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926

Tests: `tests/test_forward_a_orderly_clamp.py` (not frozen). The runner imports only the standard library and
lab.prereg, so no evolving module can change a read.

## Question
From 2026-12-23, does an equal-weight paper basket long Orderly / short Extended on the 25 coins where Orderly's
funding clamp is narrow earn settled funding above its round-trip costs? The test: is the basket's mean daily net at
1x cost above zero at the 90-day read (one-sided, alpha 0.05, AR(1) design effect)?

## Mechanism (one page)
- **Orderly** (lab/funding_math.py `orderly_rate`, docs read 2026-12-22): "Funding Rate = clamp[Funding
  Function(Average Premium) + clamp(Interest Rate - Average Premium, cap_ir, floor_ir) / (8/N), Cap Funding, Floor
  Funding]". The interest term is 0.01%/8h. cap_ir is +-0.01% on 24 basket coins and +-0.02% on UNI (API
  `/v1/public/info`, read 2026-12-22T18:17Z, `basket.csv`).
- **Extended** (`extended_rate`) and **Pacifica** (`pacifica_rate`) pull toward 0.01%/8h within the usual +-0.05%.
- **The gap.** At a common premium p per 8 h, the short (Extended) stays at 0.01% for p in [-0.04%, 0.06%]. The long
  (Orderly) pays p + 0.01% when p < 0, 0.01% for p in [0, 0.02%] and p - 0.01% above. So the long collects
  -p (6 bp/day at p = -0.02%) while the premium is negative, nothing near zero, and pays once p > 0.02%: -12 bp/day
  at p = +0.10% (tests/test_funding_math.py `test_orderly_clamp_gap_curve`). The pair is a bet that Orderly's
  premium stays negative. 2026-06..12 was a flat or negative premium period.
- **In sample** (`in_sample/history_orderly_extended.json`, 25 coins, 2026-06-01..12-21, 204 days): basket gross
  2.086 bp/day per unit notional of one leg, sd 0.996, lag-1 0.587, 95.6% positive days, every month 1.2-2.5.
  At the 42 bp round trip assumed there (taker 5 + 3.5 bp a side, 25 bp of walks): net 1.62 / 1.15 / 0.69 bp/day at
  1x/2x/3x over 90 days.
- **Fermi.** On the stake both legs are funded, so the return on capital is net x L/2: 0.81 bp/day at L = 1 (below
  the T-bill's 1.13) and 2.43 at L = 3 (above the 1.52 bar). At the carry family's forward shrinkage of 0.18
  (docs/reviews/truth_math_20261222.md) the 1x net is -0.09 bp/day.
- **What decides it.** The formula is fixed, so the open question is whether Orderly's premium stays negative. Only
  forward data answers that.

## Universe
- `basket.csv`, 25 coins: AAVE, ASTER, AVAX, CRV, DOGE, ENA, HYPE, JUP, LINK, LIT, LTC, NEAR, ONDO, PUMP, SOL, SUI,
  TAO, TIA, UNI, WLD, XMR, XPL, XRP, ZEC, ZRO.
- **Rule (applied to live specs read 2026-12-22T18:17Z with scripts/radar.py's own functions).** A coin is in the
  basket when:
  - its Orderly main market PERP_<COIN>_USDC is ACTIVE with radar `mechanism()` = clamp gap (cap_ir at most half of
    the short's +-0.05%);
  - its Extended market is an active perpetual on Extended's order book, not RFQ;
  - no denylist row reserves it over 2026-12-22..2027-06-21. No row reserved Orderly, Extended or Pacifica at the
    freeze.
- **Excluded.** 23 more clamp-gap coins are excluded because their Extended market is RFQ and copies Binance's rate
  (ARB, BONK, DOT, EDGE, ETHFI, FET, GOOGL, HBAR, INJ, MON, OP, PENDLE, PENGU, PEPE, POL, S, SEI, SPX, TRUMP, TRX,
  TSLA, USELESS, WIF). Binance is reserved by R569 to 2027-06-30.
- **No selection on past gaps.** The basket is the in-sample basket coin for coin: the reproduction gave the same 25.
  It keeps the five coins with a gap near zero or negative (SUI, UNI, XMR, TIA, LTC).
- **Pacifica.** 23 basket coins trade on Pacifica (ONDO and TIA do not).
- **Delistings.** A delisted coin stays in the record and exits by the rule below. The lane cannot add coins.

## Data
- **Settled funding, read once at each read:**
  - Orderly `GET /v1/public/funding_rate_history`: 4 h or 8 h settlements, pages of 500. Probed 2026-12-22: SOL is
    served back to 2025-12-28T00:00 (1,078 settlements) and ZRO has 2,156 (4 h), so about 360 days.
  - Extended `GET /api/v1/info/{market}/funding`: hourly, one response per window with no pagination. ZRO
    2026-06-01..12-21 returned 4,896 rows, and ZRO is served back to 2025-09-26. The runner asks in 30-day pieces.
  - Pacifica `GET /api/v1/funding_rate/history`: hourly, 1,000 rows per cursor page, newest first, 3 s between
    requests (HTTP 429 at faster rates).
  - The 180-day read needs 2026-12-23..2027-06-20, 180 days back from its read date. That is inside Orderly's
    ~360-day depth and Extended's > 450 days.
- **Books.** Orderly `POST /v1/public/query {"type": "orderbook"}`, Extended `GET /info/markets/{m}/orderbook`,
  Pacifica `GET /book`. The runner walks $1,000 against the book's mid. Entry books are taken once at the freeze
  (`snapshot-entry` -> `entry/`), exit books at each read.
- **Specs.** Orderly `/v1/public/info` (status, cap_ir, floor_ir, interest_rate, funding_period), Extended
  `/info/markets` (status, isRfq), Pacifica `/info`.
- **Checks before the freeze (in-sample data only, to 2026-12-21).**
  - `scripts/radar.py history --long orderly --short extended --since 2026-06-01 --read-days 90 --walk-bp 25`, rerun
    2026-12-22T18:12Z, reproduced every field of the radar file. The only difference is a new empty `coins_failed`
    key (`in_sample/history_orderly_extended_repro_20261222.json`).
  - The runner's own fetchers give per-coin means over 2026-06-01..12-21 of ZRO 7.667, SOL 2.282 and XMR -0.378
    bp/day (204 days). The radar file shows 7.632, 2.275 and -0.394 because its per-coin means also count the partial
    day 2026-05-31 (one settlement per leg). With that day the runner gives 7.632 and -0.394 exactly. The basket
    statistics exclude that day and are unaffected.
- **Not checked.** No second independent source of Orderly or Extended settled funding (no aggregator holds them).
  The radar's tests reproduce one published settled rate per venue (tests/test_funding_math.py `NewVenues`).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| long funding per coin-day | funding_rate, funding_rate_timestamp | Orderly API, PERP_<COIN>_USDC, fraction of notional per settlement (+ = longs pay) | UTC day; a 00:00 settlement belongs to the day before | at each settlement; received at the read | the rule needs no decision after entry | basket fixed at the freeze | a day without a settlement on a leg drops that coin-day; nothing is filled |
| short funding per coin-day | f, T (Extended); funding_rate, created_at (Pacifica) | Extended / Pacifica API, hourly, same units | as above; stamps rounded to the minute | as above | as above | as above | as above |
| coin-day gap | the two above | bp of one leg's notional, re-based daily | (short - long) x 1e4 on days both legs settled | at the read | - | coins listed on both venues | equal-weight basket mean over coins present; days with < 3 coins are left out |
| entry walk | book levels | each venue, $1,000 against the mid | one snapshot at the freeze | 2026-12-22, after the freeze commit | yes | basket | no usable book: the leg-side costs 21 bp |
| exit walk | book levels | each venue, $1,000 against the mid | one snapshot at each read | read time | yes | coins still listed | delisted leg or no usable book: 21 bp |
| cap_ir (kill rule) | cap_ir, status | Orderly `/v1/public/info` | at the freeze (entry/) and at each read | read time | yes | basket coins still listed on Orderly | no cap_ir field: unknown, never counted as widened |

All inputs are forward-captured. The settled history is read after its window, and books and specs are snapshots.
The basket is a venue-own universe fixed at the freeze. A coin listed later cannot enter.

## Rule (frozen)
- Paper long Orderly / short Extended, equal notional on every basket coin, equal weight.
- Entry is the day after the freeze: the first scored coin-day is 2026-12-23. The positions are held to the read.
- A coin exits only if a leg delists: its market is gone from the venue's list (or not trading) at the read, or the leg
  has no settlement on the window's last two days. A delisted coin's last scored day is the last day both legs
  settled.
- No rebalancing, no stop, no re-entry, no added coin. A change of an Extended market from order book to RFQ is not an
  exit. It is reported.
- Changes against the proposal: the freeze is 2026-12-22, not 2026-12-29, so the reads move to 2027-03-23 and
  2027-06-21. The short leg is Extended (204 days of history against Pacifica's 82), and Pacifica is reported. The
  kill rule is checked at each read and at the entry. A look-180 PASS cannot reopen a look-90 NULL.

## P&L and costs
- **P&L per coin-day** = settled funding the short receives minus what the long pays, summed over the UTC day, per
  unit notional of one leg (re-based daily, as the in-sample basket). Basket day = mean over coins with both legs
  settled that day (at least 3).
- **Round trip per coin** = taker on both legs at entry and exit plus the $1,000 book walks: the long buys and the
  short sells at the freeze (entry/walks.csv); the long sells and the short buys at the read.
  - Taker fees in bp: Orderly 5 (builder-set; base 3, 5 in Orderly's docs example; WOOFi Pro's tier table is an image,
    not read), Extended 3.5, Pacifica 4 (scripts/radar.py FEE).
  - A leg-side with no usable $1,000 book, or on a delisted leg, costs 21 bp all-in (R524's read, radar
    NO_BOOK_COST_BP).
  - The basket's round trip is the mean over its coins.
- **Daily net** = basket day gap - k x (basket round trip) / look days, k = 1, 2, 3, with look days 90 or 180. The
  round trip is spread over the look even if some days have no data.

## Test, gates and labels
- **Test.** t = mean daily net / se, with se = sd / sqrt(n) x sqrt(D). D is the exact finite-n AR(1) design effect
  at the series' own lag-1 autocorrelation, floored at 0 (lab.power.ar1_design_effect, copied into the runner and
  tested equal). n is the number of basket days.
- **PASS at look 90:** t >= 1.6449 (one-sided alpha 0.05) at 1x cost, with the kill rule not met. **KILLED:** the kill
  rule is met (this overrides a pass). **NULL:** anything else.
- **Reported at 1x, 2x and 3x:** gross, sd, lag-1, D, se, net, t, share of positive days, monthly gross, per-coin
  table and leave-two-coins-out (the two coins with the largest mean gap dropped).
- **Against cash and the stake bar:** stake return = net x L/2 at L = 1 and 3, compared with cash 1.13 bp/day and the
  bar 1.52 bp/day (docs/reviews/yields_20261203.md), each with a one-sided t at se x L/2.
- **F421's event:** the 90-day gross is at least 1.043 bp/day (half of 2.086). It is reported in the read.
- Lane-native verdict only. No PASS buys money: `lab.gate.go_real()` and the owner decide any stake.

## Reads
- **Look 90 (decides):** scored days 2026-12-23..2027-03-22. It reads on or after **2027-03-23**, once
  (`read --look 90` -> results/look_90.json plus daily and per-coin CSVs). The weekly radar workflow first reaches
  it on Monday 2027-03-29; the owner may dispatch it from 2027-03-23.
- **Look 180:** scored days 2026-12-23..2027-06-20, read on or after **2027-06-21**, once, and only after look 90.
  Labels:
  - after a look-90 PASS: HOLDS (t >= 1.6449 at 1x) or FADES;
  - after a NULL: "NULL STANDS", descriptive; a 90-day NULL is not reopened;
  - after a look-90 KILLED there is no look 180.
- The runner refuses a read before its date (no request is sent), a second read and look 180 before look 90. Before
  2027-03-23 nobody computes this lane's P&L. The radar denylist reserves the basket's Orderly, Extended and Pacifica
  series from 2026-12-22 to 2027-06-21 (R620 rows in research/discovery/radar/denylist.csv).

## Kill rule and stop rules
- **Kill rule:** Orderly's cap_ir is at or above 0.025% on most of the basket coins still listed on Orderly. Then the
  narrow clamp is gone and the mechanism has ended. It is checked at the entry snapshot and at each read. A widening
  that reverts between snapshots is not seen; it would show in the gap.
- **Stop rules.** KILLED ends the lane. After the freeze nothing changes: basket, rule, costs, test, dates and
  runner. A changed idea is a new lane with a new id. The entry snapshot is taken once, on the freeze day. No interim
  P&L. If a source dies, the read fails and the next run retries. A leg whose history is gone after a delisting
  exits with no days.

## Null
H0: the mean daily net at 1x cost is at most zero. There is no simulated null. The one-sided t with the AR(1) design
effect is the test, read once at look 90.

## Power (before the freeze; `python scripts/forward_a_orderly_clamp.py power`, lab/power.py)
In-sample sd 0.996 bp/day, lag-1 0.587; round trip 42 bp (in-sample assumption; the real entry walks are measured at
the freeze).

| Look | D | se bp/day | MDE (80%) | Power 1x: in sample / half / 0.18x | Net 1x: in sample / half / 0.18x | Power 2x | Power 3x |
|---|---|---|---|---|---|---|---|
| 90 d | 3.77 | 0.204 | 0.507 | 1.00 / 0.88 / 0.02 | 1.62 / 0.58 / -0.09 | 1.00 / 0.13 / 0.00 | 0.96 / 0.00 / 0.00 |
| 180 d | 3.80 | 0.145 | 0.360 | 1.00 / 1.00 / 0.25 | 1.85 / 0.81 / 0.14 | 1.00 / 0.99 / 0.01 | 1.00 / 0.77 / 0.00 |

The look decides when the gap keeps more than about half its level. At the carry family's 0.18x it cannot decide,
and a NULL there does not distinguish "no edge" from "a small edge".

## Multiplicity
- **The scan.** The radar run 2026-12-22b scanned 3,023 pairs on 10 venues: 178 were clamp-gap pairs and 17 passed
  the gem rule.
- **This lane.** It tests one basket: all 25 eligible coins on one venue pair. Extended was chosen for its longer
  history.
- **Trials: 2.** The Extended basket decides; the Pacifica basket is reported. The 180-day look re-reads the same
  hypothesis and is not a new trial.
- **Program.** Program trials before this row: 9,786,570 (`registry.program_trials()`). The raw sum is bookkeeping.
  This lane is read against it, and its alpha is the lane's own.

## Secondary short leg: Pacifica (reported, not deciding)
- The same rule, long Orderly / short Pacifica, runs on the 23 basket coins listed on Pacifica, with Pacifica taker
  4 bp and its own walks.
- In sample (`in_sample/history_orderly_pacifica.json`: 37 coins, 2026-10-01..12-21): 2.19 bp/day, sd 1.16, 98.8%
  positive days. Its 90-day MDE was 0.65 and its power 0.03 at 0.18x.
- Reported beside the primary at both looks. It never changes the verdict.

## Forecast (outside view, written before the freeze)
- **The family's decided pass share.** `python scripts/base_rates.py --family carry --power 0.88 --alpha 0.05`:
  carry 16 pass / 15 fail-or-null, 52%, implied prior 0.56, P(pass) 0.52, PPV 0.96. This overstates the prior: the
  family's passes did not survive forward. Carry and structural forward effects ran at beta 0.18 [0.05, 0.30] of in
  sample (10 pairs, tau 0.12; docs/reviews/truth_math_20261222.md).
- **Outside view.** With beta ~ N(0.18, 0.12^2) and the 90-day power at net = 2.086 x beta - 0.467:
  P(PASS) = 0.093 and P(gross >= half) = 0.019.
- **Inside view.** The formula is fixed. The question is whether the negative-premium regime holds through the look.
  The judgment is q = 0.40 (7 of 7 months held in sample, but premia flip with the market's direction). If it holds,
  power is 1.00; if not, the gap is near zero and power is about 0. That gives P(PASS) = 0.40 and P(gross >= half)
  = 0.40.
- **Mixture 0.5 / 0.5** (runner `power`, `forecast`):
  - **F420: P(PASS at look 90) = 0.25.**
  - **F421: P(90-day gross >= 1.043 bp/day, half the in-sample level) = 0.21.**
- **The prior pi that the effect is real at a level the look can see** is about 0.25. With power 0.88 at half,
  PPV = 0.25 x 0.88 / (0.25 x 0.88 + 0.75 x 0.05) = 0.85.
- **Why the test is worth its cost.** It is cheap (public endpoints, no stake). It tests a payer no one has tested
  (Orderly's narrow clamp), with both legs open to French residents in practice.

## Access (France), read 2026-12-22; not legal advice
- **WOOFi Pro** (Orderly builder; https://learn.woo.org/legal/terms-of-use, "updated on Nov 12, 2026", read
  2026-12-22).
  - The Restricted Territories list: "Iran, North Korea, Cuba, Syria, Crimea and Sevastopol, Afghanistan, Libya, Mali,
    South Sudan, Sudan, Donetsk, Luhansk, US and its territories, China, Democratic Republic of Congo, Myanmar,
    Canada, Seychelles". France is not named.
  - Catch-alls: a jurisdiction "where it would be illegal under applicable laws", or where availability "could
    subject AstroLink Technology LLC to any local registration or licensing requirements".
  - The 2026-12-14 copy of the AMF blacklist (docs/reviews/proofs_20261214/raw/amf_listes_noires_20261214.csv) has
    no WOOFi, Orderly, Raydium or Aden row.
- **Orderly's default geoblock list** (https://api-evm.orderly.org/v1/restricted_areas, read 2026-12-22T18:14Z,
  saved under access/).
  - Countries: "Afghanistan, American Samoa, Bahamas, Canada, Cuba, Democratic Republic of the Congo, Guam, Iran,
    Libya, Mali, Myanmar, North Korea, Northern Mariana Islands, Puerto Rico, South Sudan, Sudan, Syria, U.S. Virgin
    Islands, United States". Cities: "Ontario, Crimea, Sevastopol, Donetsk, Luhansk".
  - France is not named. Builders that enable the default use this list.
- **Raydium Perps** (40% of Orderly builder volume on 2026-12-22 per DefiLlama).
  - https://docs.raydium.io/user-flows/perpetuals warns that it "may be unavailable in restricted jurisdictions",
    without naming them.
  - Its terms page needs JavaScript (not read).
  - The app asks https://api-perps-v1.raydium.io/main/availability-check about the visitor's IP. From this US host
    the answer was "disable": ["ALL"]. The region list is not published, so France is unverified.
- **Aden** (51% of builder volume). No terms page was found (aden.io/en/terms returns 404). The landing page
  advertises "An Unrestricted Trading Environment". France is unverified.
- **Short legs.** Extended's Restricted Regions (Interface ToU, 2026-10-30) and Pacifica's prohibited list do not
  name France (NEWVENUES, research/discovery/radar/venues.csv).
- **Result:** no front end that could be read restricts France. The path in practice is WOOFi Pro. ApeX and Aster
  are on the AMF blacklist and are not used.

## Evidence lineage and admission (future lanes only)
- **Canonical method:** M920.
- **Parents:** the radar run 2026-12-22b (no round). Inspected outputs:
  - the live 14-day gaps in `research/discovery/radar/scan.json` to 2026-12-22T17:41Z;
  - history_orderly_extended.json (2026-06-01..12-21) and history_orderly_pacifica.json (2026-10-01..12-21).
- **Decision group:** this lane only.
- **Samples seen:** settled funding of the three venues to 2026-12-21, plus the live 14-day gaps to
  2026-12-22T17:41Z.
- **Fresh sample:** from 2026-12-23. The overlap is zero days; 2026-12-22 is not scored.
- **docs/GATES.md** sha256 above.
- **Requirements met:** the 80%-power calculation (met only at half the in-sample effect or more), leave-two-coins-out
  (reported) and an on-time clock (settled funding with a fixed day rule).
- **Not met:** no dependent-null calibration (only the AR(1) design effect), no 10-day trimming, and no across-family
  selection control. Relative to the program the result stays exploratory.
- **Admission.** The frozen lane-native verdict is reported separately from gate admissibility. This section
  authorizes no reserved read and no real order.

## Pre-mortem: "it failed because..."
1. **The premium turned positive.** A rally pushed Orderly's premium above 0.02%/8h, and the long paid more than the
   short received (-12 bp/day at +0.10%). The in-sample window had no bull phase.
2. **Shrinkage.** The gap kept about 18% of its level, as carry results do, and the round trip ate it (net -0.09).
3. **Orderly changed the design.** It widened cap_ir (the kill rule) or the funding function. Or Extended moved
   markets to RFQ or changed its clamp.
4. **Costs.** The entry and exit walks, or the builder fee, were above the 42 bp assumed. Small coins (LIT, XPL,
   PUMP, ZRO) have thin books. A delisting costs 21 bp a leg-side.
5. **Data.** Orderly shortened its served history below 180 days, an endpoint changed shape, or Pacifica throttled
   the read. The read fails and retries; if the history is gone, the look cannot be computed.
6. **Paper is not a stake.** Equal notional drifts with price. Funding is paid on mark notional, not re-based daily
   (CARRYAUDIT: fixed quantity against daily re-basing moved a carry book by about 0.45 bp/day). Margin and
   liquidation at L = 3 are not modelled.
7. **Selection.** The mechanism came from a scan of 3,023 pairs, and its in-sample period was one regime.
