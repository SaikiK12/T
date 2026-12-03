# Scout: crypto plumbing that forces trades at a known time or price (room 20261203)

Date: 2026-12-03. Scope: crypto plumbing other than funding carry. Read-only. No orders, accounts, logins or bypasses.
I did not open any `experiments/*/journal/` folder and did not grep `experiments/`. No perpetual funding data after
2026-11-18 was fetched. Status: PARTIAL. Two primary sources were read; the rest are labelled.

## What the lab already did

Searches run: `scripts/seen_rounds.py --pages <term> --all` for rebalance, delist, unlock, index, ETP, plus greps of
`docs/`, `registry/rounds.csv`, `registry/methods.csv`, `registry/candidates.csv`.

| Mechanism | Lab record | Verdict and where |
|---|---|---|
| Insider/private-sale cliff unlock short | R179/R181 (OLD_SESSION_EDGES.md:42), R265 (rounds.csv:83), R258/R259, R266 forward RUNNING (rounds.csv:84) | R265 replicated at gate 0, +3.24% net, PARTIAL (in-sample, 2021-26). R266 forward PENDING. Listed as M057 (methods.csv:111). |
| Delisting-notice perp short | R267 (rounds.csv:85), R268 spot forward (rounds.csv:86) | R267 NULL: +1 h -0.12%, t -0.06 (EDGE_SCOREBOARD.md:81). Spot notices alone +4.15% t 3.07, n 25, not confirmed. |
| Monitoring Tag short | R269/R270 (rounds.csv:88-89), C06 (candidates.csv:7) | Logged variant; forward on 12 MEXC notices. |
| Pre-listing Launchpool/HODLer short | C09, R271/R272 (candidates.csv:10) | Forward paper. Family RC failed. |
| Listing-announcement ladder | M190 (methods.csv:191), M280 (methods.csv:255), M061 (methods.csv:62) | BLOCKED: no announcement catalog held. |
| Airdrop share short | M297 (methods.csv:269) | UNTESTED. Airdrop cliff never tested as a category (room_20261125d/scout_supply.md:4). |
| ETF fixing hour (BRRNY) | M304 (methods.csv:276) | QUEUED. Needs daily US spot-ETF flows (not held). Not tested. |
| Quarterly dated-futures basis | R301 (rounds.csv:120), R536 locked carry (rounds.csv:316) | R301 NULL. R536 is the alt COIN-M version. |
| Deribit expiry settlement, charm into expiry | R289 (rounds.csv:107), R296 (rounds.csv:115), M440, M309 | Covered and NULL or DONE. |
| Liquidation cascades and ADL | R206, R252 (M176), M140, M069 (BLOCKED), M070 (BLOCKED), R487 ADL stress (rounds.csv:274), docs/reviews/room_20261125/matrix_margin_liquidation.md | Fade and cascade tests NULL. ADL stress bounded. |
| Index additions and rebalancing | M222 skipped (methods.csv:223). R472 balanced-fund rebalancing front-run, NULL (rounds.csv:259). R529 commodity index roll (rounds.csv:309) | R529 status conflicts: rounds.csv:309 says RUNNING, PENDING, P 15%. LESSONS.md:495 says it was done: "earned about 3 bp gross a month, nothing". The room must settle this. |
| Crypto ETP premium/discount, European ETPs, Xetra | M491 BLOCKED (methods.csv:398), room_20261130/scout_eu_etps.md | No free intraday ETP quote or iNAV source. |
| Leveraged-ETF reset at the 16:00 NY close | R532 closeclock_v2 NULL (rounds.csv:312; closeclock_v2/FINDINGS.md:1) | BTC slope -0.003, t -0.30. |
| Bitcoin-index forced buying (Bitwise, CF, COIN50) | room_20261125d/scout_supply.md sections 3-5 | Not in the registry. Weights and notices not held. |

Data held, checked: `data/recorders/unlocks` (13 daily snapshots, 2026-10-20 to 2026-11-06, forward only);
`data/events/listings` and `data/events/tradfi_calendar` (2 files each); `data/option_expiry` (5 dates);
`data/klines_1h`, `data/markPriceKlines_1h`, `data/spot_1h`, `data/coinm_1h`; `data/hft`; `data/rawtape/liq`;
`data/curve_steth`. Not held: CF or Bitwise index weights, ETF daily flows, Aave position data, CME settlement history.
`data/unlocks/2026-10-20` is named in DATA_SOURCES.md:21 but is absent from this checkout (room_20261125d scout).

Conclusion from the lab record: unlocks, notices, listings, Launchpool, Monitoring Tag, expiries and liquidations have
all been touched. The live gaps are (a) the ETF creation mechanism, which M304 names but has not run, (b) the airdrop
cliff (M297 and the scout's candidate 1), and (c) DeFi forced sales, which no row covers.

## Cards

### Card 1. ETF creation mode at the 4 pm New York NAV fix (extends M304)

- **Mechanism.** A spot bitcoin ETF creates shares with an authorized participant (AP). The NAV is struck at a benchmark.
  A cash creation means the AP must buy bitcoin in the market before the fix. An in-kind creation means the AP delivers
  bitcoin it already holds, so no market trade is forced. The payer is the AP's constraint: deliver units at NAV.
- **Rule difference (primary).** SEC press release, 2025-07-29: "voted to approve orders to permit in-kind creations and
  redemptions by authorized participants"; "will be permitted to create and redeem shares on an in-kind basis"
  (https://www.sec.gov/newsroom/press-releases/2025-101-sec-permits-kind-creations-redemptions-crypto-etps, fetched
  2026-12-03). So the forced buy exists only for cash creations, and the mode can differ by fund. This is the reason the
  M304 test must split by mode, and why a pooled test would dilute any effect.
- **NAV timing (not a primary source).** A search summary says spot bitcoin ETF filings "tie NAV to a 4:00 p.m. Eastern
  benchmark, usually the CME CF Bitcoin Reference Rate, New York Variant", with a window of 3:00-4:00 pm ET. This is
  not a fetched prospectus. The SEC filing I tried (sec.gov/file/34-103394) was a compressed PDF and could not be read.
  **Unverified until an issuer prospectus is read.**
- **Barrier.** AP capacity and the fact that the fix is public. Arbitrageurs can pre-position, which would weaken any
  effect. The in-kind route removes the forced trade entirely for in-kind funds.
- **Fermi size (assumed, range).** Daily net creations of US spot bitcoin ETFs: assumed $0.1-1.0bn on flow days. Share
  in cash mode: assumed 0-100%. Forced buy in the 15:00-16:00 NY window: assumed $0-1bn against a BTC spot and perp
  market of assumed $10-30bn per day, so about 0-3% of the day's volume. That sits above the 0.5% floor only on the
  high end and only with cash creations. Capacity for a French retail account: none of the flow is ours; the hedge is a
  BTC perp at Hyperliquid or Kraken. **Assumed; not measured.**
- **Data.** Hourly BTC bars are held (`data/klines_1h`, `data/spot_1h`). Daily ETF flows are not held. They are published
  in public tables (free, needs one fetch). Creation mode per fund needs the prospectuses.
- **Cheapest decisive observation.** (1) Read two issuer prospectuses (NAV time, benchmark, creation mode) from issuer
  HTML pages, not PDFs. (2) Fetch the daily net flows for the same period. (3) On days of net positive cash creation,
  test the 15:00-16:00 NY return against the placebo hours and against 2021-2023 (before the ETFs), as M304 says.
- **Kill result.** If the 15:00-16:00 NY slope on cash-creation days is at or below zero, or no in-window effect appears
  against the placebo at t 2, the mechanism is closed at this rung. Closing it does not close the in-kind funds.
- **Prior.** P(effect) about 15%, from the lab's NY-close base rate (R532 NULL, M451 BLOCKED). Assumed.
- **Value for the owner.** Hedged BTC perp only. Value low to moderate. Cost 4-6 hours, 0 euros.

### Card 2. Aave v3 forced collateral sales at health-factor thresholds (DeFi liquidations)

- **Mechanism.** A borrower whose health factor falls below 1 can be liquidated. A liquidator repays part of the debt and
  receives collateral at a bonus. The collateral is sold, so the forced trade happens at the oracle price for collateral
  such as ETH and WBTC. The payer is the borrower's leverage constraint, and the price rule is the oracle.
- **Primary source.** Attempted: docs.aave.com redirected to aave.com/docs/developers/guides/liquidations, which returned
  HTTP 404 on 2026-12-03. **No primary quote for the threshold, bonus or close factor. Blocked on source.** Treat the
  mechanism as assumed from general Aave v3 design until the page is read.
- **Lab record.** R483 uses Aave v3 USDC supply as a benchmark (rounds.csv:270). No test of liquidation flow exists. The
  CEX analogue was tested and was NULL: R206 (M140), R252 (M176), R487 ADL stress. So the prior for a DeFi copy is low.
- **Barrier.** Liquidation bots are fast and the oracle is public. A retail account cannot liquidate.
- **Data.** Aave position and liquidation events are on-chain. Free access by public RPC `eth_getLogs` (not checked
  live; assumed), or a subgraph that may need a key. Not held in `data/`.
- **Fermi size (assumed).** Liquidation volume per day on Aave: assumed $1-50m in a normal week, larger in a crash. Against
  ETH daily volume of assumed $5-20bn: under 0.5%. **Below the lab's 0.5% floor, so stop unless a crash episode shows
  larger volume.**
- **Cheapest decisive observation.** Count the LiquidationCall events on the ETH and WBTC reserves by day for 2023-2026
  and compare with the 0.5% floor. If below the floor on all but crash days, close the card at once.
- **Value for the owner.** Low. Not reachable from a French retail account except as a price signal.

### Card 3. CME bitcoin futures final settlement at the CF Bitcoin Reference Rate, 16:00 London (not verified)

- **Mechanism.** A cash-settled future converges to the benchmark on expiry day. The arbitrage that closes the basis
  must trade at the fix, which is a rule-set time and price. The payer is the basis arbitrageur holding to expiry.
- **Lab record.** R501 cmecarry (rounds.csv:281): CME bitcoin futures against the Binance perp, with "carry to the held
  contract's expiry". R505, R506 are commodity term-structure versions. R301 is the COIN-M quarterly cross-section
  (NULL). So the basis-to-expiry family has been tested, but I found no row that tests the final-settlement fix window.
- **Primary source.** Not fetched. The CME rulebook for the bitcoin futures contract and its settlement window need
  reading before any claim. **Unverified.**
- **Barrier.** Basis arbitrage is capital-heavy and fast. The fix time is public.
- **Data.** CME settlement history not held. Binance klines held.
- **Fermi size.** Not estimated, because the settlement rule is unread.
- **Cheapest decisive observation.** Read the CME contract specification (settlement window, price source). If the window
  is the 60 seconds before 16:00 London, the test is the last-Friday hour against placebo hours. Two hours and 0 euros.
- **Prior.** P about 10%. The lab's basis tests were NULL and the cash-settled basis is well arbitraged. Assumed.

### Card 4. Monthly Bitwise 10 forced buy at the 86% trigger (carried over; not re-verified here)

- **Mechanism.** The index reweights to approved single-asset ETP components at the monthly rebalance. If the approved share
  is below 86% at 12 pm ET, it rebalances at 4 pm ET the same day (Bitwise special meeting page, 2025-07-14, quoted in
  room_20261125d/scout_supply.md:33-38, from a fetch the prior scout did not re-check).
- **Lab record.** Not in the registry. M222 skipped index additions (methods.csv:223). The closest test is R529 (Card 3's
  family), whose status conflicts (see the table above).
- **Barrier.** The monthly calendar is public. The 86% rule may rarely bind.
- **Data.** Bitwise weights, component list and trigger history are not held. Notices are HTML.
- **Cheapest decisive observation.** Count the monthly checks that crossed 86% since uplisting. Fewer than 12 triggers
  means the mechanism is dead. Two to three hours and 0 euros, as the prior scout wrote.
- **Prior.** P about 10%, from the prior scout. Value low (spot names, a few bp a month).

## Ranking (value x probability / cost, one line each)

1. **Card 1 (ETF creation mode at the NY fix).** Highest: it is M304 with a rule split the lab did not have, cost 4-6 hours,
   a primary quote on the in-kind rule. Probability about 15% (assumed).
2. **Card 4 (Bitwise 86% trigger).** Cheap (2-3 hours), but the trigger may never fire, which is itself a clean null.
3. **Card 3 (CME final settlement at the London fix).** Unknown until the contract spec is read; cheap to read.
4. **Card 2 (Aave liquidations).** Lowest: below the 0.5% floor on assumed sizes, and CEX liquidation analogues are NULL.

Also from the lab's own queue, not a new card: **M297 airdrop-cliff short** (methods.csv:269). It is UNTESTED, and the
airdrop category was never gated. The scout's airdrop-cliff sizing (room_20261125d/scout_supply.md:90-100) found only
4 forward tokens and 0.7-0.9% events, below the R265 dose band. Value small.

## What I could not verify

- The 4 pm ET NAV benchmark for the US spot bitcoin ETFs: only a search summary of filings. No prospectus was read.
- The Aave liquidation parameters: the docs page returned 404; the redirect path was not reachable.
- The CME settlement window: not fetched.
- The Bitwise 86% rule: quoted from the prior scout's fetch, not re-read here.
- The CF Benchmarks Q3 2026 reconstitution postponement and suspension (room_20261125d/scout_supply.md:52-56): quoted from
  a fetch and a search summary; the suspension is from a search summary only. A cancelled forced trade could serve as a
  placebo, but no constituent list is held.
- The R529 status conflict (rounds.csv:309 RUNNING vs LESSONS.md:495 DONE). Not resolved here.
- The European ETP fixing time: the prior scout (room_20261130/scout_eu_etps.md) could not read the prospectus PDFs.
  The London 16:00 fix for European ETPs is untested here.
- No daily ETF flow data was fetched. All flow sizes above are assumed.
