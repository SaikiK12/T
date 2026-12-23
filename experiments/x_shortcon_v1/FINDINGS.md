# FINDINGS: x_shortcon_v1 (R895), is Kraken's discount paid by EU-regulated shorts with nowhere else to go (H-SHORT, M1214)?

PREREG `1655d6b9` frozen in cf890aba7 after the power step and before any statistic linking funding, flow terms or
positioning to short access. Seen data only (every row before 2026-10-01, filtered at read time). Run once:
`scripts/run_x_shortcon.py run` -> `results/summary.json`, `coin_month.csv`, `events.csv`. Post hoc (labelled):
`scripts/x_shortcon_posthoc.py` -> `results/posthoc.json`. Treatment: `treatment.csv`; power: `power.json`.

## Verdict
- **Lane (R895): NULL.** P1 NULL with the wrong sign, P2 NULL with the wrong sign, P3 REVERSED under its frozen sign.
  Coins whose only EU-regulated short is Kraken's perp do not carry a larger discount. A new EU-regulated short venue
  does not shrink the discount.
- **P1, cross-section (decisive): NULL.** 107 coins, 961 coin-months 2026-01..09, month FE, coin clusters.
  - `only_k` on D (winsorized, bp/day): **+2.21** (SE 2.40, t +0.92), CI95 -2.49 to +6.91. H-SHORT predicted a
    negative sign. Fama-MacBeth: +2.47 (t +1.44), positive in 6 of 9 months.
  - Flow term f_BN (INDEXGAP's perp-below-spot term): +1.28 (t +0.76). Per extra regulated venue N: D -0.02
    (t -0.03), f_BN -0.09 (t -0.21). Holm p = 1.0 for all four cells.
  - **M1214's own rule fails:** coins without a Kraken spot margin short show D +1.83 (t +0.83). The rule needed
    b < 0 with t <= -2.
  - Effect sizes ruled out (post hoc): a discount effect of -4 bp/day (t 2.59) or of one cross-coin SD, -6.45
    (t 3.61). A -2 bp/day effect is not ruled out (t 1.76), and power there was 0.18.
- **P2, events: NULL.** 66 OKX Europe X-Perp listings on coins Kraken already had, from 2026-03-31 to 2026-09-01.
  - Mean DiD of D (60 days after minus 60 days before, minus 5 volume-matched controls): **-0.78 bp/day** (week-cluster
    SE 0.56, t -1.40, 13 weeks). The median is -0.02 and 50% are positive.
  - Placebo (300 draws, same coins on dates more than 60 days from the listing): one-sided p 0.95 for a positive
    effect, placebo SD 0.82.
  - The 10 listings that gave a coin its first regulated alternative: -0.34 (t -0.07).
  - Kraken margin additions: 18 between full snapshots. 14 fall before the window. The other 4 have blurred dates
    (ASTER -6.0, HYPE +3.3, MON +38.1, WLD +0.8 bp/day; descriptive).
- **P3, positioning: REVERSED** under the frozen sign. H-SHORT predicted fewer but larger shorts on `only_k` coins,
  KRAKENWHY's "a few large shorts".
  - `only_k` on log(long accounts / short accounts) is **-0.29** (SE 0.10, t -2.87). So `only_k` coins have about 25%
    fewer long accounts per short account: more shorts, and smaller ones on average.
  - With D as an extra control (post hoc): -0.26 (t -2.72). D's own slope is -0.013 per bp/day (t -4.89): short
    accounts multiply where Kraken longs pay more.
  - Under a head-count reading of "the short side is larger", this is the predicted direction. Without a discount
    (P1), it does not rescue H-SHORT.
- **P4, compression (descriptive).** Groups are fixed at their January 2026 state.
  - The 25 `only_k` coins: mean D +8.61 bp/day in January and +3.56 in September; cross-coin SD 28.0 -> 10.7.
  - The other 80-82 coins: mean -0.27 -> -0.02, SD 6.91 -> 6.88.
  - The 2026 compression of the cross-coin spread sits in the coins with no other regulated short. But it is a
    **premium** narrowing (Kraken longs paying more than on HL), not a discount closing.

## Numbers (bp/day of notional unless stated; D = Kraken minus HL funding paid by longs, winsorized)
| cell | b | SE | t | n / clusters |
|---|---|---|---|---|
| D ~ only_k (primary) | +2.21 | 2.40 | +0.92 | 961 / 107 |
| D ~ N | -0.02 | 0.66 | -0.03 | 961 / 107 |
| f_BN ~ only_k (INDEXGAP units) | +1.28 | 1.69 | +0.76 | 826 / 92 |
| f_BN ~ N | -0.09 | 0.40 | -0.21 | 826 / 92 |
| D ~ no Kraken margin short (M1214 rule) | +1.83 | 2.21 | +0.83 | 961 / 107 |
| robustness: raw D | +2.75 | 3.78 | +0.73 | |
| robustness: Kraken level alone / HL level alone | +2.94 / +0.19 | 3.84 / 0.97 | +0.77 / +0.20 | |
| robustness: no controls / without BTC, ETH | +3.18 / +2.12 | 2.54 / 2.39 | +1.25 / +0.89 | |
| robustness: with Bitstamp, only_k / N | +2.50 / +0.08 | 2.48 / 0.51 | +1.01 / +0.16 | |
| robustness: f with G = HL | +0.79 | 1.88 | +0.42 | |
| robustness: within coin (coin + month FE), N | +1.39 | 0.93 | +1.50 | |
| P3: lsr ~ only_k / lsr ~ N (log points) | -0.29 / +0.083 | 0.10 / 0.045 | -2.87 / +1.87 | 961 / 107 |

- Post hoc, without the five coins whose mean raw D is above +15 (BRETT, CHILLGUY, NEIRO, XPL, ZK): `only_k` -0.03
  (t -0.02). The positive point estimate comes from premium coins, and dropping them does not reveal a discount
  effect.
- Post hoc, share of coin-months with a discount (D < -1.37 bp/day, 5%/yr): `only_k` 48%, others 57%. Share with a
  premium (D > +1.37): 41% against 18%.

## Treatment and data checks
- **Short venues counted:**
  - Kraken spot margin shorts from 6 full AssetPairs snapshots (Wayback 2025-02-14 to 2026-07-25), 82 -> 86 of the 109
    coins.
  - OKX Europe X-Perps by their first daily bar: 10 coins in April, 72 by September.
  - One Trading's 9 coins (R566) and CME's 7.
  - `only_k` covers 25 coins in January and 11 in September; 11 coins are `only_k` in every month.
- **Second source for the margin list** (`check_second_source.json`): Kraken's "Margin trading pairs" page (updated
  2026-10-30) against the live API (2026-12-23).
  - 119 bases are common; the page has 13 more and the API 1 more.
  - On the 109 universe coins they agree on 105. CAKE, MELANIA, MNT and W are on the page but have no `leverage_sell`
    live, and none in the 2025-11 to 2026-07 snapshots. If they had margin in August-September, 8 of the 194 `only_k`
    coin-months are misclassified.
- **X-Perp listing dates:** the first bar falls 1.5 to 5 days before the contract's suffix date minus five years, in
  every suffix group (21 groups). Two independent encodings agree.
- **Kraken EEA access:**
  - Margin is available to "most verified clients" outside the US, UK, Canada and Australia (support page, updated
    2026-12-14).
  - From 2026-12-11, after the window, EEA margin is limited to USD and EUR pairs.
  - Not verified: whether Kraken's EEA entity gives every AssetPairs margin pair to every EEA country.
- **Not measured** (this attenuates the treatment): CFDs at EU brokers, Gemini, Coinbase and Crypto.com EU
  derivatives, short ETPs. Bitstamp's 24 perps are undated (robustness only).
- **Funding:** `panel_funding_hourly`, guard pass, rows < 2026-10-01 filtered in pyarrow. HL main dex. The second
  source for HL was checked by R893/R894 (API 72/72 h); Kraken has no second source.
- **The pooled OLS warns `invalid value in sqrt`:** this hits only control coefficients that a subset makes constant
  (`hl_native` where HYPE has no Binance spot). The treatment SEs are unaffected.

## Disclosure
Before the freeze, an outcome-only tail check printed the extreme coin means of raw D. Four of the five highest are
`only_k` coins (PREREG, Disclosure). The winsorized primary was chosen on outcome-only variance grounds. The raw-D
cell has the same sign (+2.75, t +0.73).

## Costs, hurdles, trials
- No money statistic was computed. Nothing passed, and the lane is gate 0 at most. For reference, a CARRY_KHL round
  trip costs 51/102/154 bp at 1x/2x/3x (`experiments/x_stakehedge_v1/FINDINGS.md`). The hurdles are cash at
  1.13 bp/day, the stake bar at 1.52 bp/day and the tax-free Livret A at about 0.47 bp/day, against a carry taxed at
  31.4% (EURBASE).
- Trials: 22 frozen (P1 4, Fama-MacBeth 2, M1214 rule 1, robustness 9, P2 3, P3 2, P4 1) plus 4 post hoc.
  `registry.program_trials()` was 9,786,978 before this row.
- The registry label R895 also appears inside INDEXGAP's R894 row: its PREREG labelled its T2 "R895" without
  registering it. This lane's R895 is the registered round.

## What it implies
- **Persistence:** H-SHORT is not what holds the edge up.
  - Thin regulated short supply does not predict the discount.
  - 66 new EU-regulated short venues (OKX X-Perps) did not shrink it: -0.78 bp/day, the wrong sign.
  - The edge's persistence does not depend on regulated short supply staying thin. Its 2026 decay is not regulated
    shorts finding new venues.
- **Coin selector:** short access gives no ex ante selector for CARRY_KHL. Keep R275's trailing 14-day mean.
  - Post hoc only: coins with no other regulated short sit in premium (Kraken longs pay) 41% of months, against 18%.
    They are where the gap is widest in both directions, not where Kraken's longs are paid.
- **Radar:** do not add an alarm for "a held coin gets a new EU-regulated short venue". It would have fired 66 times
  in 2026 with no effect on the gap.
  - Keep OKX Europe's X-Perp list as context only.
  - The flow-side watch (KRAKENWHY's long/short accounts, open interest) stays the useful one. Short accounts
    multiply when Kraken longs pay more (t -4.89).

## Note added by the orchestrator (2026-12-23): the label "R895" is used twice
- This lane's registry row is R895, and its forecasts are F460-F465 (labels `R895-P1`, `R895-P2`, `R895-P3`).
- `experiments/x_indexgap_v1` froze its PREREG earlier the same day with "R895" as the label of its T2. That test is
  registered inside R894's row, and its forecasts F436 and F439 carry the label `R895-T2`. They belong to x_indexgap_v1,
  not to this lane.
- A filter on "R895" in `registry/forecasts.csv` therefore returns rows from both lanes. Split them by the `path`
  column. Both PREREGs are frozen, so neither label can change. LESSONS L140 records the rule that prevents this.
