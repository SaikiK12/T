# PREREG: x_stakealts_v1, does hedged staking on higher-yield coins (Kraken stake + Hyperliquid short; HYPE staked + HYPE perp short) beat the Livret A after tax?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R872
- **Owner (single writer):** Kiro unit STAKEALTS, branch `kiro/w10-stakealts`
- **Date registered (UTC):** 2026-12-23

Rounds: R872 (T1, S-A book, decisive), R873 (T2, S-B HYPE), R874 (T3, pass-through). R875 is not used.
Method rows: M1210 (S-A), M1209 (S-B), M1221 (S-A bonded variant, unbonding wait charged at the hurdle), M1222 (S-B
with kHYPE instead of native staking), M1223 (pass-through offset of Hyperliquid funding on Kraken-staked coins).
Forecasts F472-F474 are written before the run; F475-F477 resolve them. Gate 0 on seen data only: every funding and bar
row is before 2026-10-01 (pyarrow filters at read time). No reserved sample is read, pass or fail.

## Question
After costs at 2x and venue hazards, does (S-A) an equal-weight book of the coins Kraken stakes, bought on Kraken spot,
staked flexibly in Kraken Earn and hedged by the same coin's perp short on Hyperliquid, or (S-B) HYPE staked natively
on Hyperliquid and hedged by the HYPE perp, earn more than the after-tax Livret A hurdle H = 0.679 bp/day of capital?

## Why (inputs from other lanes, not re-derived here)
- YIELDTRI R884 (`experiments/x_yieldtri_v1/FINDINGS.md`): ETH/SOL hedged staking 2.89 bp/day of capital at 2x (L 2),
  0.48 in 2026; funding is 70-80% of the gross; pass-through pi 0.96 (ETH), 0.85 (SOL).
- MENDELEEV (`docs/reviews/edge_table_20261223.md`): protocol-cash-flow row 2 of 3 decided pass; candidates K06 (M1210)
  and K23 (M1209), expected about 1.5 bp/day, MDE80 1.57 and 1.49.
- STAKEHEDGE R893 (`experiments/x_stakehedge_v1/FINDINGS.md`): Hyperliquid's own funding is lower on staked coins
  (-0.59 per bp/day of staking rate, t -3.36, ATOM-driven). T3 measures that offset in money.

## Universe
- S-A: every coin-month m in 2025-10..2026-09 in which Kraken's staking page lists the coin with a "staking" rate
  (`data/stake_hedge_20261223/staking_snapshots.csv`, sha256 bceffc33...; the month's own snapshot, STAKEHEDGE's rule:
  mid of low/high, staking_only/v2_all queries, a coin missing in m but listed in m-1 and m+1 carries m-1's rates) and
  that has a Hyperliquid main-dex perp (symbols without ":") with funding and bars, and Kraken spot bars
  (`panel_bars_daily.parquet` venue `kraken_spot`). The power run found 20 coins and 192 coin-months (13-18 coins a
  month): ADA ATOM AVAX BNB BTC DOT DYM ETH HYPE INJ MINA MON NEAR POL SEI SOL SUI TAO TIA TRX. The flexible book needs
  a flexible rate; the bonded variant needs a bonded rate. "Alts" = the book without BTC, ETH and SOL.
- S-B: HYPE, 2025-01-01..2026-09-30 (native staking live since the end of 2024; HL HYPE perp from 2024-12-05).
- No coin is chosen by its outcome. The universe is whatever each month's snapshot lists; no survivorship filter.

## Data
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet` (manifest sha256 1bdcdd0f...), venue `hyperliquid`,
  hour >= 2025-01-01 and < 2026-10-01 in pyarrow; a day's funding to the short = 24 x mean hourly rate x 1e4 (>= 20
  hours, `lab.yieldtri.daily_funding_bp` rule). All guards kept (every book coin is guard `pass`, power.json).
- Bars: `panel_bars_daily.parquet`, Hyperliquid perps (`kind == perp`) and `kraken_spot`, day < 2026-10-01.
- Kraken staking rates: as above. kHYPE: DefiLlama pool 9f25a954 apyBase (`data/stake_hedge_20261223/defillama`,
  sha256 d2a41554..., points 2026-03-01..2026-09-30).
- Static facts read live on 2026-12-23 (`static/static_facts.json`, URL, time and sha256 each): Kraken Pro fees
  (www.kraken.com/pro/fees, sha256 c56048a0...: spot Tier 1 0.40% maker / 0.80% taker; stablecoin pairs Tier 1 0.20%);
  Hyperliquid fees page (b11051ef...: perps 0.045% / 0.015%, spot 0.070% / 0.040%); Hyperliquid staking docs
  (f756fdaa...: "At 400M total HYPE staked, the reward rate is approximately 2.37% per year", 7-day unstaking queue,
  1-day delegation lockup, no automatic slashing); Hyperliquid `meta` (8198558b..., maxLeverage per coin, copy in
  `static/hl_meta.json`). REBALANCE transfer costs `research/allocator/transfer_costs.json` (sha256 732190bc...).
- Second sources (power.json, no outcome): Kraken spot vs Binance spot daily closes on the book coin-days, median
  |log diff| 7.05 bp, p95 32.5 bp (6,577 coin-days; max 1,650 bp, the 2025-10-10/11 crash); kHYPE apyBase median
  1.95%/yr (p10 1.78, p90 2.21) against the docs' 2.37% anchor (kHYPE is net of Kinetiq's fee; the native rate falls
  with total stake).

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, units | Window and close rule | Available by decision time? | Revision / missing |
|---|---|---|---|---|---|
| eligible(c, m) | Kraken staking snapshot of month m | Wayback copy of kraken.com/features/staking | one snapshot a month (dates 05..27) | yes for the posted rate of that month; the snapshot may be up to 4 weeks into the month | gap fill m-1 if m-1 and m+1 list it |
| s_flex, s_bond (bp/day) | flex/bonded mid rate %/yr | Kraken Earn | month's snapshot | as above | NaN -> coin not in that variant |
| f (bp/day to the short) | rate_per_hour | Hyperliquid funding | UTC day, >= 20 hours | yes, accrued during the day | NaN day skipped |
| spot, perp moves (bp) | daily open/close/high | Kraken spot, HL perp bars | 00:00 UTC day | yes | NaN day skipped |
| mm | maxLeverage | HL meta, 2026-12-23 | static | today's spec, applied to the past | coin missing -> 3x |

## Power (run before this file was written: `scripts/run_x_stakealts.py power`, `power.json`; dispersion only)
| Series | SE | n / clusters | MDE80 (bp/day) |
|---|---|---|---|
| T1 S-A flexible book, L 1, 2x, 2025-10..2026-09 (decides) | 0.659 | 365 days / 12 months | **1.84** |
| T1 same, 2026-01..09 | 0.435 | 273 / 9 | 1.22 |
| T1 S-A book at L 2, 2x | 2.111 | 365 / 12 | 5.91 (the liquidation leg alone has SE 2.02) |
| T2 S-B HYPE, L 1, 2x, NW lag 14 (decides) | 0.255 | 638 days | **0.72** |
| T2 same at L 2 | 0.336 | 638 | 0.94 |
| T3 book funding offset | 0.403 | 365 / 12 | 1.13 |

- Decision leverage: L 1 for both, because it has the smaller MDE80 (at L 2 the alts' 3x-5x maximum leverage puts the
  short within a 29-36% rally of liquidation, and those liquidations dominate the variance). L 2 is reported.
- Power at the expected effect: if T1's true net is 1.5 bp/day (MENDELEEV), the test of net - H (SE 0.659) has power
  Phi(0.82/0.659 - 1.96) = 0.24. T1 is weak: it can PASS only if the net is above about 1.97 and FAIL only if it is
  below about -0.61. MENDELEEV's MDE80 1.57 assumed sigma 4 and deff 4; the measured SE is larger. T2 at L 1 detects
  0.72 bp/day above H with 80% power.

## Structures and money formulas (`lab/yieldtri.py`, known-answer tests in `tests/test_x_stakealts.py`)
- Capital K = N (1 + 1/L): the staked coin worth N plus the perp margin N/L. Notional share n = 1/(1 + 1/L); n_t =
  n (1 + x_t), x_t the move since the last reset. Day gross (bp of capital) = n_t x (stake + spot - perp + funding),
  `cross_day_gross_cap`; stake = the month's posted rate in bp/day (`apr_pct_bp_day`).
- Band rule (R884): maintenance mm = 1/(2 x maxLeverage); liquidation distance x_liq = (1/L - mm)/(1 + mm). If the
  day's high crosses x_liq: liquidation (unhedged spot from x_liq to the close, the maintenance margin and a perp fill
  lost, re-entry selling spot for new margin). Else if |x| at the close >= 0.4 x_liq: reset, both legs trade |x| x n
  (`cross_reset_cost_cap`).
- Spells: consecutive eligible months of a coin form a spell. Entry on its first valid day and exit on its last (the
  sample end included) each cost `spell_cost_cap` = n (spot side + perp side) + (n/L) x margin conversion side.
- Costs at 1x, bp of notional per side (all multiplied by 1, 2, 3; **2x decides**): Kraken spot 40 (Tier 1 maker; the
  2x row equals the Tier 1 taker 0.80%), EUR->USDC margin 20 (stablecoin Tier 1), Hyperliquid perp 7.6 (the carry's
  measured cost per leg-side, R510), Hyperliquid spot 4.0 (maker), kHYPE DEX entry 8. Transfers: REBALANCE's band-rule
  bp/day at 10,000 EUR for the lane's L and cost multiple (`transfer_costs.json`; S-A only, S-B moves between its own
  accounts on one venue for free).
- Hazards (bp/day of capital, `hazard_bp_day`): S-A: Kraken C1 (Jeffreys 0/51.5 = 0.97%/yr, severity 0.25) on the
  staked share n; Hyperliquid C3 (5.33%/yr, severity 0.4875) on the margin share n/L; slashing allowance 0.10%/yr on n
  (an assumption: no source). S-B: Hyperliquid once on all the capital (both legs on it); no slashing (docs);
  kHYPE adds R884's LST hazard on n.
- S-A bonded variant (M1221): bonded rate; each spell exit also charges the lockup (`bonded_lockup_s`, max over the
  coin's months) at the hurdle on n (`unbond_charge_cap`). The hedge during the wait is not modelled further.
- S-B (M1209): stake = 2.37%/yr every day (docs anchor; no total-stake history is held). Spot leg = the perp's own move
  (no Hyperliquid spot bars are held; the basis term is 0 and telescopes in any case). Exit charges 7 days at the hurdle
  on n; a reset also loses 7 days of staking on the moved part. kHYPE variant (M1222): DefiLlama apyBase per day,
  2026-03..09 only, no exit wait.
- Hurdle H = 0.0170/365 x 1e4 / (1 - 0.314) = 0.679 bp/day of capital (Livret A after the 31.4% flat tax, EURBASE).
  Cash: 1.13 bp/day (3-month T-bill, USD, pre-tax).

## Tests and decision rules
- **T1 (R872, decides S-A, M1210).** Book = equal-weight daily mean over the coins active that day; statistic = mean
  daily book net at L 1, 2x, 2025-10-01..2026-09-30; inference: month-clustered CR1 (12 clusters,
  `lab.yieldtri.cluster_stats`). **PASS** iff (i) t(net - H) >= 1.96 at 2x, (ii) the 3x net > H, (iii) the
  2026-01..09 net at 2x > H. **FAIL** iff t(net - H) <= -1.96. Else **NULL**. Reported: 1x/2x/3x, L 1 and L 2,
  flexible and bonded, all coins and alts, each over the full window and 2026; per-coin and coin-month rows. M1210's
  own falsification line (net <= cash 1.13 or month-clustered t against cash < 2) is recorded as a second reading.
- **T2 (R873, decides S-B, M1209).** Daily net of the one HYPE spell at L 1, 2x, 2025-01-01..2026-09-30;
  Newey-West t (lag 14, calendar days, `lab.stats.newey_west_t`). Same PASS/FAIL/NULL rule as T1 with NW t. M1209's
  falsification line (net <= cash or NW t against cash < 2) recorded as a second reading. kHYPE cells descriptive.
- **T3 (R874, M1223, descriptive with a test).** For each S-A book coin-day: offset = HL funding of the coin minus the
  same day's median HL funding over main-dex coins that Kraken did not stake that month. Book offset = daily mean over
  book coins, month-clustered; "Hyperliquid hedgers eat the yield" iff t <= -1.96. Money: -n x offset at L 1 and L 2;
  share of the flexible (and best) staking yield eaten = -mean offset / mean rate over book coin-months; per coin
  pi = 1 + offset/rate (`pass_through`); pooled slope of the coin-month offset on the best rate, month-clustered.
- **Profile (in R872's trials).** Month skew, worst month, 1-in-20 year after tax and P(beat the Livret A) from 20,000
  draws of 12 iid months (R884's rule) for S-A and S-B at L 1 and L 2, plus 2026-only; funding-crash exposure: the
  first sample month's S-A coins replayed through Binance's 2022-11 funding (plus 30 days of their 2025-10 flexible
  rate, no costs or price legs), and the worst calendar month of their Hyperliquid funding in 2025-01..09.
- **Allocator.** One population-row proposal per structure (`results/population_row_proposal.csv`), not applied.
- Multiplicity: every cell is a trial (`results/summary.json` "trials"); read against `registry.program_trials()`.

## Run
- `OMP_NUM_THREADS=1 python scripts/run_x_stakealts.py run` verifies this file's sha256 first and refuses a second
  read (`results/.read_started`). It records its own sha256, `lab/yieldtri.py`'s and the inputs'.
- Post hoc checks, if any, go to `results/posthoc.json` and decide nothing.

## Not done (stated before the run)
- The EEA list: snapshots come from crawler countries US/IN/LT/CA; only 2026-01 is an EEA (LT) snapshot. Availability
  to a French Kraken account is assumed equal to the snapshot's list.
- Kraken's staking rate is the posted mid of a range, not the paid rate. The HYPE rate is a constant anchor.
- No order-book depth, no Kraken spot half-spread beyond the fee (the 2x and 3x rows cover it), no EUR/USD move, no
  French tax treatment of staking rewards (an open question in R884).
