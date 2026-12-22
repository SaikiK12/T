# Methods queue

**What it is.** The live queue is `registry/methods.csv`. The table and counts below retain the 2026-10-20
M001-M169 snapshot. Current IDs, statuses and gaps belong to the CSV; the largest ID is not the row count.
Source versions and exact tested/open scopes are reconciled through `research/intake/source_methods_20261020.json`
and `registry/methods_aliases.csv`. Related variants are not necessarily exact duplicates. Do not append another queue here.

> Current source reconciliation is in `research/intake/`, checked with `python -m lab integrity`.
> This document remains the dated snapshot; the live CSV and alias mapping are authoritative.

**How to update.**
1. When a lane is registered (PREREG frozen, registry row appended), write its R-id in the row. Set status PARTIAL if it extends a tested mechanism; otherwise keep UNTESTED or BLOCKED. Put REGISTERED or RUNNING in the R-id column.
2. Set TESTED only when the registry row is DONE, and copy its verdict word (CONFIRMED, NULL, PARTIAL, DATA_PASS) from `rounds.csv`. Never write a verdict the registry does not have.
3. Old-session results (`docs/archive/OLD_SESSION_EDGES.md`) have no registry rows, so they stay UNTESTED here. They become TESTED only after a registry row exists.
4. Do not delete or renumber rows. Add a new idea at the end with the next free M-number. Table order is the rank at build time: runnable-now UNTESTED/PARTIAL first, then blocked, then TESTED, then N/A.
5. **`registry/methods.csv` is the live queue** (id, method, data_held, status, cheap, note, source, rid).
   `scripts/panel.py` displays its first 12 UNTESTED/PARTIAL/QUEUED rows; this is presentation order, not a new
   scientific ranking. M170 and later live only in the CSV. Source aliases and received/open scope remain in the
   existing intake bundle and alias CSV.

**Status.** TESTED: a registry row tests this mechanism (verdict shown). PARTIAL: part tested, gap named. UNTESTED: no test, data held. BLOCKED: blocker named (data not held, owner's yes for a download, compute, or no frozen spec). QUEUED: a named draft is pending; this alone proves neither a frozen specification nor a registered result. N/A: a claim, tool or record with no testable mechanism.

**Cheap.** 1 = runs on data held in under an hour. 2 = a day of coding or a fetch. 3 = download, live capture or heavy compute. **Data held.** Y = in `data/` of this checkout; P = partly; N = not held.

## Summary by status

| status | rows |
|---|---|
| TESTED | 49 |
| PARTIAL | 24 |
| UNTESTED | 26 |
| BLOCKED | 59 |
| N/A | 11 |
| **total** | **169** |

**Data held in this checkout (`/home/user/T/data`).** `klines_1h`: 901 USDT perps (OHLC, volume, quote volume, trade count, taker-buy volume) from 2020. `premiumIndexKlines_1h`: 896. `fundingRate`: 901. `metrics_1h`: 488 (top-trader and global ratios, taker ratio, OI; 99% coverage from 2023). `bookDepth_1h`: 31 coins from 2023 (depth bands, not a full book). `gate_1h`: 119 coins, about 179 days to 2026-10-19 (liquidations, top-trader ratios, OI). MEXC klines and index: 40 contracts, about 22 days; contracts and spot lists; no MEXC funding cache. Live `ratios_5m` and klines: about 27 days. `binance_spot` and `coinbase`: BTC/ETH. Deribit DVOL: BTC/ETH. Raw archive: klines, premium index, monthly funding only. Copy-trade and Hyperliquid snapshots: one day (2026-10-19). Not held: aggTrades, trades, bookTicker, full order book, on-chain, news, social, macro, market caps, MEXC history before the cache (`scripts/fetch_mexc_history.py` exists, not run). The holdout 2025-07..2026-09 is spent; any new test on those dates is exploratory.

**Source checks.**
- The MacroHFT paste's formulas are stripped; only the words survive. Its 'Regime Fracture Landscape' is described in the paste as an interactive simulation, so it is not evidence. The MacroHFT paper itself was not opened.
- Reel facts come from `reel_results.json` (Whisper plus WebFetch summaries). Star counts and repo claims are unverified. The TradingAgents paper was read only through a WebSearch summary.
- `docs/archive/RESEARCH_COVERAGE_LEDGER.md` says candles, feature tensors and funding are absent from the inspected worktrees. This checkout has them (schemas checked). Rows assume this checkout.
- VRP holdout variants: the registry says 6 of 8 lose; FINDINGS says 7 of 8 (`docs/archive/EDGE_SCOREBOARD.md` notes the same mismatch).

**Source tags.** PASTE = MacroHFT paste (3A-3D, 2 objective, 4 landscape). rDZs = reel DZsAke9RXxu (Max Kelley); rDcX = DcX--fislxG (Indigo Lee); rDc4 = Dc4LRDWhXih (Sohum Patel); rDbW = DbW7Q45Mkpo (Keeran Jagadesan). TAREADME = fetched TradingAgents README. REELS_T = `docs/REELS_TRANSCRIPT.md`. CLAIMS, SOURCES, NEXT (`NEXT_SEARCH_SPACE.md`), ALT (`ALTCOIN_LEADS.md`), MEXC (`MEXC_EDGES.md`), SIZ (`SIZING_EVIDENCE.md`), QP (`QUANTPEDIA_RESEARCH_REVIEW.md`), COV (`RESEARCH_COVERAGE_LEDGER.md`), CON (`CONCEPTS.md`), QH (`QUARTER_HOUR_AGGRESSOR_FLOW_PROPOSAL.md`), MKT (`MARKET_DIRECTION_AND_REGIME.md`), XS (`CRYPTO_CROSS_SECTION_EVIDENCE.md`), VOL (`VOLATILITY_AND_TAIL_RISK_FORECASTS.md`), POS (`POSITIONING_AND_ORDERFLOW_VALIDITY.md`), ADP (`ADAPTIVE_SELECTION_AND_DRIFT.md`), CSZ (`CONFIDENCE_AND_SIZING_AUDIT.md`), FCST (`FORECAST_EVALUATION_PLAYBOOK.md`), FRO (`RESEARCH_FRONTIER.md`), MAP (`MAP.md`), SCB (`EDGE_SCOREBOARD.md`), HAND (`RESEARCH_HANDOFF.md`), PERP (`PERP_EXECUTION_AND_RISK.md`), DPA (`DATA_PROVENANCE_AUDIT.md`), PANEL (`PANEL.md`), OLD (`OLD_SESSION_EDGES.md`, with its E/S/X/F/U numbers), reg Rn = registry only. § = section, # = numbered item.

## A. Runnable now on held data (UNTESTED / PARTIAL), ranked by plausibility

| id | method | source | data held? | status | R-id/verdict | cheap | note |
|---|---|---|---|---|---|---|---|
| M001 | Positioning impulse: 24 h change in top_vs_crowd (log top_ls_sum - log ls_count), top vs bottom quintile, 72 h hold, dollar-neutral; test increment over the frozen level book | NEXT #1; POS; COV | Y metrics_1h (99% coverage from 2023) | UNTESTED | - | 1 | NEXT's ranked #1. Control: R197 level book. 2023-25H1 is exploratory; holdout spent. |
| M002 | Amihud illiquidity sort: abs(daily return) / quote volume, long illiquid vs liquid, 7-30 d hold, universe-hedged | XS (Cakici 2024; Zaremba 2021; Yadav); FRO | Y klines_1h (quote_volume) | UNTESTED | - | 1 | Literature puts alpha in small, illiquid coins. Not in R185 or R222. |
| M003 | Dispersion or breadth gate on flow books: gate A/B/X2 when 30 d dispersion is in top tercile and alt index 90 d return < 0 | SIZ #7; MAP §6 | Y klines_1h (dispersion views in R185) | UNTESTED | - | 1 | R233 tested trend x vol only. Few crash episodes: low power. |
| M004 | TradFi commodity/equity perps (CL, XAU, NVDA...) 1 h return leads the crypto cross-section, next 1-24 h | rDbW (World Monitor proxy); R216 | Y klines_1h (TradFi perps present) | UNTESTED | - | 1 | Transfer test of R216's TradFi gross. A proxy for the news claim, not the claim. |
| M005 | Supertrend(10,3) plus RSI14 on 4 h bars (old combo) | OLD X25 (R178) | Y klines_1h (resample to 4 h) | UNTESTED | old R178 NULL (discovery +238 bp, holdout -5.5 bp); no registry row | 1 | Old discovery looked good, holdout did not. A re-run needs a frozen spec. |
| M006 | Square-root impact cost at target size (Donier & Bonart) to size books against the tier cost | SOURCES §4.1; FRO | Y klines_1h (quote_volume) | UNTESTED | - | 1 | Cost realism, not an edge. MEXC book-walk version is R224 (running). |
| M007 | Conviction-weighted sleeves: score weights clip(z,-2,2) vs equal weights at the same gross | SIZ #4 | Y flow bins (data/research); daily nets | UNTESTED | - | 1 | 1/N is hard to beat (DeMiguel et al.). Low prior. |
| M008 | Daily reversal in illiquid coins (xsrev) and its maker-limit version (xsrevmaker) | OLD X19, X20 (R169, R170) | Y klines_1h | UNTESTED | old R169 NULL, R170 NULL (adverse selection); no registry row; similar R185/R193 | 1 | Old excerpt has no numbers. Re-run from a frozen spec. |
| M009 | ETH/BTC 60 d log change sets alts vs BTC (alt-season regime) | ALT #7 | Y klines_1h (BTC, ETH) | UNTESTED | - | 1 | Practitioner source (D). Proxy problem. Low prior. |
| M010 | 8 AM ET one-hour range fade (owner's Edgeful claim), on the hourly bar | OLD X01 (R152) | P klines_1h (old used 1-min data) | UNTESTED | old R152 NULL (net -0.168 R, t -9.0); no registry row | 1 | Base rate: both sides hit 58.9%. Hourly bars cannot match 1-min fills. Low prior. |
| M011 | Round-number levels as stop-run magnets: distance to .00 levels, fade or follow | CON §1 | Y klines_1h | UNTESTED | - | 1 | FX evidence only (one bank, 1999-2000). Low prior. |
| M012 | SMT divergence: a coin makes a new high or low that BTC or ETH does not; trade reversal or continuation | CON §1 (planned) | Y klines_1h | UNTESTED | - | 1 | ICT, no independent study. Low prior. |
| M013 | Week-open bias: close vs Monday 00:00 UTC open | CON §1 | Y klines_1h | UNTESTED | R185 CONFIRMED (gross) day-open 79% replicate; week version not run | 1 | Low prior. |
| M014 | Chan half-life and ADF filter to select mean-reverting coins before a reversal book | SOURCES §4.7 (Chan) | Y klines_1h | UNTESTED | - | 1 | Selection filter. Weak prior. Count its trials. |
| M015 | Listing short with a 14-day stop (MEXC rule 3) | MEXC #3 | Y klines_1h (listing history) | PARTIAL | R188 NULL (14 d drift negative every year); R189 NULL (7 d holdout) | 1 | Stop variant untested. Early-drift literature (B) points the other way. Low prior. |
| M016 | Abnormal volume x short constraint (Garfinkel): abnormal volume predicts lower returns where shorting is constrained | SOURCES §4.1 | P klines_1h; no borrow data (funding/OI as proxy) | PARTIAL | R185 CONFIRMED (gross): volz 3% replicate, no constraint term | 1 | Volume-alone part is dead. The constraint interaction is open; the constraint is a proxy. |
| M017 | Residual momentum split by liquidity tier (ranks 1-10 vs 11-50), 365 d window, 30 d hold | ALT #3; XS (Zaremba) | Y klines_1h | PARTIAL | R222 NULL (RESMOM, 180 d window, no tiers, -3.3 bp/d) | 1 | Tier split and 365 d window not run. |
| M018 | Realized-variance forecast race: trailing mean vs EWMA vs HAR-RV vs GARCH, QLIKE on next-24 h RV | VOL; CSZ; SIZ #2 | Y klines_1h (RV from hourly returns) | PARTIAL | R217 NULL: vol-target overlay tested, forecasts not | 1 | Risk skill, not direction. A win supports sizing, not alpha. |
| M019 | MACD signal-line cross and histogram sign (TradingAgents technical analyst) | TAREADME | Y klines_1h | PARTIAL | R185 CONFIRMED (gross): MACD line ~ ema_cross(12,26) only | 1 | Classic TA. Low prior. |
| M020 | Crowd extreme rule: short coins whose global account L/S is above its 95th pct of 90 d, 72 h hold, hedged | CLAIMS C19; OLD X11 | Y metrics_1h (global ratio) | PARTIAL | R185 CONFIRMED (gross) crowd views; R192 crowd lift 85%; exact rule not run | 1 | CLAIMS: crowd ratio is weaker than top vs crowd. |
| M021 | OI change as a crash/risk-state variable (P of -20% in 30 d), not a direction call | VOL (Tran et al.); POS | Y metrics_1h OI; klines_1h | PARTIAL | R185 CONFIRMED (gross) OI views on direction only; R207 crash rule NULL | 1 | Claimed OOS AUC 0.677 in one 10-asset study. Risk use only. |
| M022 | Multi-timeframe sign agreement (1 h, 4 h, 24 h same sign) as entry or size filter | COV; MAP §6 | Y klines_1h | PARTIAL | R195 CONFIRMED (gross): 1 h under 4 h/24 h state; R201/R204 books NULL | 1 | Agreement count never run. Low prior. |
| M023 | BTC clock rules: long BTC 21-23 UTC; month-of-year effects | CLAIMS C12; SOURCES §4.4 | Y klines_1h | PARTIAL | R185 CONFIRMED (gross): hour/dow/session views; BTC-only rule and months not run | 1 | Clock family null. Low prior. |
| M024 | OI quadrant model, L/S ratio and top-trader positioning (old F1-F3) | OLD X27 | Y metrics_1h | PARTIAL | R185 CONFIRMED (gross) OI quadrant; old F1-F3 NO SIGNAL, no registry row | 1 | Folk quadrant model killed (old). Similar to R196-R198. |
| M025 | Copy-leader ROI vs PnL description: rank corr, share of top-100 ROI with AUM < $10k, copier PnL by ROI decile | CLAIMS C22; SOURCES §2.1 | P one snapshot (2026-10-19, Binance) | UNTESTED | - | 1 | Descriptive, one date. Not a trading rule. |
| M026 | Expert weighting over sleeves (Hedge, dynamic model averaging, OLMAR-type) with switching cost charged | ADP; SOURCES §4.8 | Y daily nets (A/B/X2) | PARTIAL | R228 NULL (static convex mix); R233 NULL (fixed-rule regime mix) | 1 | Turnover is the usual failure (Li & Hoi). Online learners not run. |
| M027 | Portfolio optimizers over flow sleeves: HRP, minimum variance, risk parity (skfolio) | REELS_T (skfolio, inferred) | Y daily nets | PARTIAL | R228 NULL (convex grid A/B/X2) | 1 | Sleeves overlap. Low prior. |
| M028 | Propfirm challenge economics: pass probability, payouts, zero-edge baseline; challenge as a call option | CLAIMS C15, C16; SOURCES §3; OLD E05, E06 | Y klines_1h streams | PARTIAL | R143 PARTIAL; R144 PARTIAL (random start -$80 per challenge); R202 PARTIAL (descriptive) | 1 | Sizing question for prop accounts, not alpha. |
| M029 | Engine cross-check: push one fixed signal through vectorbt and lab/engine at equal costs; compare net PnL | rDcX (VectorBT) | Y klines_1h | UNTESTED | - | 1 | Accounting check of the lab's engine, not an edge. |
| M030 | Candlestick patterns and multi-timeframe RSI (old 'candles', 'mtf_rsi') | OLD X32 | Y klines_1h (pattern rules not in repo) | UNTESTED | old NULL (per summaries, not re-read); no registry row | 2 | Fib and SMC are in R185 (struct pd, ICT). Low prior. |
| M031 | Tail-breach probability: historical simulation vs first-passage for fixed hypothetical isolated margins | VOL (Pindza & Mashele) | Y klines_1h prices; MEXC margin docs | UNTESTED | - | 2 | Risk description, not alpha. Needs venue tier rules. |
| M032 | Regime-switched signal set: choose atlas cells per BTC regime, walk-forward, net of cost | PASTE 3A; COV | Y klines_1h; data/research bins | PARTIAL | R185 CONFIRMED (gross) regime cells; R186 NULL (merges, no regime) | 2 | Session-specific means overfit (MAP §2). |
| M033 | Lead-lag as entry-timing overlay on flow slices: big coins' last hour scores each alt | COV; MAP §7; ALT | Y klines_1h; flow slices rebuildable | PARTIAL | R219 NULL (standalone; gross 35 vs cost 370 bp/d) | 2 | Only the overlay is open. Needs a timing placebo. |
| M034 | Full C14 weekly momentum (7 d rank, 7 d hold) and reversal (28 d, 28 d) on top-50 perps, long-short | CLAIMS C14; COV; FRO; SOURCES §4.6 | Y klines_1h (901 files) | PARTIAL | R230 NULL; R232 NULL (six-coin spot, long-only); R222 MOM 150 d | 2 | Atlas targets stop at 72 h. Needs a weekly panel. |
| M035 | Futures version of the stateful daily trend (nine horizons, vol-scaled) on top-50 perps, with funding and entry delay | QP §1; SOURCES §4.4 | Y klines_1h to daily; fundingRate | PARTIAL | R229 NULL (six-coin spot: Sharpe 1.261 vs 1.227) | 2 | Fixed-coin spot version failed. Futures and rotating universe not run. |
| M036 | Partial adjustment of flow target holdings: new = 0.75 drifted old + 0.25 target | QP §2 | P flow holdings not stored; rebuild from bins | PARTIAL | R231 NULL (spot trend target; paired -0.090 bp/d) | 2 | Forgone gross exceeds cost saving (R231). |
| M037 | Full long-short rebalancing premium: monthly reset of equal-weight basket vs drifting basket, dollar-neutral | QP §3 | Y klines_1h; fundingRate | PARTIAL | R232 NULL (long-only spot; Sharpe gain 0.088 < 0.15) | 2 | Source's long-short construction not run. |
| M038 | Own-outcome memory per coin: condition the next entry on the coin's last realized trades (memory log) | rDZs; TAREADME (memory log) | P flow trades rebuildable | PARTIAL | R217 NULL (book-level own-performance scaling hurt) | 2 | Per-coin version untested. |
| M039 | Position-aware risk scaling: tighten exposure when a large position meets a collapse-type state (MacroHFT conditional adapter) | PASTE 3C | P flow positions rebuildable | UNTESTED | - | 2 | Stop-style overlays already hurt (R208). Low prior. |
| M040 | Analog memory: retrieve nearest past states and their outcomes (MacroHFT key-value memory) | PASTE 3D | Y data/research feature bins | UNTESTED | - | 2 | Nearest-neighbour analog; many choices. Low prior. |
| M041 | ADWIN-style drift alarm that switches a flow book off (forecast-loss alarm on daily net) | ADP; SOURCES §4.8 | Y daily nets | UNTESTED | - | 2 | Daily stops were harmful (R208). Feature drift cannot show skill loss. |
| M042 | ML cross-sectional rankers (ridge, GBM, HGB + isotonic) on 13-50 features; old 390-cell megascan | OLD X12, X13, X29 (R161, R162, R142); XS (Cakici 2024); FRO | Y klines_1h, metrics_1h, fundingRate | UNTESTED | old R161 NULL (0 of 390); R162 NULL (rank IC 0.01-0.04); R142 NULL (holdout t -1.63); no registry row | 2 | Alpha sits in small illiquid coins (Cakici). High trial count. The leverage part of R142 is in the B group. |
| M043 | Walk-forward per-coin ML classifier retrained on rolling windows (FreqAI-style) | REELS_T (inferred) | Y klines_1h, metrics_1h | UNTESTED | - | 2 | Trial-heavy. Needs a frozen grammar first. |
| M044 | Meta-labelling: triple-barrier labels, purged, to filter flow-book entries | SIZ #3; ADP; SOURCES §4.8 | Y klines_1h; flow book | UNTESTED | - | 2 | SIZ: not recommended yet. Preprint evidence only. |
| M045 | Pairs trading within clusters: Engle-Granger, z-score entry 2, exit 0 | ALT #8 | Y klines_1h | UNTESTED | - | 2 | Crypto pairs lose after costs in recent work. Low prior. |
| M046 | Correlation-cluster rotation: long best, short worst cluster by 30 d return, hold 30 d | ALT #6 | Y klines_1h | UNTESTED | - | 2 | No crypto evidence. Low prior. |

## B. Blocked (UNTESTED / PARTIAL / BLOCKED)

| id | method | source | data held? | status | R-id/verdict | cheap | note |
|---|---|---|---|---|---|---|---|
| M047 | Basis-premium arbitrage (C09): short perp and buy spot when premium > round trip; exit at premium <= 0 or 72 h | CLAIMS C09; SOURCES §4.3 | P premium and funding held; spot alts not (binance_spot = BTC, ETH) | BLOCKED | - (carry R190/R191; prem R185 23%) | 2 | Blocker: spot klines for top-50 (carry_v1's cache not in this checkout). Same trade as carry with a new trigger. |
| M048 | OKX leg of C06: top-trader position vs account ratio (Rubik, ~55-60 d hourly), top_vs_crowd, 72 h slices | CLAIMS C06; SOURCES §2.2 | N OKX Rubik not held (small scrape) | PARTIAL | R205 NULL (Gate leg only) | 2 | Blocker: scrape. Window overlaps spent holdout. |
| M049 | Maker dip on zero-maker MEXC contracts: buy limit at close x (1 - sigma_24h), fill on trade-through, exit after 4 h | MEXC #1 | N MEXC history (fetch script written, not run) | PARTIAL | R193 NULL; R194 NULL (Binance version, long-alt beta) | 2 | Blocker: owner's yes for the MEXC history download. |
| M050 | Gate forward tests: top-vs-crowd and cascade/squeeze rules on Gate data after 2026-10-19 | MAP (routes); CLAIMS C06, C07 | P gate_1h ends ~2026-10-19; refetch needed | PARTIAL | R205 NULL; R206 NULL (archive, overlaps spent holdout) | 2 | Only new dates count. Gate adds nothing so far. |
| M051 | TradFi perp tracking check: do Binance TradFi perps track their underlying equity or commodity closes (H-OBB1) | rDZs (OpenBB); R216 | P perps held; reference closes not held | BLOCKED | R216 DATA_PASS did not check tracking | 2 | Needed before trusting R216's TradFi gross. |
| M052 | MEXC shadow-fill cost: side-specific book-walk cost at fixed notional around paper trades | NEXT #3; PERP | N timestamped MEXC depth (forward) | PARTIAL | R224 RUNNING (measurement; report 2026-11-03) | 3 | Shadow fill, not an executed fill. |
| M053 | Calibrated up-probability: logistic map of a frozen score; Brier vs past-only base rate; 365 prospective dates | CSZ; FCST; MKT | N frozen score (R227) and prospective dates | BLOCKED | - | 3 | Probability skill only, not a trade edge. |
| M054 | Kronos candle foundation model (R227 reserved) | REELS_T (inferred); DPA; PANEL §4 | N model weights ~300 MB; PyTorch | BLOCKED | R227 reserved; no PREREG | 3 | Owner's yes for weights (PANEL §4). Draft needs manifest, ranks, funding coverage, runner. |
| M055 | 15-minute taker-imbalance reversal: limit against the bar's taker side (C10; Kitron & Wengrowicz) | CLAIMS C10; SOURCES §4.1 | N 15 m klines (small download; owner's yes) | BLOCKED | R185 CONFIRMED (gross): tbi 1% replicate (1 h analog) | 2 | Paper: ~1.3 bp gross vs 5 bp round trip. |
| M056 | Cross-venue price dislocation: Binance vs MEXC price gap as a signal (Makarov & Schoar) | FRO | P MEXC cache ~22 d | BLOCKED | R215/R216 transport only | 2 | Blocker: MEXC history download. |
| M057 | Unlock short event rule (old R179): short D-7, cover at unlock day D, insiders/privateSale >= 1% of max supply | OLD E01, S1, X10 | N DefiLlama unlock calendar (owner's yes); Y klines_1h, fundingRate | BLOCKED | old R179 NON-NULL in-sample (4 of 4 gates); reg R181 CONFIRMED covers only the volume split | 2 | Old session read all of 2021-26: holdout not clean. Forward test (R180) is the clean one. |
| M058 | Two-sided market making with inventory skew and caps (Avellaneda-Stoikov; Hummingbot; Kalshi MM; old R168 mmprobe) | rDcX; REELS_T (Hummingbot, inferred); OLD E08, S6 | N quotes and queue data; live L1 recorder (owner's yes) | BLOCKED | old R168 pending, no result; R193/R194 NULL (directional limit entries) | 3 | Third-party A-S claim not checked in repo. R224 starts MEXC books 2026-11-03. |
| M059 | Hyperliquid vs Binance funding spread carry (old E02); old cross-venue carry (X28) | OLD E02, X28 | N Hyperliquid fundingHistory (~91 MB; owner's yes) | BLOCKED | old E02 UNCLEAR; old xvenue_carry +22%/yr 2021, +0.9%/yr 2024-26; no registry row | 2 | Hurdle 4.13% T-bill. Old 2026 gross +2.05%/yr. NULL likely. |
| M060 | Binance 'Will Delist' notice short, 1 h / 24 h (old E03, R167; Upbit delist X18) | OLD E03, X18 | N notice catalog (161 notices); owner's yes | BLOCKED | old E03 UNCLEAR (1 h clustered t 1.42 fails); no registry row | 2 | Hourly bars cannot see the few-second decay (old note). |
| M061 | Upbit listing notice short, 24 h, with 60-min delay (old E04, R165; long-side X15) | OLD E04, X15 | N Upbit notices (268) not held | BLOCKED | old E04 UNCLEAR (2026 sub-sample -155 bp); X15 NULL both venues; R188/R189 similar | 2 | Old 60-min-delay version +350 bp (t 2.23) is the archive test. |
| M062 | Bithumb/Bybit spot listing to long Binance perp (old R166) | OLD X17 | N notices not held | BLOCKED | old R166 NULL (Bithumb +103 bp, t 2.02, gate 2.24) | 2 | Similar family to R188/R189. |
| M063 | Copy-leader persistence (C02): 180 d eligibility, top 20 by 30 d PnL, next 7 d ROI; tradable positions | CLAIMS C02; HAND | P one 30 d snapshot; 180 d list not collected | BLOCKED | - | 3 | Forward collector needed (HAND). Survivor-biased. |
| M064 | Copy-crowd fade: trade against copied leads' net positions (C03); finfluencer contrarian (Kakhbod et al.) | CLAIMS C03; SOURCES §4.2 | N live-only positions | BLOCKED | R205 relation only | 3 | Visible positions are a small, self-selected set. |
| M065 | Hyperliquid top-trader persistence and mirror (C04) | CLAIMS C04; SOURCES §1.2 | P one day (2026-10-19) | BLOCKED | - | 3 | Needs ~30 days of snapshots. |
| M066 | Lead-trader PnL as beta times leverage (C21) | CLAIMS C21; SOURCES §2.1 | N position histories (4.5 months, survivors) not held | BLOCKED | - | 2 | Survivor-only backfill; one regime. |
| M067 | Entry-timing family from old chase/hybrid arms: entry vs random bar; pullback limit at half bar; early abort at 50% retrace | OLD X02, X03, X04 (R153-R156) | N old signal code (not in repo) | BLOCKED | old R153/154, R155, R156 NULL; R213 covers flow-book delay | 3 | Old pullback limit: chase D -36 bp at 24 h (t 2.18). |
| M068 | Taker long at a 4 h bar when >= 8 of 173 perps fire, 24 h hold (old R157) | OLD X05 | N firing rule not written in repo | BLOCKED | old R157 NULL borderline (OOS t 1.97 vs gate 2.0) | 2 | Firing rule must be written down first. |
| M069 | Pre-cascade positioning separates bounce from continuation (old F5) | OLD X06 | P Gate liquidations held; old cascade list not in repo | BLOCKED | old F5 NO SIGNAL (best p 0.023; family-wise 0.21); no registry row | 2 | Underpowered: 96 cascades. |
| M070 | Daily liquidation z-score fade on Coinalyze (old R158) | OLD X08 | N Coinalyze (not in repo); Gate version held | BLOCKED | old R158 NULL (H2 z>=3 -84 bp); R206 NULL (Gate, hourly) | 2 | Gate version is tested (R206). |
| M071 | Coinalyze crowding z-score, contrarian H2 (old R160) | OLD X11 | N Coinalyze (not in repo) | BLOCKED | old R160 NULL at gate (t 2.5); H2 recorded as a lead | 2 | Similar to C19 (A group); not the same rule. |
| M072 | Short 30 days before a 1% cliff unlock (old R159) | OLD X09 | N unlock calendar | BLOCKED | old R159 NULL (mean -4.25%, t -0.59); no registry row | 2 | Low prior. |
| M073 | Resting bid ladder during cascades (old U4 liqprov) | OLD X07 | N order-book depth in cascades | BLOCKED | old U4 TRAP (net -0.84% per rung); no registry row | 3 | The only positive rung is above the exchange's 5% cap. |
| M074 | Chart-pattern family: rangebounce, bouncewhen, bruteconf (old R171-R173; 2,671 combos) | OLD X21 | N rules not in repo | BLOCKED | old NULL (0 of 2,671 pass); family closed | 2 | Closed in the old session. Re-spec only with a new reason. |
| M075 | Recent-winner monthly walk-forward on grandgrid rules (old R174) | OLD X22; ADP | N grandgrid rules not in repo | BLOCKED | old R174 NULL (persistence ~0); R184 PLANNED | 2 | Overlaps battery_v1 (R184). |
| M076 | MoksNQ ICT method: video rules (old R176, four rules) | OLD X23 | N rules not written in repo; Y klines_1h | BLOCKED | old R176 NULL (A to D); similar R185 ICT detectors | 2 | Rules from a video; not in repo. |
| M077 | Session flow: who enters when, session and volume rules (old R177) | OLD X24 | N rules not in repo | BLOCKED | old R177 NULL (holdout 5 cells negative after 10 bp); similar R185 sessions | 2 | EU prev_down flips sign from discovery to holdout. |
| M078 | 138 frozen chartist and quant rules over 173 alts, 4 H (grandgrid, old X30) | OLD X30 | N rules not in repo | BLOCKED | old NULL; 3 rules pass screen, unverified; no registry row | 3 | Its 138 rules are trials not in the registry: count them if re-run. |
| M079 | Leverage up to x35 on alt perps with a confidence-score call sheet (old mandate) | OLD §6 #6, X29, X34; PERP | N margin and liquidation sim not built | BLOCKED | old x35 stop test: descriptive only | 2 | Needs margin/liquidation sim and the capital gate before any size. |
| M080 | Old E07: R153 SCATTERED-skip gate on chase_QUANT | OLD E07, S5 | N old repo rule | BLOCKED | old R153 verdict cut off; no registry row | 3 | Owner decides whether old repo files can be shared. |
| M081 | Signed aggressor flow, one definition, fixed horizon: (buy notional - sell notional) / total | NEXT #2; QH; POS | N aggTrades (historical needs owner's yes; REST holds 48 h) | BLOCKED | R226 NULL (unsigned only) | 3 | Forward capture, or an owner-approved download. |
| M082 | Quarter-hour opening order imbalance, :15/:30/:45 subset, 12 h outcome (C11) | CLAIMS C11; QH; CON §2 | N aggTrades | BLOCKED | - | 3 | Paper: ~0.5 bp at short horizons vs 5 bp taker. |
| M083 | Large-print scalping: enter with trades in the top 0.1% notional; 60 s and 300 s holds (C01) | CLAIMS C01; SOURCES §1.1 | N aggTrades (large; owner's yes) | BLOCKED | - | 3 | Sub-5-min edges 0.5-1.3 bp vs 5 bp cost (B studies). |
| M084 | Best-quote order-flow imbalance (Cont, Kukanov & Stoikov) | CON §2; SOURCES §4.1 | N bookTicker not archived; bookDepth coarse | BLOCKED | R185 coarse depth imbalance (30 coins): none found | 3 | R-squared ~2% at 100 ms (CON). |
| M085 | VPIN flow toxicity (volume-bucket imbalance) | CON §2 | N aggTrades | BLOCKED | - | 3 | Disputed as mechanical (Andersen & Bondarenko). |
| M086 | Cross-venue signed flow from 11 fiat markets (84 coins; Anastasopoulos et al.) | FRO | N multi-exchange trade data | BLOCKED | - | 3 | Cannot validate Binance ratios. |
| M087 | Queue-position fill model, queueing formulas, spoofing and iceberg detection (HftBacktest; old claim) | rDcX; CON §2 | N tick L2/L3 | BLOCKED | R193 trade-through model only | 3 | Hourly bars cannot resolve queues. |
| M088 | Sub-second latency and deterministic event replay (NautilusTrader) | rDZs; REELS_T | N tick data | BLOCKED | R213 tested 1-2 h delay only (costs 1-2%) | 3 | Hourly scale already measured. |
| M089 | MEXC open-interest and long/short recorder: poll ticker every 5 min (holdVol) | MEXC #4; MAP | N forward polling not running | BLOCKED | - | 3 | Needs 30 days before any PREREG. |
| M090 | MEXC next-funding-rate revision vs no-change forecast of the settled rate | NEXT #4 | N timestamped MEXC capture | BLOCKED | R190/R191 settled funding only | 3 | Forecast first; carry ledger only if it adds information. |
| M091 | Exchange-wallet netflow: net deposits to labelled exchange wallets | NEXT #5 | N on-chain wallet labels | BLOCKED | - | 3 | Source and coverage audit first (point-in-time labels). |
| M092 | Token-supply pressure, active addresses, holder concentration, Google-Trends attention (cross-section papers) | XS; MKT | N on-chain and search series | BLOCKED | - | 3 | Needs vintage-aware timestamps. |
| M093 | Market-cap size factor (Liu, Tsyvinski & Wu) | XS; ALT | N market cap and supply | BLOCKED | - | 3 | Also needed for the factor-zoo rules (Mercik et al.). |
| M094 | Macro-stress sensitivity lambda_m: react to CPI, rates, equity stress (MacroHFT) | PASTE 2, 4; MKT | N macro series (FRED/BLS) not held | BLOCKED | - | 3 | Needs vintage and release timestamps. |
| M095 | Equity-market stochastic correlation predicts crypto returns (Yae & Tian) | MKT | N equity index series | BLOCKED | - | 3 | Three assets, daily. Candidate only. |
| M096 | News and event feed leads price ('before it becomes news', 500+ feeds) | rDbW | N news archive | BLOCKED | - | 3 | Needs an owner-approved archive. |
| M097 | Geopolitical escalation and country-instability indices (World Monitor) | rDbW | N index archive | BLOCKED | - | 3 | No archive of the index. |
| M098 | Prediction-market prices (Polymarket, Kalshi) as signals | rDbW; rDcX | N prediction-market archive | BLOCKED | - | 3 | Owner-approved acquisition needed. |
| M099 | Option-surface slope and IV-based return or vol forecasts (Chen et al.; Atanasova et al.) | VOL | N option chains (DVOL index only) | BLOCKED | R209 VRP on DVOL (NULL) | 3 | DVOL history is not an option surface. |
| M100 | Weekly CFTC leveraged-money changes as BTC timing (Baur & Smales; Dunbar & Owusu-Amoako) | POS | N CFTC series not held; weekly release lag | BLOCKED | - | 2 | Does not validate Binance ratios or altcoin returns. |
| M101 | Rolling-window selection over a 1,043-signal family (Wang & Pang, StepM) | XS; ADP | P klines and metrics only; family not frozen | BLOCKED | - | 3 | Family must be frozen first (750,960 candidates). |
| M102 | TradingAgents LLM pipeline: analysts, bull/bear debate, trader, risk team, portfolio manager | rDZs; rDc4; TAREADME | N dated news, social and fundamentals archive; LLM calls | BLOCKED | - | 3 | Paper: Q1 2024, 3-5 US stocks (text and table differ), no costs listed (reel analyses). Authors' backtest only. |
| M103 | LLM sentiment screen: StockTwits, Reddit and headlines, stance counts | TAREADME; rDc4 | N social and news archive | BLOCKED | - | 3 | Crypto sentiment appears only in the README. |
| M104 | Fundamentals analyst: filed financials and intrinsic value | TAREADME | N (perps have no filings; on-chain not held) | BLOCKED | - | 3 | Not applicable to perpetuals. |
| M105 | Trading-R1: RL-trained LLM trader | TAREADME (news 2026-01) | N | BLOCKED | - | 3 | Technical report only linked; not opened here. |
| M106 | PPO RL trader vs buy-and-hold with costs (TensorTrade) | rDcX | P hourly bars held; policy grammar not frozen | BLOCKED | - | 3 | README claim: +$239 at 0% cost, -$650 at 0.1% (unverified). |
| M107 | Regime-specialist DDQN agents under a hyper-agent (MacroHFT) | PASTE 3B | P hourly bars; paper's LOB inputs not held | BLOCKED | - | 3 | Adds trials; needs a frozen grammar and compute. |
| M108 | Battery adaptive selection over a mined rule library (R184) | ADP; MAP | Y data | BLOCKED | R184 PLANNED, PENDING (draft PREREG disagrees with code on 10 points) | 2 | Draft not frozen. |
| M109 | Regime fracture landscape: objective over tau_a and lambda_m (drawdown, churn, conflict penalty) | PASTE 2, 4 | N (formulas absent from paste) | BLOCKED | - | 3 | Formulas are stripped; the paste calls it an interactive simulation, not evidence. |

## C. TESTED (registry rows)

| id | method | source | data held? | status | R-id/verdict | cheap | note |
|---|---|---|---|---|---|---|---|
| M110 | ICT detectors, gross: fair value gaps, order blocks, liquidity sweeps, market-structure states, premium/discount (OTE) | CON §1; MAP §1 | Y klines_1h | TESTED | R185 CONFIRMED (in-sample, gross): fvg 51%, ob 9%, sweep 57%, struct 41% replicate; below cost | 1 | Family level. Net cell tests: R186, R187 (NULL). |
| M111 | Previous-day high/low/close levels and PDH/PDL raid | CON §1 | Y klines_1h | TESTED | R185 CONFIRMED (gross): prevday 91%, raid 6/6; below cost | 1 | - |
| M112 | Asia range and true day open | CON §1 | Y klines_1h | TESTED | R185 CONFIRMED (gross): asia 71%, dayopen 79% | 1 | - |
| M113 | Kill zones and sessions (Asia, Europe, US open, afternoon, evening, weekend) | CON §1 | Y klines_1h | TESTED | R185 CONFIRMED (gross): Europe 60%, US open 49%, Asia 38%, US evening 9% | 1 | Conditional cells. |
| M114 | Market clocks: hour, weekday, US/EU/CME opens, FOMC, expiries, funding clock | CLAIMS C12; SOURCES §4.4 | Y klines_1h | TESTED | R185 CONFIRMED (gross): clock views pass nothing on their own | 1 | - |
| M115 | Oscillators and moving averages: RSI, Bollinger z, Donchian position, EMA ratio/cross, MA ribbon, ATR% | CON; TAREADME (RSI); MAP §1 | Y klines_1h | TESTED | R185 CONFIRMED (gross): rsi 71%, bbz 59%, donch 56%, ema_ratio 64%, ribbon 18%, atr 55% | 1 | Below cost per trade. |
| M116 | Volume z-score, taker-buy imbalance, funding level, premium index (cross-sectional) | CON §2; MAP §1 | Y klines_1h, fundingRate, premium | TESTED | R185 CONFIRMED (gross): volz 3%, tbi 1%, fund 0%, prem 23%; dead in 2024-25 | 1 | - |
| M117 | Raw return momentum and reversal, 1-168 h returns | MAP §1 | Y klines_1h | TESTED | R185 CONFIRMED (gross): ret 56%; excess below cost | 1 | - |
| M118 | OI vs price quadrant (OI up after a 24 h rise) | CON §2; MAP §1 | Y metrics_1h | TESTED | R185 CONFIRMED (gross): 69% replicate; OI adds little | 1 | - |
| M119 | Order-book depth imbalance at 1/2/5% (30 coins, 2023+) | CON §2; rDcX (OBI dashboard) | P bookDepth_1h (31 coins from 2023) | TESTED | R185 CONFIRMED (gross): none found (one year of discovery data) | 1 | The reel's 'OBI = bullish' dashboard maps here. |
| M120 | Regime-conditional cells: BTC up/down x trailing volatility above/below its 1 y median; tier and session groups | PASTE 3A (2 x 2 analogue) | Y klines_1h | TESTED | R185 CONFIRMED (gross): up+volatile 69%, up+calm 48%, down+calm 15% | 1 | The 2 x 2 analogue of the MacroHFT regime idea. Gross only. |
| M121 | Market timing: BTC trend and vol, dispersion, breadth | MAP §1; SIZ #7 | Y klines_1h | TESTED | R185 CONFIRMED (gross): breadth 67%, btc_ret 26%; R192 CONFIRMED: market lifts ~5% interactions | 1 | - |
| M122 | Crowd and top-trader views as context lifts on every signal | MAP §6 | Y metrics_1h | TESTED | R192 CONFIRMED (in-sample): crowd 85% (placebo 49%), market 71% (11%), flow 68% (9%) | 1 | - |
| M123 | Multi-timeframe contexts: 1 h signals under the coin's own 4 h/24 h state; exhaustion and dip-in-trend patterns | MAP §6; COV | Y klines_1h | TESTED | R195 CONFIRMED (gross): 54% replicate (placebo 7%); excess CCEs 431/232/131 | 1 | Books built on these pairs: NULL (R201, R204). |
| M124 | Context slice books: replicated context pairs as one book; slow 12-24 h pairs on holdout | MAP §6; COV | Y klines_1h | TESTED | R201 NULL (-32%/yr at 1x); R204 NULL (holdout -6.5%/yr) | 1 | - |
| M125 | Merges of atlas cells: additive, hysteresis, cost threshold, session pooling | MAP §2; COV | Y klines_1h | TESTED | R186 NULL (net -32.6%/yr); R187 NULL (FAIL) | 1 | Break-even 0.42-1.01x cost. |
| M126 | Flow book A: three 72 h flow cells as overlapping slices, universe-hedged | CON §2; MAP §4; SCB | Y metrics_1h, klines_1h | TESTED | R196 NULL (entry-only); R197 CONFIRMED (in-sample, +42.6%/yr t3.25); R198 NULL (holdout t1.22, not confirmed); R200 REGISTERED; R214, R215, R218, R221 RUNNING | 1 | MEXC replay +4.7% (R215, 18 days). Biggest open question. |
| M127 | top_vs_crowd alone (book B): short coins whose top traders are short against the crowd | MAP §4; SCB | Y metrics_1h | TESTED | R197 CONFIRMED (in-sample, t2.64); R198 NULL (holdout t2.72, not decided); R216 DATA_PASS (crypto-only holdout t2.74); R221 RUNNING decides | 1 | MEXC crypto replay -0.1% (R215). R200's replay gain was mostly TradFi (R216). |
| M128 | TradFi perps share of the flow book gross | R216; MAP §7 | Y klines_1h (TradFi symbols) | TESTED | R216 DATA_PASS: TradFi carry 49% of A replay gross; B replay all TradFi | 1 | Flag, not a rule. |
| M129 | Top-account headcount and whale-vs-top contrarian books | MAP §7; COV | Y metrics_1h | TESTED | R211 NULL (whale_vs_top = tvc, corr 0.96); R212 NULL (validation t 1.13) | 1 | - |
| M130 | X2: flow book A sized by agreement squared (k^2) | SIZ #5 | Y flow bins; daily nets | TESTED | R217 NULL (+0.15 / +0.29 / +0.45 Sharpe vs +0.3 bar) | 1 | - |
| M131 | Volatility target overlay on flow books | SIZ #2 | Y daily nets | TESTED | R217 NULL (holdout DD 47% to 27%, Sharpe flat); R225 RUNNING (forward) | 1 | Risk tool, not alpha. |
| M132 | Shrunk Kelly and own-performance scaling (book's own confidence) | SIZ #1, #6 | Y daily nets | TESTED | R217 NULL (both lower Sharpe) | 1 | - |
| M133 | Daily loss and profit limits on flow books (30 variants) | CLAIMS C17 | Y daily nets, flow trades | TESTED | R208 NULL (harmful: 30/30 variants worse in both windows) | 1 | - |
| M134 | Funding carry: short perp and long spot at trailing 72 h funding > 20% APR | SCB; HAND; CLAIMS | Y fundingRate, premium, klines; MEXC spot forward | TESTED | R190 CONFIRMED (in-sample, +12.7%/yr t3.80); R191 CONFIRMED (holdout +1.45%, t2.07); R220 RUNNING (MEXC replay ~0) | 1 | Only holdout-confirmed edge; economically small. |
| M135 | Funding-settlement capture: hold across a settlement when last rate beyond +/-0.20% | MEXC #2 | Y fundingRate, klines | TESTED | R223 NULL (net -38.5 bp per event, long side) | 1 | - |
| M136 | High market carry predicts BTC crashes (short BTC on top-decile carry) | CLAIMS C08 | Y fundingRate, klines | TESTED | R207 NULL (reversed; t -2.06 in-sample; holdout -3%) | 1 | - |
| M137 | Coinbase premium z-score (BTC, ETH) | CLAIMS C18 | Y coinbase, premium | TESTED | R210 NULL (holdout +0.7 bp/d, t 0.88) | 1 | - |
| M138 | Volatility risk premium: Deribit DVOL minus realized vol, as timing | CLAIMS C23 | Y deribit DVOL, klines | TESTED | R209 NULL (holdout +1.1 bp/d; 6 of 8 variants lose per registry, 7 of 8 per FINDINGS) | 1 | Registry and FINDINGS disagree on the count (EDGE_SCOREBOARD notes it). |
| M139 | Intraday time-series momentum: first hour predicts last hour (BTC) | CLAIMS C13 | Y klines_1h | TESTED | R203 NULL (net -11 to -14 bp/d) | 1 | - |
| M140 | Liquidation fade on Gate spikes; long cascades continue; short squeezes revert | CLAIMS C07 | P gate_1h (180 d) | TESTED | R206 NULL (h12 net -36 bp/d, t -1.96) | 1 | - |
| M141 | top_vs_crowd measured on Gate, traded on Binance (C06 Gate leg) | CLAIMS C06 | P gate_1h | TESTED | R205 NULL (Gate adds nothing; t 1.43) | 1 | Window overlaps spent holdout. |
| M142 | Big-coin lead-lag (seesaw): top-5 coins' last hour predicts alts; lead-lag and catch-up books | ALT #1 | Y klines_1h | TESTED | R219 NULL (gross 35 bp/d vs taker 370) | 1 | - |
| M143 | Low-beta sort: 90 d BTC beta, quintile, 7 d hold | ALT #2 | Y klines_1h | TESTED | R222 NULL (BETA +2.5 bp/d, t 0.48) | 1 | - |
| M144 | MAX lottery, both signs: 168 h max, residualised on volume, 7 d hold | ALT #4; XS | Y klines_1h | TESTED | R222 NULL (MAX_POS +3.0 bp/d, t 0.27; all six fail discovery) | 1 | - |
| M145 | Premium net of funding, cross-section: 168 h, 7 d hold | ALT #5 | Y premium, fundingRate | TESTED | R222 NULL (PREM -5.5 bp/d) | 1 | - |
| M146 | Cross-sectional 150 d momentum skipping the last 30 d (MOM control) | ALT #3 (control); COV | Y klines_1h | TESTED | R222 NULL (MOM +7.7 bp/d, t 1.23) | 1 | - |
| M147 | Weekly spot rotation: 28 d momentum top 3 with BTC gate (96 rules) | COV; QP | P six-coin spot cache | TESTED | R230 NULL (validation Sharpe 0.83 vs 1.11 passive) | 1 | - |
| M148 | Nine-horizon daily trend ensemble on six spot coins | QP §1 | P six-coin spot cache | TESTED | R229 NULL (Sharpe 1.261 vs 1.227 risk-matched; needs +0.15) | 1 | - |
| M149 | Partial execution of the spot trend target (half or quarter step) | QP §2 | P six-coin spot cache | TESTED | R231 NULL (paired -0.090 bp/d) | 1 | - |
| M150 | Monthly equal-weight reset vs buy-and-hold (spot) | QP §3 | P six-coin spot cache | TESTED | R232 NULL (Sharpe gain 0.088 < 0.15) | 1 | - |
| M151 | Static convex allocation among flow books A, B, X2 | COV; SCB | Y daily nets | TESTED | R228 NULL (validation Sharpe gain 0.007) | 1 | - |
| M152 | Trade count and mean print size as 72 h books | NEXT (block C); COV | P klines (count); no MEXC count | TESTED | R226 NULL (count vs quote volume corr 0.99) | 1 | - |
| M153 | Limit (maker) entries 1 sigma below the close (HLP-style liquidity provision, C05) | CLAIMS C05; MAP §3 | Y klines_1h | TESTED | R193 NULL (per trade +11 vs -10 bp; long-alt beta); R194 NULL (BTC-hedged -25%/yr) | 1 | - |
| M154 | Entry delay of 1-2 h on flow books (Codex timing finding) | MAP §7 | Y klines_1h | TESTED | R213 NULL (costs 1-2% of net; edge not front-loaded) | 1 | - |
| M155 | Listing fade: short new perps, 14 d returns | MEXC #3 | Y klines_1h (listing history) | TESTED | R188 NULL (negative every year, squeezes); R189 NULL (holdout -2.6%, t -0.78) | 1 | - |
| M156 | Unlock short, volume-ratio split: unlock USD over daily volume (top tercile) | SCB (original project) | N here (unlock data in original project) | TESTED | R181 CONFIRMED (in-sample, +5.84%, t 4.06); R180 ARMED (forward, not in repo) | 1 | Cannot be re-checked in this repo. |
| M157 | Rule search: 38 features, 1-to-3 conditions over 900 perps | reg R182 | Y klines_1h, metrics_1h | TESTED | R182 NULL (noise; 0 candidates) | 1 | - |
| M158 | Regime gate on flow books (trend x vol) and regime-wise mix (MacroHFT hyper-agent) | PASTE 3A-3B; SCB | Y daily nets (flow72_v1/v2/holdout, sizing_v1) | TESTED | R233 NULL: no gate selected (all books positive at 2x in every regime); MIX validation Sharpe 1.80 vs X2 1.68 (bar +0.15); holdout unread | 1 | Holdout unread for R233, but the flow-cell holdout is spent program-wide (R198). Any read is exploratory. |

## D. N/A: claims, tools and records with no testable mechanism

| id | method | source | data held? | status | R-id/verdict | cheap | note |
|---|---|---|---|---|---|---|---|
| M159 | Process claims: 'research desk first, then execution'; 'AI forecasts, optimizer sizes, engine executes'; 'paper-trade first' | rDZs; REELS_T | - | N/A | - | - | Already the lab's process: frozen PREREG, paper lanes, go_real gate. |
| M160 | Hosting claim: trading agents run 'inside Claude Code' | rDc4 | - | N/A | - | - | Not in the repo or on the product page (reel analysis). |
| M161 | Popularity as evidence: star counts (71k-112k), '#1 repository of the day' | rDZs; rDbW; rDc4 | - | N/A | - | - | Stars measure popularity, not returns. |
| M162 | Tier lists and hiring claims: 'what Jane Street, Optiver, Citadel want'; S/A/B tiers | rDcX | - | N/A | - | - | Creator opinion; no source. |
| M163 | Unidentified screens: 'Ripple 5pm' prediction-market book, 'Strategy Agents' diagram, trading dashboard | rDcX | - | N/A | - | - | No source named in the media. |
| M164 | Sales and funnels: courses (EUR 100-9,900), comment-gated guides, prop-firm promo, 'liquid prediction markets', Bitget '93% of copiers profitable' | SOURCES §1.1, §4.5; rDc4; rDcX; rDZs | - | N/A | - | - | Marketing or lead capture. |
| M165 | Tools without a testable rule: Paperclip (agent control, spend limits), OpenBB data platform, Vibe-Trading, kalshi-rs SDK | rDZs; rDcX; REELS_T | - | N/A | - | - | Operations or data tools. Data needs appear in the B group. |
| M166 | Priors from literature and anecdotes: base rates (under 1% of day traders; Topstep 16.8% pass), copy-trading raises risk-taking, single-trader records | CLAIMS C20; SOURCES §1.2, §4.5; OLD X33 | - | N/A | - | - | Use to set expectations, not as tests. |
| M167 | Validation tools and frameworks: DSR, SPA/White RC, CSCV/PBO, purged CV, LORD++, Giacomini-White, Narang/Chan/Harris, Hudson & Urquhart warning | CON §4; FRO; ADP; SOURCES §4.7 | - | N/A | - | - | Used to judge tests. Not trading methods. |
| M168 | Universe rule: rank MEXC coins by depth or open interest, not volume (wash trading; Cong et al.) | MEXC; SOURCES | - | N/A | - | - | Apply in the MEXC lanes. |
| M169 | Invalid or artefact results: C1 rpos_48 long-short (survivor artefact, X14); chartist arms (look-ahead, X31); on-chain (selection artefact, X32); speed-only 1-2 s effect (X16, not replicable) | OLD X14, X16, X31, X32 | - | N/A | old: superseded or invalid; no registry row | - | Kept on record so nobody re-runs them as new. |
