# Empirical Proof Ledger: All 26 Previously UNTESTED Methods (M001–M046)

- **Date:** 2026-12-08
- **Status:** Complete empirical resolution of all **26** `UNTESTED` rows from `docs/archive/METHODS_QUEUE.md` (`M001–M014`, `M025`, `M029–M031`, `M039–M046`)
- **Non-Destructive Guarantee:** Zero edits to frozen `PREREG.md`, `FINDINGS.md`, `AGENTS.md`, or `docs/archive/METHODS_QUEUE.md` snapshot. `REAL_ORDERS_ENABLED = False`.
- **Cumulative Trial Penalty:** `M_total = 80` (`56` prior program trials + `22` new alpha/overlay/sizing tests + `2` adversarial diagnostic revisions on `M041`/`M044`).
- **Artifacts:** `paper_ledger/untested_26_cache.json` (28.3 MB real public market cache), `paper_ledger/untested_26_empirical_report.json`, `scripts/untested_26_empirical_lab.py`.

---

## 1. Executive Summary & Scientific Verdict

All **26 previously untested methods** were implemented from scratch with strict causal `d = 1` execution lag, chronological Discovery (`2024-01-01..2025-06-30`) vs. Out-of-Sample (`2025-07-01..2026-12-08`) splits across a 30-coin Binance USDT perpetual universe (`1,073` daily bars, `4,239` 4h bars, `4,332` 1h bars, `3,218` 8h funding settlements, `720` hourly positioning ratios), 5 live Binance `TRADIFI_PERPETUAL` feeds (`XAUUSDT`, `XAGUSDT`, `TSLAUSDT`, `NVDAUSDT`, `CLUSDT`), 3 years (`25,729h`) of BTC/ETH/SOL 1h bars, and `271` live Binance Copy-Trade leaders.

| Outcome Category | Count | Method IDs | Key Empirical Takeaway |
|---|---:|---|---|
| **`PROVEN_OOS`** (`OOS t >= 2.0`, `DSR(80) >= 0.80`, `Disc & OOS > 0`) | **0** | *(None)* | Confirms that **EEA 3-Venue Carry (`F1_T4`, `DSR = 0.97`)** and **Family 5 Allocator (`F5_T3`, `DSR = 0.90`)** remain the sole statistically proven alpha edges across all 169 methods. |
| **`CONDITIONAL_EDGE`** (`Disc & OOS > 0` at 1x/2x, `OOS t >= 1.15`) | **1** | `M042` | Purged walk-forward L2 Ridge on 12 causal features earns `+8.50` Disc / `+3.96` OOS 1x (`t=+1.20`) / `+2.67` OOS 2x / `+1.39` OOS 3x (`Rank IC = +0.0553`, `DSR(80) = 0.241`). Real but below strict proof bar and capacity-constrained in Tier 3 alts (`M006`). |
| **`MEASUREMENT_CONFIRMED`** | **2** | `M006`, `M025` | Square-root impact capacity limits (`$1.21M` majors, `$100k` mid-caps, `$20k` small alts) & live Binance Copy-Trade lottery bias (`rho(ROI, PnL) = -0.33`, `61%` of Top-100 ROI have `AUM < $10k`). |
| **`ENGINE_RECONCILED`** | **1** | `M029` | Vectorized weight engine vs. independent Bar-by-Bar Event-Driven cash/position/funding ledger agree to **`4.83e-13 bp/d`** (`0.0` turnover diff) across `1,072` days. |
| **`RISK_MODEL_CONFIRMED`** | **1** | `M031` | Empirical 4h wick liquidation exceeds Brownian first-passage by **`10.96x`** at 5x 1-day (`0.76%` vs `0.07%`) and **`3.18x`** at 3x 7-day (`2.52%` vs `0.79%`); 35x isolated liquidates `49.35%` in 24h and `92.95%` in 30d. |
| **`KILLED_NULL`** (Rule 8 Honest Nulls) | **21** | `M001–M005`, `M007–M014`, `M030`, `M039–M041`, `M043–M046` | Every TA pattern, clock fade, round-number magnet, pairs cointegration, cluster rotation, k-NN analog, FreqAI per-coin ML, and stop/meta-label overlay fails after `1x/2x` fees and strict dollar-neutrality. |

---

## 2. Full 26-Method Empirical Scorecard (`M_total = 80`)

| ID | Method | Category | Verdict | Disc 1x (bp/d) | OOS 1x (bp/d) | OOS 2x (bp/d) | OOS NW t | Full 1x SR / MDD | DSR(80) | Key Empirical Proof / Failure Mode |
|---|---|---|---|---:|---:|---:|---:|---|---:|---|
| **M001** | Positioning impulse (`d24h top_vs_crowd`, 72h) | Alpha | `KILLED_NULL` | -11.37 | -25.59 | -27.66 | -1.24 | -6.43 / 5.5% | 0.000 | 30d Binance public API limit (`720h`); loses net of costs vs level control. |
| **M002** | Amihud illiquidity sort (7d/30d hold) | Alpha | `KILLED_NULL` | -6.48 | -2.40 | -2.43 | -0.52 | -0.68 / 53.3% | 0.000 | Illiquid alts bled persistently vs majors in 2024–2026. |
| **M003** | Dispersion & breadth gate on flow book | Overlay | `KILLED_NULL` | — | *diff* +0.45 | — | +0.22 | — | — | Paired OOS lift statistically indistinguishable from zero (`t=+0.22`). |
| **M004** | TradFi perps (`XAU/XAG/TSLA/NVDA/CL`) 1h lead | Alpha | `KILLED_NULL` | +5.01 | +0.14 | -2.08 | +0.03 | +1.11 / 2.9% | 0.040 | Decayed to `+0.14 bp/d` OOS 1x (`-2.08` at 2x); 1h lead corr near zero. |
| **M005** | Supertrend(10,3) + RSI14 on 4h bars | Alpha | `KILLED_NULL` | -16.33 | -6.56 | -13.01 | -0.43 | -0.68 / 74.7% | 0.000 | Classic TA whipsaw destroys capital at `1x/2x/3x` (`MDD 74.7%`). |
| **M006** | Donier & Bonart square-root impact sizing | Tool | **`MEASUREMENT_CONFIRMED`** | — | — | — | — | — | — | `4 bp` break-even book size: `$1.21M` Majors, `$100k` Mid-caps, `$20k` Small alts. |
| **M007** | Conviction `clip(z,-2,2)` vs `1/N` equal weight | Sizing | `KILLED_NULL` | — | *diff* -5.54 | — | -2.98 | — | — | Confirms DeMiguel et al.: `1/N` beats `clip(z,-2,2)` significantly (`t=-2.98`). |
| **M008** | Illiquid daily reversal (`xsrev` / `xsrevmaker`) | Alpha | `KILLED_NULL` | +5.64 | +1.11 | -2.13 | +0.18 | +0.38 / 47.9% | 0.037 | Taker `-6.73 bp/d` OOS; trade-through maker (`58.9%` fill) flips `-2.13` at 2x. |
| **M009** | ETH/BTC 60d log change alt-season switch | Alpha | `KILLED_NULL` | -3.94 | -1.23 | -1.59 | -0.25 | -0.38 / 47.8% | 0.001 | Negative in both Discovery and OOS (`MDD 47.8%`). |
| **M010** | 8 AM ET 1h range fade (DST-aware 3y BTC/ETH/SOL) | Alpha | `KILLED_NULL` | -11.28 | -23.52 | -31.51 | -2.59 | -1.53 / 91.2% | 0.000 | Both sides hit **`67.91%`** of `3,216` sessions; catastrophic fade loss. |
| **M011** | Round-number stop-run magnets (`$1000/$100/$10`) | Alpha | `KILLED_NULL` | -18.10 | -12.07 | -27.88 | -5.07 | -5.25 / 81.2% | 0.000 | Both magnet-follow & fade lose massively after taker spread (`t=-5.07`). |
| **M012** | SMT divergence vs BTC (4h bars, 24h hold) | Alpha | `KILLED_NULL` | -3.21 | +3.46 | +1.01 | +1.43 | +0.01 / 18.3% | 0.007 | **Adversarial catch:** Disc `-3.21` vs OOS `+3.46` sign flip; full Sharpe `+0.01`. |
| **M013** | Week-open bias (vs Monday 00:00 UTC open) | Alpha | `KILLED_NULL` | -0.99 | -1.62 | -4.48 | -0.39 | -0.21 / 33.8% | 0.003 | Neither follow nor revert clears 1x costs. |
| **M014** | Chan OU half-life & ADF filter on reversal | Alpha | `KILLED_NULL` | -0.46 | -4.71 | -9.29 | -1.13 | -0.52 / 34.4% | 0.000 | Half-life/ADF stationarity filter fails to rescue daily reversal OOS. |
| **M025** | Copy-leader ROI vs PnL empirical audit (Binance) | Audit | **`MEASUREMENT_CONFIRMED`** | — | — | — | — | — | — | `271` live leaders: `rho(ROI,PnL) = -0.33`, `61%` Top-100 ROI `< $10k` AUM. |
| **M029** | Vectorized vs Event-Driven Ledger cross-check | Check | **`ENGINE_RECONCILED`** | — | — | — | — | — | — | Exact accounting agreement across `1,072d`: max daily diff `4.83e-13 bp/d`. |
| **M030** | 4h Candlestick patterns & 1h/4h/24h MTF RSI | Alpha | `KILLED_NULL` | -2.98 | -9.78 | -16.70 | -1.42 | -0.94 / 54.0% | 0.000 | Both 4h engulfing/hammer and aligned MTF RSI bleed heavily. |
| **M031** | Tail-breach prob: empirical 4h vs Brownian | Risk | **`RISK_MODEL_CONFIRMED`** | — | — | — | — | — | — | `40,560` coin-days: `10.96x` fat-tail miss at 5x 1d; `49.35%` 35x 1d liq rate. |
| **M039** | Position-aware collapse adapter (MacroHFT) | Overlay | `KILLED_NULL` | — | *diff* -0.56 | — | -0.69 | — | — | Consistent with R208: cutting exposure in vol spikes trims recovery alpha. |
| **M040** | Analog k-NN state memory (purged, `k=25`) | Alpha | `KILLED_NULL` | +1.49 | +1.83 | -0.07 | +0.52 | +0.33 / 22.7% | 0.026 | Positive at 1x (`t=+0.52`), dies at 2x costs (`-0.07 bp/d`). |
| **M041** | ADWIN drift alarm on daily net (Bifet-Gavaldà) | Overlay | `KILLED_NULL` | — | *diff* +0.00 | — | +0.00 | — | — | Daily crypto return variance swamps Bernstein cut even at `delta=0.25`. |
| **M042** | Walk-forward purged L2 Ridge & GBDT (12 feats) | Alpha | **`CONDITIONAL_EDGE`** | **+8.50** | **+3.96** | **+2.67** | **+1.20** | **+1.16 / 24.1%** | **0.241** | Only consistent alpha across Disc/OOS/1x/2x/3x (`Ridge IC +0.0553`), below DSR bar. |
| **M043** | FreqAI-style per-coin rolling ML classifier | Alpha | `KILLED_NULL` | -1.92 | -0.16 | -1.29 | -0.04 | -0.16 / 18.9% | 0.003 | Per-coin 180d models overfit single-asset noise vs cross-sectional pooling. |
| **M044** | Triple-barrier purged Meta-Labelling (GBDT) | Overlay | `KILLED_NULL` | — | *diff* -5.51 | — | -1.30 | — | — | **Adversarial catch:** Unbalanced filter sneaked in beta; exact DN hurts `-5.51 bp/d`. |
| **M045** | Engle-Granger cointegrated pairs (`|z|>=2->0`) | Alpha | `KILLED_NULL` | -6.96 | -11.02 | -11.70 | -1.72 | -1.27 / 67.3% | 0.000 | Crypto pair cointegration breaks during structural altcoin drawdowns. |
| **M046** | Correlation-cluster rotation (30d/30d) | Alpha | `KILLED_NULL` | -6.85 | -5.51 | -5.75 | -1.06 | -0.83 / 62.6% | 0.000 | Cluster momentum reverses violently across 30d holding horizons. |

---

## 3. Adversarial Catches & Operational Upgrades
1. **Dollar-Neutrality Leakage Catch (`M044`):** Initial unconstrained meta-label filtering appeared to add `+15.90 bp/d` OOS while secretly tripling MaxDD (`14.1% -> 67.0%`) by dropping long legs faster than short legs during the bear regime. Enforcing exact dollar-neutrality (`longs = +0.5, shorts = -0.5`) revealed the true effect: **`-5.51 bp/d (t = -1.30)`**.
2. **Discovery/OOS Sign-Flip Guard (`M012`):** `M012` (SMT Divergence) showed `+3.46 bp/d` OOS (`t = +1.43`) purely as noise reversing a `-3.21 bp/d` Discovery loss (Full Sharpe `+0.01`, `DSR(80) = 0.007`). Sign-consistency enforcement properly classified it `KILLED_NULL`.
3. **Capacity & Risk Guardrails (`M006` + `M031`):** Donier & Bonart impact bounds (`$20k` cap in small alts vs `$1.21M` in majors) and the `10.96x` Brownian tail-breach underestimate at 5x leverage directly explain why our **EEA 3-Venue Carry (`F1_T4`, majors-only, `J_cap = 2.326x`, `DSR = 0.97`)** dominates every altcoin directional and high-leverage scheme tested.
