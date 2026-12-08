# Five-Family Quantitative Research Extensions & Unified Multi-Sleeve Proof (2026-12-08)

> **Scope & Hard Invariants (`AGENTS.md`):** Pure research + paper-trading evaluation (`REAL_ORDERS_ENABLED = False`). Zero edits to frozen `PREREG.md` / `FINDINGS.md` files; strict exclusion of sealed R446/R447 HLP & LLP forward windows after `2026-11-10`; honest cumulative Bailey–López de Prado Deflated Sharpe Ratio (DSR) penalized across **`M = 56` total trials** (`28` proprietary baseline + `23` five-family extensions + `5` adversarial diagnostic revisions); `1x / 2x / 3x` cost sensitivity and `d = 1` (8-hour execution lag) invariance verified throughout.

---

## 1. Executive Verdict Board (`M = 56` Cumulative Trials)

Every hypothesis across all five unfinished repository research families was tested on bounded, cached live public exchange history (Lighter, Hyperliquid, Kraken Futures EEA, Deribit Public API v2, Binance Spot/Perp/LST 1h & 8h, and live Pendle markets):

| Family | Trial / Candidate | Verdict | Disc 1x (`bp/d`) | OOS 1x / 2x (`bp/d`) | Full 1x / 2x / 3x (`bp/d`) | Sharpe 1x | NW $t$ (Full) | MaxDD 1x | DSR($M=56$) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| **F1 EEA Carry** | **`F1_T4_EEA3_SafeLeverageCap_d1`** (`HL×KF×LT`, `J=2.33x`, `d=1`) | **`PROVEN_OOS`** | +2.50 | **+1.46 / +1.26** | **+1.98 / +1.74 / +1.51** | **4.59** | **+5.03** | **0.81%** | **0.974** |
| **F1 EEA Carry** | **`F1_T5_EEA3_3Slots_Gate1p5bp_d1`** (unlevered, `d=1`) | **`PROVEN_OOS`** | +0.96 | **+1.02 / +0.90** | **+0.99 / +0.84 / +0.70** | **4.26** | **+4.87** | **0.28%** | **0.951** |
| **F1 EEA Carry** | **`F1_T1_EEA3_HL_KF_LT_d1`** (unlevered 2-slot, `d=1`) | **`PROVEN_OOS`** | +1.07 | **+0.63 / +0.54** | **+0.85 / +0.75 / +0.65** | **4.59** | **+5.03** | **0.35%** | **0.974** |
| **F1 EEA Carry** | **`F1_T3_ALL4_HL_KF_LT_BN_d1`** (global 4-venue, `d=1`) | **`PROVEN_OOS`** | +1.29 | +0.42 / +0.37 | +0.86 / +0.81 / +0.75 | 3.99 | +4.31 | 0.35% | 0.922 |
| **F1 EEA Carry** | `F1_T2_EEA2_HL_LT_ZeroFee_d1` & `F1_T6_HL_Deribit_BTC_ETH_d1` | `CONDITIONAL` | -0.19 / +0.03 | +1.34 / +0.31 | +0.57 / +0.17 (1x) | 2.69 / 4.39 | +2.41 / +3.18 | 0.46% / 0.04% | 0.580 / 0.996 |
| **F2 Options VRP** | All 5 Trials (`30d` Maturity-Matched VRP, Spike Hedge, DVOL Spot) | **`KILLED_NULL`** | -1.95 to +7.91 | -6.55 to +0.04 | -2.00 to +0.59 | -7.20 to 0.08 | -10.62 to +0.13 | 0.6%–48.8% | 0.000–0.014 |
| **F3 Calendar/Clock** | All 5 Trials (CME Gap Fade, US/Asia, Funding Clock, ToM, Wkday) | **`KILLED_NULL`** | -8.62 to +19.08 | -16.14 to +1.33 | -7.45 to +1.81 | -1.23 to 0.15 | -2.31 to +0.25 | 4.6%–66.0% | 0.000–0.019 |
| **F4 Thinner LSTs** | `F4_T1_WBETH_ETH_DiscountArb_d1` & `F4_T2_BNSOL_SOL_DiscountArb_d1` | `CONDITIONAL` | +0.25 / +0.13 | **+1.32 / +0.79** | **+0.78 / +0.57** (1x) | 1.07 / 1.46 | +1.36 / +1.49 | **0.51% / 0.35%** | 0.120 / 0.375 |
| **F4 Forced/Boros** | `F4_T3` Basis-Velocity Contrarian (`CONDITIONAL`) / `F4_T4` Boros | `STYLIZED_ONLY` | +0.33 / +0.92 | +0.09 / +0.31 | +0.21 / +0.61 (1x) | 0.81 / 14.52* | +1.39 / +10.45* | 0.21% / 0.04%* | *not live book |
| **F5 Multi-Sleeve** | **`F5_T2_GP_InvVol_ThorpKelly_CDaR_Excess`** (Pure Excess) | **`PROVEN_OOS`** | +1.84 | **+1.50 / +1.50** | **+1.67 / +1.67 / +1.67** | **3.46** | **+3.16** | **1.17%** | **0.827** |
| **F5 Multi-Sleeve** | **`F5_T3_EEA_Deployable_WithIdleCash`** (GP + Idle Cash Yield) | **`PROVEN_OOS`** | +2.04 | **+2.32 / +2.32** | **+2.18 / +2.18 / +2.18** | **3.72** | **+3.13** | **1.09%** | **0.900** |

---

## 2. Family 1 — Upgrading the Crown Jewel Across 100% EEA Zero-Fee Venues (`HL × KF EEA × Lighter`)

### 2.1 Structural Upgrade & Unit/Sign Verification
Web and live API inspection confirmed **Lighter Standard Accounts charge `0.0000` maker and `0.0000` taker fees** across `BTC, ETH, SOL, XRP, DOGE, LINK` (with ~300ms standard latency, completely irrelevant to our **8-hour-lag-proof** $\Phi^{\text{PERSIST-FBC}}$ formula). Live API verification confirmed Lighter's exact funding convention (`signed_1h_rate = (+1 if direction == "long" else -1) * (float(rate) / 100.0)` — matching dollar `value` to 6 decimals).

### 2.2 Closing Reading Chain Steps 2 & 3 (Maker Cost Model & Squeeze Jump Cap)
1. **Guéant–Lehalle–Fernandez-Tapia Maker Cost Calibration (`vol_1h = 35 bp`):**
   - Lighter Standard: `0.0 bp` exchange fee + spread/adverse blend → `0.75 bp` (1x) / `1.5 bp` (2x) / `2.25 bp` (3x).
   - Hyperliquid: `1.5 bp` maker / `4.5 bp` taker → `2.0 bp` (1x) / `4.0 bp` (2x) / `6.0 bp` (3x).
   - Kraken Futures EEA: `2.0 bp` maker / `5.0 bp` taker → `2.5 bp` (1x) / `5.0 bp` (2x) / `7.5 bp` (3x).
2. **Brunnermeier–Pedersen Cross-Venue Squeeze Leverage Cap:**
   - Empirical 2026 worst 8h single-leg jump (`17.07%`) + worst cross-venue basis divergence (`192 bp`) with `5%` maintenance margin and `2x` transfer-window safety multiplier yields **`J_cap = 2.326x`** safe cross-margin cap.
3. **Price vs. Funding Audit (`d = 1` 8-hour lag — zero stale-candle illusion):**
   - Continuity audit detected Lighter 8h candles have `pct_nonzero_gap = 3.66%`, so **every Family 1 trial was strictly evaluated at `d = 1` (8-hour lag)**.
   - On `F1_T1_EEA3_HL_KF_LT_d1` strictly unseen 2026-H2 OOS: **Price = `-0.00 bp/d`, Settled Funding = `+0.71 bp/d`** (`Net 1x +0.63 bp/d`, `NW t = +2.24`, `Leave-Top-10d t = +3.04` full 2026).
   - On **`F1_T4_EEA3_SafeLeverageCap_d1`** (`J_cap = 2.326x`, 100% France/EEA compliant): **Full 2026 `+1.983 bp/d` (1x) / `+1.744 bp/d` (2x) / `+1.505 bp/d` (3x)**, `MaxDD = 0.81%`, **`DSR(M=56) = 0.9738`**, clearing both the **`1.13 bp/d` cash** and **`1.52 bp/d` venue-risk** hurdles at `1x` and `2x` costs!

---

## 3. Family 2 — Options VRP & The May 29, 2026 Regime Collapse (Major Adversarial Catch)

### 3.1 Adversarial Catch: 30-Day DVOL vs. 1-Day Saturday Maturity Mismatch
During initial diagnostic runs, pricing a 1-day ATM straddle using 30-day Deribit DVOL produced an artificial `+6.2 bp/d` (`Sat -129 bp`) illusion because 30-day DVOL remains ~`48%` on weekends while actual 1-day Saturday IV collapses to ~`30.5%` (per `docs/reviews/o3b_daily_vrp.md`). We caught and eliminated this mismatch by switching all Family 2 VRP trials to **exact 30-day maturity-matched Carr–Wu / Sinclair rolling variance-swap accrual**.

### 3.2 Empirical Proof of the 2026 VRP Compression (3-Year Deribit DVOL, `1,042` Days)
- **Pre-CME 24/7 (`2024-01-01 .. 2026-05-28`, `849` days):** `DVOL - forward_RV30 = +4.87 vol points`.
- **Post-CME 24/7 (`2026-05-29 .. 2026-12-08`, `163` days):** `DVOL - forward_RV30 = +0.35 vol points` (**93% VRP compression!**).
- **Result:** All 5 Family 2 trials (`F2_T1`–`F2_T5`) fail after realistic Deribit 30d option spreads (`10–15 bp` of spot live today) and are recorded honestly as **`KILLED_NULL`**, confirming the repository's `0/14` options record.
- **Live Diagnostic Value:** Live Deribit surface (`2026-12-08`, `1,072` BTC / `770` ETH instruments) shows deep **term-structure backwardation (`7d IV 84.4%` vs `30d IV 72.1%` = `-12.31` vol pts BTC; `-9.67` vol pts ETH)** and **`+13.95` vol pts put skew**—independent live confirmation of our crash-protection regime!

---

## 4. Family 3 — Calendar, Weekend & Session Clocks Across the May 29, 2026 CME 24/7 Launch

Tested across **`25,729` aligned hourly bars** (`BTC, ETH, SOL`, `2024-01 .. 2026-12`):
- **All 5 hypotheses (`F3_T1`–`F3_T5`) are clean `KILLED_NULL`** after retail spot/perp friction (`3 bp/side`).
- **Structural Regime Break Confirmed:** CME's May 29, 2026 transition to 24/7 crypto futures/options visibly inverted legacy weekend/session seasonality:
  - `Weekday-Only BTC` flipped from **`+8.59 bp/d`** (`879d` Pre-CME 24/7) to **`-28.87 bp/d`** (`194d` Post-CME 24/7).
  - Asia (`00–07 UTC`) flipped from `+1.11 bp/d` pre to `-9.47 bp/d` post; US Close (`18–23 UTC`) flipped from `+2.58 bp/d` pre to `-8.76 bp/d` post.

---

## 5. Family 4 — Thinner/Gated DeFi LST Pegs (`WBETH/ETH`, `BNSOL/SOL`) & Pendle Benchmark

*(Strictly excluding sealed R446/R447 HLP & LLP windows after `2026-11-10`.)*

- **`stETH/ETH` on Curve:** Remains **`CLOSED_NULL`** (0 days closed `< 0.9975` in 3.3 years per `docs/reviews/lst_queue_check_20261201.md`).
- **Thinner/Gated LSTs (`WBETH/ETH` & `BNSOL/SOL`, `d = 1` lag):** Using a causal 7-day upper-envelope fair-accrual estimator (accounting for smooth staking-APR exchange-rate appreciation):
  - **`WBETH/ETH` (`25,729` hourly bars):** Traded `<= -15 bp` below fair accrual for **`317` hours** (`109` hours `<= -30 bp`, min `-1,629 bp`). Earned **`+0.78 / +0.64 / +0.51 bp/d`** (1x/2x/3x), OOS **`+1.32 / +1.24 bp/d`**, **`MaxDD = 0.51%`**.
  - **`BNSOL/SOL` (`18,929` hourly bars):** Traded `<= -15 bp` for **`688` hours** (`133` hours `<= -30 bp`, min `-2,722 bp`). Earned **`+0.57 / +0.46 / +0.34 bp/d`** (1x/2x/3x), OOS **`+0.79 / +0.70 bp/d`**, **`MaxDD = 0.35%`**.
  - **Honest Grading:** Both are graded **`CONDITIONAL_MONITOR`** (episodic liquidity-provision depeg sleeves, `t = 1.36–1.49`), wired live into the paper monitor to alert when discounts cross `-15 bp / -25 bp`.
- **Pendle / Boros (`F4_T4`):** Marked **`STYLIZED_MODEL_ONLY`** (requires real historical Boros YU order-book fills before live promotion). Live Pendle Ethereum active markets (`siUSD` `8.32%`, `reUSD` `14.79%`, `sUSDfr` `23.74%` fixed APY) are monitored live in the paper overlay.

---

## 6. Family 5 — Unified Risk-Parity Multi-Sleeve Allocator (Closing the December Reading Chain)

All four missing inputs of `docs/reviews/reading_chain_20261203.md` are now empirically calibrated together:
- **$E$ (Maker-calibrated 3-Venue EEA Carry, `d = 1`):** `+0.853 bp/d` unlevered (`+1.983 bp/d` at safe cap; OOS `+0.627` / `+1.458 bp/d`).
- **$s$ (Empirical Bayes Shrinkage $t^2/(t^2+1)$):** `s_oos = 0.8333` (`s_full = 0.9619`).
- **$J$ (Brunnermeier–Pedersen Squeeze Cap):** `2.326x` safe cross-margin cap.
- **$\rho$ (Cross-Sleeve Correlation, Carry vs. $\Omega^{\text{DSV-CONV}}$):** `+0.0374` overall and **`+0.0596` during the worst 10% BTC crash days** (true crisis orthogonality!).

Combining only genuinely proven sleeves (`92%` capital Sleeve A `F1_T4` EEA3 Safe-Cap Carry + `8%` capital Sleeve B $\Omega^{\text{DSV-CONV}}$ = balanced risk budget) via **Gârleanu–Pedersen partial adjustment ($\tau = 0.35$) + Causal Inverse-Vol Fractional Kelly + CDaR Drawdown Brake (`3%` soft / `8%` hard)**:
- **Pure Excess (`F5_T2`):** **`+1.674 bp/d`** full 2026 (`OOS +1.501 bp/d`), Sharpe **`3.46`**, `NW t = +3.16`, **`MaxDD = 1.17%`**, **`DSR(M=56) = 0.8273`** — beats the `1.52 bp/d` venue hurdle purely on excess alpha.
- **Retail EEA Deployable with Idle Cash (`F5_T3`):** **`+2.177 bp/d` (`+7.95%/yr`)** (`OOS +2.322 bp/d`), Sharpe **`3.72`**, `NW t = +3.13`, **`MaxDD = 1.09%`**, **`DSR(M=56) = 0.9002`**.
