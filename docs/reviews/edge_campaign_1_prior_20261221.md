# Edge campaign 1: what the lab already knows (2026-12-21)

- **Why.** Edge campaign 1 moves the lab from bar patterns to structural edges on every venue (owner, 2026-12-21:
  all venues in scope, large downloads allowed, the prereg, unseen-sample, 1x/2x/3x and forward-paper gates kept,
  no real orders). Before its three lanes are registered, this page lists what earlier rounds already answered in
  the three families the campaign works on, so that no lane repeats closed work.
- **Families:**
  - (a) cross-venue and spot-perp funding and basis carry;
  - (b) forced flows: liquidations and ADL, index rebalances and rolls, unlocks, listings and delistings, vault
    mechanics;
  - (c) microstructure that survives 1 to 10 seconds of delay: lead-lag, maker replays, order-flow imbalance,
    DEX-CEX gaps and tape lanes.
- **Sources.** `registry/rounds.csv` (340 rows, R143..R563, read 2026-12-21 on `origin/claude/yo-9a1k5w` at
  `e740eeb0f`), `registry/methods.csv` (467 rows), each lane's `FINDINGS.md` verdict line,
  `docs/reviews/family_ledger.md`, `python -m lab find liquidation` and `scripts/seen_rounds.py --pages`
  (terms liquidation, cascade, lead-lag). Verdicts are quoted from the registry `verdict` column or, when that column
  is empty or PENDING, from the lane's FINDINGS; "running" means a forward lane still collecting days.
- **Scope of this page.** It is a map, not a test. It reads no market data and adds no trial.

## Summary

| Family | What paid | What is closed | What is open for this campaign |
|---|---|---|---|
| (a) carry | Cross-venue funding carry replicates on every venue set tried with a floorless venue (R275, R277, R288, R391, R437-R439, R507, R508, R511, R525); the first forward fast read passed (R527, Kraken + Hyperliquid carries it) | Spot-perp static carry on OKX Europe (R430), stock-perp carry on MEXC and OKX (R436, R442), xyz vs Lighter stock carry (R470), settlement hop at the last rate (R353), funding-level cross-section (R302), quarterly basis as a signal (R301) | Walk-forward selection of pairs and venues on every venue at once (R541 is the only past-only reselection, on four venues); regime gate (M550); dYdX and Lighter re-test at measured cost (M469); RWA cross-venue carry (M449); per-coin cost re-score of settlement hops (M471) |
| (b) forced flows | Unlock short replicates in sample (R265, R258, R259), forward running (R266) | Every cascade proxy built from prices, OI or Gate liquidation spikes (R206, R252, R255, R303, R388); listing fade (R188, R189); Binance delisting notice short (R267); vault picking by record (R450, R452) | The liquidation flow itself, timed in seconds and filled passively (M435, never tested; Bybit allLiquidation and OKX liquidation-orders are the only direct public feeds); HLP and LLP inventory (R454, R455 running); index reconstitution (M494, no data) |
| (c) microstructure | Resting orders save cost on thin books: Kraken passive entry +8.2 bp a leg-side at 1 h (R513), Gate maker route (R497, R498); LST resting quote passes in sample (R553) | Taker HFT on BTC/ETH at one second (R534, R431, R348); Lighter flow and WTI residual (R433, R434); settlement ticks (R362); the 303,520-cell tape atlas found 0 candidates (R386); minute-flow fade at alt costs (R351); thin-book making at k = 15 bp (R522) | Cross-venue lead-lag on many venues' tick tapes with a passive or delayed fill (R219 tested hourly bars only; R367 and R370 were INCONCLUSIVE from data gaps); ETH/SOL/sector leaders (M186); volume-burst lead (M293); OFI with maker entry (M264); DEX-CEX gap (M288) |

## (a) Cross-venue and spot-perp funding and basis carry

### Engines and rules already built
- `lab/xfund.py` is the frozen twin of `engine/src/spread.rs` (R275's engine). `lab/xfund_v2.py` (M468, TESTED by
  R437 and R438) marks legs at fixed quantity, counts a day fresh when the venue traded, and closes delisted legs.
- The decision rule most lanes reuse is R391's: one-sided NW p, 2x mean > 0, trimmed mean and leave-two-coins-out.
- The book most lanes reuse is R275's `L14d th5% K20` (14-day lookback, 5% a year threshold, 20 slots).

### Rounds run

| Round | Lane | Verdict | What it tested |
|---|---|---|---|
| R190, R191 | carry_v1, carry_holdout | CONFIRMED | Hedged spot-perp funding carry on liquid Binance perps; holdout +1.45% total, holdout spent |
| R220 | carry_fwd | running | R191 forward on Binance and MEXC spot legs |
| R223 | settle_v1 | NULL | Hold through a settlement when the last rate is extreme: price moves against the payment by more than it pays |
| R273, R274 | fundext_v1, squeeze_v1 | NULL | Extreme or negative funding onsets as directional signals (40 and 72 trials, no survivor) |
| R275 | xfund_v1 | PARTIAL | Cross-venue funding carry on Binance, Gate, Hyperliquid, MEXC, 560 trials; the source of every later carry book |
| R276 | xvfac_v1 | PARTIAL | Other venues' funding as a factor for a Binance perp |
| R277 | xfund_kd_v1 | PARTIAL | R275's book on KuCoin and dYdX: KuCoin sets replicate (NW t 11), dYdX sets fail |
| R278, R279, R294, R390, R440 | xfund_fwd, xfund_kc_fwd, xfund_lt_fwd, xfund_bg_fwd, xfund5_fwd | running | Forward paper of R275, R277, R288, C14 and the five-venue book; looks 2027-01..05 |
| R280, R281 | levcarry_v1, sizecarry_v1 | DATA_PASS, NULL | Leverage: legs liquidate at 1x isolated; confidence sizing adds turnover, no SPA pass |
| R288 | xfund_lt_v1 | CONFIRMED | R275's book with Lighter: 5 of 6 sets replicate, dYdX fails |
| R301, R302 | qbasis_v1, fundxs_v1 | NULL | Quarterly basis and funding level as cross-sectional signals |
| R310, R311 | equations_v1, equations_v2 | INCONCLUSIVE | Twelve cost-aware funding/basis forecasts on MEXC/Lighter |
| R335, R536 | locked_carry_v1, locked_carry_alts_v1 | DATA_PASS | Coin-margined cash-and-carry locked to expiry (BTC/ETH, then alt quarterlies) |
| R353-R356, R363, R364, R387 | settlehop_*, settlelit_* | NULL, PARTIAL, running | Settlement-window hops: last-rate form NULL; predicted-rate form PARTIAL at gate 0; Lighter route PARTIAL; 1-hour version NULL; forwards running |
| R382, R384 | fundvol_v1, xfundint_v1 | NULL, PARTIAL | Volatility sizing of the KuCoin book; settlement-interval audit |
| R391 | reserved_batch2 | CONFIRMED | R275's book on the reserved KuCoin, dYdX, Lighter long tail: +2.48/+1.93/+1.38 %/yr at 1x/2x/3x |
| R406, R412, R413 | lockcarry_fwd2, boroslock_v1, boroslock_fwd | running, DATA_PASS, running | Locked carry on Deribit and Boros funding locks |
| R430, R436, R442, R470 | okxcarry_v1, stock_carry_v1, xperp_stock_v1, xvfund_v1 | NULL | Static OKX Europe spot-perp carry, MEXC and OKX stock-perp carry, xyz vs Lighter stock carry: all below the T-bill |
| R437-R439 | carry_v2_audit_v1, carry_v2_audit_kc_v1, carry5_v1 | CONFIRMED | All audited books survive on the v2 engine; five-venue book +18.46/+17.02/+15.57 %/yr, NW t 8.71 |
| R441, R443, R445 | xperp_carry_v1, xperp_hl_v1, hlspot_pm_v1 | running | OKX Europe X-Perp carry, OKX vs Hyperliquid, Hyperliquid spot vs perp |
| R444 | hlspot_carry_v1 | NULL | Hyperliquid spot-against-perp carry on one venue |
| R475-R482 | hip3stock_v1 .. xvroll_fwd | PARTIAL, running | HIP-3 stock, index and roll-funding carry; forwards to 2027 |
| R483 | carryhurdle_v1 | CONFIRMED | Do the forward carry books beat DeFi stablecoin yields |
| R487 | adlstress_v1 | PARTIAL | Worst-case ADL stress on 2025-10-10 for nine carry books |
| R500 | carrycost_hist_v2 | COST_OK | C14's real entries and exits re-costed on recorded books |
| R507, R508, R511 | xfund_bfx_v1, xfund_eea_v1, xfund_kaster_v1 | PASS | R275's book on Binance + Bitfinex, Kraken + Hyperliquid, Kraken + Aster (gate 1) |
| R509, R510, R512, R520, R521, R524 | forward and fast reads | running | Forward paper of the design-gap pairs |
| R515, R516 | xfund_kokx_v1, xfund_listing_v1 | PASS (gate 0) | Kraken + OKX Europe; carry in a pair's listing phase |
| R517, R518, R519 | hip3list_v1, hip3gap_v1, deribitgap_v1 | FAIL | HIP-3 cross-dex listing and design gaps; static Deribit design-gap carry |
| R525, R526 | gap_breadth_v1, risk_limits_v1 | PASS | All 12 floorless x floor pairs as one book; live risk limits priced |
| R527 | gap_combo3_fast | PASS | First forward look at 20 common scored days: combined fund_book 1.71 bp/day, NW t 5.18; carried by Kraken + Hyperliquid |
| R531 | carry_meta_v1 | FAIL | ML meta-label filter on the carry book |
| R533 | mechanism_placebo_v1 | NULL | Floor x floor placebo: the floor's role in the design gap is not proven |
| R535 | gap_breadth_ext_v1 | WEAK | R525's books run on to 2026-11-17: mean > 0, NW t < 1 |
| R541, R542 | carry_reselect_v1, pick_costs_v1 | PICK_PAYS, pending | Books re-chosen each year from past data only: pick +8.29 %/yr at 2x, NW t 3.08 |
| R547 | stockperp_gap_v1 | FAIL | Kraken stock-perp design gap, reserved batch 1 of 4 |
| R557 | borrow_carry_v1 | ALIVE on ETH/Hyperliquid only | Borrow-financed carry via Aave |

### Methods still open
- **M469 (QUEUED):** dYdX and Lighter carry sets re-tested on the v2 engine at measured book cost.
- **M471 (QUEUED):** settlement hops re-scored at each coin's measured Lighter cost (the audit's recompute was negative).
- **M550 (QUEUED):** regime gate: trade carry only while BTC funding and CME basis clear cash.
- **M449 (UNTESTED):** cross-venue carry on tokenised real-world assets (xyz, Lighter, Kraken, Binance).
- **M172 (UNTESTED):** predict the settled rate from the partial-interval premium.
- **M476 (UNTESTED):** shrunk-Kelly and no-trade-band sizing on a positive carry book.
- **PARTIAL rows still waiting on forward lanes:** M267 (settlement hops), M409/M410 (carry forecasts and inventory),
  M480 (Boros), M488/M490/M502 (European routes), M530-M533 (HIP-3 and roll carry).

### What this means for the campaign's carry lane
- The mechanism that replicates is the funding-design gap between venues. R533 says the floor alone does not explain
  it, and R535 says the edge was weak in the most recent weeks of history.
- R541 is the only past-only reselection, and it ran on four venues. A walk-forward selection over every venue's
  funding history at once has not been run. Neither has a sealed holdout of the newest months on venues that are not
  in R525's set (OKX, Bitget, Bybit, Deribit, Bitfinex).
- Reserved samples (`docs/GATES.md`) stay unread unless a batch is spent on purpose.

## (b) Forced flows

### Rounds run

| Round | Lane | Verdict | What it tested |
|---|---|---|---|
| R180, R181 | unlocks_sf, unlocks_deep | running, CONFIRMED | Unlock short forward; unlock size over volume drives the short (in sample) |
| R265, R258, R259 | unlocks_v1, unlocks_daily_v1, unlocks_funding_bounds_v1 | PARTIAL | Unlock short replicates in sample: +3.24/+3.04/+2.84 % an event at 1x/2x/3x, week-cluster t 3.19 |
| R266 | unlocks_fwd | running | Unlock short forward on MEXC paper |
| R485 | linstart_v1 | NULL (INSUFFICIENT, 4 priced events) | Short around a token's linear unlock start on OKX |
| R188, R189 | listings_v1, listings_holdout | NULL | Fade new perp listings; holdout -2.6% (t -0.78), squeezes to +710% |
| R267, R268 | delist_v1, delist_fwd | NULL, running | Binance delisting notice short (futures); spot-notice variant forward |
| R269, R270 | montag_v1, montag_fwd | NULL primary, running | Monitoring Tag short; +24 h variant forward |
| R271, R272 | announce_v1, announce_fwd | NULL, running | Every Binance announcement type, 64 trials; two forward books |
| R206 | liq_v1 | NULL | Fade Gate liquidation spikes at 12 h: net -36 bp/day; long cascades continue, short squeezes revert below cost |
| R252 | oiwick_v1 | NULL | Cascade proxy from an hourly OI drop plus a 3-ATR wick, 24 h fade |
| R255 | cascmkt_v1 | NULL | Long the market for 24 h after hours with several cascades |
| R303 | capit_v1 | NULL | Capitulation dip buys |
| R388 | forcedswitch_v1 | NULL | Binance forced hourly funding switch as an event |
| R487 | adlstress_v1 | PARTIAL | ADL stress on 2025-10-10 (in family (a) too) |
| R446, R447, R449 | dexvault_v1, llpstake_v1, jlphedge_v1 | running | Passive HLP and LLP deposits; LLP with the LIT stake; JLP against perp shorts |
| R450, R452 | hlvaultsel_v1, litpoolsel_v1 | NULL | Vaults and pools picked by their past record |
| R454, R455, R456 | hlpinv_v1, llpinv_v1, invcost_v1 | running | HLP and LLP inventory as a cross-sectional perp signal, and its cost |
| R484, R486 | llphouse_v1, litbuyback_v1 | NULL | LLP day return as the house side; LIT buyback share |
| R460, R488 | usdtmint_v1, usdeflow_v1 | NULL | USDT mints and USDe supply flow as signals |
| R472 | rebalfront_v1 | NULL | Front-running balanced-fund rebalancing on SPY/IEF |
| R529 | roll_frontrun_v1 | FAIL | Front-running the commodity index roll |

### Methods still open
- **M435 (UNTESTED):** a burst of Bybit `allLiquidation` prints as a 1 to 10 second event: does the mid continue or
  revert, and does another venue lag. The recording started 2026-10-28 and is not in this clone's `data/`.
- **M510, M511 (QUEUED):** HLP and LLP inventory signals (R454, R455 running).
- **M505, M506, M509 (PARTIAL):** vault deposits (R446, R447, R449 running).
- **M057, M156 (PARTIAL):** unlock short, waiting on R266.
- **M177 (BLOCKED):** insurance fund and ADL recorder; needs months of recording.
- **M494 (BLOCKED):** crypto index reconstitution; no announcement history held.
- **M297, M296 (UNTESTED):** post-airdrop supply short; pre-market perp price as a forecast.
- **M458 (UNTESTED):** negative-funding onset split by the prior week's direction.

### What this means for the campaign's forced-flow lane
- Every cascade lane so far was built from proxies on hourly or daily bars (price wicks, OI drops, Gate spike counts)
  and traded as a taker hours later. All were NULL. The scout page `docs/reviews/room_20261126b/scout_liquidation.md`
  says the same: nobody has tested the flow of a liquidation itself.
- The open test is the event at its own clock: liquidation prints in seconds (Bybit `allLiquidation`, OKX
  liquidation orders, Hyperliquid fills flagged as liquidations if a public source holds them), filled passively
  after a 1 to 10 second delay. Binance's archive has no `liquidationSnapshot`, so Binance can supply only the price
  path, not the event.
- R206 already showed that long cascades continue and short squeezes revert at 4 to 24 h before costs. A lane
  should state in advance which side it fades.

## (c) Microstructure that survives seconds of delay

### Rounds run

| Round | Lane | Verdict | What it tested |
|---|---|---|---|
| R193, R194 | maker_v1, pack_v1 | NULL | Limit-order entries on mined gross edges |
| R219 | seesaw_v1 | NULL | Big coins' last hours lead alts on hourly bars: gross +35 bp/day against 370 bp of cost; the FINDINGS say maker entry is the only route |
| R291 | vpin_v1 | NULL | VPIN as a forecast |
| R347, R348 | tapelag_lighter_v1, tapelag_lighter_v2 | ABANDONED, NULL | Zero-fee Lighter quote-lag scalps toward Binance on the 1-s tape: gross about 0 one second after a dislocation |
| R349, R351 | minflow_v1, minflow_alts_v1 | PARTIAL, NULL | Fade the top 0.5% 5-minute signed taker flow: passes at gate 0 on BTC/ETH/SOL; fails on nine alts at their cost |
| R362 | settleticks_v1 | NULL | aggTrades around settlement hops: the move is gone within 2 s |
| R367 | hftlead_v1 | INCONCLUSIVE | Resting 0%-maker USDC quotes on Binance led by USDT and other books; 1 usable day of 3 |
| R370 | cmelead_v1 | INCONCLUSIVE | CME leading Binance at EIA releases: Binance had already moved about 0.9 of CME's move |
| R386 | atlas_tape_v1 | NULL | 303,520 seconds-to-minutes cells on minute bars and the 1-s tape: 0 candidates |
| R400 | path_response_v1 | REGISTERED | Order-arrival equation search beyond the OFI baseline |
| R426, R427 | maker_pilot_v1, lighter_trade_contract_v1 | REGISTERED | Lighter two-sided quoting pilot and trade-role contract |
| R431 | rawlead_v1 | NULL | Taker on Binance USDC after a USDT move at machine delay (274 ms): gross +0.08 bp against 8 bp cost |
| R433 | lighter_flow_v1 | NULL | Follow toxic Lighter accounts: net -0.54 bp at 1x |
| R434 | wti_residual_v1 | NULL | Cross-venue residual on 24/7 commodity perps: 0 of 99 cells net positive; Lighter leads |
| R497, R498 | gatemaker_v1, gatefill_fwd | DATA_PASS, MAKER_ROUTE | Resting orders at the touch on Gate perps; forward MAKER_ROUTE |
| R513, R514 | passive_kraken_v1, passive_kraken_fwd | PASS (cost), running | Passive entries on Kraken's thin perps save +8.2 bp a leg-side at 1 h |
| R522 | dmake_v1 | FAIL | Make on Deribit's thin new linear perps at k = 15 bp; a lower bound, not a verdict on making |
| R534 | hft_ofi_v1 | BELOW_TAKER_COST | Per-second top-of-book OFI on BTC/ETH: next-second move 0.18-0.21 bp against a 5 bp taker fee |
| R543-R546 | maker_latency_v1 .. maker_fwd_exec_v1 | FRAGILE, INCOMPLETE, ARTIFACT, pending | Does R513's maker saving survive fills only from later executions: the open-only saving was an artifact |
| R553, R555 | lst_discount_v1, lst_fwd_v1 | PASS in sample, pending | LST discount (WBETH/ETH, BNSOL/SOL) as a resting quote on Binance |
| R558, R559, R562 | nq_absorb_v1, nq_absorb_conf_v1, nq_round_v1 | REGISTERED, REGISTERED, NULL | NQ absorption and round levels on CME tbbo |

### Methods still open
- **M186 (UNTESTED):** ETH, SOL and sector-leader lead-lag with maker-only entry (R219 tested BTC and the top 5 on
  hourly bars).
- **M293 (UNTESTED):** a volume burst on one spot venue leads the perp on another.
- **M264 (QUEUED):** OFI scalp with maker entry where the fee is 0 (R534 measured the taker side only).
- **M288 (QUEUED):** DEX-CEX gap on long-tail tokens.
- **M434 (UNTESTED):** implied USDC/USDT from Binance's BTC and ETH books.
- **M436, M437 (UNTESTED):** Bybit RPI toxicity; Kraken order-event queue replay.
- **M454 (UNTESTED):** does Binance lead CME at EIA releases (R370's finding turned into a test).
- **M474, M441, M426 (PARTIAL):** passive quoting on zero-fee venues; Lighter participant toxicity; minute extremes.
- **M427, M428, M433 (BLOCKED):** cross-venue selective maker, anticipatory ALO queue capture, arrival-state maker
  simulation; blocked on long recordings.

### What this means for the campaign's microstructure lane
- A taker at one second is closed for this account: every taker test at sub-second to second delay lost the fee
  (R348, R431, R534). The campaign should not reopen it.
- Lead-lag has only been tested on hourly bars (R219) or on days with gaps in the recording (R367, R370). A test on
  long multi-venue tick tapes (Binance aggTrades, Bybit and OKX daily trade archives) with a delay of 1 to 10 seconds
  and a passive fill is the open question. R434 adds that the leader can be the small venue, so the lane should
  measure the direction rather than assume Binance leads.
- Maker savings need fills from executions after the order, not from candles (R545 ARTIFACT). Any passive fill in a
  campaign lane should use a trade-through rule.

## Rules that carry over to every campaign lane
- Freeze the PREREG before any statistic, and count trials against `lab.registry.program_trials()`.
- Report 1x/2x/3x costs, the trimmed mean and leave-two-coins-out (or leave-two-pairs-out).
- Keep a sealed window that no round has read. For carry, the reserved samples in `docs/GATES.md` stay closed.
- A gate-0 pass earns only a forward paper lane; money needs `lab.gate.go_real()`.
