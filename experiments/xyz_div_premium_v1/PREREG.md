# PREREG: xyz_div_premium_v1 (R537). Does trade.xyz's equity perp price the dividend in before the ex-date?

- **Registry id:** R537
- **Family:** carry_tradfi (`registry/lane_families.csv`).
- **Origin:** register row MA-D1 (`docs/reviews/open_questions.md`) and method M463 (`registry/methods.csv:370`). The
  zero-trial audit is `docs/reviews/d1_dividend_audit_20261201.md`.
- **Code:** `scripts/run_xyz_div_premium.py` and `tests/test_xyz_div_premium.py`. The data comes from
  `scripts/fetch_xyz_premium.py` (public `fundingHistory` with its premium field).
- **Run:** `python scripts/run_xyz_div_premium.py --run`. It first calls `verify()` on this file, then checks every
  input's sha256 against the block below before it reads a row.

- **A first freeze, undone before any commit or read.** This file was first frozen at about 17:45 UTC with the id
  line written as "R537. Family carry_tradfi", which the integrity check rejects. That freeze, its sidecar and its
  registry row were removed before any commit, before the run, and before any premium row was read. The only
  change is this metadata line and this note. Refrozen at 17:34 UTC.

## Question and mechanism
- **The setup.**
  - Binance credits a stock perp's dividend to longs through one funding row of about −D/P at 00:00 UTC on the
    ex-date (the "atom").
  - trade.xyz (Hyperliquid HIP-3) pays no dividend. Its corporate-actions page: "Perpetual holders do not receive
    dividends directly. The dividend's economic effect is reflected in pricing and funding through arbitrage between
    the perpetual and the underlying shares."
- **What would make money.** A short on xyz held across the ex-date earns D only if the xyz perp has not already
  priced D in. Paired with a long on Binance, the trade earns D less four legs of fees.
- **What arbitrage would do.** If it works as trade.xyz says, then on the last regular session before the ex-date
  the xyz perp trades about D/P below its oracle. During that session the oracle is the external, cum-dividend price.
- **The measure.** The xyz premium field is (impact price − oracle) / oracle, hourly. It shows that discount
  directly.

## Events and windows (fixed)
- **Events.** Every Binance atom in [2026-05-01, 2026-10-01) on AAPL, MSFT, NVDA, GOOGL, BABA, META, AVGO, MU, GLW and
  LRCX (`data/fundingRate/<NAME>USDT.parquet`).
  - An atom is a second funding row within 60 s of the previous one, with a negative rate.
  - D/P = −atom rate.
  - Usable if |atom| ≥ 5 bp, the window has all four rows and the baseline has at least 10 days.
- **Window W.** The last NYSE trading day before the atom's UTC date: weekends are skipped, and so are the 2026
  holidays 04-03, 05-25, 06-19, 07-03 and 09-07. On that day, the mean of the xyz premium rows stamped 17:00, 18:00,
  19:00 and 20:00 UTC, which is 13:00-16:00 ET in EDT. All events fall in EDT.
- **Baseline B.** The same four rows on every NYSE trading day from 35 to 6 calendar days before the ex-date. The
  last five days are left out in case pricing-in starts early.
- **Per event.** r = −(W − B) / (D/P). r ≈ 1 means fully priced; r ≈ 0 means not priced.

## Decision (one trial)
On the median r over usable events:
- **PRICED** if it is ≥ 0.5;
- **NOT_PRICED** if it is ≤ 0.25;
- **INCONCLUSIVE** otherwise, or with fewer than 8 usable events.

**Reported, not decided:**
- a bootstrap 80% interval of the median (10,000 resamples, seed 537);
- each event's W, B, base days and r;
- a placebo: the same design moved 7 calendar days earlier, with the same D/P. It should read near 0.

This lane computes no P&L. A NOT_PRICED verdict says only that the gap is not priced in the premium. A money test
with fees would be its own lane.

## Supply, power and forecast (written before any premium row in W or B was read)
- **Supply.** 16 atoms on these names in five months (audit note). About 12 are expected usable: MU's 1.5 bp atom is
  below the floor, and GLW and LRCX have no xyz rows in the span (fetch manifest). That is roughly 30 a year.
- **Power.** A room specifier simulated it (`docs/reviews/room_20261201/spec_d1_premium.md`). With 13 events and a
  noise sd of 3.8 bp per window-day (from two baseline weeks of AAPL):
  - true r = 0: NOT_PRICED 0.99;
  - true r = 1: PRICED 1.00;
  - true r = 0.5: PRICED or INCONCLUSIVE, half each.
  - At a noise sd of 10 bp: r = 0 gives NOT_PRICED 0.87; r = 1 gives PRICED 0.98.

  The design can tell the two ends apart.
- **Forecast.**
  - The prior that a money gap exists (not priced) is the carry_tradfi base rate, 2/7 = 0.29 (`scripts/base_rates.py`).
  - P(NOT_PRICED) = 0.29 × 0.95 + 0.71 × 0.02 ≈ 0.29 (F061 in `registry/forecasts.csv`).
  - My own lean is lower, because trade.xyz says arbitrage prices it. The base rate is written instead.

## Pre-mortem (written before the run)
1. **The oracle could already be dividend-adjusted on some names.** Then W shows no discount even though D is priced
   through the oracle, and the reading would be a false NOT_PRICED. trade.xyz documents no such adjustment, but the
   oracle path itself is not observable (no historical oracle endpoint).
2. **Pricing-in may happen only after 16:00 ET,** in the internal-pricing hours when the oracle follows the book
   itself. In those hours the premium is blind, and W would miss it. The window was put inside the regular session for
   that reason. A miss here reads NOT_PRICED while the money is still taken in the evening hours. The reading of
   NOT_PRICED therefore names this caveat.
3. **Noise on thin names.** The sd may be well above 3.8 bp, which would leave the median INCONCLUSIVE.
4. **Too few events.** The 8-event floor stops the reading.
5. **The scale of D/P.** The atom is −D/(Mark − D), within about 1% of D/P. That is immaterial.

## What the author has seen
- **The audit note's 96-hour funding-rate sums** around each ex-date, and each event's atom size. These are funding
  rates, not the premium.
- **What the room's specifier read.** It fetched xyz:AAPL fundingHistory for 2026-08-07..08-11 and reported two rows
  verbatim, from 2026-08-07 00:00 and 01:00 UTC. Those are Thursday-night rows: outside W, which is Friday 08-07
  17:00-20:00 UTC, and outside B. It also estimated a noise sd from two baseline weeks of AAPL. It computed no W, no
  shift and no r.
- **No premium row was read by me before this freeze.** The fetch's manifest gives only row counts: 4,392 rows on
  each name from 2026-04-01, except AVGO with 2,865 (listed later) and GLW and LRCX with 0 (no xyz market in the
  span). So at most 13 of the 16 atoms can be usable, and MU's falls below the floor: 12 expected.

## Multiplicity
- **This lane:** 1 trial.
- **Program trials before R537:** 9,785,821 (`lab.registry.program_trials`); 9,785,822 after.

## Stop rules
- A failing unit test or an input hash mismatch stops the run.
- One run. A different window, baseline, floor or threshold after seeing results is a new lane.

## Inputs
```inputs
976225c137f565d740e01827b7d6b40485bd95e655f5c61c1803ef658152879d  data/fundingRate/AAPLUSDT.parquet
ce3c75297a92ae4aaa6d2661f9c0a45084937e1b99a8ce9443fb9b49d9f8f916  data/fundingRate/MSFTUSDT.parquet
f21236d4c3e188e8b43916237d6dcc982dae07be1e4ca6135e0f76994c10d7eb  data/fundingRate/NVDAUSDT.parquet
ddf513d54c9024bf22e265e0de83f8553a0f5e6b329cc88160b82feb64f98062  data/fundingRate/GOOGLUSDT.parquet
8d1dce6db33dab53d87e18e6ae3cc5d903211c4805f5434d1135837379729a64  data/fundingRate/BABAUSDT.parquet
68dd7ce13aa58be261aeeb201ca20ff490db38095d3665ea55525e76cd46a0fb  data/fundingRate/METAUSDT.parquet
9956e2720e6191138af9cbe4d63b13f976d4b151c9114d716ec5085011b8a92d  data/fundingRate/AVGOUSDT.parquet
6c03483fa681789df38dc04e5016dc60e81071bc1a41c4635d615955eb11b038  data/fundingRate/MUUSDT.parquet
afde706e1331c8230bf820edd40160a941aaa207daa30c972b0515bc5f0d51a6  data/fundingRate/GLWUSDT.parquet
7c2f1a078f8f6d2ed62e68b7cc2f494537f114538c23c793a745988143da5b47  data/fundingRate/LRCXUSDT.parquet
021b09eb19dae640f27595c31dbb548fa5ce59b8903e168f85ebb4d839891322  data/xyz_premium/AAPL.parquet
6fd3fb520153a5b7ce74f1533893c692620b1edd251086f412ceea0f626305f4  data/xyz_premium/MSFT.parquet
5e9af5df635b3e4f3908e09dc9bbcca3588fda1c51086e3953707b73449f0e51  data/xyz_premium/NVDA.parquet
b998ded0aad564d4d742a4635c4cdb65d420b9bc97c34dfb4b720b1438996f24  data/xyz_premium/GOOGL.parquet
641e24193772e54c4ebb942537bf2b70bbd9ec3d54135214cc7b50ac3570afbb  data/xyz_premium/BABA.parquet
2dc35a77a2ff566c19872d5b980fc4cdbd0aa66de26828d50dac3e5b19a02126  data/xyz_premium/META.parquet
c515310cc35a45094fa82120aac9459ba29cda5b5ef221e3633b05558bc40ad5  data/xyz_premium/AVGO.parquet
5ea9400bdddd0e40d747a92c85c71de44970ad82fcf39fde8356a10000244967  data/xyz_premium/MU.parquet
d779da9cc92ea6d0f9d64d66c30e2083d37ee3634b209c69312d67eb581f94bc  data/xyz_premium/GLW.parquet
d779da9cc92ea6d0f9d64d66c30e2083d37ee3634b209c69312d67eb581f94bc  data/xyz_premium/LRCX.parquet
e03718924e0e93efe7683b28aed2abf6742dc730023d59b912ca878805e639e0  data/xyz_premium/manifest.json
b4d262de0f1b5189a37e984591481be4c76ec99fec767b5630a146deba780dea  scripts/run_xyz_div_premium.py
bf3e78c952ea92fbb36f0606c0095debea94c5a23afde520b1df3cccfafba809  scripts/fetch_xyz_premium.py
5cb091cc7625b7937be790eaf4f87c2daad39ac65ead21d0320c698da3595758  tests/test_xyz_div_premium.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba  scripts/run_clockflow.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
```
