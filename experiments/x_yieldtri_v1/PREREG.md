# PREREG: x_yieldtri_v1, does a hedged staker (LST long, perp short on the best owner venue) beat the Livret A after tax?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R884
- **Owner (single writer):** Kiro unit YIELDTRI, branch `kiro/w8-yieldtri`
- **Date registered (UTC):** 2026-12-23

Method rows: M1195 (S1 hedged staking, best owner venue), M1196 (staking increment and pass-through), M1197 (dynamic
short venue vs fixed Hyperliquid), M1198 (S2 weETH collateral on Lighter), M1199 (S3 all-venue mechanism size and the
weekly triangle scanner). Gate-0 on seen data only: every funding, bar and price row is before 2026-10-01. No reserved
sample is read, pass or fail.

## Question
The yield triangle ties three prices on a coin c: the staking yield y_c realised by a non-rebasing liquid staking token
(LST) through its LST-to-underlying price ratio, the funding f_{v,c} received by a perp short on venue v, and the costs
between them. A staker who shorts the perp earns y_c + f_{v,c} minus costs, depeg moves and venue/contract risk. In
equilibrium hedging demand pushes funding down until this net is close to cash; segmentation (the floor design on
Hyperliquid and Lighter, `lab/funding_math.py:103-128`) can keep some venues' shorts paid. Nothing in the registry tests
the staked version of R601's cash-and-carry or the choice of the short venue.
- **T1 (decisive):** S1's net bp/day of capital at 2x costs over the full sample beats the Livret A after the 31.4%
  flat tax, on the ETH-SOL book, each coin, the 2025-01..2026-09 decay window and at 3x costs.
- **T2:** the staking increment, S1 minus the unstaked cash-and-carry on the same coins, venues and days, is positive.
- **T3:** the dynamic short venue beats a fixed Hyperliquid short, net of switch costs.
- **T4 (descriptive, power below):** S2, weETH posted on Lighter at LTV 70% with a same-size ETH short there.

## Power (run before this file was written: `scripts/run_x_yieldtri.py power`, `experiments/x_yieldtri_v1/power.json`)
Dispersion only; no mean of any planned series was computed for output. Proxy: S1 with a fixed Hyperliquid short, L 2,
costs 1x, no hazards, month-clustered (CR1) SE of the daily net per unit of capital.
- Sample: 2023-06-20..2026-09-29, 1,198 ETH days and 1,192 SOL days, 40 months (the first day with 12 of 14 trailing
  Hyperliquid funding days and every input).
- T1 ETH-SOL book: SE 0.544 bp/day, **MDE80 1.52 bp/day** (one-sided 2.5%); ETH 0.439 (MDE80 1.23), SOL 0.685
  (1.92); decay window 2025-01..2026-09: SE 0.364, MDE80 1.02 (21 months).
- T2 staking leg per notional: SE 0.073 (ETH), 0.180 (SOL) bp/day: MDE80 0.21 and 0.50.
- T3 dynamic minus fixed HL at 2x: SE 0.221 (ETH), 0.221 (SOL): MDE80 0.62 each.
- T4 S2 (Lighter, 2025-01-18..2026-09-29, 620 days, 21 months): SE 0.428, **MDE80 1.20 bp/day > 1.0, so T4 is
  descriptive** (a 1.0 bp/day threshold: the net excess this lane cares about is about 1 bp/day of capital).
- A lane that decides on 40 months with an MDE of 1.5 bp/day over a 0.68 bp/day hurdle can only detect a net of
  about 2.2 bp/day; a smaller true edge will read NULL. Say so in the findings.

## Seen before this freeze (declared)
- While checking coverage I printed the full-history mean funding to shorts per venue for ETH and SOL
  (bp/day of notional, each venue's whole panel history, not the S1 sample): Hyperliquid 3.94 / 3.38, dYdX 3.20 /
  2.48, Lighter 1.86 / 0.37, Kraken 0.96 / -0.04, Binance 3.14 / 0.24, others in the same print.
- While locating pool ids I printed the 2026-12-21 DefiLlama snapshot's current APYs (stETH 2.30%, weETH 2.87%, rETH
  2.09%, cbETH 2.71%, jitoSOL 4.94%, jupSOL 5.26%, mSOL 4.56%). They postdate the cut and are not used.
- The coingecko-vs-Binance spot check (power.json): coingecko's daily points sit near midnight on either side (median
  |log diff| 7.4 bp ETH, 9.9 bp SOL; p95 49 / 62 bp). So the spot leg uses Binance spot's 00:00 UTC bars; coingecko sets
  only the LST/underlying ratio (both legs from the same source). Decided on this data check, before any outcome.
- Prior lab results (cited, not rerun): R601 fades from 2025; CARRY_KHL; ATLAS-E's Hyperliquid below-floor shares.

## Data
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet`, `hour < 1790812800000` (2026-10-01) in pyarrow
  filters; assets ETHUSDT, SOLUSDT, BTCUSDT; HIP-3 symbols (with ":") dropped. Daily funding to shorts = 24 x the mean
  of the day's hourly `rate_per_hour`, bp, NaN with fewer than 20 hours.
- Perp prices: `data/allvenue_funding/panel_bars_daily.parquet` (`day < 1790812800000`), kind perp, open/high/close of
  the UTC day. Spot: the same file, venue binance_spot.
- LST and underlying prices, yields: `data/yield_tri_20261223` (`scripts/yieldtri_fetch.py`; coins.llama.fi
  coingecko charts and yields.llama.fi pool charts, every point at or after 2026-10-01 dropped in memory before
  writing; manifest sha256 recorded in the results). Gas: `data/gas_costs/gas.csv` rows before 2026-10-01.
- LST list (fixed): ETH: wstETH (primary), weETH, rETH, cbETH; SOL: jitoSOL (primary), jupSOL, mSOL. Only the primary
  pair decides T1-T3; the others are reported as cells.
- Lighter's series are reserved from 2026-10-23 (R294), Hyperliquid's and Kraken's from 2026-10-01 (R569): seen
  history only.

## Book S1 (owner-accessible)
Day T runs from 00:00 UTC on T to 00:00 on T+1. Capital K = N (1 + 1/L): an LST worth N in a self-custody wallet and N/L
of USDC margin on the short's venue (earning nothing). L in {1, 2, 3}; **L = 2 decides**.
- Per-notional legs (bp): staking/depeg = ln(R_{T+1}/R_T), R = LST/underlying from coingecko; basis = Binance spot
  ln(close/open) - venue perp ln(close/open); funding = the day's funding to shorts on the held venue.
- Quantities stay fixed between resets, so the notional share is n (1 + x), n = 1/(1 + 1/L), x the perp's move since
  the last reset. Band rule (REBALANCE, s 0.6): at a day's close, if |x| >= 0.4 x_liq, reset to n (cost: LST side +
  perp side on n|x|, plus one transfer). x_liq = (1/L - mm)/(1 + mm), mm 2% ETH / 2.5% SOL (Hyperliquid's half of the
  initial margin at 25x / 20x, `lab/liquidation.py:35`). If the day's high crosses x_liq first: liquidation, the
  maintenance margin and a liquidation fill are lost, the LST is unhedged from the liquidation price to the close, and
  the book re-enters at the close (LST sale for new margin, perp entry, one transfer).
- Venue rule (R275-style, M1197): owner venues Hyperliquid, Kraken EEA, Lighter, dYdX. A venue is available on T if it
  has the day's funding and bar and a trailing mean over T-14..T-1 with at least 12 days. Start on the best trailing
  venue; switch to the best only when 14 x (its trailing mean - the current one's) exceeds the switch cost (both perp
  sides + one transfer, in bp of notional, at the same cost multiplier). If the held venue is unavailable, move to the
  best available (charged).
- Costs at 1x (multiplied by 1/2/3; 2x decides): perp per leg-side Hyperliquid 5.5 bp (taker 4.5, fees page sha256
  b086a412 in `docs/reviews/passive_hl_fwd_20261223.md`, + 1 bp), Kraken 6.0 (Pro 0.05% taker, OWNERCHECKS, + 1),
  Lighter 1.0 (fees 0/0, `docs/reviews/eea_yield_20261222.md:71`, + 1), dYdX 6.0 (taker 0.05%, not verified this run,
  + 1); LST leg via a DEX 8 bp a side (pool fee 5 + slippage 2 + LST hop 1), gas 2 tx a side at the sample median
  (Arbitrum 0.058 USD; Solana 0.01 USD); one transfer = 1 USD (REBALANCE) at a 10,000 USD stake = 1 bp of capital.
  Entry and exit of both legs are charged as one round trip a year, amortised daily. Route B (Kraken Pro spot taker
  0.40% + hop) is a reported sensitivity.
- Hazards (expected losses, charged at 1x, never multiplied): venue margin share n/L at rate x mean severity:
  Hyperliquid 5.33%/yr x 0.4875 (`docs/reviews/venue_hazard_c3_20261223.md:70`, :113); Lighter and dYdX the DEX class
  (4 + 0.5)/86.82 = 5.18%/yr x 0.4875 (`scripts/allocate.py:62-63`); Kraken (0 + 0.5)/51.5 = 0.97%/yr x 0.25
  (ALLOCATOR3 C1). LST share n: 12/72.78 x 3.2% (partial losses) + 0.69% x 0.4875 (failure) = 0.86%/yr
  (`venue_hazard_c3_20261223.md:71`).

## Tests and decision rules (one read)
Hurdle: the Livret A 1.70%/yr tax-free (`scripts/eur_base.py:50`) = 0.4658 bp/day; a gain taxed at 31.4%
(`lab/eur_base.py:34`) needs **H = 0.4658/0.686 = 0.679 bp/day of capital** before tax. Inference: month-clustered CR1
SE, one-sided.
- **T1 (M1195, decisive):** the ETH-SOL book is 0.5 x (ETH wstETH S1 + SOL jitoSOL S1) on common days, L 2, 2x costs,
  hazards charged. PASS iff (i) t of (net - H) >= 1.96 on the full sample, (ii) each coin's own mean > H, (iii) the
  book's mean over 2025-01-01..2026-09-29 > H, (iv) the book's mean at 3x costs > H. PARTIAL iff (i) holds and another
  fails. FAIL iff t of (net - H) <= -1.96. NULL otherwise. Reported beside: the T-bill (1.13 bp/day, USD, pre-tax),
  CARRY_KHL (6.65 in sample, 3.457 forward, `research/allocator/population.csv:2`), 1x costs, L 1 and 3, by year.
- **T2 (M1196):** the unstaked carry U holds the underlying (DEX 7 bp a side, no LST hazard) on S1's own venue path;
  increment = S1 - U per day; the ETH-SOL book increment decides. Pass-through (descriptive): pi = 1 + mean(f_c -
  f_BTC on Hyperliquid, same days) / mean(staking leg); pi near 1 = the yield is passed through, near 0 = eaten by
  lower funding.
- **T3 (M1197):** book of (S1 dynamic - S1 fixed Hyperliquid), 2x costs.
- T2 and T3 by Holm (one-sided): the larger t needs 2.2414, then the other 1.96; FAIL at t <= -1.96.
- **T4 (M1198, descriptive):** S2 = weETH on Lighter, LTV 70%, K = N, ETH short of the same notional on Lighter,
  liquidation at a rally of (0.70 - mm)/(0.30 + mm) from entry; costs LST 8 bp a side, Lighter 1 bp a side, Ethereum
  gas 2 tx a side, one round trip a year; hazards: Lighter's class on all capital + the LST rate on all capital.
- **S3 (M1199, paper only):** each panel venue as a fixed short and the dynamic rule over all of them, primary LSTs,
  L 2, 2x costs (6 bp a side outside the owner set), no hazards. Not a money claim.
- **Profile** for each structure: month skew, worst month, depeg episodes (LST/underlying below its trailing 30-day
  max by more than 0.5%), the 1-in-20 after-tax year (5th percentile of 20,000 iid 12-month draws of the monthly net),
  P(beat the Livret A) from the same draws.
- Second sources: Binance spot vs coingecko (above); realised ratio drift vs DefiLlama `apyBase` over the same days.

## Trials and forecasts
- Trials = every cell the run computes (S1 7 LSTs x 3 L x 3 cost levels, U, fixed-HL, S2 x 3, S3 venues, route B);
  the runner counts them into `results/summary.json` and the registry row.
- Forecasts F366 (T1 PASS), F367 (T2 PASS), F368 (T3 PASS), resolved by F369-F371.
- Read against `registry.program_trials()`; a gate-0 pass is not a money decision.

## Integrity
- `scripts/run_x_yieldtri.py run` verifies this file's sha256 first and refuses a second read
  (`results/.read_started`). It records its own sha256, `lab/yieldtri.py`'s and the data manifest's.
- If T1 passes: a weekly triangle scanner for the radar (spec only), one instance per new staking product, LST, venue
  or collateral type.
