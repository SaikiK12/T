# Verified Literature & Quant-Book Edge Dossier (2026-12-07)

**Scope & Constraints:** France resident access (excludes ANJ/AMF-blocked prediction markets, EU-PRIIPs-blocked US spot ETFs, and EU/EEA-restricted yield stablecoins), small capital (€2k–€20k), non-HFT latency (minutes to days), common `bp/day` scale compared against cash (`1.13 bp/day`) and the venue-risk hurdle (`1.52 bp/day`), with mandatory 1x / 2x / 3x cost sensitivity.

**Verification Architecture (Honest Process Note):** This environment executes tool calls directly rather than spawning separate OS subagent processes. To achieve equivalent rigor without confirmation bias, work was split into four bounded, non-overlapping passes:
1. **Pass 1 — Repo Deduplication:** Audited `docs/guides/WEB_SEARCH.md`, `docs/archive/PRIMARY_EQUATIONS.md`, `docs/reviews/reading_chain_20261203.md`, `docs/reviews/room_20261125d/scout_prediction.md`, `docs/reviews/room_20261203/scout_crypto_plumbing.md`, and `docs/reviews/room_20261203/scout_defi_rates.md` to eliminate already-extracted papers and already-blocked venues.
2. **Pass 2 — Literature & Quant-Book Discovery (12 targeted web searches):** Surveyed 2024–2026 primary papers and foundational quant books (Carver, Sinclair, Ilmanen, Pedersen, Booth & Fama) across DeFi AMM/PDLP microstructure, perpetual no-arbitrage pricing, tokenized gold stress dislocations, options VRP / dealer gamma, and portfolio-level rebalancing/sizing.
3. **Pass 3 — Adversarial Critic Pass (5 targeted disconfirmation searches):** Explicitly hunted for out-of-sample failures, replication breakdowns, fee kills, exact arXiv IDs/constants, and France/EU access blocks (catching the **Cederburg et al. 2020 *JFE*** OOS refutation of Moreira–Muir volatility scaling and confirming France access blocks on Polymarket/Kalshi/IBIT/sUSDe).
4. **Pass 4 — Independent Mathematical & Live Empirical Verification (`scripts/verify_literature_edges.py` + `tests/test_literature_edges.py`):** Verified closed-form equations numerically and via first-principles Monte Carlo simulation, then tested four material claims empirically on held repository data (`docs/reviews/lane_scan_20261117/cells.csv` and `experiments/adlstress_v1/raw/`).

**Honesty on Source Reading (`docs/guides/WEB_SEARCH.md` & `AGENTS.md` Rule 7):** External papers and books in this dossier were consulted via web search summaries (`fetch_status = SEARCH_SUMMARY_ONLY`), not full PDF/book ingestion. No paper or book is claimed fully read; where an equation or claim is marked `MATHEMATICALLY_VERIFIED` or `EMPIRICALLY_TESTED`, that status applies strictly to our independent Python proof/simulation or held-data test in `scripts/verify_literature_edges.py`.

---

## 1. Executive Summary: What Survived vs. What the Critic Killed

| Rank / Status | Edge or Claim | Primary Source(s) | FR / €2k–€20k Access | Verification Outcome |
|---|---|---|---|---|
| **#1 ACTIONABLE** | **PDLP Target-Weight-Mechanism (TWM) Rebates & LVR Volatility-Regime Throttling** (GMX GM / Jupiter JLP / Hyperliquid HLP) | Chitra et al. (`arXiv:2502.06028`); Milionis, Moallemi & Roughgarden (`arXiv:2305.14604`) | **YES** (Arbitrum, Solana, Hyperliquid on-chain) | **MATHEMATICALLY_VERIFIED + EMPIRICALLY_TESTED:** Exact Poisson-block CPMM sim matches $\text{ARB}+\text{FEE}=\text{LVR}=\frac{1}{8}\sigma^2$ to `0.9989–1.0026x`; 3x vol spikes realized ARB **16.8x** (`0.375` $\to$ `6.306 bp/d`). Live Oct 9–10 2025 HL–Binance test (`n=94` coin-hours, 22 coins): `corr(log LVR, log disloc) = +0.617`; top-decile LVR hours have **`14.49x`** higher basis dislocation (`105.01` vs `7.25 bp`) — directly validating a **PDLP Volatility-Throttle + Stress-Dislocation Barbell**. |
| **#2 ACTIONABLE** | **Tokenized Gold (`PAXG` vs `XAUt`) Pair Convergence & Weekend Oracle Gap** | *MDPI FinTech* (2026) tracking study; DSE (2026) *"Tokenized Gold Under Stress"* | **YES** (24/7 DEX/CEX/perp, zero PRIIPs block) | **SEARCH_SUMMARY_ONLY (Mechanism Plausible, Needs Live Data):** Both are 1:1 claims on 1 troy oz physical gold, removing directional gold beta in the `PAXG–XAUt` pair while harvesting crypto-stress panic rotation and weekend London-close oracle gaps. |
| **#3 UPGRADE (`carry.md` rung j)** | **AHJ Fair-Value Interest-Term & Clamp-Band Perpetual Carry Filter** | Ackerer, Hugonnier & Jermann (`arXiv:2310.11771`); He et al. (2024–2026); Inan (2025/2026) | **YES** (Kraken, Hyperliquid, Lighter, Deribit) | **MATHEMATICALLY_VERIFIED:** Discrete AHJ formula converges monotonically to continuous limit ($\text{err} = 3.97\times 10^{-10}$). Quantifies exact no-arbitrage basis (`0.41 bp` BTC 8h vs `53.7 bp` clamped hard-to-borrow alts) so carry filters trade true dislocations outside the clamp band rather than raw funding noise. |
| **#4 UPGRADE (`gex.md` rung h)** | **Signed Deribit Option Flow $\to$ Volatility & Short-Gamma Intraday Feedback** | Sinclair (*Volatility Trading*); Ilmanen (*Expected Returns*); Alexander et al. (*JFM* 2024); Baltussen et al. (*JF*) | **YES** (Deribit read/exec) | **MATHEMATICALLY_VERIFIED (VRP Jump Kill):** At `IV=65%`, `RV=55%`, `gamma=0.25`, `2%/yr` liquidity drag leaves only **`0.274 bp/day`** net before jumps (break-even **`0.125` jumps/yr**). Explains why naive short straddles died (R409/R410) and redirects testing to signed net buying pressure $\to$ next-24h RV/IV (`gex.md` rung h) and negative-gamma conditional momentum. |
| **#5 PORTFOLIO RULE** | **Carver 1/3 Speed Limit Gate & Booth–Fama Multi-Axis Rebalancing Cadence** | Carver (*Systematic Trading*); Booth & Fama (1992) | **YES** (Universal lab pre-PREREG & portfolio rule) | **EMPIRICALLY_TESTED ON REPO DATA:** Across `n=309` OOS rows in `cells.csv`, **0.0%** (`0/44`) of Carver violators (`cost > gross/3`) are `robust` (`med_net2 = -7.334 bp/d`) vs **18.49%** (`49/265`) of passers (`med_net2 = +14.299 bp/d`). On 8 Binance alts (`152d`), Booth–Fama realized log-growth bonus is **`+49.41%/yr`** vs **`+50.54%/yr`** theory; **monthly 30d rebalancing (`+57.54%/yr` at 3x)** beats buy-and-hold (`+23.66%`) and daily/weekly rebalancing. |
| **CRITIC KILL #1** | **Naive Real-Time Moreira–Muir Volatility Scaling ($w_t \propto 1/\hat{\sigma}_{t-1}^2$)** | Moreira & Muir (2017 *JF*) vs **Cederburg et al. (2020 *JFE*)** | N/A | **CONTRADICTED_OOS (LIVE CONFIRMED):** On 8 Binance alts (`138` OOS days, 2025-06-16 to 2025-10-31), causal $1/\hat{\sigma}_{t-1}^2$ **cuts Sharpe from `+0.781` to `+0.203` (1x) / `+0.171` (3x)** and worsens MaxDD from `-45.32%` to **`-71.40%`** because calm pre-crash variance scales leverage to `2.0x` right into the Oct 10 crash. |
| **CRITIC KILL #2** | **Prediction Market FLB & NegRisk Arbitrage** (Polymarket / Kalshi) | Cardozo & Rivero-Wildemauwe (`arXiv:2609.12878`); Saguillo et al. (2025) | **BLOCKED (FR)** | **BLOCKED_FR_ACCESS (Deduped vs `scout_prediction.md`):** Real inefficiencies (`<10c` longshots lose `19.3c/$`, NegRisk multi-leg arb), but Polymarket is ANJ-blocked/close-only in France and Kalshi restricts France. Read-only benchmark only. |
| **CRITIC KILL #3** | **US Spot BTC ETF (`IBIT`) Options vs CME Futures Carry** (~2.58%/yr) | *Implied ETF Carry Rates* (`arXiv` 2026) | **BLOCKED (EU/Size)** | **BLOCKED_FR_ACCESS:** EU-PRIIPs restricts retail `IBIT` access and CME contract sizing exceeds €2k–€20k accounts. Useful only as confirmation of cross-rail segmentation and as motivation for M304 (15:00–16:00 NY BRRNY fix). |
| **CRITIC KILL #4** | **Crypto Size / Momentum Factors on Liquid Perps** | Liu, Tsyvinski & Wu (2022 *JF*); 2024–2026 OOS replications | YES (but cost-dead) | **CONTRADICTED_OOS (Cost-Killed):** OOS replications show alpha concentrates in illiquid micro-caps and turns negative above `100–125 bp` round-trip cost, consistent with the lab's R276/R282 null findings. |

---

## 2. Source Ledger (`docs/guides/WEB_SEARCH.md` Compliance)

| Source / Author(s) | Year / ID | `source_tier` | `fetch_status` | `verification` | Exact Scope Used |
|---|---|---|---|---|---|
| Chitra, Diamandis, Yusubov, Sheng et al. — *"Perpetual Demand Lending Pools"* | 2025 (`arXiv:2502.06028`) | `primary` | `SEARCH_SUMMARY_ONLY` | `UNVERIFIED` (text) / `EMPIRICALLY_TESTED` (regime logic) | PDLP formalization of GMX GM, JLP, HLP; Target Weight Mechanisms (TWMs) & delta-hedgeability |
| Milionis, Moallemi, Roughgarden & Zhang; Milionis, Moallemi & Roughgarden | 2022; 2023/2024 (`arXiv:2305.14604`) | `primary` | `SEARCH_SUMMARY_ONLY` | `MATHEMATICALLY_VERIFIED` + `EMPIRICALLY_TESTED` | $\text{LVR}=\frac{1}{8}\sigma^2$, $\text{ARB}\approx \text{LVR}\cdot P_{\text{trade}}$, $\text{FEE}\approx \text{LVR}\cdot(1-P_{\text{trade}})$ verified via exact Poisson-block CPMM sim |
| Ackerer, Hugonnier & Jermann — *"Perpetual Futures Pricing"* | 2023–2025 (`arXiv:2310.11771` / NBER 32936 / *Math. Finance*) | `primary` | `SEARCH_SUMMARY_ONLY` | `MATHEMATICALLY_VERIFIED` | Discrete & continuous no-arbitrage perpetual ratio $f_t/x_t$ and convergence check |
| He, Manela, Ross & von Wachter — *"Fundamentals of Perpetual Futures"* | 2024–2026 (`arXiv:2212.06888`) | `primary` | `SEARCH_SUMMARY_ONLY` | `DEDUPED_ALREADY_IN_LAB` | No-arbitrage clamp bounds (already in `docs/archive/PRIMARY_EQUATIONS.md`) |
| Inan — Double-AR Perpetual Funding Rate Predictability | 2025/2026 (CFE-CMStatistics) | `primary` | `SEARCH_SUMMARY_ONLY` | `UNVERIFIED` | Out-of-sample funding predictability on Binance/Bybit; needs own-data replication before PREREG |
| *MDPI FinTech* PAXG vs XAUt Tracking Accuracy; DSE *"Tokenized Gold Under Stress"* | 2026 | `primary` / `secondary` | `SEARCH_SUMMARY_ONLY` | `UNVERIFIED` | XAUt tighter spot gold tracking than PAXG; panic-rotation basis during BTC sell-offs |
| Robert Carver — *Systematic Trading*; *Advanced Futures Trading Strategies* | 2015 / 2023 | `practitioner` | `SEARCH_SUMMARY_ONLY` | `MATHEMATICALLY_VERIFIED` + `EMPIRICALLY_TESTED` | 1/3 Speed Limit ($c_{\text{SR}}\le \text{SR}_{\text{gross}}/3 \iff \text{BE mult}\ge 3.0$) tested on `cells.csv` |
| Booth & Fama — *"Diversification Returns and Asset Contributions"* | 1992 (*FAJ*) | `primary` | `SEARCH_SUMMARY_ONLY` | `MATHEMATICALLY_VERIFIED` + `EMPIRICALLY_TESTED` | $\Delta g \approx \frac{1}{2}(\sum w_i\sigma_i^2 - \sigma_p^2)$ verified via MC + 8-coin 2025 Binance series |
| Moreira & Muir (2017 *JF*) vs **Cederburg, O'Doherty, Wang & Yan (2020 *JFE*)** | 2017 / 2020 | `primary` | `SEARCH_SUMMARY_ONLY` | `CONTRADICTED_OOS` (Cederburg confirmed live) | Real-time causal $1/\hat{\sigma}^2$ scaling tested on 2025 Binance alts |
| Euan Sinclair (*Volatility Trading*); Antti Ilmanen (*Expected Returns*); Lasse Heje Pedersen (*Efficiently Inefficient*) | Books | `practitioner` / `primary` | `SEARCH_SUMMARY_ONLY` | `MATHEMATICALLY_VERIFIED` (VRP jump break-even) | VRP decomposition $\mathbb{E}[R]=\gamma\cdot\text{VRP}_t - \lambda\mathbb{E}[J] - c_{\text{liq}}$ |
| Carol Alexander et al. (*JFM* 2024); Guido Baltussen et al. (*JF*) | 2024 / 2021 | `primary` | `SEARCH_SUMMARY_ONLY` | `UNVERIFIED` | Deribit net buying pressure $\to$ volatility; dealer short-gamma intraday momentum feedback |
| Cardozo & Rivero-Wildemauwe (`arXiv:2609.12878`); Saguillo et al. (2025); Bürgi et al. (2025) | 2025–2026 | `primary` | `SEARCH_SUMMARY_ONLY` | `BLOCKED_FR_ACCESS` | Polymarket/Kalshi FLB & combinatorial arb (France restricted) |
| *Implied ETF Carry Rates and Limits of Arbitrage in Segmented Bitcoin Markets* | 2026 (`arXiv`) | `primary` | `SEARCH_SUMMARY_ONLY` | `BLOCKED_FR_ACCESS` | CME minus IBIT options ~2.58%/yr wedge (EU-PRIIPs + CME margin blocked) |

---

## 3. Live Mathematical & Empirical Verification Results

All numbers below were generated verbatim by `python3 scripts/verify_literature_edges.py` and checked by `python3 -m unittest discover -s tests -t . -v` (**9/9 tests PASS**).

### 3.1 Independent Mathematical Verifiers (Section A)

1. **Ackerer–Hugonnier–Jermann (`arXiv:2310.11771`) Perpetual Pricing:**
   - Discrete formula: $f_t / x_t = \frac{K(1+r_b)}{K(1+r_b)-(r_a-r_b)}$; continuous limit: $f_t/x_t = \frac{\kappa}{\kappa - (\rho_a-\rho_b)}$.
   - Monotonic convergence across step refinements `12 -> 365 -> 1,095 -> 8,760 -> 87,600` steps/yr; fine-grid absolute error = **`3.97e-10`**.
   - Regime calibration:
     - `BTC_Binance_8h_unclamped` ($\rho_a=4.5\%, \rho_b=0\%, \kappa=1095/\text{yr}$): fair basis = **`+0.411 bp`**, implied carry = **`1.233 bp/day`**.
     - `ETH_Staked_Binance_8h` ($\rho_a=4.5\%, \rho_b=3.2\%, \kappa=1095/\text{yr}$): fair basis = **`+0.119 bp`**, implied carry = **`0.356 bp/day`**.
     - `Alt_HardToBorrow_Clamped` ($\rho_a=4.5\%, \rho_b=-15\%, \kappa=36.5/\text{yr}$): fair basis = **`+53.71 bp`**, implied carry = **`5.343 bp/day`**.
     - `Slow_Funding_Stress` ($\rho_a=8.0\%, \rho_b=-10\%, \kappa=6.0/\text{yr}$): fair basis = **`+309.28 bp`**, implied carry = **`4.932 bp/day`**.

2. **Milionis–Moallemi–Roughgarden (`arXiv:2305.14604`) Exact Poisson-Block CPMM Simulation:**
   - Frictionless LVR = $\frac{1}{8}\sigma^2$. Exact discrete Poisson-block arbitrage simulation confirms **$\text{ARB} \approx \text{LVR}\cdot P_{\text{trade}}$** and **$\text{ARB}+\text{FEE} \approx \text{LVR}$** to $<0.6\%$:

| Simulation Regime | $\sigma_{\text{ann}}$ | Fee | Block $\Delta t$ | Frictionless LVR | Sim ARB | Sim FEE | $P_{\text{trade}}$ | $(\text{ARB}+\text{FEE})/\text{LVR}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero-fee baseline | 60% | 0 bp | 120s | `1.233 bp/d` | `1.232 bp/d` | `0.000 bp/d` | `1.000` | `0.9989` |
| Fee 30bp, 300s block | 60% | 30 bp | 300s | `1.233 bp/d` | `0.375 bp/d` | `0.858 bp/d` | `0.303` | `1.0002` |
| Fee 30bp, **60s block (5x faster)** | 60% | 30 bp | 60s | `1.233 bp/d` | **`0.201 bp/d`** | `1.032 bp/d` | `0.163` | `1.0004` |
| **Stress 3x vol**, 30bp, 300s | **180%** | 30 bp | 300s | **`11.096 bp/d`** (9.0x) | **`6.306 bp/d`** (**16.8x**) | `4.819 bp/d` | `0.566` | `1.0026` |

   - **Break-even frictionless volatility $\sigma^* = \sqrt{8 \cdot \text{FeeAPY}}$:**
     - `HLP_target_12pct` (`3.288 bp/d`): $\sigma^* = \mathbf{97.98\%}/\text{yr}$ (`5.13%/day`)
     - `GMX_GM_calm_15pct` (`4.110 bp/d`): $\sigma^* = \mathbf{109.54\%}/\text{yr}$ (`5.73%/day`)
     - `Uniswap_v3_30bp_20pct` (`5.479 bp/d`): $\sigma^* = \mathbf{126.49\%}/\text{yr}$ (`6.62%/day`)
     - `JLP_mid_25pct` (`6.849 bp/d`): $\sigma^* = \mathbf{141.42\%}/\text{yr}$ (`7.40%/day`)
   - **Key Insight:** Under fees, a 3x volatility spike raises frictionless LVR **9x**, but simultaneously expands $P_{\text{trade}}$ (`0.303 -> 0.566`), causing actual LP adverse selection (`ARB`) to explode **16.8x**! That non-linear cliff is why unthrottled vaults suffer sudden multi-month givebacks in cascade regimes.

3. **Booth–Fama (1992) Monte Carlo Identity (`n=4` uncorrelated assets, $\sigma=60\%$):**
   - Theoretical $\Delta g = \frac{1}{2}(\sum w_i\sigma_i^2 - \sigma_p^2) = \mathbf{0.1350/\text{yr}}$ (`3.699 bp/day`) vs simulated **`0.1349/yr`** (relative error **`0.07%`**). Mean daily one-way turnover = `1.085%`, giving break-even daily one-way fee = `341 bp` under iid returns (though serial momentum/mean-reversion changes optimal cadence in real crypto — see Section 3.2.3).

4. **Sinclair (*Volatility Trading*) VRP Jump Break-Even:**
   - With `IV=65%`, `E[RV]=55%`, `gamma=0.25`, `liquidity drag=2%/yr`, `E[Jump]=8%`: gross VRP = `3.0%/yr`, net before jumps = **`0.274 bp/day`**, and break-even jump frequency = **`0.125 jumps/year`** (one 8% unhedged jump every 8 years wipes out all net carry). Explains R409/R410 failure mathematically.

---

### 3.2 Live Empirical Tests on Held Repository Data (Section B)

#### Test B1: Robert Carver's 1/3 Speed Limit (`cost <= gross / 3`, i.e., `BE multiple >= 3.0`) on `docs/reviews/lane_scan_20261117/cells.csv`
Algebraically, Carver's rule $c_{\text{SR}} \le \text{SR}_{\text{gross}}/3$ is identical to requiring a `>= 3.0x` break-even cost multiple (`net_3x >= 0`). Tested across all rows in `cells.csv` (`2,059` total rows; `309` OOS rows and `469` IS rows with positive gross return and computable cost):

| Cohort (`cells.csv`) | `n` | `robust` % | `cost_killed` % | `net_2x >= 1.52 bp/d` % | Median `net_1x` | Median `net_2x` | Mean `net_2x` |
|---|---:|---:|---:|---:|---:|---:|---:|
| **OOS PASS** (`cost <= gross/3`) | 265 | **18.49%** | **0.00%** | **99.25%** | `+16.422 bp/d` | **`+14.299 bp/d`** | `+15.751 bp/d` |
| **OOS FAIL** (`cost > gross/3`) | 44 | **0.00%** | **15.91%** | **6.82%** | `-0.671 bp/d` | **`-7.334 bp/d`** | `-17.010 bp/d` |
| **IS PASS** (`cost <= gross/3`) | 332 | **24.40%** | **0.00%** | **83.13%** | `+3.754 bp/d` | **`+3.354 bp/d`** | `+5.272 bp/d` |
| **IS FAIL** (`cost > gross/3`) | 137 | **6.57%** | **23.36%** | **5.11%** | `+0.292 bp/d` | **`-3.787 bp/d`** | `-18.652 bp/d` |

*Caveat on paired IS$\to$OOS rows (`n=382`):* Only `3` paired rows violated Carver IS and still ran OOS because the lab already screened out high-cost candidates prior to holdout. On the full `309`-row OOS corpus, **not a single strategy violating Carver's 1/3 rule achieved `robust` status (`0/44`)**. **Verdict:** Adopt Carver's 1/3 Speed Limit (`cost_bp_day <= gross_bp_day / 3`, i.e., `min_holding_days = 365 / ((SR_gross/3) / (cost_rt / sigma))`) as a mandatory zero-compute pre-PREREG kill filter.

#### Test B2: Moreira–Muir (2017 *JF*) vs. Cederburg et al. (2020 *JFE*) Real-Time Volatility Scaling
Tested on the 8 multi-month Binance altcoins held in `experiments/adlstress_v1/raw/binance/` (`AIOT, BNT, CVC, ENS, INJ, REZ, RIF, TUT`; strictly causal 14-day realized variance, causal expanding-median calibration so target leverage averages `1.0x`, capped at `2.0x`, `138` OOS days `2025-06-16` to `2025-10-31`, one-way costs `5 / 10 / 15 bp`):

| Strategy | 1x (5bp) Sharpe | 2x (10bp) Sharpe | 3x (15bp) Sharpe | 1x Geom Ann | 1x Max DD | Daily Turnover |
|---|---:|---:|---:|---:|---:|---:|
| **Unmanaged Equal-Weight** | **`+0.781`** | **`+0.781`** | **`+0.781`** | **`+32.90%`** | **`-45.32%`** | `0.0000` |
| **Moreira–Muir (`1 / sigma^2`)** | `+0.203` | `+0.187` | `+0.171` | `-51.37%` | **`-71.40%`** | `0.1044` |
| **Inverse-Vol (`1 / sigma`)** | `+0.279` | `+0.267` | `+0.256` | `-37.26%` | **`-64.86%`** | `0.0678` |

**Verdict (CRITIC WIN):** Cederburg et al.'s (2020) real-time critique is **decisively confirmed**. Calm volatility prior to the October 10, 2025 crash caused causal inverse-variance scaling to lever up to `2.0x` directly into the liquidation cascade, slashing Sharpe by `0.58` and deepening MaxDD by `26` percentage points. **Do NOT deploy unconditioned inverse-variance leverage scaling on crypto directional books** (only use *downside-only* volatility throttling — scaling *below* `1.0x`, never levering *above* `1.0x` on quiet regimes!).

#### Test B3: Booth–Fama (1992) Diversification / Rebalancing Return on 2025 Binance Alts
Tested across the same 8 overlapping Binance coins (`152` days, `2025-06-01` to `2025-10-31`; average individual annualized variance = `1.6565`, equal-weight portfolio variance = `0.6458`):
- **Exact Booth–Fama Log-Growth Identity:**
  - Average individual coin log-growth ($\sum w_i g_i^{\text{log}}$): **`-38.76%/yr`**
  - Daily-rebalanced equal-weight log-growth ($g_p^{\text{log}}$): **`+10.65%/yr`**
  - **Realized Diversification Bonus:** **`+49.41%/yr` (`+13.536 bp/day`)** vs **Theory $\frac{1}{2}(\overline{\sigma_i^2} - \sigma_p^2)$ = `+50.54%/yr` (`+13.846 bp/day`)** (within **2.2%** on real crypto data!).
- **Cadence & 1x/2x/3x Cost Sensitivity (Simple Annualized Geometric Return):**

| Cadence | 0x Cost | 1x (5bp) | 2x (10bp) | 3x (15bp) | 1x Sharpe | 1x Max DD | Daily Turnover |
|---|---:|---:|---:|---:|---:|---:|---:|
| Buy & Hold (drifting) | `+23.66%` | `+23.66%` | `+23.66%` | `+23.66%` | `+0.727` | `-63.45%` | `0.0000` |
| Daily Rebalance (1d) | `+11.23%` | `+10.93%` | `+10.63%` | `+10.33%` | `+0.553` | `-45.34%` | `0.0148` |
| Weekly Rebalance (7d) | `+5.04%` | `+4.93%` | `+4.83%` | `+4.73%` | `+0.485` | `-46.48%` | `0.0056` |
| **Monthly Rebalance (30d)** | **`+57.95%`** | **`+57.82%`** | **`+57.68%`** | **`+57.54%`** | **`+0.988`** | **`-46.12%`** | `0.0046` |

**Verdict:** Rebalancing captures massive variance-reduction compounding (`+49.4%/yr` vs holding single coins), **and cadence matters**: short-term crypto momentum penalized daily/weekly rebalancing relative to buy-and-hold, whereas **monthly (30d) rebalancing** captured both variance reduction and short-horizon momentum, beating buy-and-hold by `+33.88%/yr` even at **3x costs** (`15 bp`/side) while cutting MaxDD from `-63.45%` to `-46.12%`. Apply monthly/band-triggered rebalancing across the lab's uncorrelated sleeves (Vaults + Book B + Weekend Fades + Stress Dislocation).

#### Test B4: MMR Implied LVR ($\frac{1}{8}\sigma^2$) vs. Hyperliquid–Binance Cross-Venue Dislocation (Oct 9–10, 2025)
Tested across all **`22`** overlapping coins (`94` aligned coin-hours in `experiments/adlstress_v1/raw/{hyperliquid,binance}`):
- **Calm Baseline (Oct 09, `n=46`):** Median implied LVR = `2.19 bp/d` (mean `5.19 bp/d`); median HL–BN dislocation = `7.47 bp`, p95 = **`24.30 bp`**.
- **Stress Cascade (Oct 10, `n=48`):** Median implied LVR = `2.95 bp/d`, **mean implied LVR = `975.08 bp/d` (`188x` spike)**; p95 HL–BN dislocation = **`129.55 bp` (`5.3x` spike)**.
- **Direct Cross-Regime Coupling:** `corr(log(1 + LVR), log(1 + disloc)) = +0.617`. Bottom-half LVR hours have median HL–BN dislocation **`7.25 bp`** vs top-decile LVR hours **`105.01 bp`** — a **`14.49x`** regime jump.
- **Verdict:** The exact high-$\sigma^2$ hours that destroy AMM/PDLP LPs via LVR are the exact hours where Hyperliquid–Binance cross-venue basis dislocation widens 14x. Pairing a **volatility-throttled PDLP sleeve** with a **stress-dislocation sleeve** creates a structural anti-correlated barbell.

---

## 4. Ranked Actionable Edge Cards (Ready for Next PREREG Lanes)

### Edge Card 1 — PDLP Target-Weight-Mechanism (TWM) Rebates & Volatility-Throttled Hedged Vaults
- **Payer / Mechanism:** Perpetual Demand Lending Pools (`GMX v2 GM` on Arbitrum, `Jupiter JLP` on Solana, `Hyperliquid HLP`) formalize liquidity provisioning with PID-like Target Weight Mechanisms (`arXiv:2502.06028`) that explicitly pay fee discounts/rebates when arbitrageurs swap/mint in the direction that restores target asset/stablecoin ratios, while pool LPs earn fee flow minus adverse selection ($\text{LVR}\cdot P_{\text{trade}}$).
- **Two Concrete Sub-Strategies:**
  1. **1A (Downside-Only Vol Throttle on Hedged PDLPs):** Hold delta-hedged `GMX GM` / `JLP` / `HLP` in calm regimes (`realized_7d_vol < 0.75 * sigma*`); step down LP weight (never lever above `1.0x`) when realized volatility approaches break-even $\sigma^*$ (`98–141%/yr`), rotating released margin into stress-dislocation convergence.
  2. **1B (TWM Weight-Deviation Rebate Harvester):** Monitor on-chain `GMX v2` pool imbalance ratios (`longToken / shortToken` vs `50/50` target) and `JLP` target weights; execute low-slippage rebalancing swaps/mint-redeems only when TWM rebate + price-impact credit exceeds swap fee + gas + hedge cost (`1x/2x/3x`).
- **France & Capital Feasibility:** 100% on-chain (Arbitrum / Solana / Hyperliquid), works cleanly at €2k–€20k (gas `< $0.05` on Arbitrum/Solana).
- **Public Data Needed:** Arbitrum `GMX v2` subgraph / contract state snapshots (pool balances, `priceImpactFactor`, `fundingFactor`), Solana `JLP` AUM/weight snapshots, paired with hourly CEX/Hyperliquid perp closes.
- **Falsifiable Kill Test:** (1A) Does downside-only vol throttling improve OOS Sharpe and reduce worst-week drawdown on `HLP`/`LLP`/`GMX GM` net of 2x entry/exit & hedge costs without dropping net carry below `1.52 bp/day`? (1B) Are net-of-3x-cost positive TWM rebate events frequent enough (`>= 20/yr`) and large enough (`>= 15 bp` net per event) to beat `1.52 bp/day` on committed capital?

### Edge Card 2 — Tokenized Gold (`PAXG` vs `XAUt`) Pair Convergence & Weekend Oracle Gap
- **Payer / Mechanism:** `PAXG` (Paxos) and `XAUt` (Tether Gold) both represent 1 troy oz of LBMA physical gold, yet *MDPI FinTech* (2026) and DSE (2026) document tighter spot tracking in `XAUt` and asymmetric retail panic-rotation into tokenized gold during crypto sell-offs and London-closed weekends, while large physical redemption minimums prevent instant institutional arbitrage.
- **Two Concrete Sub-Strategies:**
  1. **2A (`PAXG–XAUt` Market-Neutral Pair Convergence — Zero Gold Beta):** When `|ln(PAXG / XAUt)|` exceeds a strict threshold (e.g., `>= 35–50 bp` during crypto stress or weekend retail flow), short the rich token / long the cheap token across Kraken/Hyperliquid/DEXs; close on mean reversion to `< 10 bp`.
  2. **2B (Weekend Tokenized-Gold Premium Fade):** Friday 21:00 UTC $\to$ Monday 08:00 UTC fade of excess tokenized-gold move relative to BTC/macro beta when London bullion spot is closed (same closed-market oracle payer as trade.xyz B3 / Lighter B2).
- **France & Capital Feasibility:** 100% accessible from France (Kraken spot/perps, Hyperliquid/DEX pools), scalable down to €2k.
- **Public Data Needed:** 2+ years of hourly `PAXGUSDT` / `XAUTUSDT` spot + perp klines and funding rates (Binance, Bybit/OKX, Kraken, Hyperliquid) plus `XAUUSD` benchmark closes.
- **Falsifiable Kill Test:** Strict Carver 1/3 screen first (`cost <= gross/3`). Kill if OOS `2x`-cost net return is `< 1.52 bp/day` or if `PAXG–XAUt` spread deviations are dominated by persistent issuer credit risk rather than mean-reverting liquidity shocks (check max holding duration `< 7 days` and zero permanent drift).

### Edge Card 3 — AHJ Fair-Value Interest-Term & Clamp-Band Filter (`carry.md` Rung j Upgrade)
- **Payer / Mechanism:** Exact AHJ pricing $f_t = \frac{\kappa}{\kappa - (\rho_a - \rho_b)} x_t$ separates equilibrium rate-differential carry (USD T-bill $\rho_a$ minus coin staking/borrow yield $\rho_b$) from genuine mispricing beyond venue funding clamps.
- **Actionable Upgrade:** Replace naive raw-funding ranking in cross-venue carry with **AHJ Residual Basis** = `(Observed Basis) - (AHJ Fair Basis from USDC borrow, native staking yield, and venue kappa)` and trade only when residual exceeds `3x` execution cost (Carver Speed Limit).
- **Falsifiable Kill Test:** On held Binance/Hyperliquid/Kraken/Lighter funding & basis archives, test whether conditioning entries on AHJ residual outside the clamp band raises OOS `net_2x` bp/day above raw funding carry by `>= 0.5 bp/day` with lower turnover.

### Edge Card 4 — Deribit Signed Option Net Buying Pressure $\to$ Realized Volatility (`gex.md` Rung h Upgrade)
- **Payer / Mechanism:** Sinclair (*Volatility Trading*) and our live jump-break-even calculation (`0.125 jumps/yr`) show unconditional short options die to tail jumps and spread costs. Alexander et al. (*JFM* 2024) and Baltussen et al. (*JF*) show signed option order flow predicts **volatility and conditional short-gamma momentum**, not unconditional price direction.
- **Actionable Upgrade:** Compute daily/4h signed taker net buying pressure on Deribit BTC/ETH options (`deribit_trades`) and test two non-directional/conditional targets: (a) predicting next-24h realized variance $\hat{\sigma}^2$ to drive the Edge Card 1A PDLP volatility throttle, and (b) conditioning perp intraday trend-following strictly on dealer net gamma $< 0$.
- **Falsifiable Kill Test:** Out-of-sample $R^2 > 0$ on next-24h log realized variance above HAR-RV baseline, or positive OOS `net_2x` on short-gamma-only intraday perp momentum vs zero/negative on positive-gamma days.

### Edge Card 5 — Lab-Wide Portfolio & Pre-PREREG Rules (Carver 1/3 Gate + Monthly Multi-Axis Rebalancing)
- **Actionable Upgrade (Zero New Data Required):**
  1. **Pre-PREREG Carver Gate:** Before spending compute on any new lane, calculate theoretical `min_holding_days` from `cost_per_rt_bp`, `annual_vol`, and conservative `gross_sr`. Reject any design whose expected `cost_bp_day > gross_bp_day / 3` (`BE multiple < 3.0`), which eliminated `100%` of OOS-robust failures in our `cells.csv` audit (`0/44` robust when violated).
  2. **Monthly / Band-Triggered Multi-Axis Rebalancing:** Harvest Booth–Fama diversification return across uncorrelated sleeves (Vaults + Book B + Weekend Fades + Stress Dislocation) on a **monthly (30d) or drift-band cadence** (never daily/weekly on momentum-heavy legs), and **ban unconditioned upward leverage scaling** ($w_t \propto 1/\hat{\sigma}^2$ above `1.0x`) per Cederburg et al. (2020) and Test B2.

---

## 5. Reproduction Commands

```bash
# Run full mathematical & live empirical verification suite
python3 scripts/verify_literature_edges.py

# Emit full structured JSON verification report
python3 scripts/verify_literature_edges.py --json

# Run all 9 unit & live-data integration tests
python3 -m unittest discover -s tests -t . -v
```
