# Edge campaign: state, findings and the ranked queue (2026-12-22)

This is the checkpoint of the campaign the owner asked Kiro to run on 2026-12-21/22. Campaign 1 ran four parallel
tracks (A–D). Wave 2 then ran single units, one at a time, because sub-agent launches are throttled. Everything below
is on `kiro/campaign-1` ([PR #107](https://github.com/SaikiK12/T/pull/107)). The workflow is in
[`docs/guides/CAMPAIGN_WORKFLOW.md`](../guides/CAMPAIGN_WORKFLOW.md).

## 1. What the evidence says now

- **No strategy has passed the money gate.**
- **The lab's one paying mechanism is Kraken's perpetual funding paying longs**
  ([carrypool review](carrypool_20261222.md); [funding math](funding_math_20261222.md)).
  - On the history before the forward windows (2026-01-01..10-21), every pair long Kraken pays after costs. Kraken >
    Hyperliquid, the pair the owner can trade, nets 5.54 bp/day at 1x and 3.15 at 3x.
  - Every other venue without an interest term (Deribit, Bitfinex, dYdX) nets −0.69 bp/day when used as the long leg.
  - Pooling dilutes the edge: the six-pair EEA book only matches cash, and the all-venue book is below it.
  - The "design gap" is therefore not mainly structural: the formula's 3 bp/day is real, but the money comes from
    Kraken's discount.
  - It is shrinking. Kraken > HL netted 12.1 bp/day in January and 3.4 in October.
  - R510 (forward, 30 days) PASS at 3.97 bp/day net fits that recent level. R509's look 1 (about 2027-02-17) and its
    180-day look decide.
- **House vaults reproduce, but their excess is smaller than the headline** ([vaults review](vaults_repro_20261222.md)).
  - HLP + LLP earn about 2.9 bp/day in 2026 to 11-10, which is about 1.9 bp/day over the T-bill.
  - HLP's 2026 is one event: 700 of its 925 bp came in a single fortnight.
  - What a stake keeps depends on a drain hazard nobody has measured. The 1-in-20-year loss is 0.5% if a drain is
    rare, and 38–50% if it happens more than 5% a year.
  - Vault returns are uncorrelated with carry day to day. The one shared crash day is 2025-10-11.
- **Most forward tests cannot decide** ([power audit](pending_power_20261222.md)). Of 79 lane-books, 4 can decide on
  time, 32 are monitors and 26 are kill candidates. The hourly flow-paper bot ticks 17 books, and none of them can
  decide.
- **The process review** ([process v2](process_v2_20261222.md)): the lab's tests are sound, but its search is
  mis-aimed.
  - Structural mechanisms pass 16% of the time, pattern searches 3.8%.
  - 29% of cells with a positive gross are net ≤ 0 after costs.
- **New verdicts this campaign** (costs at 1x / 2x / 3x are in each FINDINGS):
  - R600–R602 carry: NULL / NULL / LEVER_NONE;
  - R650–R652 forced flows: NULL;
  - R700 maker at latency: NULL. The fill itself is the adverse event: the move after a fill is −1.4 bp, against a
    half-spread of 0.2–0.8 bp;
  - R701 lead-lag: BELOW_COST;
  - R750 macro releases: PARTIAL, weak;
  - R751 event-day straddle: NULL;
  - R752 stablecoin lending: FAIL;
  - R755 weekend straddles: PARTIAL, and they close at 2x;
  - R800 trend: CONFIRMED on 2013–2019 only, with no alpha since 2021.
- **Bugs confirmed, fixed in new versioned modules, frozen originals untouched:**
  - `lab/xfund_v3.py`: reused tickers;
  - `lab/dated_symbols.py`: BNBUSD parsing;
  - `lab/liquidation.py`: documented liquidation formulas;
  - `lab/tbill.py`: DTB3 is a discount rate, so the hurdle was about 2.5% too low, relative;
  - `lab/stats_v2.py`: overlapping-horizon Newey-West t inflated by up to 1.22×;
  - `lab/anytime_v2.py`: bandwidth off by one at cubes;
  - `lab/policy.py`: ties in the IC;
  - `lab/screen.py`: one holdout close leaked into validation;
  - `lab/tearsheet.py`: constant-stream Sharpe;
  - the integrity reader: four false errors, now zero.

## 1b. Wave 3 (2026-12-22, later the same day)

- **No past verdict flips** under the confirmed bugs ([bug impact](bug_impact_20261222.md)).
  - Four verdicts are weaker but still hold: R411 (BTC gap NW t 5.50 → 4.56), R276, R282 and R185 (bound only).
  - The carry books R509, R510 and R527, and R800, are unaffected. They use daily nets with lag 5 or 10.
- **Never-tested edges** ([frontier scan](frontier_scan_20261222.md)).
  - Binance HODLer + Launchpool, hedged short BNB on Hyperliquid: 2.9–3.8 bp/day on events before 2025-07. This is
    the only payer above the bar, but it is reported closed to French residents since 2026-07-01 (secondary sources,
    unverified). Its 46 later events stay unread.
  - M297, a short after an airdrop: +11.7% per event at 30 days on 22 events, t 1.49, with a worst case of −72%.
    Power is 0.23, so it is a proposal only.
  - Prediction-market sums are not positive after fees, and both venues are closed from France.
  - Buying depegged stablecoins earns about 0.5 bp/day over cash at best.
- **Yield on margin for the owner** ([EEA yield](eea_yield_20261222.md)). Both items are PARTLY verified, and the
  owner must confirm them on the accounts:
  - Kraken EEA USDC Auto Earn at 4.25%: the funds stay in the Main wallet, but no page says they back futures while
    earning;
  - Hyperliquid portfolio margin supplies idle USDC at 2.7% now, for accounts above $10k.
  - Together they add +0.95 bp/day of stake. R510's expected excess over cash would go from 0.67 to 1.62 bp/day.
  - The AMF rule amended on 2026-11-19 caps French retail crypto perps at 10x on a PCCA trading platform, 2x
    otherwise.

- **Vault drain hazard, measured** ([vault hazard](vault_hazard_20261222.md)).
  - 7 drains of at least 5% in 58.2 pool-years: 12.0% a year (Garwood 90% interval 5.6–22.6%, recomputed
    independently). Large drains (20% or more) run at 3.4% a year; venue failure at 4.6% a year (1.6–10.5%).
  - For one vault, the expected loss is about 1.0 bp/day and the 1-in-20-year loss 8.9% (bootstrap 6–36%). The
    1-in-100-year loss is the whole deposit.
  - After the hazard, HLP or LLP nets about 0.7–0.9 bp/day over the T-bill. That clears the stake's bar of 0.39
    bp/day over cash in expectation, with a fat tail.
  - Sizing: at most 20% of the stake per venue, or 40% split between HLP and LLP.
- **Data overlap disclosed** on issue #7: Kiro's R600/R601 sealed window and the FUNDMATH/CARRYPOOL studies read
  Kraken funding from 2026-10-01, which R569 (frozen later the same morning) treats as unopened.

- **R702, a zero-fee maker quote hedged on Binance: NULL** ([micro results](micro_results_20261222.md)).
  - All 12 cells lose before fees, in discovery and again in the holdout read once. Lighter's hedged L1 cell nets
    −7.75 bp per fill at 1x.
  - The markout at fill time is −1.9 bp (Lighter) and −2.6 bp (MEXC), against half-spreads of 1.26 and 0.86 bp. The
    Lighter book had no desync and no crossed state in 939,692 updates.
  - With R700 and R701, the lab's microstructure routes from a retail seat are closed: a resting quote at the touch
    is filled when the price is about to move against it.

## 2. Ranked queue for the next session

| # | Unit | Why | Where to resume |
|---|---|---|---|
| 1 | ~~REAUDIT~~ **done**: no flips ([bug impact](bug_impact_20261222.md)). Was: do the bugs above flip any past CONFIRMED / DATA_PASS / PASS verdict? | The empirical truth of the lab's wins. The Newey-West overlap inflation applies to the FOUNDATION rule itself. | Worktree `wt-reaudit`, branch `kiro/w3-reaudit` (empty). Rounds R900–R909 are reserved for reruns. |
| 2 | Owner account checks (no code) | Kraken EEA perps access and leverage. Do Kraken Earn balances and Hyperliquid USDC keep earning while posted as margin? That adds about +1.5 bp/day if so. | [funding math §4](funding_math_20261222.md) |
| 3 | Passive entry on the Hyperliquid legs (R513's method) | Worth about 0.4 bp/day on the one paying edge. Kraken's legs are already covered: R513 PASS at gate 0 (+4.91 bp per leg-side), with R514 forward. *Corrected 2026-12-22: the first version of this row said no Kraken study existed.* | New unit, using R513's `scripts/run_passive_kraken.py` as the template |
| 4 | ~~R702 zero-fee maker, hedged~~ **done: NULL** | The only open microstructure route, using Lighter's 300 ms taker delay. The recording is complete (4.05 usable hours); write and lock the implementation, then run discovery and the holdout. | `T-micro`, handoff "MICRO2" (summarised in the PR) |
| 5 | ~~Vault drain hazard~~ **done** ([vault hazard](vault_hazard_20261222.md)) | Counting pool-years from DefiLlama's derivatives TVL replaces the assumed hazards, which drive the stake result. | `wt-vaults` |
| 6 | Identity guard (BUGDATA work in progress) | Ticker reuse across venues (the NU case). The draft `lab/identity_guard.py` is unverified. | `wt-bug-data`, branch `kiro/w2-bug-data` |
| 7 | STATUS rewrite + generated findings ledger | So the owner reads the state in one page. | `wt-findings-docs` (not started) |
| 8 | Cost map, engine parity, ops health, frontier scan | Drafts exist for the cost map and the frontier scan; the other two are not started. | `wt-costwall`, `wt-frontier`, `wt-engine-parity`, `wt-ops-health` |

## 3. Operational notes
- **R754's forward workflow** (`.github/workflows/claude-d-macro-release-fwd.yml`) exists only on this branch.
  Scheduled workflows run from the default branch, so PR #107 must be merged before R754's first event on
  2027-01-08, or that event is lost.
- **Id blocks Kiro uses:** rounds R600–R919, methods M900–M1199, forecasts F420–F459 (the default branch owns
  F300/F301). This was posted on issue #7.
- **Sub-agent launches:** the session allows one at a time, and about half of them were throttled. A throttled launch
  sometimes starts, takes its lock and then dies. The `campaign/locks/<UNIT>` rule stops two instances from running at
  once.
