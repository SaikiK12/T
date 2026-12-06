# Axis B: order flow and ICT, stated as falsifiable objects and run against random-walk nulls

Room 2026-12-06. Everything below is **EXPLORATORY**: nothing here is registered, frozen or a lane, no registry or data file was touched, and the numbers come from a scratch pull (deleted afterwards) that cannot be reproduced from the repo. The rules are written out exactly enough in §5 to rerun them.

## 0. Answer

**No ICT or order-flow construct survives.** Each is killed by a named assumption (§8). Three numbers carry the result:

| # | Number | Meaning |
|---|---|---|
| 1 | M232 (round-number fade as a resting maker order): **-2.2 bp gross per fill** (95% CI -8.6 to +4.4, 9,747 fills), **round minus placebo levels -3.2 bp** (CI -6.6 to +0.2), 4 h hold, 22 thin Binance perps, 2025-07..2026-10 | The sign is wrong for an edge. With a zero maker fee and a 7.25 bp taker exit the net is -9.4 bp. The CI's upper end (+4.4 gross) is still below the exit cost. |
| 2 | R249's mechanism on the same sample at taker entry (fade the first close through a 2SF level): **round minus shifted grid -0.1 bp** (CI -3.2 to +3.1) against R249's +4.8 (t 2.53) | The only chart-level effect the lab had confirmed does not reappear on thin alts in the newest window (2.2 combined standard errors below R249's size). |
| 3 | The only statistic past the ledger's Bonferroni line: **post-settlement price move +39.5 bp** (30 min after a Binance settlement with |funding| of at least 5 bp, 633 of 634 negative, against the same events 4 h later; day-clustered t 3.34, p 0.0010; coin-clustered p 0.0029, which misses) | It is the lab's R362/R363 effect (the move completes within seconds). A 5-minute-delayed short keeps +10.8 bp gross at 30 min (t 1.45) and +32.0 bp at 4 h (t 2.26). Neither clears cost with a margin at 2x, and neither reaches the Bonferroni t. |

**Ledger: 22 hypothesis tests.** Bonferroni threshold 0.05/22 = 0.0023 (two-sided |z| 3.05).

## 1. What the lab already ran (not retread)

| Round | Finding | Source |
|---|---|---|
| R246 | 8 ICT books NULL on hourly bars (round-number crosses, SMT vs BTC, 8 AM NY range). Round minus shifted grid: -10.8 bp/day, t -3.30 (2021-23, post hoc). | `experiments/ictlevels_v1/FINDINGS.md`, rounds.csv R246 |
| R249 | Fade of the first close through a 2SF level, validation 2024-01..2025-06: book NULL (RN2SF/4 +0.2 bp/day, t 0.03, gross 13.7, cost 13.5). Round minus shifted +4.8 bp/day, t 2.53. | `experiments/rnfade_v1/FINDINGS.md:1-45` |
| M232 | Maker version of R249, UNTESTED before today. Prior written as low (R193 adverse selection, R246 touch-and-close-back lost gross). | `registry/methods.csv` row M232 |
| M110, R185-R187 | ICT detectors (FVG, order block, sweep, structure, premium/discount) on hourly bars: gross replicates in-sample (fvg 51%, ob 9%, sweep 57%, struct 41%), net NULL. | methods.csv M110 |
| R349 / M306 | Absorption and exhaustion on 1-minute bars NULL (RC 0.80 / 1.00). The lab's one order-flow pass is R349's 5-minute signed-flow fade on Lighter at zero fee, +7.11 bp/day at 1x, forward lane. | rounds.csv R349 |
| R534 | Top-of-book OFI predicts the next second by 0.2 bp (Binance) to 0.4 bp (Hyperliquid), 10-40 times below a 5 bp taker fee. | `experiments/hft_ofi_v1/FINDINGS.md:1-30` |
| R291 | VPIN adds nothing to a HAR variance forecast (BVC version DM t +0.19). | rounds.csv R291 |
| R289, R290 | Clock and auction levels: real sessions no more structured than random clocks (p 0.36). | rounds.csv |
| R252 | Liquidation-cascade fade NULL. | rounds.csv |
| R386 | 303,520-cell tape and minute screen, 0 candidates (family-wise p 0.87). | rounds.csv |
| R223, R353-R364, R387 | Funding-settlement family. R362: the price moves about 85 bp against the receiving side within 15 s of a deep Binance settlement, half within 0.5 s. R363/R364: a Lighter scalp around it passes gate 0 and runs forward. | `experiments/settleticks_v1`, `settlelit_v1` FINDINGS |
| R544, R545 | Kraken 5-minute candles open at the previous trade, so candle-based fills are artifacts; 53% of R543's first-candle fills had no through print. | `experiments/maker_seconds_v1/FINDINGS.md:1-12` |

## 2. ICT and order-flow vocabulary as mathematical objects, with the null that removes them

Notation: X_t = ln P_t, bars indexed i, H/L/C bar high/low/close, σ the per-bar volatility, Φ the normal cdf. **Master fact (optional stopping):** if X is a martingale (or a driftless random walk), then for any rule built from stopping times and a fixed hold, E[gross return] = 0. Every construct below is therefore a claim about non-martingale behavior at specific stopping times. A rule can only earn gross if the data departs from the null *at that event*. The placebo must keep the rule's frequency and geometry and change only the thing the story is about.

| Construct | Object | Null model that removes it if it is only a random-walk property | Run here |
|---|---|---|---|
| **Liquidity sweep / stop run** | Level b above the start (barrier distance a = b - X_0). Sweep time τ = inf{t : X_t >= b}. For driftless Brownian motion, P(τ <= T) = 2(1 - Φ(a / (σ√T))) (reflection principle). With drift μ: 1 - Φ((a - μT)/(σ√T)) + e^{2μa/σ²}(1 - Φ((a + μT)/(σ√T))). Event "sweep and reversal": a pierce of at least ε beyond b, then a close back at or below b within m bars. Stopping-time problem: the fade's expected gross is zero under the martingale null. | (i) reflection-principle frequency, (ii) hour-block permutation with sign flips of the bar path (same daily volatility, no directional memory), (iii) placebo levels at P_ref(1 + dist(1 + x)) for x in ±{0.1..0.4} (the same geometry, no prior extreme there), after Osler 2000's artificial-level bootstrap | D2, B |
| **Fair value gap (FVG)** | Bullish gap at bar i: g = L_i - H_{i-2} > 0. Fill time θ = inf{t > i : L_t <= H_{i-2}}. Continuous-path martingale: P(θ <= T) = 2(1 - Φ(ln(p/H_{i-2}) / (σ√T))) | Within-day permutation of 15-minute blocks with sign flips, re-stitched to a continuous path. The closed-form formula ignores that the gap is formed by an impulse and over-predicts (see D1), so it is not the null. | D1 |
| **Order block** | Last opposite-colored candle before an impulse, impulse = |ln(P_{t+k}/P_t)| >= cσ√k. Zone [L_o, H_o]. Claim: the retest bounces. Under a martingale a bounce of +x before a breach of -y has probability y/(x+y) (gambler's ruin), so "1:2 risk:reward" is break-even at a hit rate of 1/3. | Same impulse rule on placebo zones (a random earlier candle at the same distance); compare hit rate with y/(x+y) | not run (R185: ob replicates 9%, below cost) |
| **Premium / discount** | q_t = (P_t - L_R)/(H_R - L_R) in dealing range R. Claim: E[r_{t+h} - (trailing) | q_t > 0.5] < E[... | q_t < 0.5]. q is a function of the past path, so under a martingale E[r | q] = 0. It is also collinear with the trailing return, which must be controlled. | Regress r on (q - 0.5) and on the trailing return; ranges built from a lagged placebo window | not run (M110/R185 gross only) |
| **Killzone** | Clock window W = [t1, t2) in UTC. Claim: range, volume or direction differ inside W. Intraday seasonality is real, so the null is the same statistic on shifted placebo clocks. | Placebo clocks (R290's 8 placebo clocks) | lab: R289/R290, null |
| **Signed volume, Kyle λ, impact** | x_t = sum of signed aggressor quantity. Δp = λ x + e (Kyle); Cont-Kukanov-Stoikov: ΔP = β OFI + e with β inversely proportional to depth. The contemporaneous relation is mechanical. | For prediction: OFI permuted across days at the same clock time, or shifted by k bars | D3 (impact near levels), lab R534 |
| **Hawkes branching ratio** | λ(t) = μ + ∫φ(t - s) dN(s); branching ratio n = ∫φ, stationary iff n < 1; n near 1 means "endogenous". Moment estimator n ≈ 1 - √(E[N_W]/Var[N_W]). | Inhomogeneous Poisson with time-varying μ(t) (n = 0). A constant-μ fit cannot tell exogenous bursts from excitation, so the null must keep the burst structure. | D4, D4b |
| **CVD divergence** | CVD_t = sum of x_s. Bearish divergence: new price high over w bars while CVD stays below its window maximum. Price and flow are correlated (Kyle), so the null must simulate flow from price at the fitted λ and R², not independently. | Flow simulated as x = r/λ + noise at the matched R² | not run (R349 exhaustion NULL) |
| **Absorption** | |x_t| large and |r_t| small. Under Kyle, absorption is a residual e_t = r_t - λ x_t with sign(x) e_t << 0. Event rate is set by the residual distribution, and the follow-up return is zero under the martingale. | Offset-grid placebo of λ near levels (D3); R349 for the bar-level rule | D3 |
| **VPIN toxicity** | VPIN ≈ Σ|V_S - V_B| / (nV) over n volume buckets (Easley et al. eq. 9) | HAR variance forecast with and without it | lab R291 |

## 3. Literature (read from the public PDFs; page numbers are PDF pages of the copy I read)

- **Osler, "Currency Orders and Exchange Rate Dynamics" (NY Fed Staff Report 125; J. Finance 58(5), 2003).** The sample is 9,667 conditional orders at one dealing firm (p.11); stop-loss and take-profit rates cluster at round numbers, with about 8.7% of orders at levels ending 00 (p.14). Take-profits cluster more at 00 than stop-losses (9.3% against 4.4%, p.18), and stop-loss buys cluster just above round numbers (p.19-20). Prediction 1 (reversal at the level) comes from take-profits, prediction 2 (momentum once crossed) from stop-losses. Simulated rates bounce 3.4 points more at round numbers, against 4.6 points in actual rates from Osler 2001 (p.30). **This is FX dealer-order data. The paper does not test crypto, and the return tests are simulations.**
- **Osler, "Support for Resistance" (FRBNY Economic Policy Review, July 2000).** Over 70% of published support/resistance levels end in 0 (p.5). The test compares bounce frequencies of published levels with 10,000 sets of random artificial levels per day (p.8-9). R249's shifted grid and my offset grid are this design.
- **Osler, "Stop-Loss Orders and Price Cascades in Currency Markets" (NY Fed SR 150, 2002).** Abstract (p.1): trends are faster at levels where stop-losses cluster, and the stop-loss response is larger and lasts longer than the take-profit response; most results are significant for hours, not days. I read the abstract only.
- **Cont, Kukanov, Stoikov, "The Price Impact of Order Book Events" (arXiv:1011.6402; J. Financial Econometrics 12(1), 2014).** Linear relation between top-of-book OFI and price change, slope inversely proportional to depth (p.1, p.3); average R² of 65% (p.3). Contemporaneous, NYSE TAQ stocks, not a forecasting result. R534 measured the forward version on crypto.
- **Easley, López de Prado, O'Hara, "Flow Toxicity and Liquidity in a High Frequency World" (RFS 25(5), 2012).** VPIN definition, §2.4, eq. (9) (p.18-19 of the working paper); volume buckets of 1/50 of average daily volume, n = 50. **Andersen and Bondarenko** (Fields Institute slides, 2013, title and p.18-19) test VPIN under perfect trade classification, against the bulk-volume proxy; the lab's R291 agrees. I read their slides, not the journal paper.
- **Bouchaud, Farmer, Lillo, "How markets slowly digest changes in supply and demand" (arXiv:0809.0822; Handbook of Financial Markets, 2009).** §6 "Theory of market impact" derives permanent impact from long-memory order flow (eq. 6.35, p.55-56). I did not verify the square-root law in this copy.
- **Hardiman, Bernacchia, Bouchaud, "Critical reflexivity in financial markets" (EPJ B 86:442, 2013; arXiv:1302.1405).** E-mini S&P mid-price changes, 1998-2011: the Hawkes kernel integrates to about 1 in every period, so markets sit near criticality (abstract p.1; branching ratio around 1, p.4). **Hardiman and Bouchaud (PRE 90, 2014; arXiv:1403.5227):** mean-variance estimator n ≈ 1 - √(E[N]/Var[N]) (p.3); warns that maximum-likelihood fits depend on the kernel family and on millisecond packet clustering (p.2).
- **Bacry, Mastromatteo, Muzy, "Hawkes processes in finance" (Market Microstructure and Liquidity 1(1), 2015; arXiv:1502.04592).** Survey: §3.1 (p.20) volatility clustering; the near-critical reading and its caveat on intraday seasonality of μ (p.21-22).
- **Crypto-specific evidence.** I found one unreviewed arXiv preprint, Garcia Seuma, "Measuring the engine of a liquidation cascade" (arXiv:2608.03616, Aug 2026, abstract p.1). It reports a branching ratio of 0.1-0.2 inside the October 2025 crash on one venue and impact up 1.2-3.5 times. That is subcritical forced selling, not stop hunting. **I found no peer-reviewed evidence of stop-loss clustering or stop hunting in crypto.** Blog claims such as "70% of traders place orders at round numbers" carry no source and are ignored. A Bitcoin price-clustering paper (Acta Univ. Sapientiae) appeared in search; I saw its abstract only.

## 4. What data reaches this sandbox (probes: HEAD, or GET of at most 1 KB, one 10 MB accident)

Date of probes 2026-12-06. Pull totals about 175 MB (klines 104 MB, one tape sample 40 MB, one OKX day 7 MB, funding 1.5 MB, PDFs 11 MB, one stray 10 MB Bitstamp response).

| Source | Reach | Depth and size |
|---|---|---|
| **Binance live REST** (fapi, api) | **HTTP 451** | blocked; recorded, not bypassed |
| **data.binance.vision** (archive) | 200 | USD-M aggTrades from 2020-01 (BTCUSDT; 2019-10 is 404), DOGEUSDT from 2020-07. Daily BTCUSDT 15.7 MB (2026-10-14), 66.7 MB (2024-03-05). Thin alts 0.26-0.41 MB a day, 1.5 MB per coin-month at 1 minute and 0.34 MB at 5 minutes. Spot trades monthly BTCUSDT 1.0 GB. |
| Binance bookTicker | 200 for BTCUSDT (daily 369 MB, 2024-03-05; monthly 4.6 GB, 2023-06); **404** for ONTUSDT daily 2026-10-14 | not available for every symbol and date |
| Binance bookDepth, metrics | 200 daily (ONT bookDepth 0.5 MB; metrics 12 KB); metrics monthly 404 | percentage-depth snapshots and OI, not a raw book |
| **Binance liquidationSnapshot** | bucket listing empty for um monthly, um daily and cm monthly; file 404 | **does not exist in the archive**, so there is no free liquidation tape from Binance |
| **Bybit REST** (api.bybit.com) | **HTTP 403** (CloudFront country block) | blocked; recorded |
| **Bybit archive** (public.bybit.com) | 200 | linear trades daily files from 2020-03-25 to 2026-12-03; BTCUSDT 194 MB a day (2024-03-05), ONTUSDT 0.35 MB; spot BTCUSDT 12 MB; `orderbook/` 404 |
| **OKX** | REST history-trades 200 (recent only); CDN daily files 200 | BTC-USDT-SWAP trades: earliest found 2021-11-05 (1.6 MB; the start was not bisected), 2022-03-05 (5.6 MB), 2024-03-05 (16.5 MB; aggtrades 7.3 MB); 2020-03-05 and 2019-03-05 are 404; DOGE-USDT-SWAP 2024-03-05 18.7 MB. Header is GBK-encoded. |
| **Hyperliquid** (POST /info) | 200 | candleSnapshot capped at 5,000 rows: 1 m covers about 3.5 days, 1 h covers about 208 days; windows older than the cap return `[]`. `recentTrades` returns recent prints with counterparty wallet addresses. |
| **Bitstamp** | 200 | ohlc step 60, 1,000 rows a call, from 2011 (first row at timestamp 1,320,000,000, 2011-10); `transactions` serves only the last 24 h (10 MB per call) |
| **Kraken** | 200 | Trades history since 2013-10 for XBT/USD and 2019-12 for DOGE, 1,000 prints a page |
| **Deribit** | live 200; `history.deribit.com` 200 | BTC-PERPETUAL returned trades for a 2026-09 window and **zero for 10-minute windows in 2021-12 and 2023-11** (not investigated; the lab holds option trades, not perp trades, from this host) |

**Consequence for tick-level tests:** the cheap, deep tape is Binance thin-alt aggTrades (about 0.3 MB a day, from 2020) and OKX/Bybit archives. A year of 20 thin coins is about 2 GB of tape, too much for this task, so the wide test used 5-minute klines (0.34 MB per coin-month). Binance's kline high/low are real trade extremes: against the tape, 3 of 34,560 high/low comparisons (6 coins x 10 days x 288 bars x 2) differed. So the Kraken artifact (R544) does not apply to Binance candles.

## 5. The tests

Universe (new for this idea): 22 USDT-M perps outside the majors, chosen for thinness before looking at any result: ONT, ZIL, ENJ, CHZ, IOTA, RVN, ZRX, KAVA, 1INCH, SKL, ANKR, COTI, CELR, BAND, ALGO, KNC, YFI, SNX, SUSHI, ONE, CTSI, GALA. Median 5-minute dollar volume $3k-64k. Window 2025-07-01..2026-10-31 (487 days, 485 usable). R246 used 2021-23, R249 used 2024-01..2025-06 on the top 50. **Caveat:** the lab calls the 2025-07 holdout spent at program level; it is unread for M232 specifically. The coins are new, the window is not.

**Cost model (assumed, derived from R249).** R249's 1x taker cost is 13.5 bp/day on 25,519 trades over 50 coins x 547 days, about 0.93 trades per coin-day, so about 14.5 bp round trip, 7.25 bp a side. I use 7.25 / 14.5 / 21.75 bp per side at 1x/2x/3x for a taker exit, and maker fees of 0 or 2 bp. **Thin coins likely cost more than the top-50, so every net figure is an upper bound.**

### Test A (prime): M232, the round-number fade as a resting order
- **Rule.** At 00:00 UTC, for each coin-day, reference price P_ref = last close of the previous day. Grid step g = 10^(floor(log10 P_ref) - 1), levels at (k + u)g. Rest a sell at the smallest level above P_ref and a buy at the largest level below.
- **Fill.** A sell fills when a 5-minute high is at least one tick above the level (a print strictly through the level fills every order resting at it under price-time priority; the same rule as R544/R545 and L086). First fill of the coin-day only; both sides in the same bar are dropped. The order is cancelled at 24:00.
- **Exit.** Close of the bar 4 h or 24 h after the fill bar, taker. Fill price is the level. 1x/2x/3x costs as above.
- **Placebo distribution.** 200 offsets u = 0, 0.005, ..., 0.995 (u = 0 is round; u = 0.5 is R249's shifted grid). The statistic is G(0) - mean G(u != 0), gross bp per fill. CI by 2,000 day-block bootstraps. Rank p is one-sided for a positive effect.
- **Time-shuffled placebo.** Levels of day d, price path of a random other day of the same coin, 200 permutations.
- **Random-walk simulation with matched volatility.** Hour-block permutation with sign flips inside each 2-day window of bars, preserving daily volatility and bar shapes; 40 simulations, 20 offsets.
- **Optimistic variant.** Fill on touch (zero ticks), reported only to show the adverse selection.
- **Engine checks.** Against the tape (6 coins x 10 days, Oct 2026), the engine's fill bar matched the tape's for 53 of 53 coin-days, the per-trade return correlation was 0.998 and the mean difference -0.24 bp, once both used the same reference price.
- **A0 (calibration):** R249's rule on the same sample. Hourly closes, first cross of a 2SF level per coin-day, fade at that close, 4 h and 24 h hold, 200 offsets.

### Test B: ICT sweep with absorption on prior-day extremes
- **Level:** prior UTC-day high (and, mirrored, low). Day must start inside the range by more than 15 bp.
- **Event:** a 5-minute high at least 5 bp above the level (sweep) and a close at or below the level within 6 bars (reclaim). First event per coin-day-side. Entry at the next bar's open (one-bar delay), taker, hold 1 h or 4 h.
- **Absorption filter (fixed before the run, not tuned):** mean quote volume over the pierce window at least 2x the prior day's median; extension above the level at most 3x the prior day's median 5-minute range; taker-buy share at least 0.55 (mirrored 0.45 for lows).
- **Placebo levels:** P_ref(1 + dist(1 + x)) for x in ±{0.1, 0.2, 0.3, 0.4}, same rule. Statistic: gross fade return at the real level minus the pooled placebo. Null also by the hour-block simulation (40 simulations).

### Diagnostics and cheap screens (each counted)
- **D1 FVG:** 15-minute bars, bullish and bearish gaps, fill within 32 bars, four gap-size bins relative to the median 15-minute range; real against 20 within-day permutations.
- **D2:** share of coin-day-sides whose prior-day extreme is exceeded, against 2(1 - Φ(a/σ_30d)).
- **D3:** λ of 5-minute return on signed quote volume (normalized by the prior-day median) for bars opening within 10 bp of a 2SF level, against 49 offset grids. Absorption predicts a lower λ at the round grid.
- **D4:** moment-estimator branching ratio on aggressor-order times, windows 10 s and 60 s, against the same events shuffled inside 5-minute blocks. **D4b:** exponential-kernel maximum likelihood on the same series.
- **C:** order-flow imbalance and price move around Binance 8-hour settlements with |funding| >= 5 bp (634 events, 21 coins, 239 days, 245 episodes; 633 of 634 negative), against the same events shifted by +4 h. Then C3 with the previous settlement's rate as the filter (no look-ahead; 625 events), and delayed-entry shorts (open of the second post-settlement bar, 30 min / 1 h / 4 h hold).

## 6. Results

### Test A: M232 (4 h hold primary; 24 h in brackets)

| Measure | Value |
|---|---|
| Fills at the round grid | 9,747 of 10,670 coin-days |
| **Gross per fill, strict fills (round)** | **-2.16 bp** (CI -8.6 to +4.4) [24 h: -4.78, CI -20.9 to +11.4] |
| Shifted grid (u = 0.5) | -1.66 bp |
| Placebo mean over 199 offsets (sd) | +1.00 bp (1.29) [+0.63 (3.61)] |
| **Round minus placebo** | **-3.16 bp** (CI -6.6 to +0.2) [-5.41, CI -15.1 to +3.6] |
| Rank of the round grid among 200 offsets | second lowest of 200; one-sided p for a positive effect 0.99 [0.90] |
| Time-shuffled placebo | mean +2.05, sd 1.87; round is -4.2 below it; p(placebo >= real) 0.98 [0.90] |
| Random-walk simulation, round minus placebo | real -2.48 against simulation mean -0.20 (sd 2.01); p(sim <= real) 0.12 [real -5.22 against +1.41 (sd 4.22); p 0.049] |
| Touch fills (optimistic) | round +4.80 against placebo +3.37; difference +1.43 (CI -1.9 to +4.8) [+1.09] |
| **Net, strict, zero maker fee, 1x / 2x / 3x taker exit** | **-9.4 / -16.7 / -23.9 bp** per fill (maker fee 2 bp: -11.4 / -18.7 / -25.9) |
| Net if gross is at the CI's top (+4.4) | -2.9 bp (zero fee, 1x) |

- **Strict-through fills lose about 7 bp to touch fills** (-2.2 against +4.8). That gap is adverse selection: a print through the level means the buyers kept coming.
- **Round levels do worse than arbitrary ones.** That fits Osler's second prediction (stop-loss buys just beyond round numbers push the price through). It is directional only: the 4 h gap is -3.2 bp, CI touching zero, p 0.12 against the simulation, and the 24 h simulation p of 0.049 does not pass Bonferroni.
- **Per-coin 4 h means** run from -15.3 (ANKR) to +10.0 (ALGO), 376-465 fills each; the coin spread is noise-sized.
- **A0, the R249 mechanism on this sample (taker):** round +6.29 bp gross (CI -1.9 to +13.6), shifted +5.00, placebo mean +6.39. **Round minus placebo -0.10 bp (CI -3.2 to +3.1)**; 24 h +1.44 (CI -5.5 to +8.3). The generic reversal of the day's first crossing is there (+6 bp gross against R249's +8.8 control), the round-number increment is not. R249's +4.8 is 3.0 standard errors of this estimate above it, 2.2 using both standard errors (R249's is about 1.9).
- **Why the maker version loses even the generic reversal:** R249 earns its gross by entering at the close beyond the level. A resting order enters at the level, before the overshoot, and only after a trade through it. The reversal after the overshoot is not captured.
- **Tape calibration (Oct 2026, 6 coins x 10 days), underpowered:** with a queue ahead of q median-minute dollar volumes, the placebo grids' post-fill 4 h return runs +13.4 (touch), +10.7 (q = 1), +10.7 (q = 3), +10.5 (q = 10, and strict through), n about 1,450, SE 6.2. The round grid has 77 fills, SE 30, so it says nothing. The only reading is that the queue haircut moves the number by about 3 bp, less than its noise.

### Test B: sweep and absorption (gross bp per event)

| Variant | Events (round) | Gross at the prior extreme (CI) | Placebo levels | Real minus placebo (CI) | Simulation: p(sim >= real) |
|---|---|---|---|---|---|
| 1 h, no filter | 7,606 | +2.09 (-3.4 to +7.2) | +1.29 | +0.80 (-1.5 to +3.1) | 0.24 |
| 1 h, absorption | 3,054 | +2.55 (-3.6 to +8.6) | -0.71 | +3.26 (-0.8 to +7.6) | 0.17 |
| 4 h, no filter | 7,606 | +2.80 (-8.0 to +12.3) | +2.92 | -0.12 (-3.7 to +3.2) | 0.51 |
| 4 h, absorption | 3,054 | +5.79 (-4.6 to +16.4) | +2.31 | +3.49 (-2.2 to +9.3) | 0.20 |

- Best gross is 5.8 bp against a 14.5 bp round trip. The absorption filter passes 40% of events, so it is loose; I did not tighten it (that would be tuning).
- 36% of coin-day-sides produce a sweep-and-reclaim at all, so a "sweep" is a routine event, not a rare one (D2).

### Diagnostics

| Test | Result |
|---|---|
| **D1 FVG** | Full-fill probability within 8 h, by gap size (<0.25, 0.25-0.5, 0.5-1, >=1 median ranges): real 0.871 / 0.822 / 0.763 / 0.639; within-day permutation 0.868 / 0.819 / 0.766 / 0.647 (sd 0.001-0.002). **Gap fills are a bar-sequence property.** Partial fills (touch the near edge) agree within 0.008, except the largest gaps (0.863 against 0.891 in simulation). The reflection-principle formula overstates (0.98 / 0.95 / 0.90 / 0.81) because gaps follow impulses and bars are discrete. Real data has 172,000 gaps against about 236,000 in the simulation, so the simulation is a rough null for counts. |
| **D2 sweep frequency** | Reflection principle predicts 49.2% of 20,007 coin-day-sides see their prior extreme exceeded; observed 46.2%. By distance (a/σ): 0-0.25: 88.5% against 84.4%; 0.5-1: 47.3% against 42.0%; 1-1.5: 22.8% against 25.9%; above 2: 1.5% against 6.2% (fat tails). Sweeps of prior extremes are the random-walk norm. |
| **D3 impact near round levels** | λ = 4.18 bp per unit of normalized flow overall; 3.99 near round levels against 4.23 (sd 0.54) near the 49 other grids. **Round minus placebo -0.24 (CI -0.91 to +0.28); rank p 0.32.** No absorption at levels. |
| **D4 Hawkes, moment estimator** | Thin alts, 60 coin-days (median 25,500 aggressor orders): n̂ = 0.54 at 10 s against 0.27 after within-5-minute shuffling; 0.65 against 0.52 at 60 s. OKX BTC-USDT-SWAP 2024-03-05 (756,000 orders): 0.87 / 0.91 / 0.94 at 1 / 10 / 60 s against 0.46 / 0.77 / 0.90 shuffled. Near-critical on BTC, as Hardiman et al. found; the estimator cannot tell exogenous bursts from excitation. |
| **D4b Hawkes, exponential-kernel MLE** | **Not identified here.** The shuffled series (no excitation below 5 minutes by construction) fits n = 0.97 (OKX), 0.88 (ONT), 0.82 (ZIL), 0.86 (CHZ). The real series fits 0.56, 0.32, 0.08, 0.77, several with a half-life of 0 s (the packet-clustering minimum Hardiman and Bouchaud describe). A constant baseline absorbs rate drift as memory. |

### C: flow around funding settlement

- **Pre-settlement imbalance** (signed to the paying side): -0.017 against +0.009 at the shifted clock; difference -0.027 (CI -0.051 to -0.003), t about -2.2. Payers (shorts, since funding is negative) buy in the 15 minutes before the snapshot. Counted; it does not reach Bonferroni.
- **Price path** (bp from the last close before the snapshot, 634 events): -30 an hour before (a +30 bp run-up into the snapshot), 0 at the snapshot, -26.7 after the first 5-minute bar, -37.7 at 30 min, -45 at 1 h, -59 at 4 h. At the shifted clock the same coins stay within 4 bp up to 1 h, then -18 at 2 h and +16 at 4 h (noisy). The hour-long run-up and the first-bar drop are the lab's settlement hop seen at 5-minute resolution.
- **Post-settlement move, real minus shifted clock: +39.5 bp** (day-clustered SE 11.8, t 3.34, p 0.0010; coin-clustered SE 11.6, t 3.39 on 21 clusters, p 0.0029). Median +27.8, trimmed mean +35.3, both halves of the sample positive (+35.2 / +43.8), leave-one-coin-out range +33.7 to +43.6. The real move (not net of the shifted clock) by |funding|: -10 bp (up to 10 bp), -39 (10-20), -51 (20-50), -115 (above 50 bp), a dose-response.
- **No look-ahead version (previous settlement's rate as the filter):** +31.1 bp (day-clustered t 3.16, p 0.0018; coin-clustered p 0.010).
- **Tradeability at 5-minute resolution:** short at the open of the second post-settlement bar, no funding paid because the snapshot has passed:

| Hold | Gross bp (t, coin-day clusters), settled-rate filter | Net 1x / 2x / 3x | Gross (t), previous-rate filter | Net 1x / 2x / 3x |
|---|---|---|---|---|
| 30 min | +10.8 (1.45) | -3.7 / -18.2 / -32.7 | +9.7 (1.43) | -4.8 / -19.3 / -33.8 |
| 1 h | +18.1 (1.78) | +3.6 / -10.9 / -25.4 | +13.0 (1.33) | -1.5 / -16.0 / -30.5 |
| 4 h | +32.0 (2.26) | +17.5 / +3.0 / -11.5 | +29.2 (2.29) | +14.7 / +0.2 / -14.3 |

  The 4 h drift is a state drift (R223's off-cycle control already found one), and these are shorts in coins at their funding floor. The cost used is the top-50's; thin-coin spreads at a settlement are wider.

## 7. Trial ledger

| # | Test | Result | Reaches |Z| 3.05? |
|---|---|---|---|
| 1 | A, 4 h: M232 round minus placebo | -3.16 bp | no (wrong sign) |
| 2 | A, 24 h | -5.41 bp | no |
| 3 | A0, 4 h: R249 mechanism, taker | -0.10 bp | no |
| 4 | A0, 24 h | +1.44 bp | no |
| 5-8 | B: 1 h / 1 h absorption / 4 h / 4 h absorption | +0.80 / +3.26 / -0.12 / +3.49 bp | no (largest t 1.5) |
| 9 | D1 FVG fill against permutation | matches the null | no |
| 10 | D2 sweep frequency against reflection principle | within 3 points overall | no |
| 11 | D3 λ near round levels | -0.24 | no |
| 12 | D4 moment-estimator branching ratio | above shuffle, not identified | not a trading claim |
| 13 | D4b exponential Hawkes MLE | fits the shuffle as well | not a trading claim |
| 14 | C1 pre-settlement imbalance | t about -2.2 | no |
| 15 | C2 post-settlement move, real minus shifted | +39.5 bp, day t 3.34 | **day clusters yes, coin clusters no (p 0.0029 > 0.0023)** |
| 16 | C3 same, previous-rate filter | +31.1 bp, day t 3.16 | day yes, coin no (p 0.010) |
| 17-19 | C delayed short, settled-rate filter: 30 min / 1 h / 4 h | t 1.45 / 1.78 / 2.26 | no |
| 20-22 | C delayed short, previous-rate filter | t 1.43 / 1.33 / 2.29 | no |

**22 trials. Bonferroni 0.05/22 = 0.0023.** Not counted: the tape calibration, the Binance-versus-tape bar match, the engine check, the touch-fill variant (a sensitivity of tests 1-2), the cost scenarios, and the shuffle/simulation nulls (inference procedures for tests 1-2 and 5-8). The ledger is conservative: C's delayed-short rows and C3 were added after seeing C2's path, and I counted them.

## 8. What kills each construct

| Construct | Verdict | Assumption that fails |
|---|---|---|
| **M232 round-number resting fade** | **Dead** (4 h and 24 h) | (a) The R249 gross is earned at the close beyond the level, not at the level. (b) The maker fill is the adverse-selected one: strict-through fills earn -2.2 bp against +4.8 for touches. (c) The round-number increment itself did not replicate on thin alts in 2025-26 (-0.1 bp, CI -3.2 to +3.1). (d) Even at zero maker fee a taker exit costs 7.25 bp. |
| **Liquidity sweep / stop run on prior extremes** | Dead | A random walk sweeps its prior extreme about half the time (D2), so the event is not special. Placebo levels with no prior extreme behave the same (best real minus placebo +3.5 bp, CI -2.2 to +9.3). Gross at most 5.8 bp against 14.5. |
| **Sweep plus absorption** | Dead | The filter keeps 40% of events and adds nothing distinguishable from the volatility-matched simulation (p 0.17-0.20). |
| **Fair value gap** | Dead as an edge | Fill rates equal the permutation null to 0.003-0.008. It is a property of bar sequences. |
| **Order block, premium/discount** | Not rerun | Prior: R185 gross only, below cost on hourly bars. The definitions and nulls are in §2. |
| **Killzones** | Dead (lab) | R290: real sessions no more structured than placebo clocks. |
| **Absorption at levels (impact)** | Dead | λ near round levels equals λ near arbitrary grids (rank p 0.32). |
| **CVD divergence, exhaustion** | Dead (lab) | R349 sub-family RC 1.00. |
| **Hawkes branching ratio** | Not a signal | The moment estimator and the MLE both mistake rate drift for excitation unless μ(t) is modelled. No trading content here. |
| **Funding-settlement order flow** | Real, known, not capturable at 5 minutes | The move is complete within seconds (R362). A delayed short earns +10.8 bp (30 min) to +32 bp (4 h) gross, t at most 2.3, cost 14.5 bp at 1x (more on thin coins), negative at 3x. The capturable route is R363/R364 (Lighter, zero fee, entry before T), which is already a forward lane. |

**Is any construct frozen-lane ready? No.** One row passes the day-clustered Bonferroni line (C2), and it is a replication of an existing lane (R363/R364), so it needs no new design. If the owner wants one more shot at M232, the one corner not run is the top-50 coins in a window nobody has read, which this sandbox cannot supply (on this sample the offset curve G(u) over the 200 offsets runs only from -2.3 to +3.4 bp, and an order placed just beyond the round number, u = 0.05 and 0.10, earns -1.4 and -2.3 bp, the same as at the number). I do not recommend a lane.

## 9. What could invalidate this

- **One sample.** 22 thin coins, 16 months. Thin-coin microstructure (wide ticks of 0.4-8.6 bp, small depth) differs from the top-50 R249 used, and thin coins could simply lack the round-number crowd. A decisive test of R249's mechanism needs the top-50 in a fresh window, which the lab does not have.
- **5-minute resolution.** The fill rule is exact (trade-through) but fills are timed to a bar, and the exit is a bar close. The tape check on 53 coin-days found no bias (-0.24 bp), but it is 10 days in October 2026 only.
- **Costs are borrowed.** 14.5 bp a round trip comes from R249's cost line, and a thin alt's real taker cost is probably higher. The conclusions would only flip if costs were near zero on both legs.
- **The settlement result is on the lab's own prior finding,** so the Bonferroni family arguably understates how much of this idea space has already been searched (R223, R353-R364, R387).
- **Funding intervals vary.** 10 of the 22 coins had 1 h or 4 h intervals in some months. I used only 8-hour settlements.
- **633 of 634 extreme-funding events are negative.** The symmetric positive case (longs pay, price rises after) was not testable here.

## 10. Hygiene

Scratch was `/projects/sandbox/.scratch/axisB/` (deleted at the end of the session). No existing file was edited, nothing was staged or committed, no registry/PREREG/data file was touched, and no orders or credentials were used. Two 403/451 blocks (Binance live REST, Bybit REST) were recorded and not bypassed; the Binance, Bybit and OKX public archives are separate hosts that serve public files. The one oversized probe (a 10 MB Bitstamp `transactions` response) was not intended and is disclosed above.
