# Scout: on-chain rate markets against perp funding (room 20261203)

Scope: Pendle Boros (fixed vs floating funding), Aave v3 borrow rates, Ethena USDe/sUSDe hedge flow, points loops.
Read-only. No CEX funding data after 2026-11-18 was fetched. No wallets, no orders. Only the one file above was written.

## What the lab already did

Searches run: `scripts/seen_rounds.py --pages <term> --all` for boros, pendle, ethena, aave. Hits by file:

- **Boros:** `docs/reviews/room_20261125d/scout_rates.md` (40 hits), `docs/reviews/room_20261125d/triage.md` (6), `docs/reviews/room_20261202/audit_carry_tests.md` (4), `docs/reviews/room_20261202/audit_blocked_b.md` (2), `docs/reviews/mechanism_map.md` (1), `docs/LESSONS.md` (1).
- **Pendle:** `docs/reviews/room_20261125d/scout_rates.md` (6), `docs/reviews/room_20261202/audit_blocked_b.md` (1), `docs/reviews/room_20261125/audit_carry.md` (1).
- **Ethena:** `docs/reviews/room_20261125d/scout_rates.md` (16), `docs/reviews/room_20261126b/scout_stablecoin.md` (8), `docs/reviews/room_20261201/miss_crypto.md` (7), `docs/reviews/reflection_20261124_gap.md` (1).
- **Aave:** `docs/reviews/room_20261125d/scout_rates.md` (15), `docs/reviews/room_20261125/inventions.md` (4), `docs/reviews/room_20261201/miss_151_b.md` (2), `docs/reviews/room_20261201/quants_crypto.md` (2), `docs/reviews/lst_queue_check_20261201.md` (1).

Rounds in `registry/rounds.csv`:

| Round | Line | What it did | Status |
|---|---|---|---|
| R412 (`boroslock_v1`, M480) | `registry/rounds.csv:198` | Boros lock vs realized funding, BTC/ETH on Binance and HL. Lock holds (median \|realized-locked\| 0 bp, p95 <= 3.6 bp). Locked T-bill gap +2.07 pts (HL), +0.08 (Binance). Below the T-bill after a 0.30% round trip. | DONE, DATA_PASS |
| R413 (`boroslock_fwd`) | `registry/rounds.csv:199` | Forward paper lock at live bids, K0 and K1 books. | RUNNING, first read at 4 settled K0 locks or 2027-10-01 |
| R483 (`carryhurdle_v1`) | `registry/rounds.csv:270` | sUSDe and Aave USDC as benchmarks for six carry books. Aave USDC data from DefiLlama `/chart`, sealed 2026-11-12. The free endpoint stopped 2026-11-13. | DONE, CONFIRMED |
| R488 (`usdeflow_v1`, M535) | `registry/rounds.csv:275` | Weekly USDe supply change vs HL funding change, BTC and ETH. rho -0.031 (BTC), -0.085 (ETH). Next-week level rho +0.48/+0.55 reported post hoc, not a gate. | DONE, NULL |
| M508 | `docs/reviews/room_20261202/audit_blocked_b.md:70` | Pendle PT price history. 112 of 668 Ethereum factory markets return 404. | STILL BLOCKED |

Other lab facts:

- `docs/reviews/room_20261125d/triage.md:13` closes the Boros fixed-floating spread: naked HL funding minus the lock averaged +0.73 pts/yr, 5th-95th -4.7 to +4.6, "not a rent after costs". Line 39-40 flags that this closure carries no cost line.
- `docs/reviews/room_20261125d/triage.md:14` says the Aave kink needs a utilization series the lab does not hold. Ethena negative-funding needs rare hours.
- `docs/reviews/room_20261201/miss_crypto.md:107-109` records the USDe mint-forces-perp-short idea. Minter and redeemer roles are "Ethena Labs, with 20 EOAs". Barrier is role-gating.
- `data/defillama/manifest.json` (fetched 2026-11-18) holds perp `tvl`, `fees`, `revenue` only. No borrow-APY series.
- `data/boros/` holds `markets.json` (242 markets, from `docs/provenance/boros_hist.json`) and `hist/` with 115 folders (`market-data` and `settlement`, per venue and expiry, e.g. `10-HYPERLIQUID-BTC-31OCT2025`, `101-BINANCE-ETHUSDT-25SEP2026`). Settlement folders have the same index.

Reading: the Boros lock is measured twice (R412, plus the triage closure). The HL floor band and the Ethena flow link are tested. The Aave kink and Pendle PT prices have never been tested, because the data is absent, not because the idea is dead. That is a blocked-for-data row, dated; check it again before closing (rule 16).

## Card 1: Boros floor-band split (HL), a sub-question of R412

- **Mechanism:** On Hyperliquid, the funding formula has an interest term fixed at 0.01% per 8h. Quote from the lab's prior read (`docs/reviews/room_20261125d/scout_rates.md`, section 1; I did not re-fetch it this session): "For consistency with CEXs, interest rate component is predetermined at 0.01% every 8 hours, which is 0.00125% every hour". With the premium inside the clamp band, HL settles at the floor. Boros' BTC HL market settles against that same realized rate (Boros settles every epoch against the venue's funding, per the Pendle search summary below).
- **Who must trade:** the long side pays the floor whenever the premium is small. The fixed-pay side of a Boros swap receives or pays a price set by an order book, not by the rule.
- **Barrier:** a retail client can post bids on Boros, but Boros is on Arbitrum with a CLOB + AMM (search summary, not verified). The barrier is cost and the lock's own bid-ask, not secrecy.
- **Primary source:** Hyperliquid funding docs (quoted in the room_20261125d file; formula fetch not re-run here). Boros settlement wording: only a search summary, "Fixed APR ... equals the average implied APR of the filled order" and "a long's payout is position size × (floating − fixed) × settlement period", from docs.pendle.finance / pendle.gitbook.io. Not verbatim, see "could not verify".
- **Fermi size:** assumed, a range of 0-5 k EUR notional per lock on a retail account, because the lock must be sized against bid depth. R412 reported only the T-bill gap, not depth. Capacity is bounded by Boros' per-market hard OI cap (`data/boros/markets.json`, field `hardOICap`, e.g. `686000000000000000000` = 686 in 1e18 units for the BTC Binance market; unit to be confirmed).
- **Data held:** `data/boros/hist/settlement/10-HYPERLIQUID-BTC-31OCT2025` (716 hourly rows, per room_20261125d/scout_rates.md section 2) and the market-data folder for the same market. Prior-scout counts (not re-measured here): mid within 1 bp of 10.95%/yr in 4.5% of hours; settlement prints 0.1095 exactly on the last row.
- **Cheapest decisive observation:** one script over the existing zips. Split hours by whether the premium is inside the clamp band (requires the HL premium series, which I did not check exists in `data/`; check first). Compare mid vs settled floor in the in-band hours, by coin and year.
- **Kill:** in in-band hours, the mid equals the settled floor within 1 bp. Then the order book prices the floor and there is no gap.
- **What the lab did:** R412 (the lock), triage.md:13 (the +0.73 closure). The floor-band split is not tested anywhere (scout_rates.md section 3 Q1 proposed it; no round picked it up).
- **Value if true:** small. The fixed-pay leg is a known-floor payer, useful for a hedge, not a standalone return. Assumed, not measured.
- **P(true):** 0.3 (prior-scout estimate, kept; the 4.5% share argues against a pin, and R412 already shows the lock holds).

## Card 2: Aave v3 variable borrow kink against perp funding (same asset)

- **Mechanism:** Aave v3 sets the variable borrow rate as a piecewise-linear function of utilization U, with a kink at an optimal utilization U_opt and a steep second slope above it. Who must trade: leveraged longs that loop (borrow the asset on Aave, buy the perp) pay the borrow rate. When utilization passes the kink, the borrow rate jumps. The rule is the on-chain formula, not a market price.
- **Barrier:** borrowing needs collateral and a wallet; it is open to anyone with the collateral. The barrier against arbitrage is the gas and the liquidation risk, not access.
- **Primary source:** the Aave rate-model page was not retrievable this session (redirect to aave.com/docs/..., then 404 on both paths). The wording the lab-side search gave is a summary only: "two-slope piecewise-linear variable borrow rate in utilization U with optimal U_opt, slope 1 below, slope 2 above" (`docs/reviews/room_20261125d/scout_rates.md` section 1, from a WebSearch summary, not verbatim). The contract source (`aave-dao/aave-v3-origin`, `DefaultReserveInterestRateStrategy.sol`) returned 404 at the raw URL I used. **Unverified.**
- **Fermi size:** assumed, not measured. A retail loop of 10-50 k EUR of USDC/ETH on Aave v3 against a perp hedge. The kink affects only the loop's borrow cost in the utilization-above-kink hours, which are few.
- **Capacity for a retail account:** gas per borrow/repay on Ethereum or an L2, and a liquidation threshold. Smart-contract risk is a standing cost. The owner's account must be on a venue they can legally use; this is a lead, not an instruction.
- **Data:** not held. `data/defillama/manifest.json` has perp TVL/fees only. The Aave borrow series the lab had (R483, `registry/rounds.csv:270`) came from DefiLlama `/chart` sealed 2026-11-12; the free endpoint stopped 2026-11-13. Free alternative to test: the Aave v3 subgraph or RPC reads of `getReserveData` (not checked this session; cost: some hours of setup).
- **Cheapest decisive observation:** pull daily utilization and variable borrow rate for USDC and ETH on Aave v3 Ethereum for the last year (one API or RPC job), then test whether the kink hours coincide with perp funding spikes on the same asset. Kill: no kink hours in the perp-funding window, or the correlation is explained by a common market factor (test the residual, not the raw correlation).
- **What the lab did:** the Aave kink was listed as a candidate (triage.md:14) and not tested. `docs/reviews/room_20261201/quants_crypto.md` and `miss_151_b.md` mention Aave, not checked line by line here.
- **Value if true:** unknown; a lending rate that moves with leverage demand is a real payer, but the size is unmeasured. Assumed.
- **P(true):** 0.15 (prior; no utilization data yet).

## Card 3: Pendle PT and YT (sUSDe), fixed price against the sUSDe floating yield

- **Mechanism:** a Pendle PT on sUSDe is a fixed-rate claim; the YT is the floating leg. The YT buyer is a levered yield holder who pays the implied rate. The implied rate sets a term-structure price, set by the Pendle AMM and by the demand for leveraged yield, not by the sUSDe rule.
- **Barrier:** Pendle markets are on-chain; access is open but gas and smart-contract risk apply. Ethena's sUSDe is not offered to EU/EEA residents (`registry/methods.csv`, M481, per room_20261126b/scout_stablecoin.md:12). So for the owner, sUSDe is a benchmark, not a product. Any Pendle-on-sUSDe lead is a research observation, not a retail trade.
- **Primary source:** not retrieved this session. The Pendle doc URLs returned 404 or empty. Not verified.
- **Fermi size:** not computed; data blocked.
- **Data:** the M508 PT history is blocked (`docs/reviews/room_20261202/audit_blocked_b.md:70`). 112 of 668 factory markets return 404 from the public API (`registry/rounds.csv`/`docs/reviews/room_20261125d/scout_rates.md` section 0). Check the blocked claim in `data/` today (rule 16): `data/boros` holds rate markets, not PT prices, as the audit says.
- **Cheapest decisive observation:** pull the live PT and YT price history for the 556 working markets (not the 112 that return 404), compare implied APR with the realized sUSDe yield over the same window. Kill: implied and realized agree within the cost band.
- **What the lab did:** M508 BLOCKED. No test.
- **Value if true:** the owner cannot use sUSDe, so the value is a benchmark: a Pendle implied rate that deviates from the realized rate is evidence for the carry hurdle (R483), not a trade.
- **P(true):** 0.1.

## Card 4: Ethena USDe supply as a forced perp short (weekly test already NULL)

- **Mechanism:** Ethena mints USDe against collateral and hedges by shorting perps, so supply growth forces shorts. Quote (Ethena docs, funding risk page, fetched this session): "In periods of low or negative funding, more of the backing assets of USDe will be shifted into liquid stables." And: "An Ethena reserve fund exists and will step in on occasions when the combined revenue between LST assets". The page gives no reserve size.
- **Who must trade:** the hedge desk, forced by mint volume. Barrier: role-gated mint (`docs/reviews/room_20261201/miss_crypto.md:82`, "Ethena Labs, with 20 EOAs").
- **Fermi size:** assumed, not measurable from public data. The venues that hold the hedge are not named.
- **Data:** USDe supply from DefiLlama (sealed 2026-11-12 per R488). R488 `registry/rounds.csv:275`: weekly change in supply vs HL funding change, NULL. Next-week level rho +0.48/+0.55 is a post hoc, not a gate.
- **Cheapest decisive observation:** a daily-resolution test would need venue-level hedge data, which is not public. So the next rung is blocked for data.
- **What the lab did:** R488 NULL at weekly resolution. The forced-short mechanism has no venue data.
- **P(true):** 0.1 (after R488 NULL). Parked.

## Card 5: Points and airdrop loops (leveraged long demand)

- **Mechanism:** a points program rewards volume, so some traders run leveraged loops and push a long bias into a perp. The rule is the program's volume formula.
- **Primary source:** none retrieved. Not verified.
- **Data:** none held. Blocked.
- **Cheapest decisive observation:** not available without a points-program volume rule.
- **P(true):** 0.05. Parked; no source, no data.

## Ranking (value × probability ÷ cost, one line each)

1. **Card 1, Boros floor-band split (HL).** Data held, cost about one hour, P 0.3, value small. Highest ratio, and it is a sub-question of R412 that is not yet tested.
2. **Card 2, Aave kink vs perp funding.** Value unknown but possibly larger; cost is a data pull (one day), P 0.15. Second.
3. **Card 3, Pendle PT vs realized sUSDe.** Benchmark use only for the owner; blocked on M508 data. Third.
4. **Card 4, USDe forced short.** NULL at weekly, no venue data. Parked.
5. **Card 5, points loops.** No source, no data. Parked.

## What I could not verify

- Pendle Boros settlement formula and interval: the gitbook and docs.pendle.finance pages returned 404 or empty this session. The quotes in Card 1 come from a WebSearch summary, not verbatim. Re-fetch the gitbook page (redirect to app.gitbook.com) before any test.
- Aave v3 rate formula: docs.aave.com redirects to aave.com/docs/...; both returned 404. The contract source on GitHub raw returned 404. The formula in Card 2 is from a summary.
- Hyperliquid funding formula: quoted from the lab's earlier scout file, not re-fetched this session.
- Ethena funding-risk quotes: fetched this session and verified (docs.ethena.fi/protocol-overview/risks/funding-risk). No reserve size is stated on that page.
- Boros `hardOICap` units in `data/boros/markets.json`: I read the raw string, not the unit convention.
- Whether `data/` holds a premium-index series for HL (needed for Card 1's clamp-band split): not checked.
- Capacity numbers: all Fermi sizes are assumed ranges, not measured.
- No journal folder under `experiments/` was opened. R412/R413 and R483/R488 details come from `registry/rounds.csv` only.
- I did not fetch any CEX or Hyperliquid funding data (the sealed forward tests are untouched).
