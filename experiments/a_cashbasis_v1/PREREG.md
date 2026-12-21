# PREREG: a_cashbasis_v1 (R601). Do a walk-forward cash-and-carry book (long spot, short the same asset's perp on any venue) and a dated-futures basis book (dated future against the same venue's perp) beat the T-bill at 2x measured cost on the sealed window 2026-09-01..2026-11-30?

- **Registry id:** R601
- **Family:** carry (`registry/lane_families.csv`).
- **Method:** M901 (`registry/methods.csv`).
- **Owner (single writer):** Track A agent of edge campaign 1 (branch kiro/edge-campaign-1).
- **Date registered (UTC):** 2026-12-21
- **Frozen together with:** `experiments/a_wfcarry_v1/PREREG.md` (R600) and `experiments/a_levbook_v1/PREREG.md`
  (R602), in one commit, before any funding differential, basis or return of any of them was computed.
- **Origin:** owner 2026-12-21 ("… or spot etc"); `docs/reviews/edge_campaign_1_prior_20261221.md` section (a):
  spot-perp carry was tested static on OKX Europe (R430 NULL) and in sample on Binance (R190, R191); dated basis as a
  signal R301 NULL; locked dated carry R335/R536 DATA_PASS; dated_carry_v1/v2 PARTIAL. No walk-forward selection of a
  cash-and-carry leg across venues, and no dated-versus-perp funding comparison on all venues' dated contracts, has run.
- **Code:** `scripts/run_a_cashbasis.py` and `tests/test_run_a_cashbasis.py`, written after this freeze to this text
  (FEAT-003 of the campaign). The run script calls `lab.prereg.verify()` first and records its own sha256 and the code
  commit in `results/report.json`. It reuses `scripts/run_a_wfcarry.py` (hashed by R600) for panel loading, the cost
  rule, the T-bill, the bootstrap and the statistics. Required tests before the run: no look-ahead (a settlement or
  bar at or after D never changes D's decision), expiry handling of dated contracts, spot leg unlevered and never paid
  funding, only the positive-funding direction in book A.
- **Critic:** no Haiku critic was available before the freeze.

## Question
Book A: holding spot on Binance, OKX or Kraken against a short perp of the same asset on any venue, chosen every Monday
by the trailing funding the short perp received net of the round trip, does the book earn more than the T-bill at 2x
cost on the sealed window? Book B: when a dated future's annualised basis differs from the same venue's trailing perp
funding by more than the round trip, does holding the gap (short the rich leg, long the cheap leg) earn more than the
T-bill at 2x cost on the sealed window?

## Universe
- **Book A spot legs:** `panel_bars_daily.parquet` rows with kind `spot` on binance_spot, okx_spot and kraken_spot,
  guard not fail or noisy (757, 488 and 596 contracts with bars; Kraken spot from 2024-12-31 only, 720 days).
  **Perp legs:** R600's legs (every perp venue in the panel). A pair is one spot leg and one perp leg of the same asset
  key (the panel's Binance-perp key or `X:<BASE>`).
- **Book B:** dated contracts in `data/allvenue_funding/dated/{binance_um, binance_cm, deribit, kraken}/` (52, 205,
  619 and 359 with bars; expired contracts included) with the same venue's perp of the same asset as the hedge:
  Binance USD-M perp for binance_um and binance_cm, the Deribit perp in the panel (USDC linear) for deribit, the Kraken
  PF perp for kraken. OKX dated (23 live contracts, settled ones refused by OKX: survivor-only) is reported only.
- **Survivorship:** spot legs are whatever the venues list in the panel (Binance spot includes delisted pairs with
  bars; OKX spot and Kraken spot are current listings); dated contracts include expired ones on all four decided
  venues.
- **Reserved samples:** none read (same panel as R600).

## Data
Same funding, perp bars, books, fees and T-bill files as R600 (hashes below), plus `panel_bars_daily.parquet` spot
rows, the dated contracts' daily klines `dated/<venue>/<SYMBOL>.parquet` (t = bar open, open, high, low, close,
volume) and `dated/<venue>/contracts.csv` (expiry_ms), `docs/provenance/dated.json`.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| Perp funding sum F(D, L) | rate_per_hour, settle_ms | the perp's venue | settlements in [D - L days, D) | at settlement | yes | as R600 | as R600 (90% hours covered, first funding by D - L) |
| A: gross g = F / L | F | per day | | at D | yes | | only g > 0 can enter |
| A: round trip | spot taker (FEES binance_spot 10, okx_spot 10, kraken_spot 40 bp) + spot $10k book cost; perp cost as R600 | bp per side | Dec 2026 books | Dec 2026 | **no (latest-vintage cost)** | | a spot leg with no book row takes its venue's 75th percentile of measured spot legs; thinner than $10k: untradeable |
| B: basis b = ln(F_dated / P_perp) x 365 / tau | daily closes, expiry_ms | venue's dated future and perp | last close at or before D; tau = (expiry - D) in days | bar close | yes | expired included | both fresh at D, 14 <= tau <= 180 |
| B: funding fp = 365 x F / L | perp funding | | [D - L, D) | | yes | | |
| B: gap = b - fp | | per year | | at D | yes | | |
| Freshness, entry price, guards, marks, dead and blowout exits | as R600 | | | | as R600 | | |
| T-bill | DTB3 | FRED | 2-day lag | | yes | latest vintage | as-of fill |

## Rule (frozen)
- **Day axis and decisions:** R600's (Mondays 00:00 UTC, 2021-02-01..2026-11-30, rows d -> d + 1).
- **Book A (cash-and-carry):** for each eligible (spot, perp) pair of an asset at D: g = F_perp(D, L) / L; RT = 2 x
  (c_spot + c_perp); n = g - RT / 14. Long spot (fully paid, never levered, earns no funding), short perp (receives the
  perp's funding). Entries: assets not held, best pair by n, n x 365 >= 5%, ranked by n, while free slots remain and
  both R600 identity guards pass. Monday exit when the held perp's gross trailing funding x 365 < 2.5% or is undefined
  (legs fresh); daily dead and blowout exits as R600. Marks: lab.xfund_v2 with the spot leg's funding set to zero. Daily
  net on stake = (sum of pair P&L - k x cost of legs traded) / (2 K): the stake is the fully paid spot plus a perp
  margin equal to its notional (1x).
- **Book A grid:** L in {7, 30} x K in {10, 20}: four cells.
- **Book B (dated basis):** for each eligible dated contract at D (fresh, 14 <= tau <= 180) and its hedge perp: gap =
  b - fp. If gap > 0: short the dated future, long the perp (earn the basis, pay the funding); if gap < 0: long dated,
  short perp. n = |gap| / 365 - RT / min(tau, 28), RT = 2 x (c_dated + c_perp), c_dated = the venue's perp taker fee +
  2 x the hedge perp's $10k book cost (dated books were not recorded). One position per asset, best contract by n;
  entry when n x 365 >= 5%, ranked by n, slots K = 5. Exit on a Monday when the held orientation's gap falls below 2.5%
  a year; exit at the close of the last day with tau <= 2 (no expiry settlement is modelled); daily dead and blowout
  exits as R600. Inverse contracts (binance_cm, deribit, Kraken FI_) are marked as linear in USD at fixed quantity: an
  approximation that ignores the coin-margined convexity and assumes the coin collateral is hedged.
- **Book B grid:** L in {7, 30}: two cells.
- **Universes reported, not decided:** EEA: book A with kraken_spot against perps on okx_xperp, kraken, hyperliquid,
  lighter, dydx, deribit; book B on deribit and kraken. OKX dated (live only) as a diagnostic.

## Splits and cost
R600's: walk-forward history rows 2021-02-01..2026-08-31 reported; **SEALED window 2026-09-01..2026-11-30 decided**,
read once (results/.read_started, crash reruns recorded). Seen before: Binance spot-perp carry in sample (R190, R191,
R220 forward), OKX Europe static spot-perp (R430), dated BTC/ETH carry (R335, R536, dated_carry_v1/v2, R406); nobody
read this sealed window for these books. Cost 1x as defined, 2x decides, 3x reported.

## Gates (decided, sealed window, 2x cost)
Per cell, R600's four conditions: mean daily excess over the T-bill > 0; one-sided stationary block bootstrap p <=
0.05 / 6 = 0.0083 (block 10, 10,000 replicas, seed 601); 10-day trimmed mean > 0; leave-two-assets-out mean > 0.
**Verdict, one word per book:** book A PASS if one of its four cells passes; else WEAK if its lead cell's sealed 2x mean
excess > 0; else NULL. Book B the same over its two cells. A lead cell is the book's cell with the highest
walk-forward-history 2x mean net (ties: shorter L, then smaller K); R602 uses both lead cells. If a book has no
position in the sealed window its word is NULL and FINDINGS says so.

## Null (placebo, reported)
Book A: R600's within-date permutation of the assets' (gross, net) scores, 100 replicas, lead cell. Book B: the sign
of each date's gaps flipped at random (seed 601), 100 replicas, lead cell: does the direction carry information.

## Multiplicity
Six decided cells (4 + 2), Bonferroni across both books. Registry trials: 6. Program trials before R600: 9,785,964;
after R600-R602: 9,785,988.

## Forecast (outside view, before the freeze)
- Book A: Binance spot-perp carry passed in sample in 2021-2025 (R190, R191) and the static EU version was below the
  T-bill (R430). Spot taker fees (10-40 bp) are two to eight times perp fees, so the 14-day amortisation needs a
  trailing funding of about 15-25% a year to enter. pi (sealed 2x excess >= 1 bp a day) 0.3; power about 0.15 (as
  R600's computation, fewer and steadier positions); **P(PASS) about 0.05**.
- Book B: BTC/ETH basis and funding track each other; gaps above costs are rare and short. pi 0.2, power about 0.1,
  **P(PASS) about 0.03**.
- Why run: the cash-and-carry is the only spot route open to an EEA resident (Kraken spot), and the dated book uses the
  newly fetched expired contracts no lane has read. Not appended to `registry/forecasts.csv` (parallel tracks).

## Pre-mortem
1. Spot fees eat the carry: few entries, mostly in funding spikes that mean-revert within a week.
2. Kraken spot's 40 bp taker and its 720-day history leave the EEA book nearly empty.
3. Book B's dated books were not recorded: the 2x perp cost proxy can understate thin quarterlies.
4. The inverse-contract linear approximation misstates P&L on large moves; the blowout exit and the by-contract table
   are read first.
5. Funding in the sealed window was low on majors (R535): book A rests on alts with spot listings.

## Look-ahead audit
As R600: scores from settlements before D, prices at or before D; dated expiry dates are contract terms known at
listing; the latest-vintage cost, panel guard, dead exit and survivor listings are the disclosed look-aheads.

## Evidence lineage and admission
M901 (new); parents R190, R191, R220, R301, R335, R406, R430, R536, dated_carry_v1/v2 and R600's engine and rule.
Decision group: spot and dated carry. `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926.
Met: dependent null, trimmed mean, leave-two-out, 1x/2x/3x. Not met: forward days, 80% power (futility screen), no
across-family control. A pass earns a forward paper lane only.

## Stop rules
One run; no new cell, venue, cost or window after it. If the PREREG proves unrunnable as written, the deviation is
recorded in FINDINGS and the affected book is scored INCONCLUSIVE.

## Inputs (sha256)
```inputs
3bfa6577b73de710b4b016108d2d13f0600d3b025dc97385eab4d1c4e541bfb3 data/allvenue_funding/panel_funding_hourly.parquet
4c0c76f61c78d6b91bc8f0927af4441f7016ce723e728b87eec85083526c9540 data/allvenue_funding/panel_bars_daily.parquet
3319cb2d307cadf2bec761d66a62e0fd5361108d83cf8475811d119db5f1c37c data/allvenue_funding/panel_identity_guard.csv
56d5638c761c8bba82f33d5f9eea9679965fcc9296d4d55dc67ef12186d0fd9f data/allvenue_funding/dated/binance_cm/contracts.csv
1729baa6a3ae7ca513332d42e14f998b919d03b3885709c7ba6122cd80ae265d data/allvenue_funding/dated/binance_um/contracts.csv
cf3dc6ac45ae28f807724b23eba36b1a7373639918d666854051f702b20d161d data/allvenue_funding/dated/deribit/contracts.csv
c3cd596287a417137d327c62bfb40e4fe4a4448446ab15ae23816645144554c9 data/allvenue_funding/dated/kraken/contracts.csv
99188f17e4db78b594619a00dc4b3e4401848fe49fe8806cac30bf7a96b64ff0 data/allvenue_funding/dated/okx/contracts.csv
78866b344b5d790d57a83f503c19c2755d5d8acc8a80284352f0cf3624fb5718 data/allvenue_books/2026-12-21/1959.parquet
6ec61b34ba90b29f4785b2f94b05a067aee457217c5e5ddc51a1fb69618ce3ae data/allvenue_books/2026-12-21/2030.parquet
95d1c5fe8ec0475cc0d3106fd3acffa5ffead921418d9dfd7ea303c8f88147b6 data/allvenue_books/2026-12-21/2058.parquet
54401810368cdb093e6018a96aba9c3c02a2896cac55b09b9dc9b413b7c94137 data/allvenue_books/2026-12-21/2129.parquet
152ee67f379ad4c18096645399fb4c936a4ae93770faec0d522bf8bfa2bed772 experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv
8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb docs/provenance/allvenue_funding.json
ebba19b77b11f5cbbb1019abbb64d07a74c0eea151c102cefa950959e4f7c26a docs/provenance/allvenue_books.json
f4972fa4e25b527346179fc71225c81c164cb3d4f690bc1656e1608ef1814416 docs/provenance/dated.json
fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd lab/xfund_v2.py
d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d lab/xfund.py
96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f lab/inference.py
f6301c6ae1bcdbc1a23ab2d926f345e7cab5503e6312091fc96cdd4b12705402 lab/allvenue.py
e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 docs/GATES.md
7998c321d38915ab2de6902befebf0205730289832cd701dcd889c310b78b2e0 scripts/run_a_wfcarry.py
```
