# House vaults reproduced from raw public data, and what a small stake would earn after tail risk (2026-12-22)

VAULTS unit, wave 2 of campaign 1. Branch `kiro/w2-vaults`. The lab's claim (`docs/reviews/yields_20261203.md`,
`docs/reviews/approach_yield_20261203.md` §6): the house vaults HLP (Hyperliquid) and LLP (Lighter) paid about
3 bp a day in 2026, the only payers measured above the stake's bar of 1.52 bp a day. `docs/reviews/process_v2_20261222.md`
ranks a tail-sized HLP/LLP deposit with an e-process kill rule as bet #2.

**Verdict: CONFIRMED in sample.** From fresh API pulls, HLP earned 2.88 bp a day over 2026 to 11-10 (lab: 2.94).
LLP earned 2.99 over 2026 to 11-09 (lab: 2.99; 3.01 to 11-10). Half of each earned 2.93 (lab: 2.97). R449's hedged
pool books also reproduce: GM ETH-USDC earned 1.87 (lab 1.96) and JLP 1.52 (lab 1.53). The excess over the T-bill is about 1.9 bp a day, not 3.
After a haircut for drains and venue failure, the expected excess is about 1.1-1.5 bp a day in the low and middle
scenarios. That is about 158-183 € a year on 2,000 € and 4,190-4,820 € on 50,000 €, T-bill included. The 1-in-20-year
loss is either about 0.5% (a bad market year) or 38-50% (a drain), depending on a hazard nobody has measured.

Code: `scripts/fetch_vault_nav.py` (fetch), `scripts/vault_repro.py` (every number below), `lab/vault_nav.py`
(arithmetic, known-answer tests in `tests/test_vault_nav.py`). Outputs: `docs/reviews/vaults_repro_20261222/*.csv`,
`checks.json`, `run_log.txt`. Data: `data/vaults_20261222/` (pool link), `docs/provenance/vaults_20261222.json`.

## 0. Reserved windows: every series stops at 2026-11-10
- R446 (`dexvault_v1`, HLP and LLP) and R447 (`llpstake_v1`, LLP with the LIT stake) score forward days from
  **2026-11-11**. R449 (`jlphedge_v1`, JLP and GM ETH-USDC hedged) scores from 2026-11-12. R454/R455 read HLP's and
  LLP's inventories from 2026-11-12. R548 (the HLP + LLP pair) was withdrawn before its freeze.
- So **2026-11-10 is the last unreserved date** for every series here.
- `fetch_vault_nav.py` parses each answer in memory and drops every point at or after 2026-11-11 00:00 UTC before
  anything is written or printed. It records the raw body's sha256 and the count of dropped points, never their values
  (`fetch_log.json`). It never saves fields that describe a vault today: APR, followers, TVL, shares.
- The lab's recordings are read only at commits fetched before the cut: `claude/okx-xperp-data` 55a0b58 (R446's
  gate-0 commit; HLP fetched 2026-11-10 20:30 UTC) and `claude/hl-vaults-data` ed333fff (HLP allTime fetched
  2026-11-10 23:12 UTC).
- **Disclosure.** While inspecting file layouts, two things after the cut were printed once:
  - the last row of the pool's Hyperliquid ETH daily bars (2026-11-29) and of its ETH funding, which are market data
    and not a lane's P&L;
  - DefiLlama's 2026-12-21 pool list with today's TVLs (HLP $135M), which contains no return figure.

  No statistic uses either.
- Two inputs end later but were cut at 11-10: A1's daily book (`experiments/xfund_eea_v1/results/daily.csv`,
  in sample to 11-15) and DTB3.

## 1. Data and second-source checks
| Series | Source | Points kept | Second source | Result |
|---|---|---|---|---|
| HLP | `vaultDetails` `allTime` (2023-05-10 .. 2026-10-28 23:00, 14-day steps) | 101 | the lab's two fetches of 2026-11-10 | **identical** at 99 common points (account value and pnl, diff 0) |
| HLP, 10-28 → 11-10 | not in the fresh pull (the next allTime point is reserved) | — | `month` window of the 55a0b58 snapshot | one 12.9-day step, +104.5 bp |
| LLP | `account?by=index&value=281474976710654`, `pool_info.share_prices` (daily, about 21:00 UTC) | 664 | R446's recorded share prices (34 sampled days); the API's own `daily_returns` | identical; ratio vs `daily_returns` max diff 8.7e-14 |
| JLP | DefiLlama coins (2 decimals before 2024) | 1,079 | GeckoTerminal JLP/USDC pool closes, 2026-05-12..11-10 | median level diff 0.006%, daily corr 0.988, mean 0.56 vs 0.53 bp/day |
| GM ETH-USDC, GM BTC-USDC, MLP, GLP | DefiLlama coins | 1,096-1,133 | none in time | unchecked |
| gDAI (gTrade) | DefiLlama coins | 1,334 | none | **level drops of −35% (2025-01-23) and −18% (2026-02-09) that never recover; not verified, not used** |
| gUSDC (gTrade) | DefiLlama coins | 702 | — | 2 decimals, 39 gaps: not usable |
| DTB3 | `experiments/a_wfcarry_v1/inputs/tbill_dtb3_20261221.csv` | — | DGS3MO (`data/defi_yields/dgs3mo.csv`) | coupon equivalent 0.058 pts below DGS3MO on average (965 days) |

- The T-bill leg is `lab.tbill.daily_from_discount` (DTB3 is a discount rate), lagged one day: 1.04 bp a day in 2026,
  not the 1.13 the lab's bar assumes.
- Not reproduced: dYdX MegaVault (the indexer serves daily points only from 2026-09-24, and the lab found its equity
  does not reconcile), GMX GLV (no public price history found), Aster ALP and Ostium OLP (DefiLlama has no price at the
  addresses tried), Drift.

## 2. Reproduction of the lab's numbers
| Book, 2026 to 11-10 | Lab | This unit | Gap and reason |
|---|---|---|---|
| HLP | 2.94 bp/day (945 bp over 321 days) | **2.88** on the fresh grid (925 bp); **2.945** on R446's own grid; 2.80 modified Dietz | The allTime grid moves with the fetch time. R446's last two steps were 10-26 → 11-08 18:49 (−13 bp) and a 2.1-day stub (+139.5 bp). The fresh grid has one step 10-28 → 11-10 (+104.5 bp). Inside it HLP lost $24.7M to withdrawals, and an 11-08 pnl jump of +$2.24M (+151 bp in seven hours) is divided by the larger starting account value. |
| HLP without the 2026-01-21 → 02-04 fortnight (+699.7 bp, +$18.8M) | 0.80 | 0.73 | same |
| LLP, 2026-01-01..11-09 | 2.99 | **2.986** (3.01 to 11-10) | none |
| HLP + LLP, half each | 2.97 | 2.93 (2.97 on R446's grid) | the HLP grid |
| LLP, 12 months to 2026-09-30 | 2.19 | 2.19 | none |
| HLP, 12 months to 2026-09-30 | 4.50 (fortnights spread over days) | 4.65 (steps booked on their end day) | booking convention |

**R449's hedged pool books, re-implemented independently** (`hedged_vs_r449.csv`). The pool token is short the perps on
Hyperliquid, with rolling 60-day OLS slopes clipped to 0-1 and margin 1:1. Costs: 6 bp per unit of hedge traded and
30 bp a year of pool round trip. Prices: DefiLlama pool prices and the pool's Hyperliquid daily bars and hourly
funding (`data/allvenue_funding/hyperliquid`, cut at 11-10).

| Book | Window | Lab (R449 `daily.csv`) | This unit | Daily corr with the lab's book | Excess over T-bill (NW t) |
|---|---|---|---|---|---|
| G: GM ETH-USDC hedged with ETH | 2026 to 11-10 | 1.96 bp/day | **1.87** | 0.998 | 0.82 (1.42) |
| G | 12 m to 2026-09-30 | 1.78 | 1.69 | 0.998 | 0.66 (1.02) |
| J: JLP hedged with SOL, ETH, BTC | 2026 to 11-10 | 1.53 | **1.52** | 0.995 | 0.48 (1.46) |
| J | 12 m to 2026-09-30 | 1.40 | 1.41 | 0.996 | 0.38 (1.09) |

Both are CONFIRMED within 0.1 bp a day. The small gap on G comes from R449's span and age rules for its regression
(`scripts/run_jlphedge.py:51-53`), which this version does not copy. In 2026 the hedged pools beat cash by 0.5-0.8 bp a
day, and neither excess is distinguishable from zero.

The stub the lab left unchecked is real in HLP's own data: the `month` window shows the +$2.24M step between 11-08
15:58 and 23:17 UTC (`hlp_steps.csv`, `run_log.txt`).

## 3. Per vault (bp a day of capital; excess over the coupon-equivalent T-bill; NW t on the daily excess, lag 10; HLP on 14-day steps, lag 4)
| Vault | Window | bp/day | T-bill | Excess | NW t | %/yr compounded | Worst step or day | Max drawdown | Longest under water |
|---|---|---|---|---|---|---|---|---|---|
| HLP | 2026 to 11-10 | 2.88 | 1.04 | 1.84 | 0.91 | 10.8 | −51 bp (14 days to 04-15) | −0.51% | 154 days |
| HLP | 12 m to 2026-09-30 | 4.65 | 1.03 | 3.62 | 1.32 | 17.7 | −80 bp (to 2025-11-12) | −0.80% | 154 |
| HLP | 2025 | 4.81 | 1.15 | 3.66 | 1.71 | 18.6 | −80 bp | −0.80% | 56 |
| HLP | 2024 | 16.89 | 1.41 | 15.49 | 2.64 | 81.4 | +3 bp (no losing step) | 0 | 0 |
| LLP | 2026 to 11-10 | 3.01 | 1.04 | 1.97 | 3.49 | 11.6 | −40 bp (03-09) | −0.49% | 57 |
| LLP | 12 m to 2026-09-30 | 2.19 | 1.03 | 1.16 | 0.84 | 8.1 | −535 bp (2025-10-11) | −5.35% | 118 |
| LLP | 2025 (from 01-17) | 35.44 | 1.14 | 34.30 | 3.22 | 251.5 | −673 bp (2025-03-03) | −8.94% | 82 |
| JLP (unhedged) | 2026 to 11-10 | −1.69 | 1.04 | −2.73 | −0.23 | −12.3 | −957 bp (02-05) | −35.5% | 300 |
| JLP | 2024 | 24.51 | 1.40 | 23.11 | 3.95 | 135.0 | −593 bp | −10.1% | 47 |
| GM ETH-USDC (unhedged) | 2026 to 11-09 | −0.60 | 1.04 | −1.64 | −0.18 | −6.8 | −860 bp (02-05) | −28.2% | 299 |
| GM BTC-USDC (unhedged) | 2026 to 11-09 | 1.06 | 1.04 | 0.02 | 0.00 | 1.0 | −884 bp (02-05) | −19.9% | 250 |
| MLP (MUX) | 2026 to 11-09 | −1.53 | 1.04 | −2.58 | −0.36 | −8.1 | −764 bp (02-05) | −23.0% | 299 |
| GLP (GMX v1) | 2025 to 07-09 | — | — | — | — | — | −95.7% marked on 07-09 (exploit; §4) | — | — |

All windows, the per-year rows and gDAI are in `summary.csv`.
- **HLP's level is one event a year.** 700 of its 925 bp in 2026 came from the fortnight to 02-04. In the 12 months
  to 09-30, +970 bp came from the fortnight of the 10-10 crash. Every other 2026 fortnight averaged 0.73 bp a day,
  below cash.
- HLP's time under water is long even at 14-day resolution: 154 days from the 2026-04-15 dip. A 14-day step nets
  losses inside it against gains, so its drawdowns are lower bounds.
- **The pool tokens are market books, not yields.** JLP, GM and MLP hold SOL, ETH and BTC, and lost 20-46% from peak in
  2025-26. Hedged, they earn 1.5-1.9 bp a day (§2).

### Tails on the named days (bp; HLP on the 14-day step that contains the day)
| Vault | 2025-03-26 (JELLY) | 2025-10-10 | 2025-10-11 | 2026-02-03 | 2026-02-05 |
|---|---|---|---|---|---|
| HLP step | +35.1 (03-12 → 03-26) | +970.3 (10-01 → 10-15) | same step | +699.7 (01-21 → 02-04) | — |
| LLP | +377.9 | +13.9 | **−534.8** | +40.7 | +25.2 |
| JLP | −202.5 | −675.6 | −275.7 | −384.7 | −957.3 |
| GM ETH-USDC | −108.1 | −512.0 | −98.2 | −221.8 | −859.7 |
| MLP | −73.3 | −473.8 | −80.1 | −174.2 | −763.6 |

- **JELLY** does not show as a loss for a depositor. HLP's fortnight to 03-26 23:50 netted +$1.24M (+0.35%), after the
  validators delisted the market the same day. The intraday mark-to-market loss (reported at up to about $12M) is
  invisible at this resolution and was not verified here. What protected depositors was a venue decision, which is
  itself a governance risk.
- HLP's real losing events are visible: the 2025-03-12 ETH-whale liquidation (−$3.96M, −0.78% for the step), the
  2025-11-12 POPCAT step (−$4.66M, −0.80%) and 2026-04-15 (−$2.28M, −0.51%). In 2023, when HLP was $1-13M, it had
  14-day losses of up to −4.4%.

### Lockups, caps, fees (docs fetched 2026-12-22 unless marked)
| Vault | Lockup | Cap | Fees | Source |
|---|---|---|---|---|
| HLP | 4 days after the last deposit | none seen (`allowDeposits` true) | protocol vault: commission 0.0 (API); "no fees or profit share" | HL docs, protocol-vaults page; `hlp_meta.json`; R446 PREREG |
| LLP | none; 5-minute withdrawal cooldown | **10 USDC per LIT staked**; staking pays a fixed 6% APR; unstaking locks 3 days | operator fee 0.0000 (API) | Lighter docs, public-pools and LIT-utility pages |
| JLP | none (swap or burn) | none | mint/burn fee depends on the asset's pool weight; the pool keeps 75% of trading fees | Jupiter docs, JLP page |
| GM / GLV | none | per-market caps | buy/sell fees | GMX docs page returned 404; not checked |

## 4. Risk
### Dated blowups (DefiLlama's hack list `data/vaults_20261222/llama_hacks.json`, before the cut, plus events in the vaults' own data)
| Date | Pool or venue | Event | Loss | Loss to a depositor | Source |
|---|---|---|---|---|---|
| 2022-05-11 | Drift v1 | market manipulation | $14.5M | 0 net (returned $14.5M) | DefiLlama |
| 2022-10-11 | Mango Markets v3 | oracle manipulation | $115M | not verified | DefiLlama |
| 2023-07..12 | HLP ($1-13M) | trading losses | −$0.05M to −$0.59M a step | −4.0% to −4.4% per 14 days; max drawdown −5.8% | this unit |
| 2023-11-18 | dYdX v3 | YFI manipulation | $9.0M | insurance fund (not depositors) | DefiLlama |
| 2025-03-03 | LLP | crash day | — | −6.73% in a day; drawdown −8.94% | this unit |
| 2025-03-12 | HLP | ETH 50x whale liquidated into HLP | −$3.96M in the step | −0.78% | this unit |
| 2025-03-26 | HLP | JELLY squeeze, market delisted by validators | about $12M marked intraday (not verified) | +0.35% for the step | this unit |
| 2025-04-14 | KiloEx | oracle manipulation | $7.5M | $0.75M net after the return | DefiLlama |
| 2025-07-09 | GMX v1 GLP | reentrancy | $42M | $2M net after $40M returned; DefiLlama marks GLP −95.7% on the day (redemptions halted) | DefiLlama; this unit |
| 2025-10-11 | LLP | 10-10 crash, backstop liquidations | — | −5.35% in a day; 118 days under water | this unit |
| 2025-10-15 | Typus Perp (Sui) | oracle misconfiguration | $3.4M | pool share not known | DefiLlama |
| 2025-11-12 | HLP | POPCAT step | −$4.66M | −0.80% | this unit |
| 2026-04-01 | Drift | proxy-upgrade hijack | $295M | venue failure; recovery not known | DefiLlama; lab §6 |
| 2026-04-30 | Wasabi Perps | deployer key compromised | $5.5M | not known | DefiLlama |
| 2026-07-15 | Ostium OLP | private key compromised | $23.8M | about 38% of TVL (lab §6, The Block) | DefiLlama; lab §6 |
| 2026-11-10 | Arcus Perps | withdrawal logic flaw | $2.2M | 0 net (returned) | DefiLlama |

From 2025-01-01 to 2026-11-10, seven perp-DEX pool or venue events kept $1M or more after returns: GMX v1, Typus,
Mars, Aftermath, Wasabi, Ostium and Drift. Two took a large share of depositors' money: Ostium (a house pool) and Drift
(a venue). Neither HLP nor LLP has had a drain.

### Haircut model (assumptions; `haircut.csv`)
- The hazard is not measured: no denominator of pool-years exists in the lab. The scenarios bracket the count above.
  - **low:** drain 2%/yr at 38% loss; venue failure 0.5%/yr at 50%.
  - **mid:** drain 3.3%/yr (one Ostium in about 30 pool-years) at 38%; venue failure 2%/yr at 50%.
  - **high:** drain 10%/yr at 50%; venue failure 4%/yr at 100%.
- Expected haircut: 0.28 / 0.62 / 2.47 bp a day.
- Fixed costs are assumed at 12 €/yr on 2,000 € and 60 €/yr on 50,000 € (a 0.1% EUR→USDC round trip plus transfers).
  That is 0.16 and 0.03 bp a day.
- The 1-in-20-year loss is the 95th percentile of the year's event loss (Poisson, two events exact; `annual_loss_quantile`),
  or the worst in-sample drawdown, whichever is larger.

**HLP + LLP, half each, on the 2026 level (excess 1.91 bp a day):**
| Scenario | Net excess, bp/day (2k € / 50k €) | Net with T-bill, € a year on 2,000 € | on 50,000 € | Chance of an event loss in a year | 1-in-20-year loss |
|---|---|---|---|---|---|
| low | 1.47 / 1.60 | 183 € | 4,816 € | 2.5% | 0.5%: 10 € / 251 € (market) |
| mid | 1.12 / 1.26 | 158 € | 4,194 € | 5.2% | **38%: 760 € / 19,000 €** (event) |
| high | −0.72 / −0.59 | 23 € | 821 € | 13.1% | 50%: 1,000 € / 25,000 € |
| cash (T-bill) | 0 | 76 € | 1,898 € | — | 0 |

- On the 12-month level with the crash inside (excess 2.39), the mid scenario nets 1.61 / 1.74 bp a day:
  193 € and 5,054 € a year.
- **Read the 1-in-20 column with care.** It jumps from 0.5% to 38% when the yearly event chance crosses 5%. The mid
  scenario sits on that edge. An honest summary is "about a 2-13% chance a year of losing 38-100% of the deposit, on
  top of drawdowns of up to 5-9% in a crash".
- Each vault alone is in `haircut.csv`. LLP on its 12-month level nets only 0.38-0.51 bp a day in the mid scenario.
- **LLP as a depositor must hold it.** It needs 1 LIT staked per 10 USDC. R447's hedged unit earned +10.04%/yr on all
  capital (2026-01-15..11-10, gate 0, seen), against +10.8% for LLP alone. For 1,000 € in LLP that is about 117 LIT
  plus a short hedge.
- **Euro investor:** the vaults pay in USD. An unhedged stake carries EUR/USD moves, which are larger than the yield.
  Hedging costs about the rate gap, so the excess over a T-bill is the comparable figure.

### Access from France (not legal advice)
- **HLP and LLP:** no KYC. The lab read both venues' terms on 2026-11-10 and found no exclusion of France (R446
  PREREG). They were not re-read today: hyperliquid.xyz/terms returned HTTP 403.
- **JLP, GM:** terms not read. jup.ag/terms-of-use returned 404, and gmx.io/terms and app.hyperliquid.xyz/terms are
  JavaScript shells (116 bytes) with no readable text.
- None of these venues is an authorised CASP under MiCA. EUR→USDC goes through an EEA exchange, and the owner checks
  tax and status.

## 5. Co-movement with the funding-carry books (`comove.csv`, `comove_hlp_steps.csv`, `crash_days.csv`)
| Pair | Daily corr | Monthly corr (months) | Book on the vault's worst 5% days | Vault on the book's worst 5% days |
|---|---|---|---|---|
| LLP vs A1 (Kraken + HL carry, 2025-12-08..2026-11-10) | −0.03 | −0.25 (11) | 7.0 bp (mean 6.7) | 2.7 bp (mean 2.9) |
| LLP vs A4 (12 pairs, 2025-01..2026-09) | −0.00 | −0.27 (20) | 0.2 bp (mean 1.5) | 2.5 bp (mean 21.2) |
| JLP / GM / MLP vs A4 (2023-09..2026-09) | −0.03 to −0.04 | +0.13 to +0.33 (34-36) | 1.3-1.9 bp | +28 to +42 bp |
| HLP 14-day steps vs A4 (97 steps) | corr 0.08, Spearman 0.00 | — | — | in A4's 3 worst steps HLP made −80, +35, +11 bp |

- **They lose in the same crash only sometimes.** On 2025-10-11, LLP lost 535 bp and A4 lost 22.7 bp on the same day.
  That is the one day in the sample in both books' worst 5%; independence predicts 0.8-1.6. HLP gained 9.70% in that
  crash fortnight.
- On 2026-02-05 the pool tokens lost 7.6-9.6%, while LLP gained 25 bp, A4 11.5 bp and A1 39 bp.
- The pool tokens move with A4 month by month (+0.13 to +0.33): both earn when leveraged longs pay. Against A1 the
  monthly correlation is negative, on only 11 months.
- **For a combined vault + carry book:** day to day the returns are close to independent. Splitting money between the
  two lowers the variance of the market part. It does not lower the drain or venue tail, which is specific to each
  venue. HLP and A1 share Hyperliquid, so a Hyperliquid failure would hit both legs at once.

### A combined LLP + carry book, in sample (`mix_llp_carry.csv`; daily rebalanced weights, seen days, no drain inside)
| Carry book and window | LLP weight | bp/day | sd, bp | Sharpe (annual) | Worst day | Max drawdown |
|---|---|---|---|---|---|---|
| A1, 2025-12-08..2026-11-10 (338 days) | 0 | 6.72 | 18.1 | 7.1 | −47 bp | −0.57% |
| | 0.5 | 4.82 | 9.7 | 9.5 | −27 bp | −0.43% |
| | 1 | 2.92 | 7.8 | 7.2 | −40 bp | −0.49% |
| A4, 2026-01-01..09-30 (273 days) | 0 | 2.60 | 9.5 | 5.2 | −42 bp | −0.51% |
| | 0.5 | 2.79 | 6.1 | 8.8 | −20 bp | −0.28% |
| A4, 2025-01-17..2026-09-30 (622 days, LLP's crash days inside) | 0.5 | 11.34 | 52.7 | 4.1 | −335 bp (2025-03-03) | −4.49% |

- Half and half cuts the daily sd by about 40-50% against either book alone, because the daily correlation is near 0.
- This is a seen sample. A1's rule was picked on its window, and LLP's 2026 had no crash day. The drain or venue tail
  of §4 comes on top and does not diversify within one venue.

## 6. A forward test? Power first (`power.csv`)
| Series | sd, bp a day (long-run) | MDE at 90 / 180 / 365 days (one-sided 5%, 80%) | Anytime crossing day at a +1.3 bp/day effect |
|---|---|---|---|
| LLP, 2026's sd | 8.0 (10.0) | 2.61 / 1.85 / 1.30 bp | about 602 days |
| LLP, whole window (crash days inside) | 102 (145) | 38 / 27 / 19 bp | not within 1,095 |
| HLP, 14-day steps 2025-26 | 45 | 11.9 / 8.4 / 5.9 bp | not within 1,095 |

- **No new lane is registered; ids R820-R839, M1120-M1139 and F360-F379 are unused.**
  - R446 already reads HLP and LLP forward, and R447 reads LLP with its stake. LLP's 2026 excess (1.97) is detectable
    at 180 days only if no crash day falls in the window. HLP cannot be decided within a year, as R446's FINDINGS say.
  - A new lane on HLP/LLP forward days would re-read R446's sealed series. The R548 critic rejected that for the pair.
  - An e-process kill monitor at the expected net effect would take about 600 calm days to cross. It is a risk rule,
    not a test.
- **How the two e-processes would have behaved on LLP's seen days** (`ekill_llp.csv`; `lab.anytime_v2.monitor`,
  pass at E ≥ 20 on mean ≤ 0, kill at E ≥ 10 on mean ≥ 0.62 bp a day; descriptive, decides nothing):

  | Start | Days to 11-10 | Pass crossed | Kill crossed | Mean excess |
  |---|---|---|---|---|
  | 2025-04-01 | 589 | day 82 (2025-06-21) | never | 6.33 bp |
  | 2025-07-01 | 498 | day 55 (2025-08-24) | never | 3.57 bp |
  | 2025-10-01 | 406 | **never** | never | 1.25 bp |
  | 2026-01-01 | 314 | day 30 (2026-01-30, the burn-in) | never | 1.97 bp |

  - In a calm year LLP passes within a month: its 2026 daily sd (8 bp) is small against its mean.
  - One crash day ten days after the start (2025-10-11, −536 bp of excess) wipes out the evidence for the rest of the
    sample.
  - The kill process never fired, and it could not have fired before the crash. A kill rule stops a slow decay; it does
    not protect against a jump or a drain. The deposit's size has to come from the tail model in §4.
- **Proposal for the owner:** after R446's 90-day read (2027-02-08, not before), size any real deposit by the drain
  tail (§4), not by the in-sample mean. Then register the kill rule (lab/anytime_v2, kill at E ≥ 10 on mean ≤ the T-bill)
  as the deposit's monitor.

## 7. What was not checked
- HLP's intraday path: the JELLY marks, the 10-10 cascade, and drawdowns inside 14-day steps. HLP's daily path before
  2026-10-11 is not public in the API.
- GM, MLP and GLP against a second source. gDAI's two −35%/−18% level shifts: real or a DefiLlama artifact. An
  on-chain `convertToAssets` check failed: arb1.arbitrum.io keeps no historical state, and publicnode returned 403.
- GLV, ALP, OLP, Drift and MegaVault NAV histories.
- Venue terms for France (HL terms 403; Jupiter and GMX not read). GMX fees (docs 404). HL's withdrawal fee.
- The hazard of a drain: no pool-year denominator exists, so the scenarios are assumptions.
- Nothing after 2026-11-10.
