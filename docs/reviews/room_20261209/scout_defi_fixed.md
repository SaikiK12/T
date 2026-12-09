# Scout: DeFi fixed income and forced flows, excluding Pendle PT (2026-12-09)

Scope: forced flows in DeFi fixed income outside Pendle principal tokens. Read-only. No wallet, no account, no fetch of
Kraken, Hyperliquid, Deribit, Bitfinex or Binance data after 2026-11-18. Every number below is either quoted from a page
(fetch-extracted, to be checked byte-for-byte before it moves a rule) or labelled "assumed".

## What the lab already has (searched first)
- `scripts/seen_rounds.py --pages` run for: LST, withdrawal, Morpho, Ethena, liquidation, fixed rate.
- `registry/methods.csv` and `docs/reviews/open_questions.md` grepped for: cooldown, Notional, Term Finance, Spectra,
  peg keeper, Liquity, crvUSD, redemption, Aave, auction, unstak, EigenLayer, Lido, bad debt, rocket, cbETH, weETH.
  Nothing on Liquity, crvUSD, Term Finance, Notional, Spectra, EigenLayer, Rocket Pool, cbETH or weETH.
- Lab rows that bear on the candidates:
  - MA-S1, stETH withdrawal discount: `docs/reviews/open_questions.md:40`. Tested on the stETH/ETH Curve pool only:
    `docs/reviews/lst_queue_check_20261201.md`, daily series 2023-05..2026-08. Pool low never below 0.9975 in any year
    (table in that file). Held data: `data/curve_steth/curve_steth.json` (keys: chain, address, data).
  - Other LSTs explicitly unread: `docs/reviews/room_20261201/scout_lst_queue.md:14` ("NOT DONE. The Rocket Pool,
    cbETH and wBETH primary pages were not read") and `:49` ("Other LSTs unread").
  - Ethena sUSDe is not offered to EU/EEA residents: M481, `registry/methods.csv:388`. sUSDe is a benchmark only
    (R483, `registry/rounds.csv:270`).
  - Ethena supply as a perp hedge: R488 NULL (`registry/rounds.csv:275`; M535, `registry/methods.csv:442`).
  - USDe peg and the Galaxy event: M073, `registry/methods.csv:74`, BLOCKED.
  - Morpho bad-debt and delist events (sdeUSD, USD0++): `docs/reviews/room_20261208/reader_pendle_pt.md:83-93`
    (secondary sources only).
  - Liquidation work in the lab is centralized-venue or Hyperliquid (`docs/reviews/room_20261203/scout_hl_liquidations.md`).
    No DeFi lending liquidation bonus is measured.

## Candidate 1. Liquity V2 (BOLD) peg floor: is the discount bounded by a redemption rule that a retail wallet can use?
1. Question: when BOLD trades below $1, does the redemption rule create a floor, and how often does the market breach
   it by more than the redemption fee plus costs?
2. Mechanism:
   - Who must trade: a troves borrower is redeemed at par, and an arbitrageur buys BOLD to redeem it.
   - Constraint: the redeemer receives collateral at oracle market value, minus a dynamic fee.
   - Pricing rule (primary, README): https://github.com/liquity/bold (README.md, redemptions section, fetched
     2026-12-09). Quote (fetch-extracted): "redeeming 1 BOLD token returns $1 worth of collaterals (minus a dynamic
     redemption fee)"; "the fees cannot become smaller than the fee floor of 0.5%"; fee `min(REDEMPTION_FEE_FLOOR +
     baseRate, 1)`.
   - Barrier: the redeemer needs an on-chain wallet and gas, and carries the ETH price risk between buy and redeem
     unless hedged. Floor is set by the fee, so the gap a retail client could capture is at most the fee minus costs.
   - Decay half-life of the base rate is NOT verified (a third-party wiki says 6 hours; not in the official docs I read).
   - Relaunch status: a search snippet says "Liquity V2 is being relaunched"; unverified against liquity.org.
3. Lab status: nothing found (grep above; search "Liquity" on methods, rounds and open questions, empty).
4. Data needed: BOLD/USD secondary price (DEX pool or a daily aggregator), base-rate and redemption events from the
   chain. Not fetched; no endpoint tested. A pool price API from the lab's usual sources is the cheapest route.
5. Cheapest decisive observation: 12 months of BOLD/USD daily or hourly pool prices against the fee floor (0.5%).
   Count the episodes where BOLD is below 0.995 for more than one hour. Kill: no episode of 30 bp or more, or every
   episode closes within minutes.
6. Fermi (assumed, not measured):
   - Episodes: 2-4 a year, 30-60 bp gross each (assumed).
   - Stake 2,000 EUR, gross 12-48 EUR a year (assumed).
   - Cost about 20 bp round trip plus gas (assumed), so net about 0-30 EUR a year, i.e. 0-150 bp of capital a year.
   - Against the 5.55% hurdle, this is far below. Cash is about 1.13 bp per day on 2,000 EUR (lab yield table).
   - Market capacity: BOLD supply not checked (assumed unknown).
7. Kill: the discount never clears the fee plus costs (about 25 bp); or the peg holds within 5 bp in every window.
   Also kill if the owner cannot use a DeFi wallet (owner's decision, not a research question).

## Candidate 2. rETH withdrawal queue: a thin-LST rung MA-S1 has not climbed
1. Question: does rETH (or cbETH, weETH) trade below its redemption value by more than the queue's time value, and does
   a queue or burn rule set a floor? This is the rung the lab's MA-S1 test skipped.
2. Mechanism:
   - Who must trade: an rETH holder who needs ETH now, against the deposit pool's excess balance.
   - Constraint: current burn depends on the deposit pool, and the queue is not live.
   - Pricing rule (primary, RPIP-71): https://rpips.rocketpool.net/RPIPs/RPIP-71 (status: "in the review stage").
     Quotes (fetch-extracted): "Starting 28 days after the upgrade that implements this RPIP, the Withdrawal Queue MUST
     accept rETH deposits"; "Redemption of rETH outside the queue SHALL be prevented to the extent possible"; "The user
     SHALL receive the stored ETH value at the time of the request or at the time of the rETH burn, whichever is
     smaller"; mint fee "currently set to 0.05%".
   - Burn path today: an older audit writeup says burn withdraws ETH from the deposit pool excess, so it can fail. Dated,
     secondary (https://codehawks.cyfrin.io/c/2023-09-ditto/s/111); not verified against current contracts.
   - The "whichever is smaller" price rule means the holder bears any discount that opens before the request or the
     burn; the queue does not set a floor at par.
3. Lab status: MA-S1 (`docs/reviews/open_questions.md:40`) tested only stETH, Curve pool, floor never below 0.9975
   (`docs/reviews/lst_queue_check_20261201.md`). Rocket Pool, cbETH, weETH: not read (`scout_lst_queue.md:14`, `:49`).
4. Data needed: rETH/ETH and cbETH/ETH pool prices, daily, 2023-2026, on the same basis as `data/curve_steth/`. Not held,
   not fetched. The lab's Rocket Pool API route returned 404 in the earlier scout (`scout_lst_queue.md:14`).
5. Cheapest decisive observation: the rETH/ETH pool daily low against the 25 bp break-even (20 bp cost plus about 5 bp
   time value, from the stETH file). Kill: no daily low below 0.9975 across the sample, as with stETH.
6. Fermi (assumed): pool depth unknown, so capacity cannot be sized from the lab's files. A 2,000 EUR stake is well inside
   a deep pool if one exists. Value if the discount exists: 2-4 episodes at 30-60 bp, net about 0-30 EUR a year (assumed).
   Probability of a tradable discount: low, given the stETH result (my estimate, 0.15, not a measured base rate).
7. Kill: the pool floor holds at 0.9975 for every LST sampled, or the queue is live and fills at par.

## Candidate 3. Aave v3 liquidation bonus as a fixed price for forced sellers (killed for the owner, kept for the lab)
1. Question: does the liquidation bonus on Aave v3 set a price a forced borrower must pay, and is there a window a
   retail client can use?
2. Mechanism:
   - Who must trade: a borrower below health factor 1 (forced seller of collateral at the bonus).
   - Pricing rule (primary, Aave docs): https://aave.com/docs/developers/liquidations (fetched 2026-12-09). Quote
     (fetch-extracted): "liquidation bonuses follow a Dutch auction where lower health factors result in higher
     liquidation bonuses"; the liquidator "will pay the debt tokens and receive the seized collateral". Close factor and
     oracle rule were NOT stated on the page read; not verified.
   - Barrier: liquidators run bots with flash loans and gas. A retail client cannot be first. This is the "someone faster
     is paid first" case in the lab's approach page.
3. Lab status: nothing found for Aave liquidation (grep above; M478 is Aave rates only, `registry/methods.csv:385`).
4. Data: Aave liquidation events on-chain (not fetched). Not needed for the owner's decision.
5. Cheapest decisive observation: count liquidation events and the time from HF below 1 to liquidation, from chain logs.
   Kill: liquidations clear within one block of the oracle move, which the barrier already implies.
6. Fermi (assumed): not sized. Value for a French retail client: near zero (assumed), because the speed barrier holds.
7. Kill: the first observation above, or the owner cannot run a liquidator (gas, wallet and custody are the owner's).

## Dropped or not checked
- sUSDe cooldown (Ethena unstake): dropped. The forced flow is real, but sUSDe is not offered to EU/EEA residents (M481).
- Term Finance, Notional, Spectra: not researched beyond the lab grep. Spectra is principal-token-like and is closer to the
  excluded Pendle family. Term Finance auctions and Notional fixed-rate markets are not checked; no forced flow is
  visible from the search terms alone.
- EigenLayer withdrawal queue, crvUSD peg keeper: not fetched (no time).
- Ethena reserve fund: size not on the official page (`docs/reviews/room_20261125d/scout_rates.md:93`).

## Ranking (value x probability / cost, all assumed)
1. Liquity V2 peg floor (candidate 1): new to the lab, primary rule, cheap data (pool prices). Value low (about 0-30
   EUR a year). Probability unknown, about 0.2 (assumed).
2. rETH/cbETH/weETH rung (candidate 2): the lab's own named gap, data not held. Probability about 0.15 (assumed), cost
   higher (pool data).
3. Aave liquidation bonus (candidate 3): killed for retail by speed; kept only as a lab-level mechanism note.

## What I could not check
Fetched text from Liquity, Aave and RPIP-71 was extracted by a small model, so the quotes are not byte-exact and need
a check against the file or the page before they move a rule; the Rocket Pool burn page and the current contracts were
not read. BOLD supply, pool depths and any on-chain redemption volume are unmeasured, and every number above that is not
quoted from a page is assumed.
