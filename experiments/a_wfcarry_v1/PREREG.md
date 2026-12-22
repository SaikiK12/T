# PREREG: a_wfcarry_v1 (R600). Does a walk-forward cross-venue perp-perp funding carry, chosen every Monday from past funding over every same-asset venue pair of the all-venue panel, beat the T-bill at 2x measured cost on the sealed window 2026-09-01..2026-11-30?

- **Registry id:** R600
- **Family:** carry (`registry/lane_families.csv`).
- **Method:** M900 (`registry/methods.csv`).
- **Owner (single writer):** Track A agent of edge campaign 1 (branch kiro/edge-campaign-1).
- **Date registered (UTC):** 2026-12-21
- **Frozen together with:** `experiments/a_cashbasis_v1/PREREG.md` (R601) and `experiments/a_levbook_v1/PREREG.md`
  (R602), in one commit, before any funding differential, basis or return of any of the three was computed. R602's
  inputs are chosen from this lane's results by a rule written in its PREREG now.
- **Origin:** owner 2026-12-21 ("find a leverage, a pnl, an edge… all across micro, macrostructure, HFT or spot… always
  be empirical… don't miss data"); `docs/reviews/edge_campaign_1_prior_20261221.md` section (a): "A walk-forward
  selection over every venue's funding history at once has not been run. Neither has a sealed holdout of the newest
  months on venues that are not in R525's set."
- **Code:** `scripts/run_a_wfcarry.py`; tests `tests/test_run_a_wfcarry.py` (14 OK before the freeze, including a
  no-look-ahead test, a decision test, cost amortisation, the placebo shuffle, leave-two-pairs-out and an end-to-end run
  of `main` on a synthetic panel).
- **Critic:** no Haiku critic was available to this agent before the freeze. The design below was checked against
  R541's and R535's FINDINGS and R275's rule by the author alone. This is a weaker pre-freeze review than recent lanes
  had (R553, R559).

## Question
Over every same-asset pair of perps on two different venues in `data/allvenue_funding/panel_funding_hourly.parquet`,
does a book that every Monday holds the K pairs with the widest trailing funding differential net of measured
round-trip cost earn more than the 3-month T-bill on its stake, at twice the measured cost, in the sealed decision
window 2026-09-01..2026-11-30?

## Universe
- **Legs:** every perp contract with both funding rows in `panel_funding_hourly.parquet` and perp bars in
  `panel_bars_daily.parquet`, guard not `fail` or `noisy` (`panel_identity_guard.csv`). The dry run on 2026-12-21
  (coverage and freshness only; no funding value, differential or return was printed) found 5,808 legs and 16,616
  cross-venue same-asset pairs. Venues: binance, okx, okx_xperp, bitget, gate, mexc, kucoin, kraken, hyperliquid
  (main dex and every HIP-3 dex, all named `hyperliquid`), lighter, dydx, deribit, bitfinex. Bybit is absent (HTTP 403,
  `data/allvenue_funding/report.json`).
- **Pairs:** two legs of one asset (the panel's Binance-perp key or `X:<BASE>`) on two different venue names. Two
  Hyperliquid dexes are one venue name and never pair with each other.
- **Delisted contracts:** included where the panel has them. Binance (162), Gate (150), Lighter (9) and Hyperliquid
  carry delisted contracts with bars. OKX has funding for 95 delisted contracts but bars only for live ones (OKX refuses
  candles of settled contracts), so those 95 cannot be marked and never enter: OKX legs are current-survivor-only.
  KuCoin, MEXC, Bitget, Deribit, dYdX, Kraken and Bitfinex show no delisted contract with funding ending before
  2026-11-23: current-survivor-only too (or short histories). A survivor-only leg removes the delisting blowouts it
  would have had; this biases those pairs upward, and the never-tested subset (mostly OKX, Bitget, Deribit, Bitfinex,
  dYdX) carries most of that bias.
- **Reserved samples:** none read. The panel holds no row before 2021-01-01 and no Gate, KuCoin, dYdX or MEXC contract
  whose base lacks a Binance perp (`docs/GATES.md`; `lab/allvenue.py` RESERVED_TAIL).

## Data
| Input | Source | As of | sha256 |
|---|---|---|---|
| Funding, hourly | `data/allvenue_funding/panel_funding_hourly.parquet` (venues' public funding APIs and archives, `docs/provenance/allvenue_funding.json`) | fetched to 2026-12-21, window [2021-01-01, 2026-12-01) | below |
| Daily bars | `data/allvenue_funding/panel_bars_daily.parquet` | same | below |
| Book costs | `data/allvenue_books/2026-12-21/{1959,2030,2058,2129}.parquet` (`docs/provenance/allvenue_books.json`) | 2026-12-21 19:59-21:29 UTC | below |
| Fees | `lab/allvenue.py` FEES (perp taker, retail lowest tier, read 2026-12-21) | 2026-12-21 | below |
| T-bill | FRED DTB3, `experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv` (fetched 2026-12-21 from fredgraph.csv) | to 2026-12-18 | below |

Backtest data and trade venue are the same venue for every leg. Prices: each venue's own daily bars (last trade close);
no mark-price series in the panel, so lab.xfund_v2 values every leg at its last trade.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| Leg funding sum F(D, L) | rate_per_hour, settle_ms | each venue's perp funding, fraction of notional | settlements with D - L days <= settle_ms < D | at each settlement instant | yes: strictly before D | panel as fetched 2026-12-21 (survivor classes above) | a leg needs hourly rows for at least 90% of the window's hours and its first funding row at or before D - L, else ineligible; no fill |
| Pair gross g = (F_short - F_long) / L | F of both legs | per day | as above | computed at D | yes | as above | short leg = the leg with the higher F |
| Round trip RT | FEES taker, book buy/sell_10k_bp | bp per side | snapshots of 2026-12-21 | Dec 2026 | **no: a December 2026 cost stands in for every past day** | contracts listed on 2026-12-21 | see cost rule |
| Net score n = g - RT / 14 | g, RT | per day | | at D | yes except RT's vintage | | |
| Freshness | daily bar volume | per venue | a bar with volume ended in (D - 1 day, D] | bar close | yes | | not fresh = no entry, no spread exit |
| Entry price | daily close | per venue | last close at or before D | bar close | yes | | |
| Identity guards | daily closes, close_adj | both legs | 30 days to D | at D | yes | | corr of fresh daily log returns >= 0.9 with >= 20 obs (lab.xfund.pair_corr); median abs log price ratio < log 1.05 with >= 10 days |
| Panel guard verdict | `panel_identity_guard.csv` | built on the whole history | | 2026-12-21 | **no: whole-history check** | | fail and noisy legs dropped |
| Dead exit | last fresh day of a leg | lab.xfund_v2 | | | **no: uses the leg's last trading day in the whole file** (the engine's delisting rule) | | |
| T-bill | DTB3 per cent | FRED | latest value dated at least 2 days before the row's day | FRED | yes (2-day lag) | latest vintage | as-of fill |

Classification: funding and bars are point-in-time for Binance, Gate, Hyperliquid and Lighter; current-survivor-only for
OKX bars and for KuCoin, MEXC, Bitget, Deribit, dYdX, Kraken and Bitfinex. Costs are latest-vintage. The panel guard
and the dead-exit rule use whole-history information; both are disclosed look-aheads in membership and exit timing,
not in the decision score. No lab.coverage survival comparison was run (the panel has no later-delisted coverage for
the survivor venues to compare); this is a limit, stated here instead.

## Rule (frozen)
- **Day axis:** day d is the instant 2021-01-01 00:00 UTC + d days; the last instant is 2026-12-01 00:00. A row d is
  the interval d -> d + 1 and is dated by d.
- **Decisions:** every Monday 00:00 UTC from 2021-02-01 (the first Monday with 30 days behind it) to 2026-11-30, 305
  decision instants D.
- **Score:** for every eligible pair, g = (F_short - F_long) / L per day from settlements strictly before D; RT = 2 x
  (c_a + c_b), c = taker fee + walk-the-book cost per side at $10k; net n = g - RT / 14 days.
- **Cost per leg-side c:** perp taker fee from `lab/allvenue.py` FEES (binance 5, okx 5, okx_xperp 5, bitget 6, gate
  7.5, mexc 2, kucoin 6, kraken 5, hyperliquid 4.5, lighter 0, dydx 5, deribit 3.5, bitfinex 0 bp) plus the median over
  the four snapshots of (buy_10k_bp + sell_10k_bp) / 2. Binance perp books are unobtainable (HTTP 451): a Binance leg
  takes the median measured $10k cost of the same asset on OKX, Bitget and Gate, else the 75th percentile of those
  proxies. A leg with no book row (delisted, or not listed today) takes its venue's 75th percentile of measured legs. A
  leg listed with a book thinner than $10k in every snapshot is untradeable and never eligible.
- **Eligible pair at D:** both legs eligible (coverage, first funding, fresh at D, finite positive price, finite cost).
- **Book:** at most K open pairs, at most one per asset. On each Monday, in order:
  1. spread exit: a held pair whose legs are both fresh exits when its gross trailing spread in its held orientation
     (same L) is below 2.5% a year or undefined;
  2. entries: assets not held, each represented by its best eligible pair by net (ties: the lower pair index), with
     n x 365 >= 5%, ranked by n, enter while free slots remain if they pass both identity guards.
  Every day (lab.xfund_v2 rules): exit `dead` when a leg has no fresh bar on or after that day; exit `blowout` when
  the legs' price ratio moves more than 20% from entry. A pair never switches venues while held.
- **Marks (lab.xfund_v2):** q = 1 / entry price per leg; price P&L = q x price change (no gain credited on an interval
  where a leg did not trade); funding = short leg's settlements minus long leg's, on each leg's current notional,
  settlements in (d, d + 1] (xfund's bucketing, the hour-floored settlement).
- **Daily net on stake** at cost multiple k: (sum of pair P&L - k x sum over legs traded that day of c) / (2 K). The
  stake is one unit of notional per leg and slot, fully funded (1x); an idle slot earns zero. Open pairs are closed on
  the last row (2026-11-30) and pay their exit cost there.
- **Grid (closed list):** L in {7, 14, 30} days x K in {10, 20}: six cells. Threshold 5%/yr, exit at half, hold 14 days
  for amortisation, guards and blowout as above are fixed, not searched.
- **Universes:** `all` (every pair); reported, not decided: `eea` (both legs on okx_xperp, kraken, hyperliquid, lighter,
  dydx or deribit: the venues FEES marks accessible to a French resident) and `new` (a leg on okx, bitget, deribit,
  bitfinex or dydx, or binance paired with a venue other than gate, mexc and hyperliquid). Each universe re-runs the
  same rule on its own pairs.

## Splits and cost
- **Walk-forward history:** rows dated 2021-02-01..2026-08-31. Every decision uses only funding before it, so the
  history is out of sample in time for the rule, but most of its pairs were read by earlier carry lanes (R275, R277,
  R288, R391, R437-R439, R507-R525): reported, not decided.
- **SEALED decision window:** rows dated 2026-09-01..2026-11-30 (91 days), scored once. Pairs entered before
  2026-09-01 carry into it with their own decisions. No round of this track has read it. Seen by others: R535 read
  R525's twelve floorless x floor books on 2026-10-01..11-16, and the forward fast reads (R527 and later) read Kraken +
  Hyperliquid, Deribit + Hyperliquid and other R525 pairs on their forward days. So for those venue pairs the window
  is partly seen; the `new` subset is the part nobody has read.
- **Cost:** 1x as defined; 2x decides; 3x reported. lab/config.py program version 1 (its splits are not used: this
  lane's split is in time, as above).
- **Run:** `python scripts/run_a_wfcarry.py` once. It verifies this file, writes `results/.read_started` before any
  statistic and refuses a second run (a crash rerun must pass `--rerun-after-crash`, which records every start in
  `report.json`).

## Gates (decided, sealed window, `all` universe, 2x cost)
A cell PASSES when all of:
1. mean daily excess (net on stake minus the T-bill daily rate) > 0;
2. one-sided p <= 0.05 / 6 = 0.0083, from a stationary block bootstrap of the excess series with its mean removed
   (`lab.inference.boot_means`, mean block 10 days, 10,000 replicas, seed 600; p = (1 + #{boot mean >= mean}) / 10,001).
   `lab/dependent_null.py`'s kernels require exactly 273 x 3 samples, so the lab's general block bootstrap is used;
3. the 10-day trimmed mean of the excess (10 best and 10 worst days removed) > 0;
4. leave-two-pairs-out: the mean excess after removing every row of the two assets with the largest 2x net
   contribution in the window > 0.

**Lane verdict:** **PASS** if at least one of the six cells passes; else **WEAK** if the lead cell's sealed 2x mean
excess is > 0; else **NULL**. The lead cell is the cell with the highest walk-forward-history 2x mean net in `all`
(ties: shorter L, then smaller K); it is chosen without the sealed window and is the input R602 uses.

Reported, not decided: every cell at 1x/2x/3x on history and sealed, in all three universes; Newey-West t (lag 10);
share of positive days; mean held pairs; trades; by venue pair (lead cell); the top ten assets by contribution; the
placebo. The registry verdict vocabulary has no PASS/WEAK; the lane word is in FINDINGS and the round row stays as
appended.

## Null (placebo, reported)
On each Monday the (gross, net) values of the assets' best pairs are permuted across the assets of that date (seed
600000 + i, 100 replicas, lead cell, `all`); pairs, legs, guards, marks and costs stay as they are, and held pairs'
spread exits read the permuted gross. The date's cross-section of scores is preserved exactly. Reported: the share of
replicas whose 2x mean net is at or above the real one, on history and on sealed. It tests whether the ranking by
trailing differential carries information beyond holding random eligible pairs; it decides nothing.

## Multiplicity
Six decided cells (Bonferroni inside the lane). Subsets and placebo are diagnostics, not chances. Registry trials: 6.
Program trials before this round: 9,785,964 (`lab.registry.program_trials`); with R600-R602 (6 + 6 + 12):
9,785,988. The raw program sum is bookkeeping, not an effective independent-test count, and there is no
across-family correction: a PASS here is gate 0 for most venue pairs and gate 1 only for the `new` subset's unseen
pairs.

## Forecast (outside view, written before the freeze)
- **Base rate:** carry, 16 of 29 decided tests pass (`scripts/base_rates.py --family carry`, Laplace 0.55); in this
  family past passes were in sample and the newest weeks were WEAK (R535), so the share overstates the prior here.
- **pi:** 0.5 that the 2x excess over the T-bill on the sealed window is at least 1.2 bp a day (R275's book at 2x,
  2.33 bp a day, less a T-bill of about 4% a year, 1.1 bp a day).
- **Power at the decided look (assumed, no daily row exists):** daily sd of the 2x net on stake about 7 bp (R541's top
  K20 book: 7.35 bp), Newey-West inflation 1.6, so the standard error of a 91-day mean is about 1.2 bp. At alpha
  0.0083 one-sided (z 2.39): power about 0.09 at 1.2 bp a day, about 0.45 at 2.5 bp a day, about 0.75 at 3.6 bp a day
  (R439's five-venue level, 17%/yr at 2x). 80% power at 1.2 bp a day needs about 910 days. **This is a futility
  screen** (`docs/GATES.md`, gate 1 power rule): the window is shorter than the days needed.
- **P(PASS) = 0.5 x 0.25 + 0.5 x 0.008, about 0.13; I write 0.15.** PPV about 0.97 if it passes. P(WEAK) about 0.45,
  P(NULL) about 0.40. Not appended to `registry/forecasts.csv`: four tracks write in parallel and F ids would collide;
  the numbers here are the record.
- **Why run it at about 15%:** the walk-forward history over all venues is new evidence in itself (R541 had four
  venues), the run is cheap, and the `new` subset gives the first read of OKX, Bitget, Deribit, Bitfinex and dYdX legs
  at measured cost.

## Pre-mortem: "it failed because..."
1. The design-gap edge has faded since 2025 (R535 WEAK): the sealed mean is near zero whatever the rule. The history
   by year in FINDINGS shows the trend.
2. Costs: the 2x line at measured December books is still optimistic for thin legs in 2021-2023; a history pass may
   rest on thin Gate or KuCoin legs. The by-venue-pair table and 3x line are read before any claim.
3. The best pairs are survivors (OKX, KuCoin and others have no delisted legs), so the history overstates.
4. A few assets carry the book (meme coins with funding spikes): leave-two-pairs-out and the trimmed mean decide.
5. Ninety-one days at K = 20 hold about 40 independent positions; the bootstrap block of 10 days may be short for
   positions held about two weeks, so p can be optimistic. Newey-West t is reported next to it.
6. Blowouts and dead legs: their exits are in `pairs.csv` (reason) and are read before the headline.

## Look-ahead audit (written before the run)
- Scores use settlements with settle_ms < D only (`score_date`; test `test_settlement_at_or_after_decision_never_changes_score`,
  and `test_decisions_at_d_ignore_later_funding`: rewriting every settlement at or after D leaves D's entries unchanged).
- Entry prices are the last close at or before D; freshness uses the bar ending in (D - 1 day, D].
- The funding a new pair earns starts with settlements after D: a settlement exactly at D belongs to the pairs held
  over (D - 1, D].
- Known look-aheads, all outside the score: December 2026 costs (and the untradeable flag) for every past day; the
  panel guard verdict built on the whole history; the dead exit's use of a leg's last trading day; survivor-only legs.
- The T-bill is lagged two days.

## Evidence lineage and admission
- Canonical method id: M900 (new). Parent methods: M468 (xfund_v2 engine), R275's rule (L14d th5% K20), R541's
  past-only reselection (M on carry rung i).
- Parent rounds: R275, R277, R288, R391, R437-R439, R507, R508, R511, R515, R525, R527, R533, R535, R541.
- Decision group: cross-venue funding design-gap carry, walk-forward, all venues.
- Samples already seen: the history for Binance, Gate, Hyperliquid, MEXC, KuCoin, dYdX, Lighter, Kraken, Bitfinex
  and Deribit pairs; the sealed window for R525's twelve pairs (2026-10-01..11-16) and the forward lanes' pairs.
  Fresh: the sealed window for every pair in `new` and for Binance, Gate, KuCoin, MEXC pairs outside R525's set.
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. Met: one-sided test with a
  dependent (block bootstrap) null, trimmed mean, leave-two-pairs-out, 1x/2x/3x. Not met: strict on-time forward
  days (this is an archive window), 80% power (futility screen), no across-family control (exploratory beyond gate 0).
- A pass earns a frozen forward paper lane (FEAT-004), not money.

## Stop rules
One run. After it: no new cell, threshold, cost model, universe or window; no rerun except a crash rerun recorded in
`report.json`. A code fix after the freeze ships as a new file and is recorded in FINDINGS as a deviation.

## Inputs (sha256)
```inputs
3bfa6577b73de710b4b016108d2d13f0600d3b025dc97385eab4d1c4e541bfb3 data/allvenue_funding/panel_funding_hourly.parquet
4c0c76f61c78d6b91bc8f0927af4441f7016ce723e728b87eec85083526c9540 data/allvenue_funding/panel_bars_daily.parquet
3319cb2d307cadf2bec761d66a62e0fd5361108d83cf8475811d119db5f1c37c data/allvenue_funding/panel_identity_guard.csv
78866b344b5d790d57a83f503c19c2755d5d8acc8a80284352f0cf3624fb5718 data/allvenue_books/2026-12-21/1959.parquet
6ec61b34ba90b29f4785b2f94b05a067aee457217c5e5ddc51a1fb69618ce3ae data/allvenue_books/2026-12-21/2030.parquet
95d1c5fe8ec0475cc0d3106fd3acffa5ffead921418d9dfd7ea303c8f88147b6 data/allvenue_books/2026-12-21/2058.parquet
54401810368cdb093e6018a96aba9c3c02a2896cac55b09b9dc9b413b7c94137 data/allvenue_books/2026-12-21/2129.parquet
152ee67f379ad4c18096645399fb4c936a4ae93770faec0d522bf8bfa2bed772 experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv
8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb docs/provenance/allvenue_funding.json
ebba19b77b11f5cbbb1019abbb64d07a74c0eea151c102cefa950959e4f7c26a docs/provenance/allvenue_books.json
7998c321d38915ab2de6902befebf0205730289832cd701dcd889c310b78b2e0 scripts/run_a_wfcarry.py
eb919eb2f8be178f6ea0efc1d2d9ab85d96b3cebd87266b42962b2c2f13aea25 tests/test_run_a_wfcarry.py
fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd lab/xfund_v2.py
d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d lab/xfund.py
96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f lab/inference.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
f6301c6ae1bcdbc1a23ab2d926f345e7cab5503e6312091fc96cdd4b12705402 lab/allvenue.py
e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 docs/GATES.md
```
