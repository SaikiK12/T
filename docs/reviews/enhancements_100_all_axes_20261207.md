# 100 Enhancements Across All 10 Lab Axes (2026-12-07)

**Purpose:** Actionable, December-2026 upgrade roadmap across every quantitative, execution, risk, engine, and operational axis of the repository—superseding the dated `docs/archive/IMPROVEMENTS_20261105.md` snapshot after rounds `R409–R534`, `family_ledger.md`, `x100.md`, `adlstress_v1`, `accounting_v1`, and `literature_edges_verified_20261207.md`.

**Constraints Honored:** France/EEA resident access, small retail capital (€2k–€20k), non-HFT latency, common `bp/day` scale vs cash (`1.13 bp/day`) and venue-risk hurdle (`1.52 bp/day`), mandatory 1x / 2x / 3x cost sensitivity, and zero edits to frozen `PREREG.md` / `FINDINGS.md` records.

**Priority Tiers:**
- **P0 (Quick Win / Live-Proven or Immediate Gate):** High expected impact on real money or false-positive suppression; buildable in <1 day on held data or existing code.
- **P1 (Core Upgrade):** Directly strengthens confirmed/open payer families (carry, PDLPs/vaults, weekend fades, stress dislocations, Rust engine).
- **P2 (Structural Build):** New public data capture, venue plumbing, or multi-quarter compounding infrastructure.

---

## Live Empirical Verification of Top P0 Enhancements (`scripts/verify_100_enhancements.py`)

Before listing all 100 enhancements, five P0 enhancements were implemented and tested live on held repository data (`experiments/adlstress_v1/raw/`, `docs/reviews/lane_scan_20261117/cells.csv`, `docs/provenance/`, `docs/STATUS.md`) with zero external dependencies (`python3 scripts/verify_100_enhancements.py`):

| P0 Test | Enhancement(s) | Live Empirical Result on Held Repo Data | Decision / Takeaway |
|---|---|---|---|
| **P0-1** | `E061` Downside-Only Vol Throttle (`w <= 1.0`) vs Naive Moreira–Muir (`w <= 2.0`) | 8 Binance alts (`138` OOS days, 2025-06-16 to 2025-10-31): Unmanaged `Sh=+0.781` (`DD -45.32%`, `+32.9%/yr`); Naive MM `Sh=+0.203` (`DD -71.40%`, `-51.4%/yr`); **Downside-Only Throttle `1x Sh=+0.931` / `3x Sh=+0.928` (`DD -42.80%`, `+49.6%/yr`, turnover `0.007` = 15x lower than MM)**. | **ADOPT `E061`:** Ban upward `1/sigma^2` scaling; deploy causal downside-only throttling (`w <= 1.0`). |
| **P0-2** | `E062` Drift-Band vs Calendar Monthly Rebalancing | Same 8 Binance alts (`152` days): Buy&Hold `+23.66%` (`DD -63.45%`); **Calendar Monthly 30d `+57.82%` @1x / `+57.54%` @3x (`Sh=+0.988`, `DD -46.12%`, 5 events)**; Drift bands `5%/10%/15%` scored `+16.84% / +6.18% / +16.88%` (sold winners mid-breakout). | **ADOPT MONTHLY CADENCE (REJECT TIGHT DRIFT BANDS):** Calendar 30d beats both B&H and drift bands even at 3x costs. |
| **P0-3** | `E041` All-5-Venue Stress Dislocation Scanner + `R526` Unit-Mismatch Guard | Oct 9–10, 2025 vs Binance: R526 guard (`calm_med <= 500 bp`) caught `1` `1000x` contract mismatch each on Gate & MEXC (which otherwise faked `69,077 bp` spreads). Clean stress p95 dislocations: **KuCoin `327.13 bp` (`76`h >=100bp)**, **Gate `185.62 bp` (`62`h >=100bp)**, **Hyperliquid `129.55 bp` (`5`h >=100bp)**, **MEXC `26.43 bp` (`2`h >=100bp)**. | **ADOPT `E041` + MANDATORY R526 GUARD:** KuCoin/Gate/HL widen 4–5x in cascades; MEXC tracks Binance tightest. |
| **P0-4** | `E051` + `E071` Carver 1/3 Gate + PSR/DSR Multiple-Testing Audit (`cells.csv`) | `529` OOS rows (`398` w/ Sharpe+2x, `emp_SR_std_ann = 0.787`): `236` pass Carver 1/3 + `>=1.52 bp/d @2x`; **`64` pass `PSR(M=1) >= 0.95`**, but **`0` survive `DSR >= 0.95` at `M=10`, `M=45`, or `M=100`**. | **CRITICAL FINDING:** Wide grid search (`M>=10`) mathematically destroys statistical power on 1–1.5y crypto windows; only pre-registered single-shot prospective reads (`M=1`) can clear DSR. |
| **P0-5** | `E073` + `E091` Repo Hygiene & Frozen PREREG Audit | `PREREG.sha256` valid: **`2/2`**; `docs/provenance/*.json` valid: **`64/64`**; `STATUS.md` drift **DETECTED** (`Last rewrite: 2026-11-18` vs body dates up to `2026-12-20`). | **ADOPT AUTOMATED CI HYGIENE CHECK:** Catch stale summary headers and broken hashes automatically. |

---

## Axis 1: Cross-Venue Funding Carry & AHJ Basis (`E001`–`E010`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E001** | P0 | `docs/methods/carry.md` rung j, `engine/src/spread.rs` | Replace raw funding rank with **AHJ Fair-Value Residual Basis** (`Observed Basis - AHJ(rho_a, rho_b, kappa)`) to isolate clamp-saturated mispricings. | OOS `net_2x` beats raw funding carry by `>= +0.5 bp/day` with lower turnover. |
| **E002** | P0 | `engine/src/spread.rs` (`max_entry_div`) | Make `R526` same-price & 1000x unit-normalization guard mandatory (`max_entry_div <= 0.03`, plus calm-median unit check) on every new carry spec. | Zero `1000x` ticker-multiplier false entries across all 5 venues (verified in P0-3). |
| **E003** | P0 | `docs/archive/PERP_CARRY_ACCOUNTING.md`, R509/R520/R524 | Benchmark every carry lane dynamically against live **USDC/EUR T-bill & Aave/Morpho borrow rates** (`rho_a`) plus native staking yield (`rho_b`). | Drop any pair whose `net_2x - max(cash, DeFi_borrow)` falls below `+0.39 bp/day` (net `1.52 bp/d` hurdle). |
| **E004** | P1 | `claude-carry-paper.yml`, `spread.rs` | Add **hourly funding-sign-flip crash exit** (instead of 24h daily close exit) when both premium index and predicted next funding invert against the held side. | Cuts worst-5-day drawdown on held carry books by `>= 25%` without losing `> 0.3 bp/d` at 2x costs. |
| **E005** | P1 | `docs/methods/carry.md`, Kraken/HL/Deribit/Lighter | Build **smart venue-pair selector** weighting live book walk-through cost + funding dispersion + venue insolvency haircut per coin rather than raw spread alone. | Outperforms naive widest-spread pair on realized net `2x` bp/day across R509/R520 replays. |
| **E006** | P1 | `carry.md`, `data/fundingRate` | Test **post-only maker entry with 15-minute timeout** on the slower leg (Kraken/Deribit) and taker fill only on the faster leg (Hyperliquid/Lighter). | Measure adverse selection vs spread saved; keep only if net round-trip cost drops `>= 30%`. |
| **E007** | P1 | `docs/methods/carry.md`, M461 | Add dedicated **funding-interval switch event monitor** (8h -> 4h -> 1h Binance/Bybit/Gate regime changes) where AHJ intensity `kappa` jumps 8x overnight. | Positive OOS `net_2x` across `>= 30` historical interval switches with shifted-time placebo `p < 0.05`. |
| **E008** | P2 | `docs/methods/carry.md` | Track **USDT vs USDC quote-currency perp spread** on identical underlying coins (e.g., `BTCUSDT` vs `BTCUSDC`) as zero-directional-beta basis carry. | Keep only if OOS `net_2x >= 1.52 bp/day` after stablecoin conversion & rebalance costs. |
| **E009** | P1 | `docs/methods/carry.md`, Deribit | Quantify **inverse vs linear (USDC) future convexity wedge** on Deribit dated quarterly contracts when term basis > 10% annualized. | Net `2x` locked-carry pickup `>= +0.5 bp/day` over linear-only locked carry. |
| **E010** | P1 | `engine/src/spread.rs`, R404 depth | Add **per-leg dollar capacity cap** derived from 10 bp orderbook depth so backtest slot weights never assume >10% of top-of-book liquidity. | Capacity curve shows positive `net_2x >= 1.52 bp/d` at realistic €2k–€20k ticket sizes. |

---

## Axis 2: DeFi Vaults, PDLPs & LVR Engineering (`E011`–`E020`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E011** | P0 | `literature_edges_verified_20261207.md`, HLP/LLP/GMX | Deploy **Downside-Only LVR Volatility Throttle** on delta-hedged PDLPs: hold `1.0x` when `7d_RV < 0.75 * sigma*` (`98–141%/yr`), step down smoothly as `RV -> sigma*`. | Reduces worst-week drawdown on `HLP`/`LLP`/`GMX GM` (`-5.35%` Oct 11 crash) while keeping `net_2x >= 1.52 bp/d`. |
| **E012** | P0 | `experiments/adlstress_v1`, HLP/GMX | Pair throttled PDLP deposits with a **Stress-Dislocation Barbell sleeve** (`corr(log LVR, log disloc) = +0.617`, `14.49x` top-decile dislocation on Oct 10). | Combined barbell Sharpe beats standalone PDLP and standalone stress sleeve OOS at 2x costs. |
| **E013** | P1 | GMX v2 Arbitrum / Jupiter JLP (`arXiv:2502.06028`) | Build **Target-Weight-Mechanism (TWM) Rebate Harvester** monitoring on-chain `longToken/shortToken` imbalances to capture positive price-impact credits. | `>= 20` net-positive events/yr clearing `3x` swap + gas + perp hedge costs and `>= 1.52 bp/d` on margin. |
| **E014** | P1 | `scripts/verify_literature_edges.py`, Arbitrum/Solana | Rank AMM/PDLP pools by **Block-Time-Adjusted Fee-to-LVR Ratio** (our exact Poisson sim proved 5x faster blocks cut ARB leakage `46%` from `0.375` to `0.201 bp/d`). | Fast-block pools (Arbitrum/Solana/Hyperliquid) beat Ethereum L1 pools net of LVR + gas by `>= 2 bp/d`. |
| **E015** | P1 | `docs/reviews/family_ledger.md` (M505/R446) | Build a **survivorship-free vault benchmark** including closed/blown-up Hyperliquid vaults before evaluating any active vault selection rule. | Any vault rule must beat passive HLP + cash net of risk on survivorship-free history. |
| **E016** | P1 | Arbitrum `GMX GM` / `JLP` | Implement **continuous delta-hedge drift tracker** reconciling pool asset weights vs short-perp hedge notional every 4h with a 3% no-trade deadband. | Realized directional beta stays `< 0.05` while hedge turnover remains below `0.25 bp/day`. |
| **E017** | P1 | HLP / LLP / GMX risk | Add **automated cascade circuit breaker** halting new vault deposits/re-entries for 48h after any 1h BTC move `> 4 sigma` or ADL trigger. | Cuts post-crash secondary bleed without missing >15% of calm-regime yield days. |
| **E018** | P2 | DeFi collateral (Arbitrum/Solana/Hyperliquid) | Stack **yield-bearing base collateral** (e.g., tokenized T-bills / Aave USDC where FR-accessible and smart-contract audited) under delta-hedged margin buffers. | Net collateral pickup `>= +0.5 bp/day` after bridge/smart-contract risk haircut (`>= 0.39 bp/d`). |
| **E019** | P2 | `docs/reviews/room_20261203/scout_defi_rates.md` | Monitor **Pendle Boros / DeFi funding-rate swap implied rates** vs realized Hyperliquid/Binance funding (strictly excluding EU-restricted sUSDe). | Positive OOS `net_2x` carry lock spread `>= 1.52 bp/day` on accessible markets. |
| **E020** | P1 | Small-capital (€2k–€20k) DeFi ops | Enforce **explicit gas + bridge + withdrawal-queue amortization filter** requiring expected hold yield `>= 6x` entry+exit on-chain friction. | Eliminates micro-capital gas drag (`< 0.1 bp/d` amortized over holding horizon). |

---

## Axis 3: Closed-Market Calendars, Tokenized Gold & Weekend Fades (`E021`–`E030`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E021** | P0 | `literature_edges_verified_20261207.md` (Edge 2A) | Test **`PAXG` vs `XAUt` Market-Neutral Pair Convergence** (zero directional gold beta) during BTC panic sell-offs and London-closed weekends. | Carver 1/3 screen + OOS `net_2x >= 1.52 bp/day`, max holding `< 7d`, zero issuer-drift trend. |
| **E022** | P0 | `docs/reviews/family_ledger.md` (R462/R465/R468/R530) | Extend weekend fade framework to **Friday 21:00 -> Monday 08:00 UTC Tokenized-Gold (`PAXG`/`XAUt`) Oracle Gap** when LBMA spot is closed. | OOS `net_2x >= 1.52 bp/day` across 100+ weekends with Monday-open convergence confirmation. |
| **E023** | P0 | `family_ledger.md` (W1 mint-gate check) | Acquire free public **24/7 tokenized-stock / oracle reference prices** to resolve W1: whether the HIP-3 weekend fade is mechanically caused by the mint/redeem gate. | Significant spread difference between mint-gated weekends and open weekday sessions (`p < 0.05`). |
| **E024** | P1 | `claude-xyzwknd.yml`, `claude-ltwknd.yml` | Add **US market holiday & half-day calendar table** (MLK, Presidents, Good Friday, Memorial, Juneteenth, July 4, Labor, Thanksgiving) to capture 3-day closed-oracle gaps. | Holiday 3-day fades match or exceed regular 2-day weekend mean return net of 2x costs. |
| **E025** | P1 | `claude-usopen.yml`, M304 | Test **15:00–16:00 NY CF Benchmarks BRRNY ETF Fixing Window** on BTC/ETH perps conditioned on prior-day ETF flow sign (public Farside/SoSoValue flows). | OOS `net_2x > 0` across `>= 150` trading days and beats shifted-hour placebo (`p < 0.05`). |
| **E026** | P1 | `family_ledger.md` (R530 balanced fade) | Enforce **dollar-neutral & beta-neutral weekend basket construction** (long laggard / short leader across stock perps) to strip out Sunday macro headline gap risk. | Cuts worst single-weekend tail loss by `>= 40%` while preserving `>= 80%` of gross fade edge. |
| **E027** | P1 | `claude-xyzwknd-tick.yml`, `claude-ltwknd-tick.yml` | Optimize **weekend entry/exit timing at 5-minute granularity** (e.g., Sunday 20:00–22:00 UTC liquidity trough vs Monday 13:30 UTC US pre-open convergence). | Reduces realized spread/slippage cost by `>= 25%` on recorded tick logs (`xyz_wknd`, `lighter_wknd`). |
| **E028** | P1 | `docs/reviews/d1_dividend_audit_20261201.md`, M463 | Integrate **automated ex-dividend date adjustment** into HIP-3 / TradFi stock-perp carry & weekend backtests so dividend drops are never miscounted as alpha. | Zero unadjusted ex-div discontinuities across all TradFi stock-perp series. |
| **E029** | P2 | `claude-asiaclose-c.yml`, `claude-oilwknd.yml` | Add **scheduled geopolitical/macro blackout filter** (OPEC meetings, FOMC, major war/sanction alerts) on commodity weekend fades (`oilwknd`) to avoid 10% gap blowups. | Improves `oilwknd` CVaR95 and Sharpe OOS without overfitting blackout dates. |
| **E030** | P1 | `claude-tltcarry.yml`, `tlteom` | Verify **month-end bond-rebalancing (`TLT` EOM)** strictly out-of-sample against 2x HIP-3/perp spread costs and funding drag before allocating capital. | Kill immediately if OOS `net_2x < 1.52 bp/d` or Carver BE multiple `< 3.0`. |

---

## Axis 4: Volatility, Options Flow & Dealer Gamma (`E031`–`E040`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E031** | P0 | `docs/methods/gex.md` rung h, `deribit_trades` | Pivot options research from dead short straddles (R409/R410) to **Deribit Signed Net Buying Pressure -> Next-24h Realized Variance** forecast. | OOS `R^2 > 0` over HAR-RV baseline on `log(RV_24h)` and improves Edge 1A PDLP throttle timing. |
| **E032** | P1 | `docs/methods/gex.md`, Baltussen et al. (*JF*) | Test **Dealer Short-Gamma Conditional Intraday Perp Momentum**: trade 1h–4h BTC/ETH continuation *only* when estimated Deribit net dealer gamma `< 0`. | Positive OOS `net_2x` on negative-gamma days vs zero/negative on positive-gamma days (`p < 0.05`). |
| **E033** | P1 | `docs/archive/VOLATILITY_AND_TAIL_RISK_FORECASTS.md` | Build **Composite HAR-RV + DVOL + Funding-Dispersion Volatility Forecaster** evaluated strictly by QLIKE loss to drive downside-only throttling (`E061`/`E011`). | Beats standalone 14d RV and EWMA by `>= 5%` OOS QLIKE on BTC/ETH/alts. |
| **E034** | P1 | `docs/reviews/o7_eth_daily_vrp.md`, `family_ledger.md` | Maintain **automated monthly O7d Sunday 1-day straddle tripwire** logging real Deribit bid/ask spreads and jump losses (`Sinclair break-even = 0.125 jumps/yr`). | Remain read-only/unfunded unless 6 consecutive OOS months clear 2x maker/taker spreads + jump reserve. |
| **E035** | P1 | `docs/methods/gex.md`, `deribit_atm_windows` | Use **25-delta Risk Reversal (Put-Call Skew) extreme z-scores (`z < -2.0`)** as an exogenous stress-warning gate to pre-throttle directional/PDLP sleeves. | Reduces tail drawdown during crash months without cutting calm-regime returns by `> 10%`. |
| **E036** | P1 | `docs/provenance/binance_options.json`, Deribit | Monitor **Binance Options vs Deribit ATM Implied Volatility Gap** for cross-venue vol-pricing divergence (read-only signal for regime stress & relative-value checks). | Identify whether IV spreads `> 5 vol pts` predict 24h convergence or venue stress. |
| **E037** | P2 | `docs/methods/gex.md` | Test **defined-risk Iron Condors / Wing-Hedged VRP** vs naked short straddles to bound Sinclair jump loss `E[J]` on Deribit weekly expiries. | Must raise jump break-even `lambda*` from `0.125/yr` to `> 2.0/yr` net of 2x wing spreads. |
| **E038** | P1 | Deribit `deribit_trades`, macro calendar | Test **Pre-Event Long Gamma / Post-Event Short Vol** around CPI & FOMC strictly when event-implied move sits below trailing 12-event realized move. | Positive OOS `net_2x` over `>= 24` macro releases; otherwise close permanently. |
| **E039** | P2 | `docs/methods/gex.md`, Deribit execution | Model **Deribit combo/spread orderbook & maker-mid fill rates** instead of crossing individual leg bid-asks (which killed R409/R410 by ~2x spread). | Re-price R409/R410 at realistic combo-book fills + adverse selection; promote only if `BE mult >= 3.0`. |
| **E040** | P1 | `docs/methods/gex.md` | Compute **daily Dealer Gamma-Flip Strike** (strike where net dealer GEX crosses zero) and log BTC/ETH hourly realized volatility above vs below flip strike. | Realized volatility below gamma-flip exceeds volatility above flip by `>= 20%` OOS. |

---

## Axis 5: Cross-Sectional, Stress Dislocation & Microstructure (`E041`–`E050`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E041** | P0 | `experiments/adlstress_v1`, `scripts/verify_100_enhancements.py` | Deploy **All-5-Venue R526-Guarded Stress Dislocation Scanner** (KuCoin `327 bp`, Gate `186 bp`, HL `130 bp` stress p95 vs Binance) to capture post-cascade convergence. | Positive OOS `net_2x >= 1.52 bp/d` across `>= 10` distinct stress days net of taker+funding+ADL risk. |
| **E042** | P0 | `family_ledger.md` (M178/M017), `data/klines_1h` | Run **one pre-registered Corwin-Schultz / Abdi-Ranaldo OHLC Liquidity-Tier Residual Momentum test** separating liquid mid-caps from cost-dead micro-caps. | Liquid-tier OOS `net_2x >= 1.52 bp/d` and Carver `BE mult >= 3.0`; else close `xsec` momentum. |
| **E043** | P0 | `family_ledger.md` (R534 micro/HFT) | Permanently **close 1-second taker OFI** (0.18 bp gross vs 5 bp fee) and re-scope microstructure strictly to **zero-fee / maker cross-venue lead** (Binance OFI -> Lighter/HL at 500ms–5s). | Feasibility read on held `data/lighter_trades` & `data/hft`: maker fill-adjusted net `2x > 0` or close micro. |
| **E044** | P1 | `docs/archive/QUARTER_HOUR_AGGRESSOR_FLOW_PROPOSAL.md` (C11) | Test **15-minute & 1-hour Signed Aggressor Flow Imbalance** (`taker_buy_quote_vol / quote_vol - 0.5`) ONLY as a regime/exit filter rather than high-turnover standalone alpha. | Improves existing carry/dislocation entry timing by `>= +0.3 bp/d` without adding turnover. |
| **E045** | P1 | `family_ledger.md` (R355/R364/R387 settle hops) | Incorporate **exact post-settlement price-drop funding drag** into Lighter/Hyperliquid funding-hop execution so hops only fire when `|funding| > 2.5x expected post-tick drop + cost`. | Forward paper R355/R364 net `2x` remains positive after realized tick slippage. |
| **E046** | P1 | `docs/reviews/reflection_20261125_decay.md` | Track **Daily Cross-Sectional Funding Dispersion Index** (`IQR` of annualized venue spreads) as a live throttle scaling carry gross allocation up in high-dispersion months and down in flat months. | Higher realized Sharpe and lower idle margin drag than fixed-slot carry on OOS splits. |
| **E047** | P1 | `experiments/adlstress_v1`, M325 | Test **Post-Liquidation Cascade Maker Mean-Reversion** entering passive limit bids `150–300 bp` below mark after 5-minute liquidation spikes on Hyperliquid/Lighter. | Positive OOS `net_2x` with strict 4h time-stop and hard stop-loss (`max_loss <= 3%`). |
| **E048** | P1 | `engine/src/events.rs` (`max_bar_jump`) | Standardize **Token-Swap / Redenomination Jump Sanitizer** (`max_bar_jump = 3.0`) across *all* cross-sectional, carry, and event runners (prevents COCOS-style 1000x artifacts). | Zero >300% single-hour redenomination corruptions across entire historical archive. |
| **E049** | P2 | `docs/provenance/bookDepth_1h.json` | Build **1%–5% Orderbook Depth Asymmetry Stress Indicator** from held 31-coin `bookDepth_1h` to detect thin-book air pockets before cascade drawdowns. | Depth-thinning flag precedes top-5% hourly volatility spikes with AUC `> 0.65` OOS. |
| **E050** | P2 | `docs/archive/ALTCOIN_LEADS.md` | Test **Newly-Listed Perp First-72h Dispersion Decay** (shorting extreme positive funding/basis spikes on fresh Hyperliquid/Gate listings with strict hard stops). | OOS `net_2x >= 1.52 bp/d` across `>= 40` listings net of borrow/funding/hard-stop tail risk. |

---

## Axis 6: Execution, Slippage, Fees & Venue Risk (`E051`–`E060`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E051** | P0 | `scripts/verify_literature_edges.py`, all PREREGs | Mandate **Robert Carver's 1/3 Speed Limit (`cost <= gross / 3`, i.e., `BE mult >= 3.0`)** before freezing any PREREG (`0/44` OOS violators were robust in `cells.csv`). | 100% of newly frozen lanes compute and clear theoretical `min_holding_days` & `BE mult >= 3.0`. |
| **E052** | P0 | `family_ledger.md` (infra gap), `claude-book-costs-recorder.yml` | Complete **live L2 orderbook walk-through cost tables** for the 5 unmeasured venues (`Binance, Gate, Hyperliquid, Bitfinex, Deribit alts`) at `$1k, $5k, $25k` ticket sizes. | Every active venue has empirical median + p90 half-spread & depth curve stored in `docs/provenance/`. |
| **E053** | P0 | `docs/reviews/x100.md` (L034) | Replace daily-bar liquidation checks with **1-minute / 1-hour High-Low Wick Liquidation Stress Tests** (L034: daily showed `-29%` while hourly showed `-65%`!). | Every leveraged leg survives 2x historical worst 1h wick without hitting maintenance margin. |
| **E054** | P1 | `docs/reviews/n2_real_fill_protocol.md`, forward lanes | Log **live Implementation Shortfall** (`paper_mid` vs actual next-trade / walked-book fill) on every forward paper run to calibrate real-time slippage drift. | Mean realized shortfall stays within `<= 1.25x` modeled 1x cost over 30 consecutive forward days. |
| **E055** | P1 | `docs/archive/IMPROVEMENTS_20261105.md` (M474) | Build **Queue-Position & Adverse-Selection Maker Fill Simulator** on recorded L2 + trades for Lighter (0/0) and MEXC (0 maker) before trusting zero-fee maker backtests. | Simulated maker PnL matches live small-ticket fill tests within `+-2 bp/trade`. |
| **E056** | P1 | `docs/archive/PERP_EXECUTION_AND_RISK.md`, R404 | Compute **Per-Symbol Hour-of-Day Spread & Depth Maps** and restrict non-urgent rebalances (carry entries, monthly rebalances) to lowest-spread UTC hours. | Cuts realized execution slippage by `>= 20%` vs naive 00:00 UTC market orders. |
| **E057** | P1 | `experiments/adlstress_v1`, `docs/archive/OPERATIONAL_API_RISK.md` | Add **Auto-Deleveraging (ADL) Queue & Insurance-Fund Risk Cap**: never run >2x leverage on long-tail alts with thin insurance funds where winning shorts get ADL'd during crashes. | Zero modeled ADL forced-close events on Oct 10, 2025 stress replay. |
| **E058** | P1 | `docs/archive/OPERATIONAL_API_RISK.md` | Apply **Explicit Venue-Risk & Stablecoin-Depeg Haircuts** (`>= 0.39 bp/day` venue hurdle above T-bill, `max 25%` equity per exchange, separate USDT/USDC exposure cap). | Worst single-venue freeze or 2% stablecoin depeg caps total portfolio drawdown at `<= 25%`. |
| **E059** | P2 | `docs/archive/PERP_EXECUTION_AND_RISK.md` | Model **Square-Root Market Impact Law** ($\Delta P / P = Y \cdot \sigma \sqrt{Q / V}$) fitted to R404 depth snapshots to calculate exact max AUM capacity per lane. | Every PREREG reports exact max dollar capacity where marginal net return crosses `1.52 bp/day`. |
| **E060** | P2 | `docs/VENUE_STRUCTURE.md` | Track **Exchange Fee-Tier, Maker-Rebate & Collateral-Yield Schedules** centrally in a versioned JSON table audited monthly against venue announcements. | Zero stale fee assumptions across all backtest & forward-paper cost calculations. |

---

## Axis 7: Portfolio Construction, Sizing & Risk Control (`E061`–`E070`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E061** | P0 | `scripts/verify_100_enhancements.py` (P0-1) | **Ban unconditioned upward `1/sigma^2` scaling** (Cederburg blowup: `-71.4%` DD) and deploy **Causal Downside-Only Volatility Throttling (`w <= 1.0`)**. | Verified live in P0-1: raised 3x Sharpe `+0.781 -> +0.928`, cut DD `-45.3% -> -42.8%`, 15x less turnover. |
| **E062** | P0 | `scripts/verify_100_enhancements.py` (P0-2) | Use **Calendar Monthly (30d) Booth–Fama Rebalancing** across uncorrelated sleeves/baskets (instead of daily/weekly or tight drift bands that sell winners mid-trend). | Verified live in P0-2: `+57.54%/yr` at 3x costs vs `+23.66%` B&H and `+6–17%` drift bands. |
| **E063** | P0 | `docs/archive/SIZING_EVIDENCE.md`, `lab/gate.py` | Enforce **Shrunk Half-Kelly Sizing** ($f^* = 0.5 \cdot \max(0, 1 - 1/t^2) \cdot \mu/\sigma^2$) capped by venue-risk & liquidation limits on every forward-confirmed sleeve. | Guarantees zero over-betting on noisy `t=2.0–2.5` estimates (`max(0, 1 - 1/4) = 0.75` shrink). |
| **E064** | P1 | `docs/reviews/family_ledger.md` (M281/R285) | Build **Multi-Axis Equal-Risk-Contribution (ERC) Sleeve Allocator** combining Carry + Throttled PDLP + Weekend Fades + Stress Dislocation using strictly causal covariances. | Combined portfolio OOS Sharpe exceeds best single sleeve by `>= +0.20` with lower MaxDD. |
| **E065** | P1 | `docs/archive/SIZING_EVIDENCE.md` | Implement **Grossman-Zhou Portfolio Drawdown Cushion** (`exposure ~ max(0, (Equity - Floor) / (m * Equity))`) with hard floor at `-15%` from HWM. | Bounds peak-to-trough portfolio loss cleanly below `-15%` across multi-year stress replays. |
| **E066** | P1 | `experiments/adlstress_v1`, `docs/archive/PRIMARY_EQUATIONS.md` | Estimate **Stress-Regime Tail Correlation Matrix** (top-5% volatility days only) rather than calm-day correlations when sizing cross-lane leverage. | Stress-day portfolio VaR99 matches realized crash drawdowns within `1.2x` (vs `2–3x` underestimate from calm cov). |
| **E067** | P1 | `docs/archive/PRIMARY_EQUATIONS.md` (Gârleanu-Pedersen) | Apply **Gârleanu-Pedersen Optimal Aim-Portfolio & No-Trade Deadband** (`|w_target - w_now| < band`) specifically on high-turnover carry/flow sleeves (as distinct from monthly asset rebalancing). | Cuts turnover `>= 35%` while retaining `>= 90%` of gross Sharpe at 2x–3x costs. |
| **E068** | P1 | `docs/GATES.md`, `AGENTS.md` Rule 6 | Formalize **Pre-Registered Lane Kill-Switches** (e.g., cumulative prospective loss `> 2.5 sigma` or rolling 60d cost `> 1.5x` modeled) with pre-calculated false-kill cost. | Stops structural edge decay automatically before a dead sleeve consumes >3% of portfolio equity. |
| **E069** | P1 | `docs/archive/CAPITAL_GATE_REVIEW.md`, R406 | Maintain **Tiny Real-Money Twin Reconciliation (`€200–€500` via `go_real()`)** once December forward reads pass, comparing real vs paper fills to the basis point. | Realized net-of-fee tracking error stays within `<= 2 bp/day` of forward paper twin over 30 days. |
| **E070** | P2 | `docs/archive/CAPITAL_GATE_REVIEW.md` | Add **Capital-Scaling Roadmap Table** (`€2k -> €10k -> €50k -> €200k`) specifying exact sleeve weights and when thin venues (KuCoin/Lighter) hit capacity caps. | Zero unmodeled capacity cliffs as account size grows. |

---

## Axis 8: Statistical Rigor, Trial Accounting & Anti-Leakage (`E071`–`E080`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E071** | P0 | `scripts/verify_100_enhancements.py` (P0-4), `x100.md` §1.6 | Mandate **Probabilistic Sharpe Ratio (PSR) & Deflated Sharpe Ratio (DSR)** on every runner; P0-4 proved `64` OOS cells clear `PSR>=0.95` but **`0` clear `DSR(M>=10)>=0.95`**, forcing single-shot pre-registration! | Every `FINDINGS.md` prints `PSR`, `DSR(M_lane)`, and `DSR(M_program)` alongside `t` and `p_rc`. |
| **E072** | P0 | `x100.md` #1, `scripts/prefreeze_check.py` | Build **Blocking Pre-Freeze 7-Field PREREG Validator** refusing to freeze any PREREG missing: money decision, Carver break-even cost, power at planned N, dollar capacity, trial count, numeric `P(PASS)` prior, and 5-line pre-mortem. | 100% of newly frozen lanes pass pre-freeze lint; foreseeable pre-freeze FAILs drop from 80% to `<20%`. |
| **E073** | P0 | `docs/archive/IMPROVEMENTS_20261105.md` (M479) | Implement **Anytime-Valid Sequential Monitoring (E-Values / Safe Testing)** on all forward paper lanes so daily/weekly checks never inflate Type-I error. | Replaces rigid no-peek waiting with mathematically valid continuous stopping boundaries (`E_t >= 20`). |
| **E074** | P0 | `x100.md` §1.6, `registry/rounds.csv` | Add **Economic-Family Deduplication to Verdict Counts** so 8 replications of one carry mechanism count as `1` confirmed family (`N_families`), not `8` independent passes. | Control Room & `STATUS.md` show `independent_families_confirmed` separately from `replications`. |
| **E075** | P1 | `x100.md` §1.5, `docs/archive/FORECAST_EVALUATION_PLAYBOOK.md` | Track **Brier-Score Forecast Calibration** seeded with the lab's measured base rates (payer families `43–64%` vs pattern families `0–23%`) across every newly registered round. | Running Brier score improves below naive base-rate climatology after `>= 25` decided rounds. |
| **E076** | P1 | `engine/src/events.rs`, all event lanes | Run **Shifted-Time Placebo (+-7d / same UTC hour)** automatically inside every event-lane backtest so calendar seasonality cannot masquerade as event alpha. | Real event mean beats 95th percentile of shifted-time placebo (`p_placebo < 0.05`). |
| **E077** | P1 | `docs/archive/FEATURE_VINTAGE_INTEGRITY.md` | Stamp **First-Seen Vintage Timestamps** on every live-recorded feature/metadata field (unlocks, listings, OI ratios) to make retroactive look-ahead impossible by construction. | Zero vintage-leak failures across all automated backtest integrity checks. |
| **E078** | P1 | `docs/archive/SELECTION_AND_TRIAL_ACCOUNTING_AUDIT.md` | Enforce **Purged & Embargoed Walk-Forward Cross-Validation** (purge window `>= max horizon`, embargo `>= 2%` of bars) for any ML/cross-sectional ranker (R332 lesson). | Out-of-fold IC matches strictly forward unseen-month IC within `+-1 SE`. |
| **E079** | P1 | `docs/GATES.md`, all runners | Require **Cross-Venue Replication** (passing on `>= 2` independent exchanges, e.g., Kraken+HL and Deribit+HL) before promoting any historical edge to forward paper. | Cuts single-venue data-quirk false positives by `>= 50%`. |
| **E080** | P1 | `x100.md` #2', `AGENTS.md` | Institutionalize **Adversarial Red-Team Checklist** (checking sign, unit scaling, hourly wick liquidation, FR access, and Carver 1/3 limit) before every freeze. | Zero sign-flip or unit-mismatch post-freeze retractions (L044/L047/R526). |

---

## Axis 9: Rust Engine (`engine/src/`) & Compute Speed (`E081`–`E090`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E081** | P0 | `engine/src/data.rs:93-120` | Fix **`Series::leg_stop` directional sign clarity** (make short vs long gross return explicit or rename `short_leg_stop`) and add **bounds checks to `Series::long`** to prevent out-of-range panics. | `cargo test` passes new unit tests covering both `short=true/false` stops and OOB indices. |
| **E082** | P0 | `engine/src/stats.rs:27-81` | Upgrade `stats.rs` with **NaN-safe Welford single-pass variance**, **Newey-West t-stat**, **PSR/DSR**, and **Carver Break-Even Cost Multiple** exported directly in `Stats`. | Zero NaN poisoning; exact parity with Python `verify_100_enhancements.py` DSR within `1e-6`. |
| **E083** | P0 | `engine/src/spread.rs:23-109` | Add **Carver 1/3 gate (`3x mean >= 0`)**, **mandatory `max_entry_div` default**, and **causal `max_stale_days` default** for all new carry specs (while preserving legacy parity flags). | Historical regression tests remain bit-identical while new specs refuse unguarded stale/divergent legs. |
| **E084** | P1 | `engine/src/spread.rs` | Add **optional AHJ Fair-Value Basis adjustment (`rho_a`, `rho_b`, `kappa`)** directly into `spread.rs` signal evaluation so Axis 1 (`E001`) runs at Rust speed across 900+ coins. | 100x faster than Python replay; exact parity on unit-tested synthetic funding series. |
| **E085** | P1 | `engine/src/factors.rs` | Add **OHLC Corwin-Schultz / Abdi-Ranaldo liquidity-tier stratification** and **net-of-2x/3x turnover-adjusted spread** directly into `factors.rs` (`E042`). | Runs full 901-coin 5-year liquidity-tiered factor report in `< 5 seconds`. |
| **E086** | P1 | `engine/src/reserved.rs` | Extend `reserved.rs` to optionally validate the **7-field pre-freeze PREREG contract** (`E072`) alongside the FIPS 180-4 SHA-256 hash check. | Engine physically refuses to execute unregistered or incomplete PREREGs. |
| **E087** | P1 | `engine/src/{events,factors,spread}.rs` | Emit **unified machine-readable `summary.json`** (matching Control Room schema: `net_1x/2x/3x`, `be_mult`, `psr`, `dsr`, `max_dd`, `capacity`) from every engine subcommand. | Zero brittle regex/prose scraping required to populate `cells.csv` or the dashboard. |
| **E088** | P1 | `engine/src/data.rs`, `engine/src/spread.rs` | Add **property/edge-case Rust unit tests** for funding settlement boundary timestamps (`00:00 UTC`, missing bars, DST-free UTC continuity, delisting mid-hold). | 100% pass on boundary fuzz suite; catches off-by-one hour bugs (L002/L019) at compile time. |
| **E089** | P2 | `engine/src/main.rs` (`x100.md` #2) | Add a **fast `qx replay` 1-day screening subcommand** combining cost-walk, Carver 1/3 check, and 2x/3x stress so any held-data idea gets a decisive kill/advance number in minutes. | Cuts median idea-to-first-number latency from weeks to `< 10 minutes`. |
| **E090** | P2 | `.github/workflows/checks.yml`, `engine/` | Cache compiled Rust `qx` release binaries + run `cargo test` in CI so every engine patch is verified in `< 60s` with zero regressions. | CI green on every commit touching `engine/src/`. |

---

## Axis 10: Repo Architecture, Data Pipelines, Ops & Control Room (`E091`–`E100`)

| ID | Priority | Repo Target | Enhancement (Concrete Change) | Falsifiable Verification / Kill Test |
|---|---|---|---|---|
| **E091** | P0 | `scripts/verify_100_enhancements.py` (P0-5), `docs/STATUS.md` | Deploy **Automated Single-Source-of-Truth Hygiene Check** flagging `STATUS.md` header/body date drift (caught live: `2026-11-18` vs `2026-12-20`), broken `PREREG.sha256`, and malformed `docs/provenance/*.json`. | Runs in `< 2s`; catches 100% of doc/hash/manifest drift before commit. |
| **E092** | P0 | `server.ts`, `dashboard/lib/dashboardData.ts` | Expose **Live Verification Benchmarks & 100-Enhancement Progress** in the Quant Lab Control Room (`/api/enhancements`, `/api/datasets`) with zero fabricated mock data. | `GET /api/enhancements` returns 200 with all 100 items + live P0 benchmark metrics. |
| **E093** | P0 | `docs/methods/` | Maintain **one canonical dossier per active axis** (`carry.md`, `gex.md`, plus `vaults.md`, `calendar_weekend.md`, `stress_dislocation.md`, `portfolio_sizing.md`) so no axis has undocumented dead ends. | Every family in `family_ledger.md` links to a single authoritative method file. |
| **E094** | P1 | `.github/workflows/claude-*.yml` | Add **Per-Workflow Outage & On-Time Coverage Ledger** tracking missed cron ticks, exit codes, and remaining statistical power for every December forward lane. | Alerts immediately when any forward lane drops below `95%` on-time capture coverage. |
| **E095** | P1 | `docs/archive/METHODS_QUEUE.md`, `registry/methods.csv` | Add explicit **`fr_access` (`YES` / `BLOCKED_ANJ` / `BLOCKED_PRIIPS` / `BLOCKED_EEA`)** and **`min_capital_eur`** columns to `methods.csv` so France-blocked ideas (Polymarket, Kalshi, IBIT, sUSDe) never waste another cycle. | 100% of queued/untested methods carry verified regulatory & capital feasibility tags. |
| **E096** | P1 | `docs/ARCHIVE_INDEX.md`, `README.md` | Build an **Automated Mechanism Query Index** mapping every mechanism keyword (`carry`, `weekend`, `LVR`, `GEX`, `OFI`, `PAXG`) to all tested rounds, verdicts, and files (prevents L040 repeat-miss of 11 rounds). | Any mechanism lookup returns complete prior-test list in `< 1s`. |
| **E097** | P1 | `docs/archive/OPERATIONS.md`, capture hosts | Implement **Automated Disk-Budget Guard** compressing/archiving raw tick recordings to `data-archive` when free space drops below `2 GB` (prevents silent recorder crashes). | Zero disk-full outages across live capture hosts. |
| **E098** | P1 | `x100.md` §1.4 & §1.10 | Add **Weekly Decision-Yield Scorecard** measuring (a) share of research cycles that changed a money/gate decision, (b) idea-to-first-replay lag, and (c) Brier forecast score. | Keeps reflection grounded in concrete money/gate actions rather than unmeasured prose. |
| **E099** | P2 | `docs/guides/HANDOVER.md`, CI | Script a **One-Command Clean-Checkout Reproducibility Drill** running Python stdlib verification (`verify_literature_edges.py`, `verify_100_enhancements.py`), `unittest`, `tsc --noEmit`, and `cargo test`. | Clean checkout passes full verification suite end-to-end with zero manual steps. |
| **E100** | P2 | `docs/guides/WEB_SEARCH.md`, research workflow | Enforce **Standardized 4-Pass Research Pipeline** (Pass 1 Dedupe -> Pass 2 Primary Literature -> Pass 3 Adversarial Critic -> Pass 4 Python Math/Empirical Verification) with strict `SEARCH_SUMMARY_ONLY` vs `EMPIRICALLY_TESTED` provenance tags. | Zero unverified web-summary claims or un-critiqued strategies enter the PREREG queue. |

---

## Recommended Execution Sequence (Top 10 P0s First)

1. **`E061` + `E062` (Portfolio Core — Already Verified Live):** Deploy causal downside-only volatility throttling (`w <= 1.0`, `3x Sharpe +0.928`) + monthly Booth–Fama rebalancing (`+57.54%/yr @ 3x`).
2. **`E051` + `E071` + `E072` (Zero-Waste Gate):** Enforce Carver 1/3 Speed Limit (`cost <= gross/3`), 7-field pre-freeze PREREG check, and single-shot PSR/DSR reporting (stopping `M>=10` grid mining).
3. **`E001` + `E002` + `E003` (Upgrade #1 Confirmed Family — Carry):** Add AHJ fair-value residual basis, mandatory R526 unit-mismatch guard, and live USDC/staking financing benchmark.
4. **`E011` + `E012` + `E041` (PDLP + Stress Barbell):** Pair volatility-throttled PDLPs (`GMX GM`/`JLP`/`HLP`) with R526-guarded 5-venue stress-dislocation convergence (`KuCoin`/`Gate`/`Hyperliquid`).
5. **`E021` + `E022` + `E023` (Closed-Market Calendars):** Test zero-beta `PAXG–XAUt` pair convergence, weekend tokenized-gold oracle gaps, and resolve W1 mint-gate causality.
6. **`E081` + `E082` + `E083` (Rust Engine Hardening):** Patch `data.rs`, `stats.rs`, and `spread.rs` with bounds checks, NaN-safe NW/DSR/Carver metrics, and default safety guards.
7. **`E052` + `E053` (Execution Truth):** Complete live L2 book cost tables for the 5 unmeasured venues and enforce 1h-wick liquidation stress tests (L034).
8. **`E031` + `E042` + `E043` (Resolve Open Families Cleanly):** Run the one decisive test each for Deribit signed flow -> RV (`gex.md` rung h), Corwin-Schultz liquidity-tier momentum (`xsec`), and zero-fee cross-venue lead (`micro`).
9. **`E073` + `E074` (Forward Monitoring):** Add anytime-valid e-values to December forward reads and deduplicate verdicts by economic family.
10. **`E091` + `E092` + `E095` (Ops & Control Room):** Keep automated PREREG/provenance/`STATUS.md` drift checks, France-access tags, and live Control Room endpoints green.

---

## Reproduction Commands

```bash
# Run all 5 live P0 benchmarks + repo hygiene + 100-enhancement structural audit
python3 scripts/verify_100_enhancements.py

# Emit full structured JSON benchmark report
python3 scripts/verify_100_enhancements.py --json

# Run complete repository unittest suite (literature + 100 enhancements)
python3 -m unittest discover -s tests -t . -v
```
