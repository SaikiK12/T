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

## 1e. Wave 5, last units (2026-12-23): size, the EUR hurdle, tail risk

- **Size does not limit the carry; its return level does** ([capacity](kraken_capacity_20261223.md)).
  - Kraken's measured taker impact is Y ≈ 0.08 on thin coins (390,556 taker orders), against 1.28 for the
    Binance-calibrated square-root law.
  - At 1x, the Kraken-long / Hyperliquid-short carry's excess over cash is 0.62 bp/day at 2k EUR, 0.50 at 50k and
    0.40 at 100k. It reaches zero near 0.74 MEUR (extrapolated). At 2x it falls from 2.45 to 1.78.
  - With doubled costs, 1x is already at −0.01 at 2k EUR. Maker entry on Kraken adds +0.14.
- **The owner's hurdle is in EUR, after tax** ([EUR base](eur_base_20261223.md)).
  - After the 31.4% flat tax: Livret A 1.70% tax-free (cap 22,950 EUR), LDDS 1.70% (cap 12,000), LEP 2.50% if
    eligible, an ESTR money-market fund 1.61%, a CIP-hedged T-bill 1.73–1.87%.
  - Best setup: EUR margin on Kraken plus a USDC buffer, the Hyperliquid leg in USDC, no currency hedge (h* = 0).
  - Paper, with the carry at 39% of the stake at 1.5x: 2k EUR gives 50.8 EUR/yr after tax, against 34 for the
    Livret A. 50k gives 1,269, against 836 for the cash ladder (before CAPACITY's impact at 50k).
- **Tail risk and leverage** ([tail EVT](tail_evt_20261222.md)).
  - Conditional EVT is calibrated: 0.70% and 1.53% one-day 99% violations on the basket's legs, against 2.70% and
    3.76% for the allocator's current tail.
  - It does not foresee the jumps that liquidate. On the eve of 2025-10-10 it forecast an ES of 21.4%; the realized
    move was 46.4%.
  - On the seen path, 2x survived only as a broad cross-margin basket with daily transfers: 0 liquidations
    2024-06..2026-09, but 0.979 of the liquidation distance on 2025-10-10. With weekly transfers there were 4
    liquidations in 2.3 years. Isolated per coin, there were 1.06–2.80 per pair-year, net below cash.
  - Transfers between venues were charged nothing. Wave 6's REBALANCE prices them.

### Wave 6 (started 2026-12-23 00:57 UTC; briefs in `campaign/briefs/`)

| Unit | Question | Ids |
|---|---|---|
| ALLOCATOR2 | Wire the wave-5 hooks (EVT tail, size-dependent cost, EUR after tax, alarms) into the allocator; the owner's paper allocation for 2k–50k EUR | none |
| REBALANCE | Margin transfers between Kraken and Hyperliquid as a cash-management problem (Miller-Orr, impulse control) with real fees and latency: is 2x worth it at 2k EUR once transfers are paid? | M1209–M1214 |
| TIMING | Do state variables time the carry: Hyperliquid below-floor share (M1230), cocarry crowding (M1231), volatility-managed scaling (M1238); power for M1234 and M1237 | R810–R819, F430–F439, M1241–M1245 |
| CASCADE | Self-exciting point processes (Hawkes, ETAS branching ratio) and leverage build-up as a dynamic 2x cap, beyond EVT | R870–R879, F440–F449, M1250–M1254 |
| HEDGEDEMAND (wave 5, still running) | Do token unlocks drive Kraken's discount? | R862–R869, M1182–M1199, F400–F419 |

## 1f. Waves 6 and 7 (2026-12-23): the night's tests and what they change

All on seen data (every venue row before 2026-10-01); no reserved sample read.

| Unit (PR) | Round | Verdict | The number |
|---|---|---|---|
| HEDGEDEMAND (#123) | R862 | NULL, reversed | Unlock-heavy coins pay Kraken longs less: −2.24 bp/day per sd (NW t −4.82) |
| CASCADE (#124) | R870 | NULL0 | The Kraken liquidation share predicts near-liquidation days (t 6.00), but a 2x/1x cap loses 4.18 bp/day to switching costs |
| TIMING (#128) | R810 | NULL0 | Below-floor share t −0.35. Cocarry is reversed (+1.13 bp/day per sd); vol-managed scaling is reversed (−0.72 at 2x) |
| DEEPBID (#126) | R880 | NULL | Deep bids on Kraken Futures: +1.88 bp/day (t 0.99 against the Livret A), skew −15.5 |
| BUBBLE (#127) | R890 | NULL0 | LPPLS crash AUC 0.502, against 0.668 for 30-day volatility |
| CONVEX (#131) | R881 | PASS0, all before 2020 | Turtle pyramiding +2.25 bp/day over fixed size; +0.12 since 2021-05 (t 0.24) |
| ATLAS-T (#125) | none | reading | Positive skew comes from trend, bought options or convex sizing. The crypto anomaly zoo fails its 2026 replications. Quantum offers nothing usable |

**What it changes**
- The carry is still the only measured edge. No gauge times it. Cutting exposure in volatile months loses, because
  the carry pays more in those months.
- The carry's book trades both directions: Kraken long / Hyperliquid short, and Hyperliquid long / Kraken short.
  Together they made 4.41 bp/day at 2x, against 1.84 for Kraken long alone (2026-03..09). The wave-5 tail and
  transfer models assumed one direction; SIZING rebuilds them on the real book.
- Allocator v2 (#129) counts in EUR after the 31.4% flat tax, against the Livret A / LDDS ladder. With REBALANCE's
  band rule (#130), the paper results are:

  | Stake | Over the ladder | Carry |
  |---|---|---|
  | 2k EUR | +36 EUR/yr | 41% @2x |
  | 10k | +201 | 42% @2x |
  | 25k | +502 | 42% @2x |
  | 50k | +956 | 41% @2x |

  The 1-in-20 loss is about 3% of the stake, and P(beat the ladder in a year) is 77–79%. This assumes the carry keeps
  its level. If the Kraken part kept decaying (3.9-month half-life), every stake would go back to cash. R509, around
  2027-02-17, decides.
- How to run it by hand ([rebalance](rebalance_20261223.md)):
  - keep 47% on Kraken and 53% on Hyperliquid;
  - transfer when Kraken falls below 30% of the total, or Hyperliquid below 33–34%, which happens 2.6–8.9 times a
    year;
  - move the money as USDC on Arbitrum One.
- Kraken's fee API lists "Consumer" schedules at 0.25% beside the 0.02% / 0.05% tier-1 schedules. At 0.25% the carry
  dies, so this is an owner check (OWNERCHECKS).
- CI's Python gate is green again (#132). Its integrity step waits on R567's sidecar, the other session's frozen file;
  the fix is posted on #7.

**Still running (wave 7):** SIZING (CPPI, exact Kelly and the barbell on the real two-direction book), OWNERCHECKS
(public evidence for every owner check, including how France taxes perps), VAULTLVR (M1233) and ATTENTION (M937).

## 1g. Wave 7, second half (2026-12-23, 04:00–06:10 UTC): sizing, the owner's checks, the manual, allocator v3

| Unit (PR) | Round | Verdict | The number |
|---|---|---|---|
| SIZING (#135) | R871 | CPPI NULL0; collateral pre-positioning NULL0; half Kelly 1.5x | The real book is a two-direction *level* gap: the design part nets +0.14 of +6.43 bp/day. Netting cuts the 99th-percentile adverse day 2.5x. The barbell sleeve is about 4% |
| ATTENTION (#136) | R863 | NULL0 | Wikipedia attention helped in 2016–2019 and is about 0 since 2021 |
| VAULTLVR (#134) | R891 | NULL | HLP/LLP returns do not decompose as adverse selection plus liquidations; the deposit rule makes −0.13 / −0.68 bp/day |
| SEGMENT (#142) | R883 | PARTIAL | The EU-hours gap is +0.65 bp/day (t 2.03) but not EU-specific; promotions and MiCA dates show nothing. The two-direction book's net halves in 6.1 months |
| OWNERCHECKS (#138) | none | desk check | Use Kraken Pro, not the app (0.25% against 0.02/0.05%). The LEP comes first. 10x is probably not available (UK-routed MTF). PFU 31.4%; 150 VH bis or 150 ter is open; form 3916-bis |
| ALLOCATOR3 (#141), VENUEHAZ2 (#146) | none | model | The netted tail is the default. Kraken is C1, about 1%/yr. Hyperliquid is C3: perp DEXs and bridges have 1 failure in 28.1 venue-years (Drift 2026-04), 5.3%/yr |
| MANUEL (#140) | none | guide | [MODE_EMPLOI_CARRY.fr.md](../guides/MODE_EMPLOI_CARRY.fr.md) |
| HLPASSIVE (#139), HLTOUCH (#145) | R882, R892 | forward | Passive entries on the Hyperliquid legs. R882 is a monitor. R892 is decisive: t ≥ 3.55, MDE80 4.0 bp by day 90 |
| CIFIX (#132), OPSHEALTH (#143), #144 | none | operations | CI's Python gate is green; lane health runs weekly into `alarms.json`; 0 failing writers; 4 of the other session's reads have no writer |

**Paper allocation now** (`research/allocator/2026-12-23.md`; EUR after the 31.4% flat tax, over the Livret A / LDDS
ladder; today's owner checks):

| Stake | Carry | Over the ladder | 1-in-20 loss | 1-in-100 loss | P(beat the ladder) |
|---|---|---|---|---|---|
| 2k EUR | 41% @2x | +39 EUR/yr | 2.3% | 15.5% | 79% |
| 10k | 42% @2x | +218 | 2.2% | 15.7% | 81% |
| 50k | 41% @2x | +1,038 | 2.2% | 15.6% | 80% |

**What it means**
- The carry is still the only measured edge. It is a level gap between two venues' trader populations, and it
  halves in about 6 months.
- At today's level, at about 42% of the stake and 2x, it adds about 2% a year over the Livret A, after tax.
- Its worst case is a venue failure, Hyperliquid's, not the market.
- The barbell sleeve that makes the 1-in-100 loss zero holds only 3–4% of the stake, for a few euros a year.
- Real money stays 100% cash until the owner gives his two answers: the amount he accepts to lose half of at once,
  and his access to Kraken derivatives.

## 1h. Waves 8-12 (2026-12-23, 06:10-16:15 UTC): who pays the carry, a discovery method, the top six tested

| Unit (PR) | Round | Verdict | The number |
|---|---|---|---|
| YIELDTRI (#149) | R884 | CONFIRMED at gate 0 | ETH-SOL staked-and-hedged book 2.89 bp/day at 2x, 0.48 in 2026; HL's below-floor share 17% -> 41% -> 47% |
| STAKEHEDGE (#150) | R893 | NULL | Staked coins sit +2.65 bp/day higher on Kraken than on HL (t 2.01): the wrong sign for staking hedgers paying Kraken's discount |
| INDEXGAP (#151) | R894 | NULL | Kraken's index carries 0.03 of the variance; the 2026 compression is in the perp-vs-index (flow) term, SD 32.5 -> 11.7 |
| MENDELEEV (#152), CHANGELOG (#153) | none | method | The "who pays x where" table with base rates (segmentation 33%, financing 28%, design 24%, behaviour 13%, information 11%); a dated market changelog (M1240-M1249) |
| SHORTCON (#154) | R895 | NULL | No discount where Kraken is the only EU-regulated short (+2.21, t 0.92); OKX X-Perp listings do not shrink it |
| STAKEALTS (#155) | R872 | PARTIAL | HYPE staked and hedged 1.77 bp/day at 2x (0.80 in 2026); Kraken-staked alts fail; HL funding on staked coins -2.26 bp/day |
| WAITPRICE (#156) | R885 | NULL | stETH's exit wait is priced at 0.12 bp/day |
| WINDDOWN (#157) | R876 | NULL | dYdX wind-down books are dead (about 39 USD of capacity per market) |
| RADAR2 (#158), MENDELEEV2 (#159) | none | method | Weekly machinery diff in the Monday radar (first run 2026-12-28); round-2 table, 16 candidates, top 6 registered as M1260-M1265 |
| THINMM (#160) | R865 | NULL (FAIL by its rule) | Passive quotes on thin Kraken perps lose 25-33 bp per fill at 1x; 49% of k = 10 bp fills are run over by the world price |
| HEDGEMAP (#162) | R868 | NULL | Out of time, HL's staked-coin discount is a large-cap composition effect; a fixed direction is HARM0 (-1.48 bp/day vs R275) |
| FEESTAKE (#163) | R867 | NULL / NULL | Fee book -3.80 bp/day; fee slope -1.15 vs issuance -0.93; HYPE's staking is issuance |
| HOMETOKEN (#165) | R866 | NULL | Home premium +1.20 bp/day (t 1.53); the owner's book makes 1.58%/yr after tax, under the Livret A |
| SHORTSEL (#166) | R877 | gate 0 FAIL0, forward | `only_k` minus all +1.09 (t 0.62); the |D| gap is thinness; read on or after 2027-06-30 |
| EUPERPS (#167) | R878 | gate 0, forward | One Trading -6.13 bp/day under HL, book +2.92 at 2x over 233 days; Bitstamp book +1.28; R566 saw both gaps close in Q4 2026 |
| POINTS (#169) | R921 | NULL | Hedged points farms returned 0.80x cost on launched programmes, 0.17x counting the 6 without a token; Hyperliquid carries 54% of the sum |
| KRAKENHIST (#170) | R920 | PARTIAL | Kraken funding rebuilt for 2024-2025 on liquid coin-days: the liquid half of CARRY_KHL paid out of time, +0.62 bp/day at 2x (t 4.18), below cash, no decay (half-life 43 months). Kraken's formula changed on 2026-06-02 (rate = premium / 8 instead of / 24) |
| #161, #164, #168 | none | process | The R895 label collision; `lab/yieldtri.py` kept at HOMETOKEN's frozen version, FEESTAKE's functions moved to `lab/feeyield.py`; LESSONS L141 |

Running at 16:15 UTC: ONETRADE (R922), STEPDECAY (R923), EUEU (R924), THINHIST (R925).

**What it means**
- **Who pays CARRY_KHL.** Kraken's thin, segmented EU perp books are pushed away from world prices by local flow, in
  both directions. The carry is paid for tying them to a deep book. It is harvested by holding the gap, not by
  quoting it (THINMM). R275's trailing-mean rule already picks the right coins and sides. A scarcity selector, a fixed
  side on staked coins and staking overlays add nothing or lose.
- **Where the money is.** 97% of R508's return comes from coins trading under $100k a day. The liquid half pays, out
  of time too, but below cash. The paying half has evidence only in 2026's seen window and in the forward paper book:
  R510 look 1 (the other session, 2026-12-19) read 30 days of R509's journal, a net of 3.97 bp/day of two-leg capital
  at 1x with measured costs.
- **Siblings.** One Trading and Bitstamp carried the same kind of gap against HL on seen data, and R566 saw both close
  in Q4 2026. EUPERPS's reading is that HL's 10.95%/yr funding floor fixes the gap's sign, while local flow sets its
  size, which can close within a quarter.
- **Regimes.** Kraken's formula change on 2026-06-02 made its funding three times as sensitive to the premium. Every
  2026 history of the carry mixes two regimes, including SEGMENT's 6.1-month half-life. STEPDECAY tests whether the
  2026 compression was a step at the change.
- **Points farming and staking overlays** are not the owner's large-gain, small-loss payoff: their averages rest on one
  outlier (Hyperliquid) or are negative.
- **For the owner:** no change to the paper allocation yet. ALLOCATOR4 will fold in R920, R510 look 1, the regime
  change and STEPDECAY/EUEU when they finish.

## 1i. Wave 12, second half (2026-12-23, 16:15-18:10 UTC): the carry's history, its decay, its risk

| Unit (PR) | Round | Verdict | The number |
|---|---|---|---|
| ONETRADE (#172) | R922 | forward | One Trading-long / HL-short carry on rows from 2026-12-24, read on or after 2027-06-30; the design-only book makes 0.67 bp/day, under cash |
| EUEU (#173) | R924 | gate 0, forward | Kraken - One Trading +3.03 bp/day at 2x (1.51 in September), Kraken - Bitstamp +1.59; both legs in C1 cut the 1-in-100 loss from 15.58% to 4.38% |
| STEPDECAY (#174) | R923 | gate 0 NOT_STEP, forward | Kraken's 2026-06-02 formula change stepped the premium, not the carry's gap; the book fell from 6.79 to 4.31 bp/day at 2x from April; post-hoc half-life 5.1 months |
| THINHIST (#175) | R925 | NULL at T0 | Thin-coin funding cannot be rebuilt from free candles (validation corr -0.075) |
| POSITION (#176) | R926 | gate 0, forward | Kraken long/short accounts predict next-week D weakly (t -2.05; z form t -6.1); the side rule loses to R275 by 0.31 bp/day |
| ALLOCATOR4 (#177), ALLOCATOR4B (#182) | none | model | v4: decay mixture as default (74/26 after R510), netted tail on priced days, 28-day freeze stress, EU-EU rows; v4.1: tail fitted on SIZING2's 297 priced days, summer fit as a stress row |
| THINBOOK (#178) | R927 | NULL at T0 | Not from public order events either (corr -0.04): Kraken's thin-coin impact mid uses liquidity absent from the public order stream |
| SIZING2 (#180) | R928 | NULL (T1 HOLD) | Half-Kelly stays at 1.5x on 297 priced days (about 1.1x in the summer regime); liquidation at 2x about 0.06%/yr (Kraken), 0.04%/yr (HL) |
| FWDREADS (#181) | none | operations | `kiro-forward-reads.yml` runs the 2027 reads of R877, R878, R922, R923, R924 and R926, restoring R509's cache read-only |
| #179 | none | guide | DECOUVERTE gains the wave-12 lessons and an eighth question: when was the gap born, and what will kill it? |

**Paper allocation now** (v4.1, `research/allocator/2026-12-23.md`; EUR after the 31.4% flat tax, over the Livret A /
LDDS ladder): at 10k EUR, CARRY_KHL 39% @2x, +139 EUR/yr, 1-in-20 loss 2.7%, 1-in-100 loss 16.0% (Hyperliquid's
failure); at 2k +23, at 50k +658 (all cash at 50k if size costs double). Real money stays at 100% cash.

**What it means**
- The carry's paying half (97% of R508's return, coins under $100k a day) cannot be tested before 2026 with public
  data. Its out-of-sample evidence is the forward paper book (R509/R510) and the 2027 reads.
- The carry decays (half-life about 5-6 months in 2026), and the allocator now prices that.
- An EU-EU version (Kraken against One Trading or Bitstamp) keeps part of the income with a much smaller tail; it is
  information only until R924's forward read.
- The REVERSE track (the owner's top-trader question) runs as its own workflow: GMX v2 on Arbitrum as the primary
  dataset (formation 2024-10-01..2025-09-30, evaluation 2025-10-01..2026-09-30), Hyperliquid's pre-cut Wayback
  leaderboard captures as a cross-check.
- Open for the other session: R508's MEW and CHILLGUY trades after Hyperliquid's candles stop (#7); R509's forward
  root durability (#7); the `test_rule_check` 151 != 149 failure and the twin_shares_v1 sidecar.

## 1j. Top traders, a dynamic switch, redeemable discounts (2026-12-23 18:10 UTC to 2026-12-25 01:05 UTC)

The owner asked three questions in this stretch. Can the strategies and information of top traders be decoded, and
reproduced by a retail account (REVERSE, R930-R933)? Is there a better dynamic strategy, or a better-executed one
(DYN2, R941)? And do the lab's past studies support a patient buyer of redeemable staking tokens sold under their
redemption value (R942)?

| Unit (PR) | Round | Verdict | The number |
|---|---|---|---|
| REVERSE (#184, #185) | R930 | NULL | GMX v2's top 100 of 2024-10..2025-09 (ranked by weekly regularity) made a mean Sharpe of -0.08 the next year. Look-alike accounts lost -47.7%/yr, so the top lost less (DIFF +0.26, z 3.75) without winning. The USD-pnl leaderboard picks losers (Sharpe -0.32, z -3.1). No clone beats the Livret A at retail costs |
| REVERSE-2 (#186) | R931 | NULL | Hyperliquid's top 100 from 26 pre-cut leaderboard captures: Sharpe +0.71 the next year (z 1.44, 95% CI -0.26..+1.68); look-alikes about zero; the test sees only Sharpe 1.4 or more |
| #187 | none | process | `denylist.csv` rows reserve the forward windows of Kiro's frozen lanes; a forward lane now reserves its window in its freeze commit (UNIT_RULES §3) |
| REVERSE-3 (#188) | R932 | NULL | Weekly top-100 re-selection has no edge over look-alikes on unseen 2023-08..2024-09 weeks (-0.04 SD next week, t -0.64). 49% of the 861 climbs to the top 1% end, within 13 weeks, in a liquidation or a loss of over half the capital |
| REVERSE-3 (#188) | R933 | gate 0, forward | TID13 (each week, hold the decoded style that GMX's climbing accounts use): Sharpe 1.0 at 2x costs, +50.8%/yr on 139 seen weeks of 2024-01..2026-09; read on or after 2027-06-30 |
| #189 | none | CI | Committed Kraken contracts fixture for R924's tests; `allocv4` assertions as ranges (the summer fit differs between host and CI) |
| #190 | none | method | [Back to basics](back_to_basics_20261224.md): five sources of return, the small investor's advantages, how long an edge lives, the five-question card now in every brief |
| DYN2BUILD (#191), DYN2V1 (#192), DYN2LANE (#193) | R941 | NULL (T1-T3), forward | On GMX v1's 2021-11..2023-07 traders, a history no test had read, TID13 loses -50.9%/yr at 2x (87 weeks). Better execution (netting, 20% vol target, no-trade band) divides drawdowns by about 3 and adds +0.1 to +0.2 of Sharpe, not significant. Forward pick: TSMOM_30d EXEC against cash |
| #194, #195 | none | dossier | [Redeemable tokens sold under their redemption value](../methods/redemption_discounts.md): literature, episodes, the lab's earlier tests, the ladder of venues |
| REDEEMDATA (#196), REDEEMEXT (#197) | none | data | 1,614 daily blocks, 91,100 + 17,320 executable quotes on 12 LSTs/LRTs, 0 mismatches against a second RPC; 49 redemption paths verified on-chain; Fluid's rsETH pool was paused through the rsETH exploit window |
| REDEEMLANE (#198) | R942 | NULL at the bar, forward | 107 trades in 10 episodes, +26.2 bp per trade over cash, 0.44%/yr after tax against a 0.5% bar; 70% of it from 2024-03..07 (the end of the LRT points seasons) |

**What it means**
- **Top traders.** On two venues, the accounts at the top of a year's ranking keep no measurable edge the next year,
  and GMX's visible leaderboard picks losers. Most of them hold one direction. A climb to the top 1% ends in a blow-up
  about half the time. There is nothing to reproduce. The useful outputs are the base rates (survival, blow-ups) and
  the decoded rule library.
- **Dynamic switching.** The one dynamic rule that looked strong on seen weeks (TID13) failed on an older venue
  history in a day, months before its forward read. Better execution cut the drawdowns but did not create a return.
  This is the fifth lab test in which a dynamic rule loses to a fixed rule net of costs (DYN1, R233, R600, R810,
  R941).
- **Redeemable discounts.** The cause is real: sellers who will not wait for a withdrawal queue, and few patient buyers
  in thin restaking pools. Measured on executable quotes and verified redemption paths, it pays, but little, and
  mostly in one season.
- **The pattern of the stretch.** Price patterns died out of time (TID13, top-trader persistence). Named causes held
  but were too small (redeem; KRAKENHIST's liquid half, R920). CARRY_KHL is still the only measured edge, and real
  money stays at 100% cash. R509's look 1, about 2027-02-17, decides the carry's weight.
- **Process.** No reviewer agent by default, one agent per dependent chain, at most two in parallel. Every test step
  of a merge chain is gated on its own exit code since #195.

## 2. Ranked queue for the next session

**After the redeem track (2026-12-25 01:05 UTC)**, in order:
1. A kill rule for CARRY_KHL stated on its causes, frozen before R509's look 1: Kraken's leverage demand (open
   interest, positioning, R926's z gauge), the arbitrage capital on its coins (new EU venues and listings) and
   Kraken's funding formula ([back to basics](back_to_basics_20261224.md) §4.1), with the stress tail of a crash of
   the levered side.
2. Risky benchmark rows in the allocator report: a world-equity index fund, and BTC/ETH held at the same volatility
   (information only; back to basics §4.5).
3. The Monday radar of 2026-12-28: read "Nouvelles pistes de la semaine"; consider REDEEMEXT's Fluid and Uniswap v4
   pools for ezETH and rsETH as alarm-only markets.
4. Dated reads: R510 look 2 about 2027-01-03; R509 look 1 about 2027-02-17; Kiro's forward reads on or after
   2027-06-30T01:00Z (R877, R922, R923, R924, R926, R933, R941, R942), R878 from 2027-07-01; EUEU's Kraken fetch
   before about 2027-11-20.

**After wave 12 (2026-12-23 16:15 UTC)**, in order:
1. Merge the running units (ONETRADE, STEPDECAY, EUEU, THINHIST), then ALLOCATOR4: the paper allocation with R920's
   out-of-time level, R510 look 1, the 2026-06-02 regime change and the step-or-decay answer.
2. If THINHIST's gate passes, the full CARRY_KHL book out of time is the most important number in the lab.
3. Dated reads, in addition to the list below: R510 look 2 about 2027-01-03; R877 (SHORTSEL), R922 (ONETRADE), R923
   (STEPDECAY) and R924 (EUEU) on or after 2027-06-30; R878's Bitstamp T2 from 2027-07-01. R509's forward root
   (Actions cache of `claude-carry-paper.yml`) must survive until then, or be rebuilt from the public APIs between
   2027-06-30 and 2027-09-30 (`campaign/handoffs/SHORTSEL.md`).
4. Round-2 candidates left: K32, K35, K40 and K31 (scores 0.087-0.102).

**After wave 7 (2026-12-23 06:10 UTC)**, in order:
1. The owner's two answers (no code).
2. The dated reads:
   - R754 on 2027-01-08;
   - R446/R447 on 2027-02-08;
   - R509 look 1 around 2027-02-17, which moves the carry's weight;
   - R620 on 2027-03-23;
   - R892 by about 2027-03-23 (day 90).
3. Check that the recorders write. The R882 timing fix and R892's first runs were dispatched by hand on 2026-12-23
   06:09 UTC.
4. Low-prior cards: M932 (a Kaminski-Lo stop on carry pairs), M933 (redeemable-wrapper bids), M936 (crypto value),
   attention as a volatility gauge (R864–R869 free), and the Multichain row and the Drift/Kelp post-mortems
   (VENUEHAZ2).

The table below is the queue as it stood after wave 3.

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
- **R754's forward workflow** (`.github/workflows/claude-d-macro-release-fwd.yml`) is on the default branch since PR
  #108, before R754's first event on 2027-01-08.
- **Model-service pauses are silent.** On 2026-12-23 three units sat paused for about 1 h 50 with no notification.
  Inspect every running workflow at each wake-up and about every 30 minutes (`docs/guides/CAMPAIGN_WORKFLOW.md`).
- **Id blocks Kiro uses (from 2026-12-23 15:00 UTC, issue #7):** rounds R920–R939, methods M1300–M1349, forecasts
  F900–F949. Earlier blocks: rounds R600–R919, methods M900–M1199, forecasts F420–F459 (the default branch owns
  F300/F301). This was posted on issue #7.
- **Sub-agent launches:** in campaign 1 the session allowed one at a time, and about half were throttled. Since wave 5,
  units run as `agent://wf-coder` workflows, up to 5 at once (the owner's limit). The `campaign/locks/<UNIT>` rule
  still stops two instances of one unit from running at once.
