# PREREG: x_redeem_v1, the patient buyer of redeemable staking tokens sold under their redemption value

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R942
- **Owner (single writer):** Kiro, redeemable-discount track step 2, unit REDEEMLANE (branch kiro/redeem-lane, worktree /projects/sandbox/wt-redeemlane)
- **Date registered (UTC):** 2026-12-25
- **Owner request (French, 2026-12-24):** build on research already done; find an edge with large gains and small losses that a lambda investor can reproduce (campaign/briefs/REDEEMLANE.md, docs/methods/redemption_discounts.md).
- **Track ids:** round R942 (one row, this folder; further tests are labels inside it); forecasts F1035-F1040 (this commit), resolve rows F1041-F1046 (F1041-F1044 after the gate-0 read, F1045-F1046 after the forward read), F1047-F1049 unused and returned; methods M1350-M1354, M1355-M1359 unused and returned.
- **Registry row:** R942 is appended in this freeze commit as RUNNING / PENDING. The gate-0 read runs once after this freeze; T3 stays open until the forward read in 2027.

## First-principles card (docs/reviews/back_to_basics_20261224.md section 5)
1. **Source:** immediacy (source 2) and risk transfer (source 1). The seller in a hurry pays: a liquidated looper, a farmer leaving at a season's end, a holder exiting after an incident. The buyer carries the wait, the token's redemption risk and its credit risk.
2. **Why large players leave it:** capacity per event is the depth of a few pools; capital is locked one to four weeks; mandates exclude LRT credit risk; bots take only the instantaneous part (rETH's atomic burn is that part).
3. **What kills it, and the first observable:** deeper pools or instant redemption (the depth curve at 1/10/100 ETH); a permanent haircut (incident posts and the protocol rate); a pause (the withdrawal contracts' state); a crowd of patient buyers (the discount's half-life after a shock, here the episode length).
4. **Capacity:** a 2k-50k EUR stake is about 1 to 20 ETH; the depth label measures what 1, 10 and 100 ETH tickets got.
5. **Worst case:** a permanent haircut on the token held. The cap of 2 tickets per token and the failure allowance a bound it; the rsETH no-make-whole stress (18%) shows its size.
- FINDINGS reports whether each answer held.

## Question
Does a patient buyer earn more than cash by buying LSTs and LRTs under their redemption value on a DEX, then redeeming through the protocol queue, net of gas, the wait, pauses and a failure allowance? If so, how much per year on a 2k-50k EUR stake, given the depth actually available?

## What the lab already knows (read for this file; not redone)
- R885-R889 `x_waitprice_v1`: stETH pays about 0.12 bp per day of waiting on executable Curve quotes (1 ETH); the patient-counterparty book is under the Livret A at 2x after tax; its gross is mostly perp funding (lesson L2). LRT residuals rested on coingecko ratios (lesson L1: never use them for bp-level discounts).
- REDEEMDATA (#196) and REDEEMEXT (#197): daily executable quotes on exact 00:00 UTC blocks, protocol rates, the verified redemption-path table and the withdrawal contracts' daily state. Both reviews state that no discount statistic was computed.
- Seen before this freeze (disclosed): WAITPRICE's stETH Curve series and its T2 trades (R886); the dossier's episode facts (stETH 2022, ezETH 2024-04 on coingecko ratios, rsETH 2026-04); the post-cut news of the dossier's section 3 on stETH and weETH (they are labels in T3). No REDEEMDATA or REDEEMEXT quote value was read by this unit before the freeze: only file headers, the redemption-path table, the state flags and the coverage table.

## Data (sha256 pinned; the read refuses on a mismatch)
| file | sha256 |
|---|---|
| data/redeem_20261224/quotes.csv | 467b1579b3d02981cb7bce85303122558a701a997fed14c6d582e78ccd3cc6fc |
| data/redeem_20261224/rates.csv | bb05d9a263a87a3652f15e22ebb0fb263d4bee611f8c3ab4e91516624ef1c13d |
| data/redeem_20261224/rates_all.csv | 11fba20e3de78d40c8d2aaf69f278e10721dc1374232cd93b3da0a381f857748 |
| data/redeem_20261224/blocks.csv | 7239b55905a1462dd4d8ca2384803f8ccdc130e694110da3a47a5e6d4bbe7b42 |
| data/redeem_20261224/selection.json | 5b1550fb32c15a9113567070b8dba22a734eeca7def9daebd18b15685b5ea337 |
| data/redeem_20261224/pool_rank.csv | 29dceb7d41a2193e8aed853bd3f173c13fcfcb0e2af111fa2d01e1832d81b30a |
| data/redeem_ext_20261225/quotes_ext.csv | 7ff1bb0e6ec8edd51ab31ba013b6ed3f7894345257d06edc170fcba073ffcb05 |
| data/redeem_ext_20261225/quotes_retry.csv | 6509ee612e6a6595245d2f79a5ba26629884338ed35df08782a3ee475c077a30 |
| data/redeem_ext_20261225/rates_retry.csv | e386a7ac59a46cd4124d20696cfacf3892ff60f030e6ddc92ff972159064e2b5 |
| data/redeem_ext_20261225/selection_ext.json | f18c0eccffe0c17e916f25c0c1c3a5f4033fd93a9e2e05af9fbde46914535195 |
| data/redeem_ext_20261225/coverage_ext.csv | 60ebbc07bbdd7673709ec4fb5e30a3756b940fbc3ec6b5a360c8f9dc72305bc4 |
| data/redeem_ext_20261225/redemption_paths_verified.csv | d6666d1ce0e01ecc2c642cf2fdac93ce04d9fbc3ab537512a7414416e269679b |
| data/redeem_ext_20261225/state_daily.csv | e72cedefd4cbda9c86b3d190450f330a5458dcb4b419791c5c1e3df8b7eaccd3 |
| data/wait_price_20261223/queue.csv | de2d8e9a95c5d469637ce135bd30195034552d979d71411ef9e5182f5d8e221a |
| data/gas_costs/gas.csv | ba1504efec1158f92a2b69826988a03a2241a2c3f0dd0fa587da734b9a5bac94 |
| data/klines_1h/ETHUSDT.parquet | 3ce4835159f1892257d3862d2ba31dc5230388534a9e4cbcec9a988bdb5eeddd |
| docs/provenance/redeem_20261224.json | 5a04237e76259de67616727b2ecbe1f92a48c30793989c3a9a5fc2346610b653 |
| docs/provenance/redeem_ext_20261225.json | 427d7496024a01443e3a0a76280016761ad489c4f4e1bce9812f9fd0d5d78c8f |
| docs/provenance/allvenue_funding.json | 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb |
| experiments/x_redeem_v1/power.json | 96ee061b2b9e869de2ea0f929ef5eaa4d83b53ed9cbe0e3c624c1898f45aa369 |
| scripts/x_redeem_power.py | 2d3f79b7fa4d17cdfe2587fa2834ff377081d4df58e63b2b6413200926693ac6 |
| lab/waitprice.py | 77370d87d3d8ac449823d9dfbf03dabe6bff01e77add4a23b56d007b4e206c08 |
| scripts/redeem_fetch.py | 35a7782205e010585078f781d351889dac6cc817bf74d3c3f4e80d7e643c9468 |
| scripts/redeem_ext_fetch.py | 15230e522412cae64d6f5b307167d74bf411a0c17a986e2872003e11fb183a8e |
| lab/redeem.py | 495787dbebfd142a7cc20933f7e7b0ac94089613909637351c112a90ef94442c |
| lab/redeem_ext.py | a6a0f1f84aef5a3f38e7923823185f31f78497ef743638039860f85bddb76773 |
- The lane code (`lab/redeemlane.py`, `scripts/run_x_redeem.py`, `scripts/x_redeem_fwd.py`, `tests/test_redeemlane.py`) is written after this freeze and before the read; the read records its sha256s in `results/gate0.json`. It implements this file and nothing else.
- **Bounds at read time.** Quotes, rates and state: the dates of `blocks.csv` (2022-05-01..2026-09-30, every block <= 26,086,587). Gas rows with date < 2026-10-01, filtered while reading. Queue rows < 2026-10-01. Funding: `data/allvenue_funding/panel_funding_hourly.parquet` with pyarrow filters `hour` < 1790812800000 and `settle_ms` < 1790812800000, venue hyperliquid symbol ETH from 2023-05-12 and venue binance symbol ETHUSDT before it, `hour` >= 2022-04-01 (no 2020 row). ETH prices: `data/klines_1h/ETHUSDT.parquet` with the filter 2022-03-01 <= t < 2026-10-01 (no 2020 row). No row at or after 2026-10-01 before 2027-06-30T01:00Z.

## Universe and redeemability
- 12 tokens: stETH, wstETH, rETH, cbETH, ETHx, osETH, weETH, ezETH, rsETH, pufETH, rswETH, mETH.
- **Redeemable on day t** only if (i) `redemption_paths_verified.csv` has a `withdrawals_enabled` row for the token with verification `verified_onchain` or `verified_doc` and a start before day t's 00:00 block, and (ii) the token's withdrawal contracts are not paused at day t's block in `state_daily.csv`: stETH and wstETH `lido_wq_isPaused` and `steth_isStopped`; ETHx `stader_uwm_paused`; weETH `etherfi_lp_paused` and `etherfi_wrnft_paused`; ezETH `renzo_wq_paused`; rsETH `kelp_wm_paused` and `rseth_paused`; rswETH `swell_acm_withdrawalsPaused`; mETH `mantle_unstake_paused`. An empty value (contract not deployed) counts as paused. (iii) rETH: `reth_totalCollateral` at day t's block at least the ticket's redemption value. cbETH, osETH and pufETH have no verified path: never redeemable. This removes entries, never adds them.

## Executable discount
- For a ticket of s ETH on day t: q_t(s) = the most tokens received for s ETH (ETH or WETH in) among the pools quoted that day, from `quotes.csv`, `quotes_ext.csv` and `quotes_retry.csv` (a retry row replaces the row it retries), with `ok` = 1. The quoted set of a token-day is REDEEMDATA's top 3 of the token-period by its frozen rule (`selection.json`, token balance, >= 100 ETH-eq) together with REDEEMEXT's selection of the period (`selection_ext.json`: top 3 per venue for Uniswap v4 and Balancer V3, every Fluid pool from its deployment day). The two folders' rankings have no common measure, so their frozen selections are joined; no other pool is used.
- d_t(s) = 1e4 x (q_t(s) x R_t / s - 1) bp, with R_t the protocol rate (ETH per token) at the same block (`rates.csv`, `rates_retry.csv`, else `rates_all.csv`, field `redeem_value_eth`); stETH's R_t = 1 (1 stETH redeems 1 ETH through Lido).
- A pool whose quote reverts that day is unavailable that day (for example Fluid's rsETH/ETH DEX from 2026-04-19 to 05-25). A day with no successful quote at size s is a day without entry.
- Primary size s = 10 ETH; 1 and 100 ETH are labels. Sell side (label): the ETH received for the 10 ETH-equivalent token amount, sd_t = 1e4 x (1 - ETH out / (tokens in x R_t)).
- **Coverage rule (decisive tests):** a token-day counts only if its token-period in `coverage_ext.csv` has a lower-bound share >= 0.80 (`share_low`, else `old_share` where no bound is given; `undetermined` and `no measured liquidity` rows fail). Other token-days are labels.

## The wait known at the decision, W_t (days)
- L_t = `lab.waitprice.predicted_wait_days(exit_wait, lag 1, floor 2)` = max(exit_wait, 2) + 1, with exit_wait from `queue.csv` (validatorqueue, the WAITPRICE convention) on day t - 1. No row for t - 1: no W, no entry for the tokens that use L.
- E_t = EigenLayer escrow: 7 days before 2025-04-17T22:30:11Z, 14 days from then (`redemption_paths_verified.csv`).
- stETH, wstETH: L_t. mETH: L_t + `mantle_urm_blocksToFinalize` x 12 s. ETHx: 10 days (the top of Stader's stated 3-10 days; the row is unverified, so the top is taken). rETH: 0 (burn). ezETH: `renzo_wq_coolDownPeriod_s` + E_t. rsETH: `kelp_wm_withdrawalDelayBlocks` x 12 s + E_t. weETH and rswETH (no stated wait in a verified source): L_t + E_t.

## Entry (frozen; no parameter is tuned on the discounts)
- Enter on day t when the token is redeemable and d_t(s) >= k_t = h x (W_t + b) + c x g_t + a_t, where:
  - h = 1.13 bp per capital-day (the lab's cash bar);
  - b = 5 days of buffer;
  - g_t = 1e4 x 10 x m_{t-1} / s bp: gas for the swap, the request and the claim in the WAITPRICE convention (10 median Ethereum L1 transactions; m = `gas.csv` ethereum `median_eth` of the day before);
  - a_t = lambda x LGD x (W_t + b) with lambda = 5.33%/yr (VENUEHAZ2, the Jeffreys mean of the "Perp DEXs + bridges" DeFi class, 1 failure in 28.14 venue-years, docs/reviews/venue_hazard_c3_20261223.md:70 and :112) and LGD = 20% (assumed; about the rsETH unbacked share) = 0.292 bp per day;
  - c = the cost multiplier, 1, 2 or 3; the decisive level is c = 2.
- Feasibility: t + max(1, ceil(W_t)) + b <= the window's last day.
- Ticket size: at most one new ticket per token per day.

## Exit
- Request the redemption on the entry day. The claim day is C = t + max(1, ceil(W_t)); every daily block in (t, C] at which the token's withdrawal path is paused (the same series as above) moves C one day later, repeated until the path is open on the days counted. D = C - t days locked.
- Payout P = q x min(R_t, R_C) x (1 - H) ETH: the amount is fixed at the request with no staking accrual during the wait (conservative where a protocol accrues); a fall of the protocol rate during the wait is passed on; H is a permanent haircut realised in (t, C] by `redemption_paths_verified.csv` (`permanent_haircut` column); none is listed, so H = 0 in the main book.
- A trade open at the window's end is valued at R of the last day with D counted to its claim day.
- **Label SELLBACK:** sell on the DEX instead at the first day u in (t, C) whose sell-side discount at 10 ETH-eq is <= c x (g_u / 3 + 1) bp (one swap plus 1 bp), when that comes before C. It is a hindsight-free rule, but a Lido-style request cannot be cancelled, so it is a label.

## Money (per trade, bp of the ticket)
- B1 (ETH-denominated, unhedged): X = 1e4 x (P / s - 1) - c x (g_t + 1) - h x D. The 1 bp is the WAITPRICE DEX slippage beyond the block's quote. X is the excess over cash per trade.
- B2 (hedged, label): an ETH perp short of s for the D days, 4.5 bp a side; margin 0.5 s idle at no yield: X2 = X + F - c x 2 x 4.5 - 0.5 x h x D, with F the funding received by the short over [t 00:00, C 00:00) (Hyperliquid ETH from 2023-05-12, Binance USD-M ETHUSDT before). F and X are reported apart (lesson L2).
- Benchmarks: holding wstETH for D days (R growth of wstETH, label for B1); cash at h.

## Book
- Tickets of s ETH, at most 4 open at once, at most 2 per token; idle capital earns h. Each day: matured claims return first; then candidates sorted by d - k descending open until a cap binds.
- Added value per year as % of a 10-ticket stake (10 s): V = sum of X x s / 1e4 over the window's trades / (10 s) / years x 100. After tax: V x 0.686 when V > 0 (31.4% flat tax), else V. Reported against the Livret A (1.70%/yr tax-free): the book's total after tax = (cash 4.12%/yr + V) x 0.686.

## Episodes
- A qualifying day is a calendar day with at least one token-day passing the entry conditions (before the caps) in the set tested. An episode is a run of qualifying days; a new one starts after at least 14 days without one. A trade belongs to the episode of its entry day.

## T1, decisive, gate 0 (2022-05-01..2026-09-30; seen in part: stETH by R885)
- B1 at c = 2, s = 10 ETH, decisive coverage set. Mean X per book trade, with the 95% CI of an episode-cluster bootstrap (10,000 draws, seed 20261225, episodes drawn with replacement, mean = sum X / trades; 2.5% and 97.5% percentiles). V after tax.
- **PASS** iff the mean X > 0, the bootstrap 2.5% bound > 0, V after tax >= 0.5%/yr and episodes >= 5. Fewer than 5 episodes: **INCONCLUSIVE**, whatever the mean. 97.5% bound < 0 with >= 5 episodes: **FAIL**. Otherwise **NULL**. Reported: the number of episodes in the decisive set and in the all-coverage set.

## T2, labels (decide nothing)
- c = 1 and 3; s = 1 and 100 ETH; all-coverage token-days (the coverage audit's effect); per token; per episode.
- K37: pooled OLS of the daily 10 ETH discount on log(1 + the ETH-eq depth of the token-period's ranked quoted pools, `pool_rank.csv` and `pool_rank_ext.csv` eth_eq) and on W, token-days with a quote, Driscoll-Kraay errors (scores summed by calendar day, Bartlett 30 lags).
- Depth curve: mean and median d at 1/10/100 ETH on qualifying days (capacity).
- Nagel conditioning: mean X by tercile of ETH's trailing 30-day realised volatility (daily closes of days < t), terciles over the window's days.
- ezETH 2024-04 hold-until-close (no withdrawals then): buy 10 ETH when d >= h x (14 + b) + c x g + a(14), at most 2 tickets, sell on the first day the sell-side discount <= c x (g / 3 + 1); if none before 2024-06-12, redeem from then (cooldown + escrow).
- B2 with its funding apart; W + 5 realised (D + 5) as a slower-queue sensitivity; SELLBACK.
- rsETH no-make-whole stress: every rsETH ticket open at 2026-04-18T17:35:35Z loses 18% of P (the unbacked share, 116,500 rsETH).
- The wstETH holding benchmark for B1.

## T3, decisive, forward (2026-10-01..2027-06-29; read once on or after 2027-06-30T01:00Z)
- The same rule, sizes, costs and book on the forward window's daily 00:00 UTC blocks (2026-10-01..2027-06-29). Pool lists refreshed only by the frozen quarterly ranking rules (REDEEMDATA's and REDEEMEXT's) at 2026-10-01, 2027-01-01 and 2027-04-01. Coverage recomputed at the same dates by the forward fetch with REDEEMEXT's lower-bound rule; a token-quarter whose coverage cannot be computed is a label.
- **Decisive tokens:** rETH, ETHx, ezETH, rsETH, rswETH, mETH. stETH and weETH are labels: the orchestrator saw post-cut news on them (dossier section 3: stETH's discount about 0.4% in early December 2026, Lido's exit queue about 1.38M ETH on 2026-12-22, the radar's dry run stETH d/W 0.31-0.33 and weETH 1.25). wstETH is a label too, by this unit's choice: it redeems through the same Lido queue and wraps stETH at an on-chain rate, so the same news informs it.
- B1 at c = 2, s = 10. PASS / INCONCLUSIVE / FAIL / NULL as in T1 (V annualised over the window). No qualifying episode: **NO_EVENT**, not a failure. A fetch with fewer than 75% of its logged requests answered: **DATA_GAP**, never PASS. B2 is not read forward (no funding row after the cut is read by this lane).
- **Read (one shot):** `.venv/bin/python scripts/x_redeem_fwd.py fetch` (archive `eth_call` on https://cloudflare-eth.com, second source https://eth.drpc.org on 2% of token-days; blocks of the forward window only; validatorqueue `historical_data.json` and growthepie `txcosts.json` rows of the window, the same sources as WAITPRICE and `data/gas_costs`; it refuses before 2027-06-30T01:00Z), then `.venv/bin/python scripts/x_redeem_fwd.py read`, or both through `scripts/kiro_forward_reads.py run --lane R942`. The read refuses before 2027-06-30T01:00Z and refuses a second run (marker `results/.fwd_read_started`, created atomically after its preflight).
- **Reserved series** (rows in `research/discovery/radar/denylist.csv` in this freeze commit): rETH, ETHx, rswETH and mETH executable DEX prices, 2026-10-01..2027-06-30, venues curve and balancer (the radar's names, so `radar.guard()` refuses them) and ethereum_dex (Uniswap v3/v4 and Fluid; documentary, no guard kind).
- **ezETH and rsETH are not reserved:** the radar's machinery step (M1218) reads their live executable d/W every Monday as an operational alarm. Their weekly live d/W is computed after this freeze; seeing it cannot change this frozen rule.

## Power (dispersion only; `power.json`, from WAITPRICE's seen stETH trades and gas levels, no new quote)
- Seen stETH trades (R886, 1 ETH, 210 trades, 11 episodes by the 14-day rule): sd of the per-trade excess 21.4 bp; cluster se 6.2 bp.
- MDE80 of the mean excess per trade: 33 bp at 3 episodes, 26 at 5, 18 at 10, 13 at 20. Gas at 10 ETH (10 transactions): median 4.6 bp, p90 16.5 bp. Failure allowance 0.292 bp per day.
- With few episodes the test sees only large edges; a NULL or INCONCLUSIVE is weak evidence and is reported so. T3's 9 months will rarely reach 5 episodes: it is expected to read INCONCLUSIVE or NO_EVENT unless stress comes.

## Multiplicity and trials
- Decisive: T1 (one hypothesis) and T3 (one hypothesis), each with its own rule.
- **Trials for the R942 row:** gate 0: B1 and B2 x 3 costs x 3 sizes x 2 coverage sets (36), W + 5, SELLBACK, ezETH hold, rsETH stress (4), K37 (2 coefficients), Nagel (3 terciles) = 45; T3: B1 x 3 costs on the decisive set and on the label set (6). Total 51.
- Program trials before this lane: 9,789,673 (`registry.program_trials('registry/rounds.csv')`, 2026-12-25).

## Forecasts (outside view, written before the freeze; `registry/forecasts.csv` in this commit)
- Family `carry` pass share 0.45 (`scripts/base_rates.py --family carry`, 40 decided, mostly funding carries); WAITPRICE found the deep-LST discount at about the cost of waiting.
- F1035 R942-T1: T1 PASS. p = 0.12.
- F1036 R942-T1-EP5: the decisive set keeps at least 5 episodes. p = 0.55.
- F1037 R942-T1-SIGN: the T1 mean excess per trade (B1, c = 2, s = 10) is positive (sign only). p = 0.50.
- F1038 R942-COVERAGE-HALF: the decisive set keeps fewer than half of the all-coverage set's episodes. p = 0.45.
- F1039 R942-T3: T3 PASS. p = 0.03.
- F1040 R942-T3-QUIET: T3 reads NO_EVENT or INCONCLUSIVE. p = 0.65.

## Evidence lineage and admission
- Methods: M1350 (the patient buy-and-redeem book B1 with the first-principles threshold k), M1351 (B2 hedged, funding apart), M1352 (the depth curve at 1/10/100 ETH as capacity), M1353 (the forward read T3 on archive eth_call), M1354 (K37 cross-section of the discount on depth and wait). Parents: R885-R889 (WAITPRICE), REDEEMDATA (#196), REDEEMEXT (#197), M1218 (radar), M1220 (LRT exit discount with the EigenLayer delay).
- `docs/GATES.md`: a frozen forward window with a dated one-shot read, costs at 1x/2x/3x, a power step, a dependent-null estimator (episode-cluster bootstrap). Not a money gate; no order, key or money.

## Stop rules
- One gate-0 read (`scripts/run_x_redeem.py gate0`, marker `results/.read_started`) and one forward read. No new token, size, cost, threshold, wait, window or test after this freeze; anything else is post hoc and labelled. A NULL is recorded with the same care as a PASS.
