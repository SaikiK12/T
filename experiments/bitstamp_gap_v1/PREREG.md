# PREREG: bitstamp_gap_v1 (R549), Hyperliquid-minus-Bitstamp funding gap, funding only

Freeze with `lab.prereg.freeze()` before the real run. After that this file is never edited; a changed idea is a new
lane. **This file is not frozen in the authoring session: no `PREREG.sha256` is created, the Hyperliquid data is not
fetched, no real-data statistic is computed, and the only execution is `--selftest` on synthetic fixtures under
`/tmp`.** The inputs block below lacks the Hyperliquid manifest and CSV lines until the owner has run the fetch (see
"Freeze procedure").

- **Registry id:** R549
- **Method id:** M573
- **Owner (single writer):** the session that freezes it
- **Date registered (UTC):** 2026-12-06
- **Code:** `scripts/run_bitstamp_gap.py` (selftest: `--selftest`), `scripts/fetch_hl_funding_bitstamp.py` (acquisition)
- **Trials:** 1. One decision cell: the equal-slot portfolio at 2x cost over the primary window. Per-coin rows, sample A
  and the cost levels are reported, not tested.
- **Mode:** mechanism screen on FUNDING ONLY, not a trading verdict.

## Question

Is the daily funding gap between Hyperliquid (public `fundingHistory`, hourly `fundingRate`, a fraction per hour) and
the Bitstamp-by-Robinhood perpetuals (8-hourly `funding_rate`, unit assumed fraction per 8 h, **unverified**)
persistent, and large enough to cover a flat per-leg-side cost, when R275's trailing sign rule is applied to the gap
and only funding is counted? The motivation is that the Bitstamp prints show no 0.01% per 8 h floor
(`docs/reviews/room_20261204/bitstamp_verify.md` section 1.4), while Hyperliquid's published rate does.

**Not measured, and stated plainly:** no price leg, no basis between the two venues' prices, no margin or collateral
cost, no borrow, no transfer or withdrawal cost, no queue or slippage beyond the flat charge, no capacity, no
liquidation risk. The **Bitstamp funding formula and the unit of its prints are unverified** (bitstamp_verify.md
section 1.4: the specification page was not read; whether prints are paid as published, and whether a cap applies, is
unknown). A DATA_PASS says the published funding series would cover costs under the stated rule. It does not say any
money can be earned.

## What the author had seen / seen exclusions

- The verify agent (`bitstamp_verify.md` section 1.4) counted zero, negative and below-0.0001 prints for BTC, ETH, SOL,
  ENA and WTI and "across all 24 contracts" over the whole stored history: BTC 789 of 2,052 prints exactly zero, ETH
  935 of 2,049, SOL 1,065 of 2,047, ENA 1,061 of 1,077, WTI 487 of 540; the largest print is 0.136. That is the entire
  exposure to Bitstamp values: counts of zero or negative prints, not daily sums, gaps or any Hyperliquid number.
  **The author therefore knows zeros are common on Bitstamp.** That is the reason for the question and it means the
  Bitstamp zero-print share is expected to be high; it is reported, not tested.
- **2026-12-01 through 2026-12-06 are already looked at and are excluded.** No Bitstamp or Hyperliquid value for an
  axis day on or after 2026-12-01 enters any statistic. The window ends 2026-11-30 (axis day, 00:00 UTC).
- No Hyperliquid funding value was read by the author for this lane. The Hyperliquid funding rule (premium plus an
  interest term) is public knowledge; the author expects Hyperliquid's published rate to sit near its interest term in
  quiet markets, which is a reason to expect a positive gap. This is disclosed as prior knowledge, not as a measurement.
- No real-data statistic was computed while authoring the PREREG, runner, fetch script or tests. File schemas
  (`head`), row counts of the Bitstamp CSVs and sha256 values were the only reads.
- Sample A (BTC, ETH, SOL, XRP, 2025-02-22 .. 2025-12-04) lies inside the history whose zero and negative counts the
  verify agent saw. It is reported separately and has no role in the decision.

## Data (read only)

- **Bitstamp, read in place:** `data/bitstamp_perps/funding/<coin>usd-perp.csv` (columns
  `contract,time_unix,time_utc,funding_rate`; `time_unix` in seconds, prints some seconds after the 8-hour mark),
  recorded by `scripts/record_bitstamp_perps.py`; nothing is copied or moved and nothing is written to
  `data/bitstamp_perps`. Every Bitstamp funding CSV (24 contracts, including the 11 the run does not read) and
  `data/bitstamp_perps/manifest.json` are pinned below.
- **Hyperliquid, to be fetched by the owner:** `scripts/fetch_hl_funding_bitstamp.py` writes
  `data/bitstamp_gap/hl_funding/<COIN>.csv` (`time` ms, `rate` = published `fundingRate`, a fraction per HOUR,
  `premium`), `receipts.jsonl` and `manifest.json` (rows, first/last timestamp and sha256 per file, hourly gaps, coins
  skipped because Hyperliquid has no history, failures). Public keyless `POST https://api.hyperliquid.xyz/info`,
  paced, window `2024-09-27T00:00:00Z` (inclusive) to `2026-12-01T00:00:00Z` (exclusive). It refuses to run when the
  manifest, receipts or any CSV already exists, and exits 1 on any failed coin.
- **Coins (13, mapped by name; Bitstamp contract `<coin>usd-perp`, Hyperliquid coin `<COIN>`):** BTC ETH SOL XRP DOGE SUI
  ADA AVAX LINK ENA HYPE TAO ASTER. A coin without Hyperliquid history is skipped and must be listed in the
  Hyperliquid manifest's `skipped_no_hl_data`; a coin that is neither pinned nor skipped stops the run.
- **Staleness and look-ahead of the inputs:** all values are latest-vintage files recorded 2026-12-06 (Bitstamp) and
  fetched later (Hyperliquid). Both venues publish funding prints after the fact; the trailing signal at axis day d uses
  only days up to d-1.

### Frozen inputs

The runner hashes every line below against the exact bytes it then parses, refuses a symlink or a path leaving the
repository, requires every file it reads to be listed (all 13 Bitstamp CSVs, the Bitstamp manifest, the Hyperliquid
manifest and one Hyperliquid CSV per coin not skipped), and repeats the whole verification after the measurement. The
real run has no `--data` or `--out` option.

```inputs
5b47345d6d9311a0bfef60de7015b03bfc5aaf872aee5a422861c30c39cae9b6  scripts/fetch_hl_funding_bitstamp.py
2139cd6504941c34162ca34ff1d3c698c5eb84385b9adc65aa430ed480309416  scripts/run_bitstamp_gap.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34  lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
0645601daa8abf0a8285c7dea703b3fa557f247f1c84c48f82a9c6b8e6f6b7d8  data/bitstamp_perps/manifest.json
10e7c0b0959b0a33987ca9008fc44d6c89ca4577850f2b564d174958ea5aa7e8  data/bitstamp_gap/hl_funding/manifest.json
f447d064dadf90a51170a7da3422392c4fdd88a82263af4aeaa02d4c0cd98884  data/bitstamp_perps/funding/adausd-perp.csv
2a29bd6545f8f326d99803b59b2f20095cae322b2e12c6ad02715dc13c22d77c  data/bitstamp_perps/funding/asterusd-perp.csv
6fde14c5bbaf225d4a49bb1a2664294b00df45c2121af52366cd17e22476c490  data/bitstamp_perps/funding/avaxusd-perp.csv
f3e52c8bb1733fe89614d5f5425b7b6a77b4dd0395c8678957fcdf94ac90ed8c  data/bitstamp_perps/funding/brentusd-perp.csv
e5b569e74859b14b7721ea5337f1180f856a929ac3bae27606be22c9f2eb4add  data/bitstamp_perps/funding/btcusd-perp.csv
ab08913b07c4f2e59a78b43e81e68ed1f871b78c6323429cf32d96ee951cf418  data/bitstamp_perps/funding/dogeusd-perp.csv
383ba05e7373f394787ea911e9821c7af2f7ea4388828387ee50196ccda9a580  data/bitstamp_perps/funding/enausd-perp.csv
b3f5e49279025621d5e3d28912633dbd3838d904310a1d00722495b39b62e531  data/bitstamp_perps/funding/ethusd-perp.csv
127d2cedc4ebef3d9f6cf0138672539ac890e0236cc70373f3c58441fc5ae29b  data/bitstamp_perps/funding/eurusd-perp.csv
67abb3b56223c92aa6ad2e560fd91581597c3bc6f61376c4d393f67b8e983ffc  data/bitstamp_perps/funding/ewyusd-perp.csv
201f2e5e8469a12c2fe1e4b3563b5e8870df829de5520348518ee68eb50eee6a  data/bitstamp_perps/funding/goldusd-perp.csv
6bc00bf5388bf5bf6580c246bb57f057778076fcf2eeb098f54a2fc877a70521  data/bitstamp_perps/funding/hypeusd-perp.csv
d65be17767257d490d1e24bbe0f427c31a0a75b486d0358699a7185aabfa0037  data/bitstamp_perps/funding/linkusd-perp.csv
da9fd593a26297e0a803155486799785e787dd9e2c24f801abd4e2108d927d9b  data/bitstamp_perps/funding/litusd-perp.csv
9ed8277d8318eb1aba2aa074b9d6bfd17a743687dfdc7adaa99a785a67a9a652  data/bitstamp_perps/funding/nearusd-perp.csv
b94c30317386bec2118497829d224f34eb359ea6959794a08219bda8ad32129e  data/bitstamp_perps/funding/paxgusd-perp.csv
23ebc3c49be8fc1e72ebf8b2948607e1a055a17c401cc365513156ac1ea6649f  data/bitstamp_perps/funding/qqqusd-perp.csv
393ce1bd2668d9846f8e8c27b64d89f6a04cf100f59ed5710880f06b8c47abf6  data/bitstamp_perps/funding/silverusd-perp.csv
728c0a600f8e64ff1c1f7b1e23683c4b4aaca540dfaac4721b0b310657779061  data/bitstamp_perps/funding/solusd-perp.csv
ea4ef05a79f65422046a928bbc9bb40a01f34bcf1d032625a0af9dc3a19261f4  data/bitstamp_perps/funding/suiusd-perp.csv
d361e7276cc3bb691da47ba5c0d89f33e402dda06dde126e518839d4754ab439  data/bitstamp_perps/funding/taousd-perp.csv
6fbe5df643711a849a0c70bcd54bbca9f6727ea4c6e1bece2b68003ec0b02055  data/bitstamp_perps/funding/wtiusd-perp.csv
213952a3fcc98da43258d2bf51b851120fdc5295be4102d860e4e2a4df02c06c  data/bitstamp_perps/funding/xrpusd-perp.csv
1f589fddd5865c20d8ef7440ed3cee599805802089efa96f6f02b00f65c910b4  data/bitstamp_perps/funding/zecusd-perp.csv
104648159e6ed2f24025277f2fa818b055cbc2b928816d1b37d7b0e01878ed6e  data/bitstamp_gap/hl_funding/ADA.csv
c00929a8182a11beeb088f33c66e615f1ad44d95dab585bcb0260e779c8adc84  data/bitstamp_gap/hl_funding/ASTER.csv
aba4e0fe63f13d0952ef68fdf7671eb711e984bf86d4ca04ccf3e7e2951fd634  data/bitstamp_gap/hl_funding/AVAX.csv
2adfb6e77d6561a9bfc34a2c01f7586fea7cbad5c51c1c0cb03b89ae736e808f  data/bitstamp_gap/hl_funding/BTC.csv
6cdbc3e17a0d416eca2c7fc01629d10b88e41818933c94a8304f79bfcd8ae8ed  data/bitstamp_gap/hl_funding/DOGE.csv
ace0fef949679ac7e0d1479779c331df4f71d4d52b3d0d8172692d555cbda867  data/bitstamp_gap/hl_funding/ENA.csv
6155449515ebca80bf46dd7991c9f512762cd9f7fa3a0444c826133862dc1bdd  data/bitstamp_gap/hl_funding/ETH.csv
549aa28802eb0d788fc11d99d7f8e67d4c7c709d720cb1b6f8050964dc580e4c  data/bitstamp_gap/hl_funding/HYPE.csv
b165a59cc5a80e06aedbb89805e0730c676d10499a2269c01c3d2a58cb5778d8  data/bitstamp_gap/hl_funding/LINK.csv
a9a2ff4e4f483f00c732eae082291f1e2004bd0bcdf76d60db2a2a1ea4374e73  data/bitstamp_gap/hl_funding/SOL.csv
9636a516bd94cf57f8a85e8da7d41e168c945693a1509be091b47e88e083b2cb  data/bitstamp_gap/hl_funding/SUI.csv
5275ab4eeeead008fedb946e9b33b16428b206d67c699e75b30b82af29b480bd  data/bitstamp_gap/hl_funding/TAO.csv
8dbf6db6194de77f88acf50f40600bc4204c24fca764b4b4cd2c71b77a0ce053  data/bitstamp_gap/hl_funding/XRP.csv
```

## Freeze procedure (owner)

1. Run `.venv/bin/python scripts/fetch_hl_funding_bitstamp.py` (real network, about 570 paced requests). Exit code must
   be 0 and `manifest.json` must show no failures.
2. Run `.venv/bin/python scripts/run_bitstamp_gap.py --print-inputs`. Append its `data/bitstamp_gap/hl_funding/...`
   lines (the manifest and one CSV per coin) to the inputs block above. Nothing else in this file changes. Lines printed
   as `# MISSING ...` mean the file is absent and must not be pasted.
3. `lab.prereg.freeze()` the file, register the round, then run `.venv/bin/python scripts/run_bitstamp_gap.py` once.
   The runner stops with an error until every required line is present.

## Window and day axis (exact)

- **Axis:** one point per UTC day at 00:00. Axis day d covers prints with time in the half-open interval (d-1, d]:
  the print stamped exactly at d belongs to d, the print stamped exactly at d-1 belongs to d-1. Print times are first
  rounded to the nearest whole hour (ties up), so a Bitstamp print at 08:00:01 or a Hyperliquid print at 00:00:00.012
  keeps its hour.
- **Primary window (decision):** axis days **2025-12-05 .. 2026-11-30 inclusive** (361 days). The last funding print
  that can enter is the one stamped 2026-11-30 00:00 UTC. Axis days 2026-12-01 and later are never used.
- **Per-coin overlap:** a coin is evaluated from its first to its last axis day inside the window on which both venues
  are observed (the common period); days outside the overlap are not part of the coin's series. Inside the overlap, a
  day that is not observed earns nothing and keeps the position.
- **Sample A (reported only):** BTC, ETH, SOL, XRP over axis days 2025-02-22 .. 2025-12-04 inclusive, the same rules.
  No outcome label is attached to it.
- Trailing history before the first window day (up to 14 axis days) may be used by the signal. No day on or after
  2026-12-01 is ever read.

## Features, formulas and rules (exact)

- **B_d** = sum of the Bitstamp prints in (d-1, d]. **H_d** = sum of the hourly Hyperliquid rates in (d-1, d].
- **Observed day:** exactly 3 Bitstamp prints and exactly 24 Hyperliquid prints, each on distinct (rounded) hours, and
  finite values. Otherwise B_d, H_d and G_d are missing (never zero).
- **G_d = H_d - B_d.** Positive G: shorting Hyperliquid and longing Bitstamp earns it (assuming both venues use
  "longs pay shorts when the rate is positive"; unverified for Bitstamp).
- **Signal:** at axis day d take the observed values of G over days d-14 .. d-1 (14 days, d itself excluded). If at
  least **10** are observed and `|mean| * 365 >= 0.05` (5 percent per year, inclusive), S_d = sign(mean), else S_d = 0.
- **Position and earnings:** the position is S_d (one unit per leg; +1 short Hyperliquid and long Bitstamp, -1 the
  reverse) and earns `S_d * G_d` on day d when G_d is observed, else 0. No price leg.
- **Cost:** a leg-side costs **2 bp (Bitstamp) + 4.5 bp (Hyperliquid)**; an entry or an exit has two leg-sides, so
  6.5 bp per unit of |position change|; a sign flip is 13 bp; a full round trip (entry plus exit) is 13 bp, four
  leg-sides. Charged on the day the position changes. The first position is an entry and every position is liquidated on
  the coin's last overlap day. Levels **1x, 2x, 3x** multiply these numbers. No funding rebate, no maker rebate.
- **Portfolio:** coin weight on day d is `1 / max(10, n_active_d)` with n_active_d the number of coins with S_d != 0.
  Idle slots earn zero. Position of coin i is `w_d * S_i,d`; cost is charged on the sum over coins of |change of
  weighted position| (so a change in n_active above 10 costs turnover).
- **Statistics (per coin, portfolio, each cost level):** annualised net funding = mean daily net over defined days
  times 365 (fraction of one-leg notional per year, not a return on capital); Newey-West t with
  `lab.stats.newey_west_t(series, 10)` on the calendar-day net series; halves (first ceil(n/2) defined days, then the
  rest) annualised; top-10-day share = sum of the ten largest daily nets over the total net (undefined when the total is
  not positive or fewer than 10 days).
- **Diagnostics (per coin, and pooled for the portfolio):** fraction of overlap days with a signal; mean `|G|`
  annualised; mean H, B and G annualised; gap sign persistence = share of days with S_d != 0 and G_d observed on which
  `sign(G_d) == S_d` (a zero G is a miss); Bitstamp zero-print share = share of Bitstamp prints with
  `funding_rate == 0` (negative prints are not zeros) among prints on the coin's overlap days; observed and unobserved
  day counts.

## Primary screen and decision (exact)

On the primary window, portfolio net funding annualised, 2x cost, Newey-West lag 10:

- **DATA_PASS:** 2x net > 0 **and** NW t >= 2 **and** both 2x halves > 0.
- **PARTIAL:** not DATA_PASS and 1x net > 0.
- **NULL:** otherwise. An undefined t or empty series fails the test it enters.

This is a mechanism screen, not a trading verdict: no price leg, no basis risk, no margin and no capacity are measured,
and the funding formula and unit of the Bitstamp prints are unverified. A DATA_PASS authorises a verification of the
Bitstamp specification and a separate lane with price legs and a fill model, nothing more.

## Cost sensitivity

1x = 2 bp Bitstamp + 4.5 bp Hyperliquid per leg-side (13 bp per round trip); 2x = 26 bp; 3x = 39 bp. Every number in
`summary.json` (net, NW t, halves, top-10-day share) is reported at each level for the portfolio and for each coin. The
decision uses 2x; PARTIAL uses 1x. No other cost, no rebate and no sensitivity beyond these is computed.

## Features lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / received / computed | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| H_d | hourly `rate` | Hyperliquid perp `<COIN>`, fraction per hour as published | sum over (d-1, d], 24 prints | published each hour, fetched after the fact | yes for days <= d-1 | current-survivor: 13 coins both venues list now; listing dates differ | missing day = unobserved, never zero |
| B_d | `funding_rate` | Bitstamp (Robinhood) perp `<coin>usd-perp`, unit assumed fraction per 8 h, UNVERIFIED | sum over (d-1, d], 3 prints | published every 8 h, recorded 2026-12-06 | yes for days <= d-1 | current-survivor, same 13 coins; 2024-09 to 2025-10 may be an institutional-only market | missing day = unobserved, never zero |
| G_d | H_d, B_d | difference of the two | same day | computed | yes for days <= d-1 | inherits both | missing if either is |
| S_d | G over d-14..d-1 | sign of trailing mean, 10-day minimum, 5 percent per year | trailing 14 days, d excluded | computed at 00:00 of d | yes | inherits both | fewer than 10 observed days = flat |
| earnings | S_d, G_d | fraction of one-leg notional per day | (d-1, d] | computed after the fact | n/a (result) | n/a | unobserved G earns 0 |

Both inputs are latest-vintage and current-survivor-only; the lane makes no cross-sectional claim, so no survivor
comparison is run. Delisted names are not considered.

## Forecast (outside view, written before the freeze)

**P(DATA_PASS) = 0.20.** (Revised from the drafted 0.15 before the freeze, for the reason in the unit-check bullet
below. No Bitstamp-versus-Hyperliquid statistic of any kind had been computed when this was written.)

- **Unit check, 2026-12-06 (read-only, three live reads, no statistic).** The Bitstamp ticker's mark and index prices
  give a premium, and the `funding_rate` endpoint's current print has the magnitude of a fraction per 8 hours of that
  premium: ENA premium -0.153% with a print of -0.0249%; ETH premium -0.022% with a print of -0.0038%; BTC premium
  -0.026% with a print of exactly 0 (inside a zero band). That is consistent with the assumed unit and with a dead-zone
  or clamp, and it is not a verification of the formula, which stays unread (Imperva challenge). This raises pi from
  0.20 to 0.30 for the unit part only.

- **Family base rate:** `scripts/base_rates.py --family carry --power 0.5` gives 16 passes, 13 fails or nulls (29
  decided, 55 percent, Laplace-implied prior 1.00). That share overstates the prior here: the carry passes are
  same-venue or engine-consistent cells, and venue-pair replications have decayed. This lane is a venue pair on a newly
  listed venue with an unverified unit.
- **Prior that the effect is real (pi):** about 0.30 (0.20 in the draft; see the unit check above). It requires that (a) the Bitstamp prints are on the stated unit
  and are paid as published, (b) the gap stays on one side for most of a year, and (c) the net after a 26 bp round
  trip (2x) is positive.
- **Power at the decided look:** about 0.65 for a real gap of that kind: a daily series of about 361 autocorrelated
  days, t >= 2 at lag 10, and a conjunction with both halves positive.
- **Size under no persistent edge:** about 0.02 (t >= 2 one-sided about 0.025, times the chance both halves are
  positive).
- **P(DATA_PASS) = pi x power + (1 - pi) x size** = 0.30 x 0.65 + 0.70 x 0.02 = 0.209, rounded to **0.20**. PPV =
  0.195 / 0.209 = 0.93. (The draft's 0.20 x 0.65 + 0.80 x 0.02 = 0.146 gave 0.15.)
- **Known upward consideration, disclosed rather than priced in:** if Hyperliquid's rate sits near its interest term
  (about 11 percent per year) and Bitstamp prints are mostly zero, the gap is positive almost by construction and the
  rule would hold one position all year at 13 bp. The forecast stays at 0.20 and not higher because the formula and whether
  prints are paid as published are unverified. A DATA_PASS here would also not mean a Bitstamp-specific payer: it
  could be only the known floor-versus-no-floor contrast (R533 found the floor cannot be told from venue identity),
  and the funding-only figure is a fraction of one-leg notional, not a return on capital. FINDINGS must report the
  portfolio figure against the 4.13% bill hurdle and the zero-print share, since neither is part of the decision.
- Above 10 percent, so no separate argument for a cheap null is needed; the lane is cheap anyway (about 570 requests,
  no capital).

## Pre-mortem: "it failed because..."

1. **The Bitstamp unit is not fraction per 8 h.** A different scale makes G meaningless in either direction. Likely
   enough that the result cannot be read without the specification.
2. **Prints are not paid as published** (a cap, a dead zone or a settlement rule outside the CSV), so the gap does not
   exist in cash. Possible; not testable from these files.
3. **The gap changes sign during stress,** so the trailing rule flips and pays 13 bp per flip. Possible; the 1x/2x/3x
   levels show how fast costs eat it.
4. **A few days carry the result** (a funding spike on one coin). The top-10-day share and the halves show it.
5. **Late-listed coins (HYPE, TAO, ASTER, ENA) have short overlaps,** so the portfolio is dominated by BTC, ETH, SOL
   and XRP for most of the window and the effective sample is four coins.

## Outputs (exact)

`experiments/bitstamp_gap_v1/results/` (written only by the real run, to a temporary directory renamed into place, and
only after the second verification passes; the run refuses when `results/` already exists):

- `summary.json`: ids, `trials: 1`, rule constants, coins used and skipped, per-coin and portfolio blocks at 1x, 2x and
  3x, the decision with its inputs, sample A blocks, the pinned inputs and the notes above.
- `portfolio_daily.csv`: date, n_active, weight, earned, turnover, net at 1x, 2x, 3x.
- `coin_days.csv`: sample, date, coin, B, H, G, trailing mean, S, earned, one row per coin and overlap day.

## Multiplicity

1 trial; 0 variants; no parameter search. The 14-day window, 10-day minimum, 5 percent threshold, 13 coins, 10 slots,
costs and lag 10 are fixed here before any Hyperliquid value is read. Program trials so far: 9,785,838 (raw sum of
`registry/rounds.csv` read by `registry.program_trials`, bookkeeping, not an effective independent-test count). The
registry row, the method row M573 and the forecast row are the owner's to append; this lane does not write them.

## Stop rules

- This authoring session creates exactly four files: this PREREG, `scripts/run_bitstamp_gap.py`,
  `scripts/fetch_hl_funding_bitstamp.py` and `tests/test_run_bitstamp_gap.py`. It creates no `PREREG.sha256`, does not
  freeze, touches no registry, methods, forecast or journal file and no existing file, writes nothing under `data/`
  and computes no real-data statistic.
- The lane ends after one frozen run. No new coin, window, threshold, cost, slot count or exclusion may be added after
  seeing a result; a changed idea is a new lane id.
- A failed second verification, a changed PREREG, a changed pinned file or a data error stops the run with nothing
  written. The fix is a new fetch directory and a new lane, never an edit of a hashed file.
- No real orders, no money movement, no credentials, no deleted data. Any trading lane needs a new registry id, price
  legs, a fill model and a read of the Bitstamp specification.

## Selftest

`.venv/bin/python -B scripts/run_bitstamp_gap.py --selftest` builds synthetic fixtures only under `/tmp` and checks that
`data/bitstamp_perps`, `data/bitstamp_gap` and `experiments/bitstamp_gap_v1/results` are unchanged. Each decision
constant has a boundary fixture (audit L-08): the half-open (d-1, d] interval and hour rounding; exactly 3 and 24
prints (2/4 and 23/25 rejected, duplicate hours rejected); the 14-day window including d-14 and d-1 and excluding d-15
and d; 9 versus 10 observed days; the 5 percent threshold with `>=` at equality and either side; G = H - B orientation;
turnover (entry, exit, flip = 2, final liquidation); 1x/2x/3x cost arithmetic against a hand computation; weights 1/10
at one coin, 1/10 at ten and 1/11 at eleven; Newey-West lag 10 against an independent implementation (lags 9 and 11
differ); halves for odd n and NaN days; top-10 share (10 versus 9 days, zero total); the decision boundaries (t = 2,
net = 0, a zero half); sign persistence with a zero G, mean |G|, zero-print share with a negative print; an unobserved
day. It also runs the L-01 and L-02 pipeline on synthetic repositories: a pinned file edited before the run, edited
between the measurement and the second check (nothing written, no temporary directory left), a PREREG edited after
freezing, a symlinked file, a symlinked parent directory, a coin neither pinned nor skipped, a Hyperliquid manifest that
does not cover the window or records failures, and the absence of `--data` and `--out`. The unit tests in
`tests/test_run_bitstamp_gap.py` repeat the pipeline checks and drive the fetch script against a stubbed HTTP function.
