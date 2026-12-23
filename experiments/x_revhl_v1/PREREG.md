# PREREG: x_revhl_v1, do Hyperliquid top traders keep winning, and can a retail trader copy them? (REVERSE-2)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R931
- **Owner (single writer):** Kiro, REVERSE-2 track (branch kiro/rev2-hl, worktree /projects/sandbox/wt-reverse2)
- **Date registered (UTC):** 2026-12-23
- **Owner request (2026-12-23, French, paraphrased in campaign/briefs/REVERSE.md):** look at top traders' public
  trades and positions, work out which strategy they run and what they predicted, whether a person without their
  costs, latency or capital could reproduce it, and what the traders who grew from a small account did. REVERSE-2
  cross-checks on Hyperliquid what R930 (`experiments/x_revtop_v1`) found on GMX v2.
- **Track ids:** round R931; forecasts F966-F972 (their resolve rows at the read take F973-F979); methods
  M1334-M1338.
- **Registry row:** on the track orchestrator's instruction, R931 is appended in the freeze commit as
  REGISTERED / PENDING with the planned trial count of the Multiplicity section. `registry/rounds.csv` is append-only
  and holds one row per lane, so the read records its verdict in FINDINGS, in the resolve rows F973-F979 and in the
  M1334-M1338 rows of `registry/methods.csv`, not in a second rounds row.

## Question
T1 (decisive): do the 100 Hyperliquid accounts with the best formation-window risk-adjusted pnl
(2025-02-27..2025-11-12, Wayback captures of the public leaderboard) earn a positive risk-adjusted pnl in the
evaluation window (2025-11-12..2026-09-14) and more than accounts matched to them on activity and size? Labels: the
same question for the groups the leaderboard itself shows (largest USD pnl), how often an account with at most
1,000 USD becomes a top or large one (T4, with a survivorship control), and, optionally, what low-frequency top
traders do and whether a 1-hour-delayed copy pays a retail trader at tier-0 fees after French tax against Livret A
(T2, T3).

## What the lab already knows (read for this file; not redone)
- **R930 `x_revtop_v1`** (GMX v2, DONE / NULL, 1,285 trials; `experiments/x_revtop_v1/FINDINGS.md`): the top 100 by
  formation weekly mtm t did not keep earning (mean evaluation Sharpe TOP -0.081, z -0.96) but lost less than
  matched lookalikes (DIFF +0.258, z 3.75); the top 100 by USD pnl picked later losers (L9 TOP -0.324, z -3.11); no
  clone or 1-hour mirror beat the after-tax Livret A reliably; 9 of 126,675 small starters reached the top 1%; the
  20-nearest lookalike lift was unpowered (REV-REVIEW finding 1).
- **M065** (`registry/methods.csv`, BLOCKED): Hyperliquid top-trader persistence and mirror. The info API has no
  leaderboard request, `stats-data.hyperliquid.xyz/Mainnet/leaderboard` shows today's ranking only, and
  `userFillsByTime` keeps the 10,000 most recent fills. This lane tests M065's question on the 26 pre-cut Wayback
  captures (REV-MAP section 4.1). M065's row is left for the read to update.
- **R450 `hlvaultsel_v1`** (NULL): Hyperliquid user vaults picked by their past record lost (-23.21%/yr at 1x). A
  smooth record can be a sold tail, so quitters and blow-ups stay in every group here.
- **R560 `hl_winners_v1`, R561 `okx_leads_v1`** (other session, REGISTERED / PENDING): post-cut rows; not opened.
- **R205, R211, M127, M129** (NULL): aggregate top-trader positioning ratios. This lane is per account.
- **M164, M166** (priors): under 1% of day traders are predictably profitable; copy trading raises risk taking.
- **Design choices taken from R930, disclosed** (REV2-DATA caveat 5). The T1 design mirrors R930 (top 100, 5
  Mahalanobis-matched controls with the top 250 excluded, intersection-union at z 2.0, labels L1-L10 and the USD
  leaderboard view) so that the two venues are comparable; this follows R930's design, not its numbers. Two changes
  follow R930's review: T4 replaces the 20-nearest lookalike lift, unpowered at base rates near 1e-4, by
  activity strata with a stated power, and every label quoted as significant gets a Holm adjustment computed by
  the committed read code. R930's outcomes informed the forecasts below and nothing else. The HL formation window
  overlaps R930's evaluation window on 2025-10-01..11-12 (with the 2025-10-10 crash); the windows were fixed by
  calendar rules in REV2-DATA, not from either venue's outcome.

## Data (sha256 pinned; the read refuses on a mismatch)
| input | sha256 |
|---|---|
| docs/provenance/rev_hl_20261223.json (every file of data/rev_hl_20261223, combined 314c930d...) | fa6a5726b5bfd0b089490ba7ae3516fb310421ea9f3344cac08545aca9048712 |
| lab/revhl.py (capture parsing, window rules) | c7598bf4b2cc9d15965405672437f5da3840157c6d9aa6b46c97cbd801f9fd74 |
| scripts/rev_hl_fetch.py (fetch and build, windows) | 9009cbe88bbd13dfa253fe7cb18f29759ecaf3af73eac9594719e92ee60d6e7d |
| lab/revhltop.py (this lane's T1, label and T4 functions) | fb97cf94004c2ffd9faf06903cd565a65607abeb6828d09a4efaede13949bd49 |
| scripts/x_revhl_power.py (formation-only power) | 777eb336a0176b16d0f2e77dd4cbb878fdadcb70a61e2fd7ec32242c24fcb878 |
| tests/test_revhltop.py (20 known-answer tests) | 5e4e46074c8ef90d8cbd340754981216b9c1fb1664af0af6c8e1f51ef9befea7 |
| experiments/x_revhl_v1/power.json | 985bcefe54eb8660df3dd2bfe75c940351f9b969ddcb718ca738cd45eaeff8a5 |
| data/rev_hl_20261223/windows.json | 352c780ad9bc95c65046cc0f6364b5612222e4c1dec90883da5d063353c35188 |
| data/rev_hl_20261223/captures.csv | 45715ec29a8b9cb75bd35cc98290df56f6fe9aa70ed931f8ed03a370c9034730 |
| lab/revtop.py (R930, frozen; bh_count and bsw_shares are reused) | f4f0db527e9bfcb9618bbb66ece6b86e621ea37e70f9a81ee6f62f2f3a1225d8 |
| lab/revtop_clone.py (R930, frozen; T2/T3 rule code reused where it applies unchanged) | 891e17162a3147ab6457e8c1d3a04be67d3ec43557c565f457eade6dcef7db0f |
| docs/provenance/klines_1h.json (pool, BTCUSDT 1h, L8) | 55e45182aade91c169b5a58b94ea9c831a64bc7753828fd276b7c94ed26e8de6 |
| docs/provenance/allvenue_funding.json (pool, Hyperliquid hourly funding, T3) | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |

- **Venue and source.** Hyperliquid's public leaderboard JSON as archived by the Wayback Machine (26 captures,
  2025-01-26..2026-09-14, REV2-DATA): per address the account value and the cumulative perp pnl and volume. REV2-DATA
  checked the pnl basis against the info API ledger (10/10 accounts without flows; 19/30 with flows match within
  max(10 USD, 1%)) and against the venue's own month window (Spearman 0.86 on 17,738 accounts): the cumulative pnl
  excludes deposits, withdrawals and transfers. The account value also counts spot tokens, vault equity and
  staking, so it is an approximate capital.
- **Fetched at the read (T2/T3 only, bounded):** `userFillsByTime` for the T1 top 100 (startTime = the formation
  start capture's origin Date, endTime <= 1790812799999, paged by time) and `candleSnapshot` 1h for the coins they
  trade (endTime <= 1790812799999), into a new folder `data/rev_hlfills_<YYYYMMDD>/` with a manifest (URL, body,
  UTC time, status, sha256 per response) and `docs/provenance/rev_hlfills_<YYYYMMDD>.json`, at most 2 requests a
  second.

## Windows and the data cut (fixed by REV2-DATA before any evaluation statistic)
- **Formation:** nodes 20250227084305, 20250519213338, 20250704142206, 20250708212755, 20250720235054,
  20250804025139, 20250830110830, 20251110111744, 20251112215736 (8 sub-periods of 81.5, 45.7, 4.3, 12.1, 14.1,
  26.3, 72.0 and 2.4 days; 258.6 days).
- **Evaluation:** nodes 20251112215736 (the boundary), 20260126175041, 20260130210457, 20260201175917,
  20260206183705, 20260220230857, 20260311115629, 20260325160123, 20260403153852, 20260627082610, 20260703095529,
  20260914031920 (11 sub-periods of 74.8, 4.1, 1.9, 5.0, 14.2, 18.5, 14.2, 9.0, 84.7, 6.1 and 72.7 days; 305.2 days).
- **Pre snapshot (T4 start):** 20250126034319 (its allTime includes spot; `pnl_cum` uses perpAllTime there).
- **Reads are bounded at read time:** `evaluation/evaluation_long.parquet` with the pyarrow filter `ts in` the 12
  evaluation nodes, asserting a largest ts of 20260914031920 (< 20261001000000); BTCUSDT 1h with
  `t < 1790812800000`; Hyperliquid funding with `venue == hyperliquid`, `hour < 1790812800000` and
  `settle_ms < 1790812800000`; info API requests with endTime <= 1790812799999. Never load-then-drop.
- **Not read:** any capture at or after 2026-10-01, the live leaderboard, any current-only page.
- No step has read the evaluation files (REV2-DATA wrote them; this step read their parquet schemas, column names
  only).

## Universe and eligibility (T1)
- **Formation rows:** the 10,928 addresses present at all 9 formation nodes (`power.json`).
- **Eligible:** cumulative perp volume >= 10M USD at the boundary (9,512), at least 4 of the 8 formation sub-periods
  with volume > 0, and a defined score (formation sigma > 0): **4,899 addresses**. Control pool: eligible addresses
  outside the top 250 by the score, **4,649**.
- **Why the volume rule.** From 2025-02-27 on, every row of the frame has accountValue >= 100k USD or cumulative
  volume >= 10M USD, and no address with volume >= 10M left the frame between any two formation nodes (REV2-DATA).
  Cumulative volume only rises (apart from small decreases for 0 to 311 accounts per formation node pair,
  REV2-DATA), so an eligible address stays visible through evaluation whatever its pnl: the outcome needs no survivor
  filter. Addresses present only through their account value leave the frame when they lose; they are outside the
  universe.
- **Missing evaluation values (rule fixed now):** an eligible address absent from an interior evaluation node gets
  its cumulative pnl, volume and account value there by linear interpolation in calendar time; one absent from the
  last node(s) keeps its last cumulative values (pnl 0 after it left, never dropped). Counted in L7.
  - **Worst-case variant:** an address absent from the end node books minus its account value at its last present
    node in the sub-period after it.
  - **DATA_GAP:** if more than 5 of the top 100, or more than 5% of the distinct control addresses, are absent from
    the end node, a T1 PASS stands only if the worst-case variant also passes (`lab/revhltop.t1_decide`).
- **Membership is point-in-time:** eligibility, ranks and matches use formation nodes only. Vaults, sub-accounts and
  system accounts stay in (no point-in-time flag exists); 77 eligible addresses have account value <= 0 at the
  boundary.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Units | Window and close rule | Available by decision time? | Missing-value rule |
|---|---|---|---|---|---|
| sub-period pnl p_k = P(node k) - P(node k-1) | `pnl_cum` (perp allTime) | USD | node to node; a capture holds values as of its origin Date or earlier | formation: yes (boundary 2025-11-12 21:57Z) | formation: present at all nodes required; evaluation: rule above |
| score sr = mu / sigma x sqrt(365), mu = sum p / sum d, sigma^2 = sum (p_k - mu d_k)^2 / d_k / (K - 1) | p_k, d_k | annualized Sharpe | formation, K = 8 | yes | sigma 0: not eligible |
| volume, active sub-periods, capital scale (median account value over the 9 nodes), turnover | `vlm_cum`, `accountValue` | USD | formation | yes | negative volume steps count as 0 |
| evaluation Sharpe of an address | p_k over the 11 evaluation sub-periods | annualized Sharpe | evaluation | outcome | no variation: 0 |
| sub-period return r_k = clip(p_k / A(node k-1), -1, 1) | p_k, `accountValue` | share | per sub-period | outcome (L2) | A <= 0: r = 0 |
| extra cost c_k = 0.00045 x max(volume_k, 0) | `vlm_cum` | USD | per sub-period | outcome (L3) | none |
| BTC sub-period return | Binance BTCUSDT 1h close of the last bar closed at or before each node time | share | node to node | outcome (L8) | none |

## T1 (decisive): skill persistence against a matched control
- **Score and top group.** Rank eligible addresses by sr (formation annualized Sharpe of node-to-node pnl, uneven
  sub-periods; ties by address). Top group = the first 100.
- **Matched control.** For each top address, its 5 nearest pool addresses by Mahalanobis distance (pool covariance)
  on log(1 + formation volume), log(1 + capital scale) and active sub-periods, with replacement
  (`lab/revhltop.match_controls`). Formation balance (standardized mean differences): volume -0.005, capital scale
  -0.014, active sub-periods -0.007 (`power.json`).
- **Outcome.** Each address's evaluation annualized Sharpe of node-to-node pnl over the 11 sub-periods
  (`lab/revhltop.sharpe`), on the pnl the leaderboard reports for it (REV2-DATA: deposits, withdrawals and
  transfers excluded; that it nets every fee, rebate and funding payment was not checked separately). No
  variation: 0.
- **Statistics** (`lab/revhltop.boot_t1`): TOP = mean evaluation Sharpe of the 100; CTRL = mean over the 100 of
  their 5 controls' mean; DIFF = TOP - CTRL. Standard errors from an iid bootstrap of the 11 evaluation sub-periods
  (2,000 draws, seed 20261223), drawn jointly for every address (common market sub-periods stay together), each
  draw keeping its sub-periods' lengths and re-estimating every Sharpe, then scaled by sqrt(11 / 10).
  z_top = TOP / se_top, z_diff = DIFF / se_diff.
- **Rule (intersection-union; `lab/revhltop.t1_verdict` and `t1_decide`):** PASS if TOP > 0 and z_top >= 2.0 and
  DIFF > 0 and z_diff >= 2.0 (and the DATA_GAP condition above). REVERSAL if z_diff <= -2.0. Otherwise NULL.
- **Size.** A simulation on the evaluation layout (zero drift, 100 accounts, t(4) factor and noise, 150 runs;
  `power.json` `size_simulation`) rejects at z >= 2 in 0.7-1.3% of runs with this bootstrap (nominal 2.3%), and in
  3.3-5.3% with a variant that keeps each account's full-sample sigma. The conservative bootstrap is frozen.
- **Why no correction for the 4,899 ranked addresses:** selection uses formation nodes only and the test uses
  evaluation nodes only (out-of-sample persistence design, as in R930).
- **Labels (reported, never decisive; Holm over every label test quoted as significant, one-sided normal p from
  each z, computed by the committed read code):**
  - L1: top 50 and top 250 (controls from the same pool).
  - L2: money view: equal-weight group series of sub-period return on account value r (top, controls, difference);
    annualized simple return sum(r) / D x 365 and drift t (`series_t`). MDE80 118%/yr (`power.json`): a label only.
  - L3: costs: pnl minus an extra 4.5 bp of volume once (2x) and twice (3x), on TOP/DIFF and on L2.
  - L4: retail size: the top 100 by sr among eligible addresses with capital scale <= 100,000 USD (2,760; 27 of the
    primary top 100), controls from that subset outside its top 250.
  - L5: USD totals of the top group's evaluation pnl and of its controls (mean of 5 per top address, summed).
  - L6: individual skill: one-sided p of each top address's evaluation drift t (Student t, 10 df);
    Benjamini-Hochberg count at q = 0.10 (`lab/revtop.bh_count`); Barras-Scaillet-Wermers shares over all 4,899
    eligible addresses from two-sided p (`lab/revtop.bsw_shares`).
  - L7: attrition and gaps: share of top and control addresses with no evaluation volume, absent from the end node,
    and with interpolated nodes; the worst-case variant's TOP and DIFF.
  - L8: market beta: L2's difference on BTC's sub-period return by GLS with variance proportional to length
    (`beta_uneven`): annualized alpha and beta with their t (9 df).
  - L9: leaderboard views, same statistics as T1, controls from eligible addresses outside each view's top 250:
    L9 = the top 100 eligible by formation window USD pnl (R930's L9; 7 overlap with the top 100); L9b = by the
    boundary capture's allTime pnl (the page's default view on 2025-11-12; 6 overlap); L9c = by the boundary
    capture's month pnl (6 overlap).
  - L10: fragility: TOP and DIFF without the 5 top addresses with the largest evaluation Sharpe.
  - L11: rank persistence: Spearman correlation of sr with the evaluation Sharpe over all 4,899 eligible addresses,
    with the same bootstrap (`boot_rank_corr`).

## T4 (label): from small to top, with a survivorship control
- **Primary cohort:** addresses of the 2025-01-26 snapshot with account value <= 1,000 USD: **13,335**
  (`power.json`). End: the last evaluation node 20260914031920. This frame's own inclusion rule is unknown; most of
  its small accounts have a trading history (median cumulative perp volume 2.46M USD), so "small" means small
  capital on that date, not a new account. Accounts created after 2025-01-26 have no start record and are outside.
- **Outcomes** (`lab/revhltop.t4_outcomes`): gain G = cumulative perp pnl at the end minus at the start (perpAllTime
  at 2025-01-26, allTime at the end). TOP = among the ceil(1%) largest G of the snapshot addresses present at the end
  (ties by address); LARGE = account value >= 100,000 USD at the end. An address absent from the end counts as
  neither: below 100k of value and 10M of volume it cannot be LARGE, and a top-1% gain without 10M of volume and
  with a withdrawal below 100k is the one undetectable case (disclosed).
- **Base rates:** P(TOP | small start), P(LARGE | small start), Wilson 95%; every small start in the denominator.
- **Survivorship control:** (a) the survivor-only rates, among small starts present at the end, what a view of
  visible accounts suggests; (b) P(small start | TOP); (c) start-size bands (<= 1k, 1k-10k, 10k-100k, 100k-1M,
  > 1M USD; `start_band`): P(TOP) and P(LARGE) by band; (d) behaved-alike strata among small starts by perp volume
  in the 30 days before the start (none 8,530; at or below the median of the positive values, 982,168 USD, 2,403;
  above it 2,402; `activity_strata`): P(TOP | small, stratum) and P(LARGE | small, stratum), Wilson 95%;
  (e) descriptive medians of the small-start TOP accounts against all small starts (start value, cumulative
  volume, 30-day volume, cumulative pnl). The 20-nearest lookalike lift of R930 is not computed: at these base rates
  it can only read 0 or a large multiple (R930 REV-REVIEW finding 1).
- **Replication cohort:** addresses of the boundary capture (2025-11-12) with account value <= 1,000 USD: **12,445**
  (all in the frame through volume >= 10M, so all present at the end); the same outcomes over the evaluation
  window (TOP among the boundary addresses present at the end), strata by the boundary capture's month volume.
- **Power** (`power.json`, Wilson 95% in %): with 13,335 small starts, 0 hits bound the rate below 0.029%, 5 hits
  give 0.016-0.088%, 20 hits 0.097-0.232%. Each activity stratum of about 2,400 accounts bounds 0 hits below
  0.16%.

## T2 (optional label): what low-frequency top traders do
- **Traders:** the T1 top 100 whose fills are complete before the cut: the perp fills returned for
  [formation start origin Date, cut) number fewer than 10,000, and their summed notional (px x sz) is within 2% of
  the change in cumulative volume over the formation window and over the evaluation window (between the captures'
  origin Dates; each window with volume > 0). `userFillsByTime` keeps an address's 10,000 most recent fills
  counted to the fetch date, so which traders qualify depends on their trading after the cut: an availability bias
  towards low-frequency traders and traders who slowed down. FINDINGS must state it with the share that qualifies.
- **Exposure, library and typing:** as R930's T2 (`experiments/x_revtop_v1/PREREG.md`), on Hyperliquid 1h candles of
  each trader's coins (at most 5, each >= 5% of its formation fill notional) and Hyperliquid hourly funding:
  exposure E per coin and hour from the position after the last fill at or before the hour end (`startPosition` plus
  the signed size); rules TSMOM_1d/7d/30d, MR_1h, MR_1d, CARRY (Hyperliquid funding), BREAKOUT_20d, CASCADE_FADE and
  LISTING_SHORT (the coin's first 30 days after its first Hyperliquid 1h candle); BASIS is dropped (no spot
  reference for most perps). Patterns TWO_SIDED, HEDGED and BETA with R930's thresholds. Type order TWO_SIDED,
  HEDGED, RULE (A >= 0.30 at C >= 0.30), BETA, UNKNOWN, on formation hours only. Markouts at 1 h, 1 d and 7 d on
  1h closes; the maker share of fills (`crossed` false) per trader and type.
- **If fewer than 10 traders qualify,** T2 is descriptive only.

## T3 (optional label): can a retail trader copy them?
- **Copies:** MIRROR (each qualifying trader's own position sign per coin), and each RULE type held by at least 3
  qualifying traders, run on the trader's coins. Equal capital per (trader, coin) leg at 1x notional.
- **Window:** hours with open time 2025-11-13 00:00Z..2026-09-30 23:00Z (46 weeks); the formation run is reported
  beside it, labelled in sample.
- **Latency:** the signal at the close of hour h is filled at the close of hour h + 1.
- **Costs:** 4.5 bp of traded notional per side (Hyperliquid tier-0 taker, no rebate) at 1x, 9 bp at 2x and 13.5 bp
  at 3x; Hyperliquid hourly funding paid or received (pool `allvenue_funding`, bounded as above).
- **Hurdle:** the after-tax net (x (1 - 0.314) when positive, no loss refund) against Livret A 1.70%/yr tax-free
  (`docs/reviews/eur_base_20261223.md`); also against cash (1.13 bp/day) and the stake bar (1.52 bp/day).
- **Verdict per family:** REPRODUCIBLE if the after-tax 1x net > 1.70%/yr, the 2x-cost net > 0 and the weekly NW t
  (lag 4, 46 weeks) >= 2.0 after Holm across the families run; BELOW_HURDLE if positive but not REPRODUCIBLE; LOSS if
  the 1x net <= 0. Each trader's own net is its annualized sub-period return on account value (as in L2). With
  fewer than 3 qualifying traders a family is not run.
- **If T2/T3 are not run** (fills or candles unavailable, or no time), FINDINGS says so, their trials are not
  counted, and T1 and T4 stand alone.

## Power (formation rows only; `scripts/x_revhl_power.py` -> `power.json`, deterministic)
- **T1, bootstrap standard errors on the 8 formation sub-periods** (1,000 draws): TOP se 1.029 (in-sample top 100)
  and 0.590 (median of 10 random eligible groups of 100 with their matched controls); DIFF se 0.884 (in-sample) and
  0.253 (random).
- **MDE80** at the z >= 2.0 bar, (2.0 + 0.84) x se, in mean annualized Sharpe: TOP 2.92 and DIFF 2.51 at the
  larger se; at the random-group se TOP 1.68 and DIFF 0.72. R930's were 0.41 and 0.73: with 11 evaluation
  sub-periods instead of 52 weeks, and common market moves inside each, T1 detects only strong persistence (a top
  group earning a mean Sharpe of about 1.7 or more, the range of market makers and other steady earners), not the
  modest skill R930 could see. A NULL with TOP below about 1.7 is therefore weak evidence of no skill, and FINDINGS
  must say so. The evaluation layout (11 sub-periods, 305 days) may give somewhat smaller standard errors than these
  formation figures (more and longer sub-periods); this was not computed.
- **L2:** median annualized se 0.42 (the 10 random groups' top and difference series), MDE80 118%/yr; 14.8% of
  eligible sub-period returns reach the +-100% clip. L2 is a label only.
- **T4:** see its section.
- No formation mean, no in-sample return of any selected group and no statistic linking a formation or start-capture
  feature to any later pnl, presence or account value was computed.

## Multiplicity
- **Decisive family:** T1 only, one hypothesis with two parts (intersection-union). No label can make the lane
  pass.
- **Planned trials for the R931 row:** T1 primary 1 + labels L1 (2), L2, L3 (2), L4, L5, L6, L7, L8, L9 (3), L10, L11
  = 16; T4 2 cohorts x 2 outcomes x (overall + 3 activity strata + 5 start bands) = 36; T2 up to 100 traders x
  (9 rules + 3 patterns) = 1,200; T3 up to 11 families (9 rules, BETA, MIRROR) x 3 cost levels = 33. Total at most
  **1,285**; FINDINGS gives the count that ran.
- **Program trials so far:** 9,789,093 (`registry.program_trials`, 2026-12-23, before this row). The raw sum is
  bookkeeping, not an effective independent-test count.

## Forecast (outside view, written before the freeze)
- **Family pass shares** (`scripts/base_rates.py --power 0.5`, 2026-12-23): xsec 3 of 21 decided (14%), vaults 0 of
  5, all families 35 of 186 (19%). The nearest past tests: R930 NULL (TOP -0.08, DIFF +0.26), R450 NULL.
- **Prior that strong persistence is real (pi) = 0.15:** Hyperliquid has an order book, fee tiers and maker
  rebates, so steady market makers can sit in the top 100 and keep earning; against it, R930's GMX top group did not
  earn, R450's past-record picks lost, and only a mean Sharpe of about 1.7 or more is detectable here.
- **Power at that size (assumed, not computed):** about 0.8 for TOP and 0.7 for both parts together;
  P(PASS) = 0.15 x 0.7 + 0.85 x 0.01 = 0.11 (0.01: the simulated size).
- **Forecasts (registry/forecasts.csv, in the freeze commit):**
  - F966 R931-T1: T1 PASS. p = 0.11.
  - F967 R931-T1-TOP: TOP > 0 (sign only). p = 0.55.
  - F968 R931-T1-DIFF: DIFF > 0 (sign only). p = 0.62.
  - F969 R931-L9: the L9 group's TOP < 0 (the largest formation USD winners have a negative mean evaluation
    Sharpe). p = 0.60.
  - F970 R931-T4-BASE: P(TOP | small start) < 0.10% in the primary cohort. p = 0.65.
  - F971 R931-T4-SURV: at most half of the primary small-start cohort is present in the end capture (so any
    survivor-only rate is at least twice the base rate). p = 0.55.
  - F972 R931-T1-L6: at least 5 of the top 100 pass Benjamini-Hochberg at q = 0.10. p = 0.40.

## Evidence lineage and admission
- **Method ids:** M1334 (T1 persistence on uneven capture sub-periods against a matched control), M1335 (L9
  leaderboard USD-pnl views), M1336 (T4 small-to-top base rate with survivorship control), M1337 (T2 cloning of
  complete-fill low-frequency top traders), M1338 (T3 retail mirror at tier-0 fees, 1-hour delay, after-tax Livret A
  hurdle). Parents: M065 (BLOCKED; tested here), M1330-M1333 (R930), M127, M129, M166.
- **Parent rounds:** R930 (NULL), R450 (NULL), R205 and R211 (NULL), R560 and R561 (pending, post-cut, not opened).
- **Samples already seen:** REV2-DATA built and described the pre and formation captures (row counts, inclusion
  rule, presence flows, a 40-address ledger check, the venue's month window) and wrote the evaluation files without
  reading them. This step read the pre snapshot and the formation nodes only, and the evaluation files' column
  names. Fresh sample: the 11 evaluation sub-periods and the end capture, never summarised.
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. This lane is a
  persistence and description test, not a money gate. Met: a power calculation (weak, stated), a dependent null
  (joint sub-period bootstrap, size simulated), a strict clock (windows and the cut fixed before the read). Not
  applicable: leave-two-coins-out (the units are accounts; L10 drops the 5 strongest). Any T2-T4 pattern stays
  exploratory. This file authorizes no reserved read and no order.

## Read procedure
- REV2-READ writes `scripts/run_x_revhl.py` (and, for T2/T3, a new module `lab/revhl_clone.py` with its own
  known-answer tests), tested on formation nodes and synthetic data only. The runner calls `lab.prereg.verify` on
  this file first, checks the sha256 table above and every `data/rev_hl_20261223` file against its provenance,
  refuses if `experiments/x_revhl_v1/results/.read_started` exists, then creates it and runs T1 (with L1-L11) and T4
  once, then T2/T3 if run, writing `results/` (json and csv) and printing the T1 verdict.
- Command: `cd /projects/sandbox/wt-reverse2 && OMP_NUM_THREADS=1 .venv/bin/python scripts/run_x_revhl.py read`.
- The formation part is built exactly as in `scripts/x_revhl_power.py` (the same eligible set, order, pool and
  controls); the evaluation part reads `evaluation_long.parquet` once with the bounded filter and applies
  `fill_nodes` to `pnl_cum`, `vlm_cum` and `account_value` of the eligible addresses (and, for `pnl_cum`, its
  worst-case variant).
- T1 and T4 use `lab/revhltop.py` as frozen. A bug found in it is fixed in a new versioned module with an impact
  note; if the verdict could flip, the rerun is a new lane.
- At the read: resolve rows F973-F979 for F966-F972; update M1334-M1338 (this lane's methods) and M065 with the
  outcome; FINDINGS with costs at 1x, 2x and 3x, the program-trial context and the owner summary in French.

## Stop rules
- One read. No new score, group size, control rule, outcome, window, rule, threshold or cost after the read
  starts; anything else is post hoc and labelled so in FINDINGS.
- If fills or candles cannot be fetched, T2 and T3 report what ran, and T1 and T4 still decide and label.
- A T1 NULL is recorded with the same care as a PASS. No real order, key or money.
