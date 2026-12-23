# PREREG: x_dynscreen_v1, a gate-0 screen of four adaptive carry rules against R275's static rule

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R630
- **Owner (single writer):** Kiro unit DYNSCREEN, branch `kiro/w5-dynscreen`
- **Date registered (UTC):** 2026-12-23

Method rows: M1200 (C1), M1204 (C2), M1208 (C3), M1239 (C4). Gate-0 screen on seen data; phase 2 (R631, a reserved
batch) runs only if a primary candidate passes here.

## Question
On the ten venue pairs that decided R565 (seen data, to 2026-09-30), does any of four adaptive rules with
literature-default hyperparameters earn more than R275's static 14-day / 5% / 2.5% rule, net of costs at 2x, with a
month-clustered t of at least 2.0, while its own net at 2x beats the 3-month bill?

## What is already known (built on, not re-tested)
- R565 `carry_band_v1`: thresholds from the gap's dynamics PASS against the fixed rule, +0.23 bp/day at 2x (t 2.13) on
  these ten pairs; its FINDINGS say a plain hand-set threshold does as well (CEQ5). Recomputed from its published
  `results/daily.csv.gz` before this freeze (no candidate statistic): +0.226, t 2.13, 67 months; on the six pairs
  without Deribit +0.096, t 0.82.
- DYN1 (`docs/methods/adaptive_policy.md`): relearning beats learning once on price, not on cash after costs.
- EDGESURVIVAL (`docs/reviews/edge_survival_20261222.md`): 279,592 gap episodes, median life 5-7 days, hazard falling
  with age (Weibull k 0.83-0.91); a hazard exit never fires and R275's static rule beats hold-to-close. Money is lost
  at entry (round trips paid on 3-day spikes), not by holding too long.
- R414 (Hedge / follow-the-leader across streams) NULL; R233 (regime gates) NULL; R600 (weekly selection) NULL on its
  sealed quarter. The atlas marks M1208 FORWARD ONLY; this screen is in-sample and decides nothing about money.

## Universe
- Coins: the 203 keys of `experiments/carry_band_v1/symbols.csv` (R565's), mapped to `data/allvenue_funding/<venue>/
  contracts.csv` by `asset == key` (Hyperliquid: rows with an empty `dex` only). Delisted contracts are included as the
  pool holds them; a coin enters a pair when both venues have bars and funding.
- **Decision set G10:** deribit+{binance, gate, hyperliquid, kucoin} and the six pairs among binance, gate,
  hyperliquid, kucoin (R565's T2). **Reported set K4:** kraken+{binance, gate, hyperliquid, kucoin} (Kraken funding
  starts 2025-12-17 in the pool). In the pool only 18 of the 203 coins have Deribit funding before 2026-06-01; the
  Deribit pairs run on what exists.

## Data
- `data/allvenue_funding` (provenance `docs/provenance/allvenue_funding.json`), per venue `bars/<symbol>.parquet`
  (daily bars: t, close, volume) and `funding/<symbol>.parquet` (t, rate). **Every row at or after 2026-10-01 00:00 UTC
  is dropped at read**; days 2021-01-01 to 2026-09-30. The last day lacks its midnight settlement, for every book.
- Daily series as POSTSTRESS built them (`scripts/post_stress.py` `book_universe`): `lab.xfund_v2.daily_prices` with
  24-hour bars, `lab.xfund.daily_funding`, `lab.xfund_v2.Daily.build`; correlation guard 30 days / 0.9 / 20 obs.
- Engine `lab/xfund_v3.py` (stale exit after 3 untraded days, identity recheck after gaps, blowout 20%): the dead-leg
  fix. Cash: `experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv` through `lab.vault_nav.tbill_daily_series`
  (lab.tbill.daily_from_discount, one-day lag).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, units | Window and close rule | Available by decision time? | Vintage | Missing rule |
|---|---|---|---|---|---|---|
| y[d,c]: gap, bp/day | funding rate of both venues | allvenue_funding, fraction per settlement | settlements in (d-1, d] | yes, at day d 00:00 | pool fetch 2026-12; point-in-time rows | NaN unless both venues settled in the day |
| m14, m60, m90: L-day mean gap | cumulative funding | as above | (d-L, d] | yes | as above | engine `Daily.window` (None if history short) |
| fresh, val | daily bars | allvenue_funding | bar ending in (d-1, d] | yes | as above | engine rules |
| BOCPD posterior, ACI alpha_t, Thompson posterior | y | derived | data to day d only | yes | inherits y | no update on a NaN day |
| sigma_c (C1, C3) | y | derived | 1.4826 x MAD of the last 180 observed days, floored at 0.5 bp/day, refit on the 1st of each month | yes | inherits y | none before 30 observed days |
The universe is R565's coin list (current-survivor vintage of R525's keys, which includes delisted contracts the pool
still holds); every feature is a time series of one coin, not a cross-sectional rank across coins with different
coverage. No missing value is filled with zero except as the engine already does for funding sums.

## Rule or search space (closed list)
Common: K = 20 slots per pair, costs c = 7, 14, 21 bp per leg per side (1x/2x/3x, R565's), daily net =
(gross - c x legs) / (2K) (lab.xfund_v3.net). Hurdle fixed at the 2x cost: round trip RT = 4 x 14 = 56 bp of one leg's
notional, h = RT / 14 days = 4.0 bp/day (R600's amortization). Eligibility for any entry is R275's: `u.candidate(c,
vset, d, 14)` is not None (both venues fresh, 14-day windows, correlation guard), both valuation prices > 0. Every book
applies `lab.xfund_v3.exit_reason` (identity, dead, stale, blowout) first each day; its own spread or hold rule is
checked only when both legs are fresh. Entries go widest signal first into free slots. Direction = sign of the signal.

- **Control R275:** `xfund_v3.Book(vset, 14, 0.05, 20)`.
- **Control BAND (R565 as published):** R565's monthly fit (`lab.carry_band.fit`, Gamma 28 bp, 180-day window, 60 days,
  5 coins, `lab.carry_band.filtered`), same entries and spread exit as `scripts/run_carry_band.py` BandBook, on v3.
- **C1, BOCPD exit and re-entry (M1200):** Adams-MacKay Algorithm 1 per coin on y: Gaussian, known sd sigma_c, unknown
  mean ~ N(0, sigma_c^2 / kappa0), kappa0 = 1, constant hazard **H = 1/30**, run lengths above 400 merged into 400;
  a coin has no C1 state (no entry) before its first sigma_c, and keeps its run-length posterior when sigma_c is refit.
  After day d's update: p_new = P(r_d < 7); mu_run = sum_r P(r) mu_r (posterior mean of the current run's mean);
  mu_new = the same over r < 7, renormalized. Entry when |mu_run| >= h. Exit when p_new > 0.5 and the held
  direction's mu_new < h. No other spread exit.
- **C2, adaptive conformal hold (M1204):** entries as R275. Point forecast of the next 7 days' funding of coin c made
  on day d: f = 7 x m14 (bp). Outcome Y = funding the pair receives over (d, d+7] from cumulative funding (hi minus lo);
  score e = |f| - sign(m14) x Y, known on day d+7. Calibration set: scores of every eligible coin of the pair whose
  outcome completed in the last 180 days. Q_d = (1 - alpha_d) empirical quantile ("higher"); alpha_d <= 0 gives
  Q = +inf, alpha_d >= 1 gives Q = -inf. Lower bound of a held pair: L = 7 x s x m14 - Q_d (s the held direction).
  Gibbs-Candes update on each day d: err_d = share of the day-(d-7) forecasts scored today with e > Q_(d-7);
  alpha_(d+1) = alpha_d + gamma (0.10 - err_d), alpha_1 = 0.10, **gamma = 0.005**; no update when nothing is scored.
  Hold while L >= 0, exit when L < 0 (the exit cost is paid now or later either way, so it cancels from the hold
  decision; the round trip enters at entry, which is R275's). Until 100 scores exist, R275's 2.5% exit applies.
- **C3, discounted Thompson sampling, weekly (M1208):** decisions on Mondays (UTC) only; between Mondays only the v3
  forced exits. Per coin, a Gaussian posterior of its mean gap (signed bp/day) with prior N(0, sigma_w^2 / n0), n0 = 1,
  sigma_w = max(sigma_c / sqrt(7), 0.5); each Monday the natural parameters shrink toward the prior (Russo et al. 2017
  sec. 6.3): N <- 0.95 N + 0.05 n0, S <- 0.95 S, then add the week's observation (N += 1, S += r) when at least 4 of
  the 7 days (d-6..d) have a gap, r their mean. **Discount 0.95 a week** = Garivier-Moulines' 1 - (1/4) sqrt(U/T) with
  one break per 25 weeks (U/T = 0.04), not tuned. Sample theta ~ N(S/N, sigma_w^2 / N); score z = |theta| - h; hold the
  top K eligible coins with z >= 1.37 bp/day (5%/yr) in direction sign(theta); held pairs not chosen, or chosen the other
  way, exit that Monday. Five sub-books with seeds 20261223 + i (i = 0..4, plus 1000 x the pair's index) share the
  capital equally: C3's daily net is their mean.
- **C3CTL (reported, R600's trailing mean):** C3 with theta replaced by m14 (no sampling): R600's L14 rule at K20.
- **C4, slow selection (M1239):** `xfund_v3.Book(vset, 60, 0.05, 20)`: R275's rule on a **60-day** mean.
  Stated secondary C4b: the same with 90 days.
- **Stated secondary C2b:** C2 with gamma = 0.05 (the atlas notes the bound at 0.005 is 0.50 after a year).
- Start: each pair's books all start on d0 = max(the BAND book's first fit day, `window_start(u, vset, 90)`).

## Splits and cost
Gate 0 uses every day of every pair from its d0 to 2026-09-30: all seen (R275, R565 and R600 read these days). Cost
7 bp per leg per side at 1x, with 2x and 3x; the decision is at 2x.

## Gates
- Metric per candidate X and cost k: D_k(t) = mean over the pairs of G10 present on day t of (X net - R275 net), bp/day of
  capital; its mean and t with errors clustered by calendar month (`lab.events.clustered_t`).
- **Gate 0 for each of C1-C4:** PASS0 when D_2x > 0 **and** its t >= 2.0 **and** X's own net at 2x (the mean over G10
  pairs) > the mean bill over the same days. Else NULL0. HARM0 is noted when t <= -2.0 (no action).
- Secondaries (C2b, C4b), C3CTL, BAND and K4 are reported and decide nothing; a secondary passing does not open phase 2.
- **Phase 2** (R631) opens only if at least one of C1-C4 is PASS0. It is a reserved batch read under docs/GATES.md
  'Reserved samples', Bonferroni over every candidate in the batch, frozen separately before that read.

## Null
No resampled null at gate 0: the contrast against R275 on the same days is the null (zero difference), read with the
month-clustered t. C3's sampling noise is part of the rule, averaged over its five fixed seeds.

## Multiplicity
Six candidate variants (C1, C2, C2b, C3, C4, C4b) plus three controls (R275, BAND, C3CTL) that are not trials.
Registry trials for R630: 6. Program trials so far: 9,786,585 (`registry.program_trials`, 2026-12-23). Gate 0 is a
screen on spent data; nothing here is admissible as a gate-1 result.

## Power (before the freeze, from R565's published daily nets on G10, no candidate run)
- The contrast of a book that overlaps R275 as R565's band does had a clustered se of 0.106 bp/day over 67 months; R275's
  own 2x net had se 0.279, the band's 0.234. A candidate with little overlap has a contrast se between 0.11 and about
  0.36 (independent books).
- MDE at 80% power for t >= 2.0: (2.0 + 0.84) x se = **0.30 bp/day** (high overlap: C2, C4) to **about 1.0 bp/day**
  (low overlap: C1, C3). The bill averaged 0.95 bp/day over 2021-03..2026-09; R275's own 2x net on R565's engine was
  1.47 on these pairs, so the cash condition mainly bites a candidate that holds little.

## Forecast (outside view, written before the freeze; `registry/forecasts.csv` F422-F425)
- Family: `scripts/base_rates.py --family carry` gives a decided pass share of 0.47 (36 decided), but refinements of
  this book read on the same days mostly failed (S1, R531, R568, R600's sealed quarter), and gate 0 is a harder bar
  than "the book beats cash". Prior that a given rule truly beats R275 by its MDE: low.
- **C1 BOCPD, P(PASS0) = 0.10.** Its 4 bp/day entry avoids part of the 3-day spikes (EDGESURVIVAL's loss channel), but a
  known-sd Gaussian on heavy-tailed gaps flags false changes, and every flagged exit pays a round trip.
- **C2 conformal hold, P(PASS0) = 0.06.** Only the exit changes; the lower 90% bound of a 7-day payment is below zero
  for most small gaps, so it leaves earlier than R275 and pays more round trips, the opposite of what R565 learned.
- **C3 discounted Thompson, P(PASS0) = 0.05.** Funding is full-information (every gap is seen), so sampling adds
  exploration noise without information; weekly decisions miss episodes of 5-7 days; R600 and R414 were NULL.
- **C4 slow 60-day, P(PASS0) = 0.15.** Fewer exits save round trips (R565: "stop paying to leave"; KMPV), but a 60-day
  mean enters late on episodes whose median life is 5-7 days and holds decayed gaps.
- P(at least one PASS0) about 0.32 if independent; less, since they share R275 as the control.

## Evidence lineage and admission (future lanes only)
Canonical method ids: M1200, M1204, M1208, M1239. Parent rounds: R275, R565, R600. Samples already seen: all days used
here. Current `docs/GATES.md` SHA-256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926. Gate 0 meets
none of the gate-1 requirements (no fresh sample, no trimming, no leave-two-coins-out); they belong to R631. No
across-family selection control: the result is exploratory.

## Stop rules
- The runner (`scripts/run_x_dynscreen.py`, written after this freeze, tested on synthetic data only) calls
  `lab.prereg.verify()` first, refuses a second run (`results/.read_started`), and records its own sha256 in
  `results/decision.json`. One run. A crash before any statistic is printed may be fixed and rerun; the fix is listed
  in FINDINGS.
- After the run: no new candidates, hyperparameters, pairs, windows or costs. A NULL0 closes these four rules at these
  defaults on this universe; it does not close tuned variants, which would need a fresh sample.
- Phase 2 reads no reserved sample unless a primary candidate is PASS0.
