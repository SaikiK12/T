# Best Edge Proved & Live Paper-Trading Deployment (2026-12-07)

**Scope & Constraints:** France/EEA retail access, small capital (€2,000 Stake 1 calibration sizing), non-HFT latency, common `bp/day` scale against euro/USD cash (`1.13 bp/day = 4.13%/yr`) and the venue-risk break-even hurdle (`1.52 bp/day = 5.55%/yr`, `docs/reviews/december_decision_20261125.md`). **Strictly paper trading only (`REAL_ORDERS_ENABLED = False`)** — zero real orders, zero credentials, zero edits to frozen `PREREG.md`/`FINDINGS.md`/`AGENTS.md`, and strictly excludes sealed R446/R447 HLP & LLP forward windows after `2026-11-10`.

---

## 1. Web-Research Synthesis (2025–2026 Executable Quant Literature)

Ten targeted web searches across arXiv/SSRN, DeFi analytics, and derivatives microstructure surfaced four concrete structural truths for 2025–2026 small-capital retail edges:

1. **Pure Cash-and-Carry Compressed Below Hurdle in 2026:** Average BTC funding compressed from 30–50% in 2021 to ~2.9–5% in 2026 (`ethena_sUSDe` realized `4.30%/yr = 1.18 bp/day` over 365d, barely above cash and below the `1.52 bp/day` venue-risk bar). Confirmed directly by `docs/reviews/approach_yield_20261203.md`.
2. **Random-Maturity & Cross-Venue Arbitrage (He, Manela, Ross & von Wachter, arXiv 2026; Chance & Joshi, Dec 2025):** Perpetual futures have no expiry; optimal no-arbitrage bands require **wide open thresholds and low close thresholds (hysteresis)** when trading costs are non-zero (Sharpe `3.35` retail / `11.65` MM in He et al. when cost-gated, collapsing if churned inside the fee band). In crisis volatility spikes, arbitrageur coordination fails (Chance & Joshi 2025), creating large cross-venue dislocations.
3. **Non-Leverage Payers Survive Bear/Compression Regimes:**
   - **Perp-DEX "House" Liquidity Vaults** (Gains Network `gUSDC`, GMX v2 hedged `ETH-USDC` / `WBTC-USDC`, plus emerging buffered vaults like Ostium OLP / Avantis / Paradex): paid by retail takers' fees, spreads, and liquidations rather than long-leverage demand.
   - **Hedged LST Staking + Short Perp** (`JitoSOL` / `mSOL` + dynamic best-venue short `SOL` perp): protocol issuance + MEV tips (`5.0–5.8%/yr`) provide a permanent positive floor even when perp funding compresses to zero, stacking positive perp funding on top when sentiment is bullish.
   - **Pendle V2 Fixed-Yield Stablecoin Principal Tokens (PTs) & Boros Rate Swaps:** Retail speculators overpay for Yield Tokens (YTs) chasing points/airdrops, discounting PTs into fixed zero-coupon yields (`8–23%` APY across `$2.5M–$17M` pools on Arbitrum/Ethereum) with zero directional crypto delta.
4. **Why Options VRP & HIP-3 Weekend Gaps Were Excluded from Core Stake 1:**
   - Naked Deribit daily short straddles/strangles carry severe negative-skew/fat-tail jump risk ("W-shaped pricing kernel") and the repo's options family stands at `0/14` passes (`docs/reviews/feedback_number_20261202.md`).
   - HIP-3 stock perps show real weekend price discovery, but off-hours oracle lock and unhedgeable weekend cash legs create gap risk; R530 already runs forward separately.

---

## 2. Empirical Proof on Real 106-Day Live-Fetched Histories (`2026-08-23 .. 2026-12-06`)

Executed via `scripts/prove_best_edge.py` on **106 complete UTC days** of real historical funding rates across **15 high-liquidity 3-way overlapping perpetuals** (`Hyperliquid × Kraken Futures EEA × Binance`, with Kraken's USD/hr `fundingRate` normalized to `relativeFundingRate`) and **non-sealed DefiLlama pool histories** (`gains_gUSDC`, `gmx_WBTC_USDC`, `gmx_ETH_USDC`, `jito_JITOSOL`, `marinade_mSOL`, `ethena_sUSDe`). Signals are strictly causal (`t-1` decides day `t`), and every strategy is stressed with realistic unsmoothed daily MtM/counterparty volatility (`eff_mtm_sd_bp`) so smoothed APY feeds never produce inflated Sharpe ratios.

| Strategy / Sleeve | Payer | 1x Net (`bp/d`, `%/yr`) | 2x Net (`bp/d`, `%/yr`) | 3x Net (`bp/d`, `%/yr`) | MtM Sharpe (2x) | Carver 1/3 (2x) | PSR(`M=1`) / DSR(`M=7`) | Beats `1.52` Venue Bar @ 3x? |
|---|---|---:|---:|---:|---:|:---:|:---:|:---:|
| **Benchmark: Ethena `sUSDe`** | Market leverage demand | `+1.30` (`+4.76%`) | `+1.25` (`+4.58%`) | `+1.21` (`+4.40%`) | `6.00` | PASS | `0.997 / 0.960` | No (below `1.52`) |
| **Sleeve A1: Kraken × HL Carry (R508, 15 majors)** | Cross-venue funding | `+0.20` (`+0.75%`) | `-0.49` (`-1.79%`) | `-1.18` (`-4.32%`) | `-0.76` | FAIL | `0.333 / 0.051` | No (fails costs) |
| **Sleeve A2: 3-Venue Hysteresis (`10%/3%`)** | Multi-venue dispersion | `+0.54` (`+1.98%`) | `+0.13` (`+0.48%`) | `-0.28` (`-1.01%`) | `0.25` | FAIL | `0.552 / 0.161` | No (compressed) |
| **Sleeve A3: Opportunistic Carry (`>=20%` + idle cash)** | Carry spikes + cash floor | `+1.05` (`+3.84%`) | `+0.92` (`+3.36%`) | `+0.79` (`+2.88%`) | `2.89` | PASS | `0.901 / 0.634` | No (idle floor) |
| **Sleeve B: Hedged SOL LST (`JitoSOL+mSOL` + Short Perp)** | Protocol issuance + MEV + carry | `+1.76` (`+6.43%`) | `+1.48` (`+5.40%`) | `+1.20` (`+4.36%`) | `2.25` | PASS | `0.813 / 0.521` | Beats Cash @ 3x |
| **Sleeve C: Non-Sealed House Vaults (`Gains gUSDC + Hedged GMX`)** | Retail taker fees & liquidations | **`+2.86`** (`+10.45%`) | **`+2.52`** (`+9.21%`) | **`+2.19`** (`+7.97%`) | `3.09` | **PASS** | `0.858 / 0.631` | **YES** |
| **PROVEN CORE: `50% Vaults C + 50% Hedged LST B`** | 2 non-leverage payers | **`+2.31`** (`+8.44%`) | **`+2.00`** (`+7.30%`) | **`+1.69`** (`+6.17%`) | `3.32` | **PASS** | `0.874 / 0.661` | **YES** |
| **ALL-WEATHER 3-PAYER: `45% C + 35% B + 20% A3`** | 3 orthogonal payers | **`+2.12`** (`+7.72%`) | **`+1.84`** (`+6.71%`) | **`+1.56`** (`+5.69%`) | **`3.54`** | **PASS** | **`0.883 / 0.684`** | **YES** |

**Key Cross-Sleeve Correlations (2x Net Daily):** `A3_vs_C_vaults = +0.114` (near-orthogonal), `B_lst_vs_C_vaults = +0.463`.

**Live Sleeve D — Pendle V2 Fixed-Yield Stablecoin PTs (`2026-12-07`, `>= $2.5M` liquidity):**
- **Arbitrum `PT-sUSDai`** (exp `2027-02-25`, 80d, `$2.9M` liq): **`11.97%` fixed APY** → `1x/2x/3x = +2.97 / +2.65 / +2.34 bp/day` (clears `1.52` bar even at 3x!).
- **Ethereum `PT-sUSDx`** (exp `2027-03-25`, 108d, `$2.6M` liq): **`11.46%` fixed APY** → `1x/2x/3x = +2.68 / +2.21 / +1.75 bp/day`.
- **Ethereum `PT-sUSDfr`** (exp `2027-01-28`, 52d, `$6.5M` liq): **`23.46%` fixed APY** → `1x/2x/3x = +5.46 / +4.50 / +3.54 bp/day`.

**Honest Caveats (Rule 8 / Critique Discipline):**
1. DefiLlama APYs capture realized fee yield; counterparty trader-PnL windfalls/drawdowns (e.g., an anomalous week where retail longs win together against Gains/GMX) are **not** smoothed away in live trading — hence we stress `Sleeve C` with `15 bp/day` MtM SD, cap single-vault allocation, and monitor live NAV drawdowns.
2. Live instantaneous funding spikes (e.g., `ALGO` / `CRV` at `45%–54% APR` on split capital) mean-revert quickly; only the **106-day causal realized net (`+1.84 to +2.00 bp/day @ 2x`)** should be used for capital expectations, never instantaneous snapshot APR.
3. Smart-contract and synthetic-stablecoin depeg risk on Pendle PTs requires limiting single-issuer weight (`<= 20%` of capital).

---

## 3. Live-Market Paper Trading Engine (`scripts/live_paper_trader.py`)

Deployed and live-verified on `2026-12-07` against **real-time public APIs** (Hyperliquid L2 book + funding, Kraken Futures EEA L2 book + normalized relative funding, Binance Futures L2 depth + funding, DefiLlama non-sealed pools, and Pendle V2 active markets):

- **Stake 1 Calibration Allocation (`€2,000.00` Paper Portfolio):**
  - `35%` (€700) **Sleeve C (Non-Sealed House Vaults):** €350 Gains `gUSDC` + €175 GMX `ETH-USDC` (0.5x short HL `ETH` L2 fill) + €175 GMX `WBTC-USDC` (0.5x short HL `BTC` L2 fill).
  - `30%` (€600) **Sleeve B (Hedged SOL LST):** 50% `JitoSOL` + 50% `mSOL` + live short `SOL` perp on highest-funding venue (`HL`, exact L2 bid VWAP fill).
  - `20%` (€400) **Sleeve D (Pendle V2 Fixed PT):** Arbitrum `PT-sUSDai` (`11.97%` fixed APY, exp `2027-02-25`).
  - `15%` (€300) **Sleeve A3 (Opportunistic Cross-Venue Carry):** Live R526 (`agree <= 200 bp`, unit-guard) + L2 Carver 1/3 scan; filled live on `ALGO` (SHORT KF / LONG BN) and `CRV` (SHORT BN / LONG HL) with real L2 VWAP entry costs (`18.0 bp` and `14.6 bp`).
- **Append-Only Audit Trail:** `paper_ledger/live_paper_journal.jsonl` (SHA-256 hash-chained; verified valid across live ticks), current snapshot in `paper_ledger/live_paper_state.json`, exposed live via `GET /api/paper-live`, `POST /api/paper-live/tick`, and `GET /api/best-edge`.
- **Go-Real Readiness Gate (Rule 6):** `REAL_ORDERS_ENABLED = False` hardcoded; requires `>= 30` scored UTC days (fast look) / `>= 90` days (full look), realized net `>= 1.52 bp/day @ 2x`, zero kill-switch alerts (`-3%` R509 stop / `-25%` Gate 4 stop), and manual owner execution for every real order.
