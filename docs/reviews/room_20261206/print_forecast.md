# Axis F: forecasting Bitstamp's 8-hourly funding print from the premium path

- **Scope.** Public, unauthenticated GET requests only. 74 requests to Bitstamp in total (2 hand probes, then one 72-request
  burst), paced at 1 request per second or slower. No credentials, no login, no bot-challenge bypass, no orders. Written
  2026-12-06 (sandbox clock, about 17:30 UTC). Nothing was committed or registered.
- **Status of numbers.** Section 1 and 2 are from public documents. Section 3's synthetic table uses assumed parameters and
  only shows how the estimator behaves. The burst (section 5) was used for shapes only: no statistic is claimed from it.
  The only data statistic in this note is a count of historical print sizes (section 7.2), read to size the power of a
  trade rule. It is a design look, disclosed in the PREREG draft, and carries no result.
- **Files.** `scripts/record_bitstamp_ticks.py`, `tests/test_record_bitstamp_ticks.py`,
  `.github/workflows/claude-bitstamp-recorder.yml`, `experiments/bitstamp_print_v1/PREREG.md` (draft, unfrozen, no sidecar), this
  note. Burst data: `data/bitstamp_ticks/` (gitignored). No existing file was edited.

## Verdict first

1. **The venue norm is a weighted average of a premium index over the settlement window, plus an interest term, inside a
   clamp.** Binance, Bybit and OKX document it; Hyperliquid uses the same shape with an hourly average. Bitstamp's own
   formula is still unread (its page is behind the bot challenge), so every statement about Bitstamp below is a hypothesis
   the recorder is built to test.
2. **A live shape changes the question.** Bitstamp's `/funding_rate/{symbol}/` value did not stay fixed within one
   window: the string changed from sample to sample for ETH and HYPE during the 6-minute burst (BTC stayed `0`). A last
   settled print cannot change mid-window, so the endpoint is probably a running estimate of the next print, as on OKX, where
   the rule is that the settlement uses the rate computed in the previous minute. If so, **the next print is not hidden at
   all: the venue publishes its running value.** What remains for the estimator is (a) the early-window forecast, where
   the running value is a partial average and the remainder is unknown, (b) learning the formula (dead zone, weights,
   clamp) from prints, and (c) checking whether the endpoint equals the print. That check is the first thing the lane
   measures (`Q0` in the PREREG). The burst cannot answer it: no window closed during it.
3. **The dead zone is the interesting structure.** With the industry formula and an interest term of zero, the print is
   exactly zero while the average premium is inside the clamp half-width and equals the premium minus that half-width beyond
   it (a soft threshold). The Binance and Bybit interest term of 0.01% instead makes the print flat at 0.01% in the band,
   which Bitstamp's prints do not show (`bitstamp_verify.md` §1.4 and §6). In the last 90 days a third of the stored 13-coin
   prints are exactly zero (section 7.2), which a dead zone would produce. The half-width is not known; the recorder is built to
   measure it.
4. **The trade is small and cost-bound.** The pair that is long one venue and short the other around the print pays about
   13 bp round trip at the R550 cost scale. Only 0.14% to 0.51% of 13-coin prints in the stored history are 15 bp or larger,
   in clusters. So the lane is an identification lane. Its trade rule is frozen as paper tickets with no pass gate, because a
   gate would need roughly 1 to 3 years of data (section 7.3). Even if it works, it is not a money source of any size.
5. **Cadence.** GitHub starts this repository's crons 40 to 90 minutes late and drops some (`claude-clock.yml` header), so a
   5-minute cron is not possible. The workflow runs one 340-minute job that samples every 5 minutes itself, on a 3-hourly
   cron that keeps one run queued behind the running one. Details and numbers in section 6.
6. **Scheduled Actions only run from the default branch** (`claude/yo-9a1k5w` here). Nothing in the workflow runs, scheduled
   or manual, until the pull request adding it and `scripts/record_bitstamp_ticks.py` is merged there.

## 1. How comparable venues define the 8-hour rate

Content below is paraphrased from the cited pages.

| Venue | Rate formula | Premium index | Averaging | Interest term | Clamp | Source |
|---|---|---|---|---|---|---|
| Binance USD-M | `[P̄ + clamp(I − P̄, ±0.05%)] / (8/N)`, N = settlement interval in hours | not shown in the announcement I read (Binance's own FAQ returned no text) | weighted average over the window; the 480-minute weighting appears only in secondary sources | 0.01% per 8 h (0.03% a day); 0 for BNBUSDT and ETHBTC | ±0.05% on `I − P̄` | [announcement 2025-09-18](https://www.binance.com/en/support/announcement/detail/c00588a7e8504b3eb28d02a2da00530b) |
| Bybit | `clamp[(P̄ + clamp(I − P̄, ±0.05%)) × (8/N), lower, upper]` | `[max(0, impact bid − index) − max(0, index − impact ask)] / index`, minute samples | linear weights 1..480 over the window, so the last minutes weigh most | 0.01% per 8 h; 0 for some pairs (USDC, ETHBTC) | ±0.05%, plus a per-symbol cap from margin rates; hourly settlement when the cap binds | [help centre](https://www.bybit.com/en/help-center/article/Introduction-to-Funding-Rate) |
| OKX | `clamp[(P̄ + clamp(I − P̄, ±0.05%)) / (8/N), cap, floor]` | same impact-price form, impact value = 200 × max leverage | linear weights 1..n, n = 480 for 8 h | 0.01% | ±0.05%, plus cap and floor | [OKX help](https://www.okx.com/en-us/help/perps-funding-fee-mechanism) |
| Hyperliquid | `P̄ + clamp(I − P̄, ±0.05%)` on an 8 h basis, paid hourly at one eighth | impact prices vs oracle | premium sampled every 5 s, averaged over the hour | 0.01% per 8 h (0.00125% an hour) | ±0.05%; funding capped at 0.5% an hour | [docs](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding) |
| Bitnomial (US, regulated) | `avg(P) + clamp(IR − avg(P), ±0.05%)` | premium index carried forward when the market is closed | average over the 8 h period | see page | ±0.05% | [docs](https://bitnomial.com/exchange/docs/market-operations/settlements/digital-asset-perpetual-pricing/) |
| BitMEX | same shape in secondary sources (Phemex's help page copies it); BitMEX's own specification was not opened | | | 0.01% | ±0.05% | [Phemex](https://phemex.com/help-center/how-are-funding-rates-calculated); [Coincub](https://coincub.com/blog/perpetual-futures-funding-rates-78-of-a-quarter-at-0-01/) (reports BTC at exactly 0.01% for 78% of Q3 2025) |

What follows from the shared form `F = P̄ + clamp(I − P̄, −c, +c)`:

- With `I > 0`, `F = I` for every `P̄` with `|I − P̄| < c`. That is the flat 0.01% floor the lab's census assumed.
- With `I = 0`, `F = 0` for `|P̄| < c`, and `F = P̄ − sign(P̄)·c` outside: a soft threshold with half-width `c`. Binance and Bybit
  already run `I = 0` on some pairs, so a floorless venue is the standard formula with a different parameter, not a new design.
- The weights matter. With linear weights the last hour carries 23% of the total weight, the last 15 minutes 6%, the first
  hour 1.6%. That is why a forecast firms up late in the window (section 3).
- OKX states that the rate used at settlement is the one computed in the previous minute. On venues that follow the norm, the
  displayed running rate is the print by construction. Whether Bitstamp's `funding_rate` endpoint is that running rate is
  the `Q0` check.

**What is not known about Bitstamp.** The specification page returned an Imperva challenge to scripts and a headless
browser, and was not bypassed (`bitstamp_verify.md` §1.4 and §6). The only text seen is a search snippet saying funding is
every 8 hours with a special rule outside index publishing hours. Unknown: the premium definition (mark minus index, mid minus
index, or impact prices), the weights, the interest term, the clamp, any cap, and the sampling frequency.

**Reading `bitstamp_verify.md` §6 again.** Its cross-section compared the instantaneous `mark − index` premium with the endpoint
value and found no stable ratio and one sign contradiction (HYPE). If the endpoint is a window-to-date average, that is
expected: an average since 08:00 can be positive while the premium now is negative. This is a consistent reading, not
a finding. The `Q0` check and the recorded series decide it.

## 2. The literature on predicting funding

- He, Manela, Ross and von Wachter, [Fundamentals of Perpetual Futures](https://arxiv.org/abs/2212.06888): no-arbitrage
  prices and bounds for perpetuals, with deviations in crypto larger than in currency markets, co-moving across coins and
  shrinking over time. It prices the contract from the funding rule; it does not forecast the print from the intra-window
  premium path.
- Inan, "Predictability of Funding Rates" (International Review of Financial Analysis), as summarised in a
  [Securities.io article](https://www.securities.io/bitcoin-funding-rates-forecasting-trading-costs/) (the paper itself was not
  opened): double autoregressive models for BTC/USDT on Binance and Bybit, 8-hourly, directional accuracy about 49% to 62% depending on
  the estimator, raw error gains over a no-change forecast not consistent, and a cross-exchange spread strategy that does not
  survive fees. That is the statistical benchmark: past prints forecast the next one weakly.
- Liu, [When is a cross-venue funding-rate spread worth trading?](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7685242)
  (SSRN; only the abstract snippet was readable): a quoted spread is not a forecast or net income, and settled differences must
  cover four-fill execution costs. This is the cost logic of section 7.
- Ackerer, Hugonnier and Jermann, [Perpetual futures pricing](https://arxiv.org/html/2310.11771v2), and
  [Designing funding rates for perpetual futures](https://arxiv.org/abs/2506.08573): pricing and design of the funding rate, not
  forecasting of settled prints.
- I found no paper that forecasts the print from the partial premium TWAP inside the window. That is a short search, not proof of
  absence. R364's use of Binance's displayed rate (`docs/DIRECTION.md`, R363/R364) is the lab's own precedent for using the
  venue's running value as the trigger.

## 3. The estimator

**Window and weights.** Let a window run from `T₀` (previous print) to `T = T₀ + 8 h`. At second `s` into the window the premium is
`π(s)`. The venue's average is `P̄ = ∫₀ᵀ w(s) π(s) ds / ∫₀ᵀ w(s) ds`, with `w(s) = sᵞ`: γ = 0 is a plain TWAP, γ = 1 the linear
weights of Bybit and OKX. Candidate premiums, all computable from the ticker: **A** `(mark − index)/index`, **B**
`((bid + ask)/2 − index)/index`, **C** `(last − index)/index`. Impact-price premiums need a book per sample and are not recorded
at 5-minute spacing (the end-of-run book snapshot gives a coarse check).

**State at time `t`** (n samples held piecewise constant): the accumulated weighted sum `S_t = ∫₀ᵗ w π ds`, and the weight mass
elapsed `W_t = t^{γ+1}/(γ+1)`. The unelapsed share of the weight is `ρ_t = 1 − (t/T)^{γ+1}`. For γ = 1: `ρ` = 0.98 at 1 h elapsed, 0.75 at 4 h,
0.23 at 7 h, 0.06 at 7 h 45 min, 0.02 at 7 h 55 min.

**Remaining-time prior.** Treat the premium as mean-reverting around a coin mean `μ` with per-step decay `φ`:
`E[π(s) | π(t)] = μ + φ^{(s−t)} (π(t) − μ)`. Then

```
P̂(t) = [ S_t + μ·(W_T − W_t) + (π(t) − μ) · Σ_{s>t} w(s) φ^{(s−t)} ] / W_T
sd(t) = σ_ε · sqrt( Σ_m ( Σ_{s ≥ t+m} w(s) φ^{(s−t−m)} )² ) / W_T        (AR(1) forecast-error variance)
print_hat(t) = f( P̂(t) )                                                   (plug-in, the median forecast)
```

`f` is the venue's rate map. Candidates: soft threshold `f(x) = x + clamp(I − x, ±c)` with `I = 0` or `I > 0`, per coin or pooled, and a
monotone nonparametric `f̂` from isotonic regression of realised prints on the window average. For squared loss use
`E[f(P̂ + sd·Z)]`, computed by Gauss-Hermite quadrature; for absolute loss the plug-in is the median and is better. The sign or
zero call has `P(print > 0) = Φ((P̂ − c)/sd)`. The forecast error is `ρ`-driven: the unknown remainder is `ρ_t` of the weight, so
`sd(t)` shrinks roughly like `ρ_t`, which is quadratic in the time left for γ = 1.

**Naive comparators.** B1: the previous window's print. B2: the endpoint's `funding_rate` at time `t`. B3: `f` applied to the
normalised partial mean `S_t / W_t`, which is what a running average would show if the endpoint is one.

**Synthetic mechanics (assumed parameters, not Bitstamp).** Premium AR(1) with 30-minute decay, 3 bp stationary sd, mean 0, linear
weights, true `f` a soft threshold with `c` = 1 bp, 20,000 windows. Mean absolute error of the forecast, in bp (the sd of the
simulated print is 0.53 bp and 60% of windows print exactly 0):

| Time before print | Unelapsed weight ρ | print_hat | B3 (partial mean) | B1 stand-in (zero) | instantaneous `f(π)` |
|---:|---:|---:|---:|---:|---:|
| 7 h | 0.98 | 0.25 | 1.16 | 0.25 | 1.61 |
| 4 h | 0.75 | 0.25 | 0.55 | 0.25 | 1.53 |
| 1 h | 0.23 | 0.13 | 0.18 | 0.25 | 1.42 |
| 15 min | 0.06 | 0.03 | 0.05 | 0.25 | 1.47 |
| 5 min | 0.02 | 0.01 | 0.02 | 0.25 | 1.51 |

Two things generalise whatever the true parameters are. A running average without the remaining-time prior is worse than doing
nothing early in the window, and the prior removes that. With the weights wrong (γ = 0 forecasting a γ = 1 truth), the root-mean-square error at 5
minutes before print is 0.31 bp against 0.01 with the right weights, so the late window identifies the weights. Sampling grid, same synthetic setup, error of
the window mean against 1-minute sampling: 5-minute samples 0.06 to 0.14 bp, 15-minute 0.2 to 0.4 bp, hourly 0.8 to 1.1 bp
(the signal sd is 0.5 to 1.2 bp). A 5-minute grid is enough, an hourly one is not.

## 4. What must be recorded, and how `f` is identified

| Quantity | Why | Where |
|---|---|---|
| `mark`, `index`, `bid`, `ask`, `last` each 5 min, per coin | premium A, B, C; spread for the cost of a ticket | `ticks/<COIN>.csv` |
| `funding_rate`, `funding_ts`, `next_funding_time` each 5 min | the endpoint comparator B2; window boundary `T` | same row |
| `open_interest` | scale of positioning; a possible regressor, not used by the estimator | same row |
| Realised print for each window | the target | `perps/funding/<symbol>.csv` (existing recorder, run at the end of each job) |
| Order book snapshot, 13 coins, once per job | impact-price premium check, walked cost at $1k and $5k | `perps/books/` |
| Hyperliquid hourly funding | the other leg's accrual | fetched at read time (`scripts/fetch_hl_funding_bitstamp.py`); its history is retrievable, so it is not recorded live |

**Identification plan** (the PREREG makes this exact):

- **`Q0`, is the endpoint the print?** Compare the last endpoint value before each print with the print. If equal to the printed precision in
  nearly all windows, the venue publishes its answer and the estimator's only job is early-window forecasting.
- **Premium definition and weights.** Fit the print on the window average for each of A/B/C and γ in {0, 1, 2}; the best fit on the first
  half of the data picks the cell; the second half scores it.
- **Dead zone and clamp by nonparametric regression.** Isotonic regression of the print on `P̄` (pooled and per coin), with LOWESS as a
  check. The dead zone shows as the interval of `P̄` where the fit is flat at zero (width `2c`, or flat at `I` if an interest
  term exists). The clamp shows as a flattening in the tails. 4 weeks give 84 windows a coin and 1,092 coin-windows across 13 coins,
  correlated across coins. The dead-zone region (small premiums) is densely sampled; **the clamp tails are not**, because only
  0.14% to 0.5% of prints are 15 bp or more. The clamp and cap stay unidentified unless a volatile period falls in the window; the
  largest stored print is 0.136.
- **Interest term.** A positive interest term would show as an offset of the flat segment from zero.

## 5. The recorder and the burst

`scripts/record_bitstamp_ticks.py`: standard library plus the existing `record_bitstamp_perps` client (rate-limited GET with retry,
atomic write, exclusive create, manifest helpers).

- **Modes.** `--once` (default, one sample), `--samples N --interval-s S`, `--duration-min M` (floor(M·60/S) samples, 300 s apart by
  default). `--only BTC,ETH` narrows the 13 coins.
- **Per sample.** All 13 tickers first (a tight cross-section), then all 13 `funding_rate` calls: 26 requests, about 26 s at the 1 request
  per second floor. A failed funding call keeps the ticker row with blank funding fields; a failed ticker writes no row.
- **Discipline.** New CSV by exclusive create; existing CSV read strictly, merged by `ts`, stored values win and a differing refetch is a
  reported conflict; replaced through a temp file only when rows were added; a malformed file stops that coin and is never touched;
  unreadable manifest renamed aside; flock against two writers; SIGTERM or Ctrl-C ends the loop and still writes the manifest.
- **Politeness.** At most 1 request per second in total (the flag refuses less than 1.0 s), hard request budget (default planned samples ×
  coins × 2 × 1.25 + 10, so 2,220 for a 68-sample run), 3 attempts with backoff on 429, 5xx and network errors, a 4xx (a bot challenge, for
  example) is an error that is not retried or worked around, and the run stops after 3 consecutive samples in which no coin was recorded.
- **Tests.** `.venv/bin/python -m unittest tests.test_record_bitstamp_ticks`: 42 tests (one skips without PyYAML), all offline. They cover parsing, the column layout, idempotent
  refetch, conflicts, malformed files, exclusive create, partial failures, 403 and 5xx handling, pacing against a fake clock, slot skipping,
  the budget cap, the dead-sample abort, interrupt, the lock, the manifest hashes, the CLI refusals, and the workflow file as text (one test
  parses it with PyYAML when installed, otherwise skips; the YAML was parsed with Ruby Psych at authoring time). Together with the 31 tests of
  `record_bitstamp_perps`, 72 pass and 1 skips. The new test file is not registered in `research/test_manifest.json` (an existing file I did not edit).
- **The burst.** `--only BTC,ETH,HYPE --samples 12 --interval-s 30 --max-requests 90`: 72 requests, 12 samples, 36 rows, no errors, about 5.5 minutes
  (17:15 to 17:20 UTC). Shape facts only: ticker and funding answers parse; the ticker `timestamp` equals the fetch second; the
  `funding_rate` answer carries a timestamp about 2 s later and `next_funding_time` 1796601600 (2026-12-07 00:00 UTC); `ts` is unique and
  increasing; bid is below ask; the `funding_rate` string takes several distinct values across the 12 samples for ETH and HYPE and one
  (`0`) for BTC. No relation between premium and rate was examined and none is claimed.

## 6. Cadence and the Actions trade-off

| Option | Samples per day, per coin | What it does to the estimator | Cost and risk |
|---|---:|---|---|
| A. cron `*/5`, one sample per run | 288 intended; in practice far fewer | the lab measured crons starting 40 to 90 minutes late with drops, so spacing is irregular and the late window, which carries the weight, is the part most often missing | 8,064 runs and commits in 4 weeks; GitHub's own minimum is 5 minutes |
| B. cron hourly, one sample per run | 24 | hourly grid error is about the size of the signal (section 3) | still late and dropped runs |
| **C. chained 340-minute loop jobs (chosen)** | about 275 to 285 | 5-minute grid; error 0.06 to 0.14 bp on the window mean in the synthetic setup | one job at a time, about 4 commits a day; gap after a dropped cron up to about 4.5 h; a bot challenge on the runner's address would stop it |
| D. a host with a persistent disk and cron | up to 1,440 at 1-minute spacing (26 requests per minute is 0.43 per second, inside the limit) | exact Binance-style minute grid | needs the owner to provide a host |

Chosen setup: `cron: '23 */3 * * *'`, one job `record` with `timeout-minutes: 355` that records for 340 minutes (68 samples),
concurrency group `claude-bitstamp-recorder-single-writer` with `cancel-in-progress: false`. When a job is running, the 3-hourly cron adds
one pending run (a newer pending run replaces an older one, which is shown as cancelled and is expected); when the job ends, the pending
run starts at once. Best-case coverage is about 95% of the clock.

- Volume: 68 samples × 26 requests = 1,768 requests per job, about 7,400 a day, 0.09 requests per second on average, about 210,000
  over 4 weeks. Data: about 105 bytes a row, 13 coins × 288 rows a day ≈ 0.4 MB a day, about 11 MB in 4 weeks, plus the book snapshots.
- Runner time is about 1,440 minutes a day, about 40,000 in 4 weeks. That is free on a public repository (this one) and would not fit the
  free allowance of a private one.
- A job that dies loses up to 340 minutes of samples; the hourly checkpoint push I considered would cost one more mechanism and I left it
  out. A user cancel or SIGTERM keeps what was recorded (the commit step runs `if: always()`).
- A 5-minute grid cannot see the last minutes before a print. The estimator does not need them (ρ = 0.02 at 5 minutes), but the ticket
  entry time (section 7.1) is set at 3 to 10 minutes before the print so a sample exists.
- **Smoke test first.** After the merge, dispatch once with `duration_min = 10`. If the runner's address gets a 403 challenge, the lane stops there
  (kill criterion K2); the lab does not route around it. The first run creates the data branch `claude/bitstamp-ticks-data` (the workflow
  uses the orphan-worktree step of `claude-hlvaults-recorder.yml` for that, which the OKX recorder does not have, and the
  hlvaults push-then-rebase order, because a rebase against a branch that does not exist yet fails).
- **Merge needed.** Scheduled workflows run only from the default branch, and the job checks its code out from the default branch too.
  Until `scripts/record_bitstamp_ticks.py` and the workflow are merged there, no sample is taken. GitHub also switches off scheduled workflows in a public
  repository after 60 days without repository activity (its documented rule), which does not matter for a 4-week lane.
- The workflow copies the OKX recorder's permissions (`contents: write` only), concurrency shape, repository guard, runner image, checkout
  action pin (checked equal in a test) and commit step. It differs in: a 3-hourly cron, a 355-minute timeout (the clock workflow's value),
  a manual `duration_min` input passed through an environment variable and checked as digits, the data-branch bootstrap step, and a second
  recorder step for the realised prints.

## 7. The frozen lane (draft R552, not frozen)

Full text: `experiments/bitstamp_print_v1/PREREG.md`. Summary:

### 7.1 Predictor and trade rule

- **Predictor.** The estimator of section 3, with the cell (premium A/B, γ, `f` family and `c`) chosen on days 1 to 14 by absolute error at
  15 minutes before the print, then frozen and scored on days 15 to 28.
- **Gap against Hyperliquid.** For each window the 8-hour gap seen by a pair that is long Bitstamp and short Hyperliquid for the whole window is
  `G = r_HL,8h − print`, with `r_HL,8h` the sum of the eight hourly Hyperliquid rates. At 1 hour before the print, 7 of those 8 hours
  are already known, so the only unknowns are the last Hyperliquid hour and `print`, and `print_hat` closes most of the second. This is the
  timing mismatch: one leg's accrual is nearly known before the other settles. A position already held for the window (the R551 carry)
  gains nothing from the forecast unless it is worth flattening, and flattening costs a round trip.
- **Ticket (paper, funding only).** Decision at the last sample 3 to 10 minutes before the print. Long Bitstamp and short Hyperliquid if
  `print_hat − r̂_HL,h` is negative, the reverse if positive, where `r̂_HL,h` is Hyperliquid's last completed hourly rate. Enter only if
  `|print_hat − r̂_HL,h| − C ≥ 2 bp`. Hold across the print and the Hyperliquid hour boundary, exit after the print. Paper result =
  `d·(r_HL,realised − print) − C`. Price legs are not counted (hedged to first order; the pair's basis drift is not recorded and
  R363 found a settlement-time price hop on Lighter, so this is a limitation, not a claim).
- **Cost `C`.** 4 fills: `2 × (2 bp Bitstamp fee + recorded half-spread + 4.5 bp Hyperliquid)`, the R550 1x scale (13 bp plus twice the half-spread),
  with 2x as a sensitivity. The Robinhood Europe route (2 bp + 0/2 bp) is 2 bp dearer a fill at the taker end.

### 7.2 Design look at print sizes (disclosed; no result)

Counts of stored Bitstamp prints for the 13 coins from `data/bitstamp_perps/funding/` (read only). Share of coin-prints with absolute size at or
above a threshold, with the count of distinct days those prints fall on:

| Window | Coin-prints | ≥ 5 bp | ≥ 10 bp | ≥ 13 bp | ≥ 15 bp | ≥ 20 bp |
|---|---:|---|---|---|---|---|
| last 90 days | 3,536 | 3.5% (125, 34 days) | 0.76% (27, 11 days) | 0.31% (11, 6 days) | 0.14% (5, 2 days) | 0 |
| last 180 days | 6,989 | 7.2% (500, 109 days) | 1.3% (92, 27 days) | 0.56% (39, 16 days) | 0.34% (24, 8 days) | 0.11% (8, 3 days) |
| all history | 17,188 | 4.5% (769, 239 days) | 1.0% (177, 78 days) | 0.62% (106, 55 days) | 0.51% (87, 46 days) | 0.35% (60, 35 days) |

In the last 90 days 32.6% of the 3,536 coin-prints are exactly zero and 35.7% are 1 bp or more. A soft-threshold or dead-zone
hypothesis has to reproduce a zero share near a third. The count does not pin the half-width `c`: that needs the window-average premium,
which is what the recorder collects.
Large prints cluster on a few days. In 4 weeks (1,092 coin-prints) that implies about 1.5 to 5.6 tickets, probably bunched on one or two days,
and a mean paper edge above cost of a few bp each.

### 7.3 Power

- **Estimator gates.** About 14 hold-out days and 546 coin-windows, correlated across coins, so day blocks are the unit (14 blocks). If the
  formula hypothesis is roughly right, the error ratios are large (the synthetic setup gives 0.5 at 1 hour and 0.1 at 15 minutes against a
  no-skill baseline), and 14 day-blocks can separate that from the gate. A ratio near 0.8 cannot be separated from no skill with this
  sample. The gates are set so a weak true effect fails them.
- **Trade gate.** To detect a mean net edge of +5 bp per ticket with a per-ticket sd of 15 bp at 5% one-sided and 80% power needs about 55
  tickets. At 0.14% to 0.51% of coin-prints that is 11,000 to 39,000 coin-prints, 10 to 36 times the 4-week lane, so 1 to 3 years. The
  ticket count is therefore reported, not gated, and recording continues past 4 weeks at no change.
- **Money.** 15-bp tickets at $1k a leg with a few bp of edge earn a few cents each. The axis's value is the formula and the forecast of the
  Bitstamp leg for R551, not income.

### 7.4 Kill criteria

- **K1 data.** Fewer than 60% of the 5-minute slots recorded over the first 14 days, or fewer than 60% of coin-windows usable: stop and change cadence.
- **K2 blocked.** A 403 challenge to the runner in the smoke test or three consecutive dead samples in a run: stop; no bypass; ask the owner for a host.
- **K3 estimator.** At day 28 the hold-out ratio against B1 at 15 minutes is above 0.8: the formula hypothesis is dead for these coins; report NULL.
- **K4 trade.** If the first 30 tickets (whenever they accrue) have a negative mean net paper result, the trade rule is closed.

### 7.5 Forecast (not registered; for the freeze to adopt or change)

| Event | P |
|---|---:|
| The `funding_rate` endpoint is a running estimate of the next print (changes within windows, ends near the print) | 0.85 |
| The last endpoint value before the print equals the print to its printed precision in at least 95% of windows (`Q0`) | 0.50 |
| The runner's address is not challenged in the smoke test | 0.75 |
| Coverage gate G1 passes | 0.65 |
| Estimator beats B1 by the PREREG ratios at 60 and 15 minutes, given G1 | 0.65 |
| Three-class accuracy gate G3 passes, given G1 and G2 | 0.85 |
| At least one ticket (|gap| − cost ≥ 2 bp) in 28 days | 0.5 |
| The trade rule has a positive mean net result at its first 30 tickets, if they arrive | 0.35 |
| A 4-week lane verdict PASS_MECHANISM overall (0.65 × 0.65 × 0.85) | 0.35 |

The first two rows are linked: if the endpoint equals the print, the estimator's early-window value is the whole contribution.

## 8. What I did not do or could not check

- Bitstamp's formula page, the weights, the interest term and the clamp: unread (bot challenge), so none of section 3's candidates is
  confirmed for Bitstamp.
- Binance's own FAQ and BitMEX's own specification: not opened; their rows rest on the Binance announcement and secondary sources.
- Inan's paper and Liu's paper: read only through a summary article and an abstract snippet.
- Whether Hyperliquid's `fundingHistory` timestamp is the start or the end of the hour it covers; R549's fetcher pins a convention, which the
  freeze must re-check.
- The runner's address and the Imperva challenge, the first run of the workflow, and the merge: all need the owner.
- The workflow file was parsed as YAML with Ruby and checked as text by tests; GitHub has not run it.
- The test file is not registered in `research/test_manifest.json`.
- No estimator code beyond the scratch prototype (deleted) exists. The runner `scripts/run_bitstamp_print.py` has to be written and tested
  before a freeze.
