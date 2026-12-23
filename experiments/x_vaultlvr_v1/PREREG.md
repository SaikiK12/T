# PREREG: x_vaultlvr_v1, do HLP and LLP returns decompose into LVR loss and liquidation gain?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R891
- **Owner (single writer):** Kiro unit VAULTLVR, branch `kiro/w7-vaultlvr`
- **Date registered (UTC):** 2026-12-23

Method rows: M1233 (the ATLAS-E card, tested here), M1110 (real-time vault deposit rule against Livret A after tax,
new), M1111 (the vault's LVR book scale as a CPMM multiple, new). M1112-M1114 unused.
Gate-0 on seen data: every vault, price and liquidation row is before 2026-10-01 00:00 UTC. No reserved sample is read.

## Question
Market-making theory says a liquidity vault loses to informed or arbitrage flow in proportion to variance
(Glosten-Milgrom adverse selection; loss-versus-rebalancing, LVR = sigma^2/8 per unit time for a constant-product pool,
Milionis-Moallemi-Roughgarden-Zhang 2022 eq. 19) and gains when it takes over liquidated positions at a discount.
On Hyperliquid's HLP and Lighter's LLP:
- **H1 (LVR):** on low-liquidation days, the vault's return per day falls with realised variance per day (slope < 0).
- **H2 (liquidation premium):** controlling for realised variance, the return rises with liquidation volume (slope > 0).
- **D (deposit rule, M1110):** depositing only when the predicted next-period return beats Livret A after tax and the
  drain hazard, using past data only, beats always-deposited at 1x.

## What is already known (cited, not redone)
- `docs/reviews/vaults_repro_20261222.md`: HLP 2.88 bp/day and LLP 3.01 bp/day in 2026 to 11-10; HLP's level is one
  event a year (+700 bp in the fortnight to 2026-02-04, +970 bp in the 2025-10-10 crash fortnight); LLP lost 535 bp on
  2025-10-11 and 673 bp on 2025-03-03. HLP's public history is 14-day steps (`allTime`); LLP's is daily (share price
  about 21:00 UTC). Both series were checked against the lab's earlier fetches (HLP identical at 99 points; LLP
  identical to R446's recorded prices and to the API's `daily_returns`, max diff 8.7e-14).
- `docs/reviews/vault_hazard_20261222.md`: pool drains 12.0%/yr, venue failure 4.6%/yr; expected loss 3.66%/yr
  = 1.00 bp/day for one vault (section 4). Kept unchanged here.
- ATLAS-E (`docs/reviews/method_atlas_econ_20261222.md` row 7, `scripts/atlas_econ_checks.py` lvr_sim): simulated LVR
  3.129 +- 0.006 bp/day against 3.125 at sigma 5%/day. Its "about 1,200 HLP days" does not exist publicly: HLP has 98
  usable 14-day steps before the cut.
- Other vault lanes, not touched and not read: R446 `dexvault_v1`, R447 `llpstake_v1`, R454-R456 (inventory). Their
  forward windows start 2026-11-11; this lane stops at 2026-10-01.
- HLP's liquidator sub-vault is not separated in `data/vaults_20261222` (parent `allTime` and `perpAllTime` only);
  no child-vault history is fetched, so the liquidation channel is measured with a market proxy (below).

## Data (all cut at 2026-10-01 00:00 UTC at read time)
| Input | Source | Read rule | Use |
|---|---|---|---|
| LLP share price | `data/vaults_20261222/llp_share_prices.csv` | CSV reader stops at the first row at or after the cut, before parsing it | daily window return p1/p0 - 1 |
| HLP account value, pnl | `data/vaults_20261222/hlp_alltime.csv` | same | step return dP/A0 (`lab.vault_nav.pnl_step_returns`, R446's rule) |
| BTCUSDT, ETHUSDT 1h | `data/klines_1h` (Binance) | pyarrow filter `t < cut` | RV_mkt |
| 109 Kraken PF_ perps 1h trade candles (assets on HL's main dex) | `data/deepbid_20261223/kraken_trade_1h`, symbols of `data/kraken_analytics_20261222/universe.csv` | pyarrow filter `time < cut` | RV_univ, USD conversion |
| Kraken daily liquidation volume (base units) | `data/kraken_analytics_20261222/daily/liquidation-volume` | stop at the first bucket ending after the cut | liquidation proxy L |
| Binance USD-M liquidations, first-of-month days | `data/tardis_free/liquidations/binance-futures` | file dates before the cut only | second-source check of L |

Second-source checks already run on the predictors before this freeze (no vault return read):
Binance BTCUSDT vs Kraken PF_XBTUSD daily realised variance, 1,369 days: correlation 0.9985, mean ratio 1.022.
Kraken universe liquidation USD vs Binance USD-M USDT-symbol liquidations on 45 first-of-month days 2023-01..2026-09:
Pearson of logs 0.55, Spearman 0.47, Binance about 8.2x Kraken (median). The proxy tracks market-wide liquidations
loosely; it is not HL's or Lighter's own liquidation flow.

## Features (point in time)
- **Windows.** LLP: consecutive share-price stamps (about 21:00 UTC to 21:00 UTC), 622 windows 2025-01-16..2026-09-30.
  HLP: consecutive `allTime` stamps (14-day steps, mean 12.6 days), 98 windows 2023-05-10..2026-09-30. A window
  (t0, t1] uses hourly bars whose end is in (t0, t1].
- **y:** window return / window length in days (return per day, fraction).
- **RV_mkt:** mean of BTC and ETH realised variance per day: sum of squared hourly log returns in the window (each
  capped at 0.25), scaled up by expected/observed hours when coverage >= 80%, divided by the window's days.
- **RV_univ:** the same per Kraken coin, averaged with weights = the coin's Kraken USD trade volume over the 30 UTC
  days before the window's start day (known at t0); coins with coverage < 80% or no weight are left out.
- **L:** sum over Kraken coins of liquidation base volume x the day's mean hourly close (USD), each UTC day weighted
  by its overlap with the window; per day; x_L = log(L per day); zL = x_L standardised over the vault's sample
  (a linear rescaling: t statistics do not depend on it). **Low-liquidation days** = x_L at or below the vault's
  sample median ("days without liquidations": no day has zero liquidations on Kraken).
- **Period fixed effects:** calendar quarter of t1 (LLP), calendar half-year of t1 (HLP), absorbing slow changes in
  the vault's size and competition.

## Regressions (each vault separately)
- **M1 (all windows):** y = FE + b_RV RV + b_L zL + e.
- **M2 (low-liquidation windows):** y = FE + b_RV RV + e.
- Each with RV = RV_mkt (primary) and RV = RV_univ (secondary).
- Robustness (reported, not deciding): M1 with RV_mkt without FE; M1 with RV_mkt and y winsorised at its 1st/99th
  percentiles.
- **Errors:** HC1 (one observation per calendar day for LLP, so day clusters equal HC1; one per step for HLP) and
  Newey-West Bartlett (lag 7 LLP, 2 HLP); every t uses the larger of the two standard errors.

## Predicted LVR slope and book scale (M1111)
- A maker with book scale b = P^2 |x'(P)| / equity loses b sigma^2 / 2 per unit time, so the slope of return per day on
  variance per day is -b/2. A constant-product pool has b = 1/4: slope **-1/8**. The CPMM multiple m = -8 b_RV (m = 1:
  the vault loses like a constant-product pool of its own equity). An order-book vault's b is not observed in public
  data; the estimate of m is the vault's own book scale.
- At the sample mean RV_mkt (sigma 2.95%/day on LLP's windows), a CPMM's LVR is 1.09 bp/day (1.71 on RV_univ); on HLP's
  windows 1.00 (1.57).

## Tests and decisions
- H1 per vault: M2 with RV_mkt, b_RV < 0 with t <= -1.96. H2 per vault: M1 with RV_mkt, b_L > 0 with t >= 1.96.
- Holm over the four primary tests (LLP H1, LLP H2, HLP H1, HLP H2), two-sided normal p: SUPPORTED needs the sign and
  Holm p <= 0.05; REVERSED is the opposite sign with Holm p <= 0.05; otherwise NOT SUPPORTED.
- **Vault verdict:** CONFIRMED (H1 and H2), PARTIAL (one), NULL (none). **Lane verdict:** CONFIRMED if a vault is
  CONFIRMED, PARTIAL if any primary test is SUPPORTED, else NULL (REVERSED tests named in the notes).
- The secondary (RV_univ) and robustness fits are read only for agreement in sign; they cannot rescue a primary test.

## Deposit rule (M1110), real time
- **Periods:** LLP, blocks of 7 consecutive daily windows (88 blocks); HLP, each step.
- **Predictor (expanding OLS, past periods only):** next period's return per day (bp) on this period's RV_mkt per day,
  log L per day and return per day; first prediction after 26 training pairs (LLP) / 13 (HLP).
- **Decision at the end of period i for period i+1:** deposit iff predicted return > hazard + Livret A / (1 - tax)
  = 1.00 + 0.4658 / 0.686 = **1.679 bp/day** pre-tax. Livret A 1.70%/yr tax-free (0.4658 bp/day); the vault's
  income at the 31.4% flat tax; drain hazard 1.00 bp/day while deposited (VAULTHAZARD section 4, expected loss, not
  simulated draws; losses offset gains in the same tax base, so tax applies to the net).
- **Score per period (bp/day, after tax, over Livret A):** in: 0.686 (r - 1.00) - 0.4658; out: 0; each switch costs
  0.686 x c / period days. Both books start deposited (no initial cost). HLP's 4-day lockup never binds at 14-day
  periods; LLP's LIT staking requirement (1 LIT per 10 USDC, R447) is not modelled.
- **Costs:** c = 6 bp per switch at 1x (round trip 12 bp: 10 bp EUR->USDC->EUR from the vaults review plus two ~1 USD
  transfers on a 10k EUR stake), 12 bp at 2x, 18 bp at 3x. Both books are at 1x (no leverage).
- **Decision:** rule minus always-deposited, calendar-day weighted mean, NW t (lag 4 LLP blocks, 2 HLP steps, larger
  of HC1/NW). PASS0 at 2x costs if the mean > 0 and t >= 1.96; else NULL. Gate 0 on seen data is never a money
  decision. Always-deposited's own after-tax excess and t are reported beside it.
- FX: the vault pays USD; the EUR hedge cost (EURBASE) is not deducted. Cash comparison in USD: 3-month T-bill about
  1.13 bp/day and the stake bar 1.52 bp/day are reported beside the raw means.

## Power (computed before this freeze; `results/power.json`, predictors and window stamps only)
Outcome sd cited from `docs/reviews/vaults_repro_20261222/power.csv`: LLP 101.9 bp/day with crash days, 8.0 bp/day in
2026; HLP 45.4 bp per 14-day step. Design effect 2 (LLP), 1.5 (HLP). MDE at two-sided 5%, 80% power, on the partial sd
of the regressor after FE and the other regressor.

| Vault, sd used | n (low-L n) | MDE b_RV M1 (CPMM multiple) | MDE b_RV M2 low-L (multiple) | MDE b_L, bp/day per sd |
|---|---|---|---|---|
| LLP, 101.9 bp | 622 (311) | 1.87 (15.0) | 6.10 (48.8) | 20.1 |
| LLP, 8.0 bp (calm) | 622 (311) | 0.147 (1.18) | 0.481 (3.85) | 1.59 |
| HLP, 45.4 bp/step | 98 (49) | 0.353 (2.83) | 0.778 (6.23) | 2.12 |

- **Read:** a CPMM-sized LVR (m = 1, about 1 bp/day) is below every MDE except LLP's M1 under the calm sd. H1 can
  only detect a book scale of about 4-50 CPMMs (LLP) or 3-6 (HLP). A null H1 bounds m; it does not show LVR is absent.
  H2 detects 2 bp/day per sd on HLP and 1.6-20 on LLP.
- Correlation of RV_mkt with zL: 0.53 (LLP), 0.69 (HLP); RV_mkt with RV_univ: 0.89 / 0.93.
- Deposit rule (rough, from the cited sd, half the periods out): MDE about 6.6 bp/day on LLP (61 weekly decisions)
  and 0.5 bp/day on HLP (84 step decisions). LLP's rule is a monitor-grade read; HLP's can decide.

## Trial count
22 = per vault 10 coefficients (M1 RV_mkt b_RV, b_L; M2 RV_mkt b_RV; the same three with RV_univ; no-FE b_RV, b_L;
winsorised b_RV, b_L) x 2 vaults + the deposit rule x 2 vaults. Program trials at registration:
`registry.program_trials()` = 9,786,715.

## Forecasts (registered with this freeze)
- F402: LLP H1 SUPPORTED, p 0.15.
- F403: H2 SUPPORTED for at least one vault, p 0.30.
- F404: deposit rule PASS0 at 2x costs for at least one vault, p 0.08.
Resolutions take F405-F407.

## Frozen inputs (sha256)
- `scripts/run_x_vaultlvr.py` a2e08d5e5461b1106af4647309fac19b856431a5ee235cdfe3ce8c106b1ebc5e
- `lab/vault_lvr.py` a16a36dc96c6967fa1c5bffbda47961ad260f9a71f527812ca2de133df0a0ce1
- `lab/vault_nav.py` 7233251f856655ea069f8a9f77d5c04c8c46cff2489abb8c3b4580a796765853
- `lab/prereg.py` 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508
- `tests/test_vault_lvr.py` 64e8fbc5ff35116121db1bf1a0a3b4d46ec128de58754951ca7c00a874d55554
- `docs/provenance/vaults_20261222.json` bd0db6f5ac6da825cf52de02f738254a9cbdd126dd00de655ae9b794fc9c37de
- `docs/provenance/kraken_analytics_20261222.json` 4d468d4b98a2fdec760896fef2cbf56ea96086ee5829c5b10e9da907d052f2c0
- `docs/provenance/deepbid_20261223.json` 244afd8cafd2d468e65427f4b89a6b84783cb7e845ce97717084f3e0f4536967
- `docs/provenance/klines_1h.json` 55e45182aade91c169b5a58b94ea9c831a64bc7753828fd276b7c94ed26e8de6
- `docs/provenance/tardis_free.json` bd8215c805b231cbe6db63dedb677129380abbe8ecddea52763db1113915ab87
- `experiments/x_vaultlvr_v1/results/power.json` b23ac6c336e587e48c528cfe35b4ad6ba9fe53119db2ce8269e4b14cecacd66c

## What would change the plan
Nothing after the freeze. A runner bug found later is fixed in a new versioned script with an impact note; if a
verdict could flip, the rerun is a new lane with a new id.
