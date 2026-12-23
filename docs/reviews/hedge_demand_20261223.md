# Do token unlocks pay Kraken's perp longs? Hedging demand against the discount, 2026-01..09 (2026-12-23)

Unit HEDGEDEMAND of the Kiro edge campaign. Round R862 `hd_hedgedemand_v1` (gate 0, seen data), PREREG frozen in
its own commit before any statistic (`experiments/hd_hedgedemand_v1/PREREG.md`). Code `scripts/hedge_demand.py`
(tests `tests/test_hedge_demand.py`). Results are added below this Design section in later commits.

## Design (committed before any statistic)

- **Hypothesis.** Holders of locked or vesting supply (teams, investors, foundations) hedge on Kraken's regulated
  venue by shorting perps, so they pay Kraken's longs. Then upcoming insider unlock supply predicts the coin's Kraken
  discount (funding paid to longs), the discount deepens before large insider cliffs and recovers after, and the
  2026 compression of Kraken's part of the gap (12.2 to 2.9 bp/day on held coins, KRAKENWHY §3) follows the calendar.
- **Data.** KRAKENWHY's panel (`scripts/kraken_who_pays.py::build_panel`, Kraken and HL rows before 2026-10-01 only)
  for the 109 Kraken PF_ perps listed on HL; DefiLlama emissions fetched 2026-12-23 with `scripts/fetch_unlocks.py`
  into `data/hedge_demand_20261223/unlocks/` (latest vintage, not point-in-time). Coins map by ticker with a price
  check; coins without a schedule are excluded, not set to zero.
- **Variables.** Per coin and ISO week: k_long_bp (the discount), gap_bp, Kraken share of the gap (ratio of sums);
  fwd_k_H = % of circulating supply unlocking in the next H = 30/60/90 days for class k (insider = insiders +
  privateSale, treasury = noncirculating, community = the rest named), its USD value, the last 30 days' unlocks;
  top-20% net short, average short size (OI / short accounts); controls log mcap, log volume, vol30, HL premium,
  log listing age, number of venues listing the coin.
- **Tests.**
  - T1: weekly Fama-MacBeth of k_long_bp on log1p(fwd_insider_90) + controls (z-scored), NW t (lag 13 weeks); H1
    holds at slope > 0, t >= 2.
  - T2: event study on R179's insider cliffs (>= 1% of max supply), days -60..-1 and 0..+30, coin and day fixed
    effects, clustered by coin and week; placebo dates (same coin, random dates; same dates, random coins), B = 200.
  - T3: the January-to-September change of the held coins' Kraken part, predicted by T1's slope times the held
    coins' change in unlock exposure; it explains the compression at >= 50% with a CI90 excluding 0.
  - T4: T2's design on average short size and top-20% net short.
  - Power: MDE at 80% from each primary SE (`lab.power`). Seventeen trials, read against 9,786,592 program trials.
- **Sample warning.** About 39 weeks, one regime, all of it already seen for other questions (never for this one).
  Survivor-only universe and a revised calendar: diagnostic only, whatever the sign.
