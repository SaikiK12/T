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

- **Carry money accounting audited** ([carry audit](carry_audit_20261222.md)).
  - A clean-room rebuild matches `lab.xfund` to 1e-16 per leg-day, so the interval and notional flags of the other
    session's critic are not bugs.
  - For a real stake that holds fixed quantities, R510's 3.97 bp/day is about **3.3–3.6**: −0.45 bp/day without
    daily re-basing, which itself would cost about 0.63; and −0.07 for the 01:18 decision time.

- **Identity guard and `lab.xfund` v1** ([identity guard](identity_guard_20261222.md)).
  - v1 has the same dead-leg / reused-ticker flaw as v2. The guard is the new module `lab/xfund_v1_guard.py`.
  - The forward books R509, R510 and R527 do not use the faulty rule: `lab/carrylane.py` passes its own exit rule,
    which closes a pair after 3 untraded days or on delisting.
  - Their universes have no identity flag before 2026-10-01. Historical replays that call `xfund.replay` (R507/R508
    runners, `xfund_parity`) are exposed.
  - 1,195 flags on 300 contracts, the NU case among them. No lookahead in `lab/daily.py` or `lab/panel.py`.

## 1c. What the evidence supports for a stake now (information, not an order; the formal mapping is the other session's `december_decision_20261125.md`)

Every number is per day, in bp of the stake. Cash is 1.13 and the stake's bar is 1.52.

| Piece | Expected | Evidence | Main risk | Owner check |
|---|---|---|---|---|
| Kraken long / Hyperliquid short carry | about 3.3–3.6 if the gap holds. Its history fell from 12 (January) to 3–4 (July–October) | R510: 30 forward days, gate PASS, adjusted by the carry audit | Kraken's discount disappears; a thin coin doubles and liquidates a short leg | Kraken EEA derivatives access; leverage. The AMF caps retail crypto perps at 10x on a PCCA platform, 2x otherwise |
| Yield on margin | +0.58 on a 2k€ stake (Kraken 4.25% on the Kraken half); +0.95 above $10k (Hyperliquid portfolio margin 2.7% on the other half) | Terms PARTLY verified ([EEA yield](eea_yield_20261222.md)) | Counterparty; the yield stops counting as collateral | Does Kraken Auto Earn USDC back futures while earning? |
| House vault (LLP or HLP) at most 20% of the stake per venue | about 1.9 on the vault part (0.7–0.9 over cash) | Repro + measured drain hazard ([vault hazard](vault_hazard_20261222.md)) | A drain: 1-in-20-year loss 8.9% (6–36%); 1-in-100-year loss the whole deposit | Access and lock terms. HLP shares venue risk with the carry's Hyperliquid leg; LLP does not |

**Corrected 2026-12-22 evening, after [truth math](truth_math_20261222.md) and [who pays](kraken_who_pays_20261222.md).**

The first version of this synthesis summed in-sample levels: about 3.5 bp/day, about 250 € a year on 2k€. That is
too optimistic, for two measured reasons:
- **Carry results keep about 18% of their in-sample effect on new data** (β 0.18, 95% CI 0.05–0.30, over 11 carry
  pairs from the lab's own record). That is not the 50% the lab assumed. R510's look 1 did better (0.60).
  - Combining the two gives R509 an expected **1.81 ± 0.68 bp/day**: +0.68 over cash, +0.29 over the stake's bar.
  - Its frozen test passes with probability 0.08 at 90 days and 0.17 at 180 days.
- **Kraken's share of the gap** on the coins the carry picks fell from 12.2 bp/day (January) to 2.9 (September),
  close to the level where only Hyperliquid's floor is left.

Honest sum for 2k€ (80% carry, 20% LLP), in bp/day of the stake:
- carry 0.8 × 1.81 = 1.45;
- yield on the Kraken margin about 0.46;
- the LLP part about 0.39 after the drain hazard.

That is **about 2.3 bp/day, about 8% a year, about 170 € a year against about 80 € for cash**. The range is wide
(carry 0.4–2.0 bp/day), and there are tail risks: a vault drain, a liquidation, a venue failure.

## 1d. Wave 5 (2026-12-22/23): dynamic methods, literature atlases, causal and survival studies

**The owner's thesis, tested.** The thesis was that no static strategy works and the strategy must be dynamic. On this
lab's edges, the evidence splits it in two:
- **Pattern rules do decay.** DYN1 (the other session): relearned signal slopes beat slopes learned once, on price.
- **On the carry, adaptive trading rules lose to the static rule after costs.**
  - R630 (DYNSCREEN), at 2x costs against R275: Bayesian change-point exit −0.97 bp/day (t −6.3); adaptive conformal
    hold −0.73 (t −5.4); nonstationary Thompson selection −0.88 (t −4.0); 60-day slow selection +0.15 (t 1.2, not
    significant).
  - The reason is measured: money is lost at ENTRY, paying round trips on 3-day spikes, not by holding too long
    (EDGESURVIVAL, 279,592 episodes: median life 5–7 days, the hazard falls with age, and a hazard exit never fires).
- **Design edges are static by construction.**
  - A venue's formula sets them. They take full effect at the first settlement and do not fade for 10–13 weeks; only
    the next rule change ends them (DESIGNCAUSAL; formula slopes 1.04 and 0.74).
  - Venues announce changes 5–11 days ahead.
  - After a crash, arbitrage capital comes back within 1–2 days, so there is no slow post-stress premium (R861, NULL).
- **So the dynamic part belongs at the meta level, not in the trading rule:**
  - a generator: the radar, plus the announcement monitor, with invalidation alarms (ANNOUNCE);
  - a Bayesian allocator with pre-committed decisions and an anytime stop;
  - each edge's rule stays simple and cheap to trade.

  This is the adaptive meta-strategy of `dynamic_strategy_20261222.md` §4, with its brick 4 in place.
- **Literature:**
  - [method_atlas_math_20261222.md](method_atlas_math_20261222.md): 25 sources, 6 schools, M1200–M1208;
  - [method_atlas_econ_20261222.md](method_atlas_econ_20261222.md): 29 sources, 7 schools, M1230–M1240.
  - Their consensus: a premium exists because someone must trade and arbitrage capital is limited; it compresses
    where arbitrage is cheap.
  - The hours where Hyperliquid's leg pays below its floor rose from 17% (2024) to 41% (2025) and 47% (2026).

## 2. Ranked queue for the next session

| # | Unit | Why | Where to resume |
|---|---|---|---|
| 1 | ~~REAUDIT~~ **done**: no flips ([bug impact](bug_impact_20261222.md)). Was: do the bugs above flip any past CONFIRMED / DATA_PASS / PASS verdict? | The empirical truth of the lab's wins. The Newey-West overlap inflation applies to the FOUNDATION rule itself. | Worktree `wt-reaudit`, branch `kiro/w3-reaudit` (empty). Rounds R900–R909 are reserved for reruns. |
| 2 | Owner account checks (no code) | Kraken EEA perps access and leverage. Do Kraken Earn balances and Hyperliquid USDC keep earning while posted as margin? That adds about +1.5 bp/day if so. | [funding math §4](funding_math_20261222.md) |
| 3 | Passive entry on the Hyperliquid legs (R513's method) | Worth about 0.4 bp/day on the one paying edge. Kraken's legs are already covered: R513 PASS at gate 0 (+4.91 bp per leg-side), with R514 forward. *Corrected 2026-12-22: the first version of this row said no Kraken study existed.* | New unit, using R513's `scripts/run_passive_kraken.py` as the template |
| 4 | ~~R702 zero-fee maker, hedged~~ **done: NULL** | The only open microstructure route, using Lighter's 300 ms taker delay. The recording is complete (4.05 usable hours); write and lock the implementation, then run discovery and the holdout. | `T-micro`, handoff "MICRO2" (summarised in the PR) |
| 5 | ~~Vault drain hazard~~ **done** ([vault hazard](vault_hazard_20261222.md)) | Counting pool-years from DefiLlama's derivatives TVL replaces the assumed hazards, which drive the stake result. | `wt-vaults` |
| 6 | ~~Identity guard~~ **done** | Ticker reuse across venues (the NU case). The draft `lab/identity_guard.py` is unverified. | `wt-bug-data`, branch `kiro/w2-bug-data` |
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
