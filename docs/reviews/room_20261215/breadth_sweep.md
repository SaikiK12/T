# Breadth sweep 2026-12-15: four Haiku scouts, my triage

Four scouts went out, one per family. Each first listed what the lab held (`scripts/seen_rounds.py --pages`) and then
read outside:
- lending and borrow-rate spreads;
- plumbing (the plumbing scout's report is kept whole in `scout_plumbing.md`);
- borrowing a field;
- DeFi liquidations.

Below, each report is condensed to its cards, with what I checked. The triage is at the end. One process slip: the
field scout made one call to a read-only documentation tool, against the no-MCP rule. It wrote nothing.

## Lending and borrow-rate spreads
1. **Bitfinex fUSD lending as idle cash.** The data is held (`data/borrow_rates/bfx_fusd.csv`).
   - I computed the candle close × 365 × 100 by year, before 2026-11-18: mean 6.07 / 6.99 / 5.99 %/yr and median
     5.11 / 5.84 / 5.47 for 2024 / 2025 / 2026.
   - A lender earns the matched rate less Bitfinex's fee on interest (15%, assumed, not read). On the 2026 median that
     is about 4.6%/yr, 0.5 point over the T-bill: 0.13 bp a day, 0.03 € a day on 2,000 €.
   - Bitfinex venue risk and French access are not checked.
2. **Aave USDC on Ethereum against Base and Arbitrum, and Spark's savings-rate-linked borrow.** The rates come from
   secondary aggregators only (assumed).
   - Borrowing on the cheap chain to supply on the dear one needs collateral at an LTV below 1, plus a bridge.
   - A 1-2 point spread at LTV 0.75 is about 0.2-0.4 bp a day before bridge cost and before the spread closes (Fermi,
     assumed).
3. **sUSDe yield against perp funding, lagged.**
   - R488 closed the weekly supply link (`registry/rounds.csv:275`).
   - The lab's note M481 says EU residents are excluded from sUSDe. That is access, not a mechanism.
4. **Literature: He and Manela (arXiv 2212.06888), and a JFQA paper on leverage and stablecoin pegs.** Only the
   abstracts were read.
5. **CEX margin borrow history.** Binance (`/sapi/v1/margin/interestRateHistory`, signed) and Bybit (v5, a key with
   Spot permission) both need a key. The scout read both pages.

## Plumbing (see `scout_plumbing.md`)
- Covered already: the Deribit TWAP (R289, R296), the unlock short, Binance delisting (R267).
- **Hyperliquid's delisting rule:** a forced settlement at the 1-hour TWAP of the spot oracle. The scout read the page.
  It has no lab row. The events are rare and small.
- **CF Benchmarks' XLM removal on 2026-10-14:** one event. M494 is blocked for weight data.
- **The Lido queue (MA-S1):** open, no queue series held.

## Borrowing a field
Nothing new that a French client can trade.
- Crypto carry (BIS WP 1087) is read on the lab's L1: the perp-dated spread showed no rent. The scout read only the
  BIS landing page.
- The variance premium: Almeida et al. (arXiv 2410.15195) Table 5 gives a gross Bitcoin VRP of 0.14. The lab's F2 is
  KILLED_NULL, and DVOL − RV30 has compressed 93% since 2026-05-29.
- Kalshi's longshot bias: blocked for France.
- Pendle's pull to par: already the lab's PT1 and GE2.

## DeFi liquidations
- **Compound III `buyCollateral`.** Anyone can call it while reserves are below target, at a fixed discount of
  storeFrontPriceFactor × (1 − liquidationFactor). That is 4.2% on WETH, and reserves were 11.1M against a 20M target
  on 12-15 (one RPC read by the scout).
  - The WETH collateral on sale was about 0.
  - The day's only purchase was $0.04, absorbed and bought in one atomic call by a contract.
  - Closed for a manual buyer.
- **Aave v3 and Morpho Blue liquidations.**
  - The scout read the close factor, the HF 0.95 threshold and Morpho's LIF formula in the contracts' source.
  - In 24 hours, 55 Aave v3 liquidation calls went to 19 liquidators, and the top one took 40%.
  - Qin et al. 2021: 73.97% paid above-average gas.
  - Speed is the barrier; the same verdict as `room_20261209/scout_defi_fixed.md:82-98`.
- **Aave's utilization kink.** The "data not held" lines in `room_20261203/scout_defi_rates.md` are now stale: the
  series is held since 12-15.
  - The scout counted 112 days in 2026 with USDC utilization above 0.92. I did not check that count, nor the
    optimal ratio.
  - R557 measured the borrower-side carry this kink feeds.

## Triage (value × probability ÷ cost; P from the family base rates, values as Fermi ranges, assumed)
| candidate | family (pass share) | value if true, € a year on 2,000 € | cost | decision |
|---|---|---|---|---|
| Bitfinex fUSD as idle cash | carry (0.55) | about 10 (0.13 bp a day) | 1 h, data held | below the overlay bar of 0.39 bp a day; noted, not pursued |
| Aave cross-chain USDC spread | carry (0.55) | 15-30, before bridge cost | 3 h, fetch 2 pools | below the overlay bar; noted |
| HL delisting at the TWAP | settle (0.43) | under 10 (rare events) | 4 h | below the bar; noted |
| Compound III buyCollateral | micro (low) | about 0 (no flow) | — | closed for a manual buyer |
| R557 (a) forward lane | carry (0.55) | about 22 (0.30 bp a day at b 0.82) | 1 day to build | below the overlay bar; ranked low (FINDINGS) |

- **No card clears the overlay bar.** The sweep's yield is negative knowledge on the lending axis the owner asked
  about on 12-14: borrowing prices sit close to funding once leverage is paid for, and the forced flows in lending
  (liquidations) belong to bots.
- **The axis that could change this:** a venue where retail borrowing is mispriced against funding for a rule-made
  reason.
  - Aave prices by utilization, and Bitfinex by an order book. Neither has the kind of floor that made the lab's
    design gap.
  - A CEX margin rate set by a fixed schedule would be such a rule. Reading it needs a key (Binance, Bybit), or a page
    of the venue's posted rates.
  - That is the next lending question, in the AL2 row.

# Breadth sweep 2026-12-16: four Haiku scouts, my triage
Four scouts, each in a family not swept on 12-15, each after `scripts/seen_rounds.py --pages`:
- CME settlement and roll plumbing;
- index-option dealer hedging;
- scheduled macro events and auctions;
- the owner's reach for Nasdaq-100 exposure.

None wrote to the repo. Two process slips: the options scout made one empty `create_session` call, and the plumbing
scout made patchright calls; the classifier denied both, and neither was retried.

## Index-option dealer hedging (verified on the page)
- **Adams, Dim, Eraker, Fontaine, Ornthanalai and Vilkov,** "Do S&P 500 Options Increase Market Volatility? Evidence
  from 0DTEs" (SSRN 5641974). I fetched the PDF (jean-sebastienfontaine.com) and read Table 7 and section 6 myself.
  - Momentum returns in ES by quartile of market makers' net gamma, 01/2018-12/2024, RTH, Newey-West t.
  - Q4 at 60 min: −1.144 bp (\*\*). Q4 at 120 min: −2.158 (\*\*). Q4−Q1 at 60 min: −1.777 (\*\*\*).
  - The text says "negative momentum returns (or positive reversal returns) of around 1-2 bps … for the higher level
    of net gamma".
  - Net gamma comes from Cboe Open-Close volumes by trading capacity at 10-minute frequency. The lab holds none of
    it, and it is not a live retail feed (assumed).
- **Triage:** a reversal of 1-2 bp over 1-2 hours against a MNQ round trip of about 0.5 bp, conditional on a signal
  retail cannot see live. The cheap rung is the lab's own: SqueezeMetrics daily GEX (held) as the quartile proxy, on
  ES hourly bars (held). That is GEX dossier rung f, from the paper's horizon. Register row GX6.

## Scheduled macro events (scout read Lucca-Moench and Lou-Yan-Zhang via pdftotext; I have not)
- **The pre-FOMC drift.** S&P +49 bp in the 24 hours before scheduled announcements, 1994-2011, the same in E-mini
  futures (scout's quotes from NY Fed SR 512). The decay papers (Kurov-Wolfe-Gilbert 2021: "essentially disappeared
  after 2015"; Boguth et al.) were read only as snippets.
  - The lab has R242 (crypto, t 0.38) and nothing on ES.
  - The ES hourly bars are held from 2010 (`docs/provenance/es_1h.json`). The FOMC dates are in `lab/sessions.py:29`
    from 2021 only, so 2016-2020 must be read on federalreserve.gov.
  - Cost about 0 $ and about 3 hours. Calendar family 15%; a published anomaly with reported decay, so π is low.
  - It can reject a drift ≥ 20 bp (about 80 meetings, SE about 9 bp, scout's assumed SD). Register row FM1.
- **The Treasury auction cycle on ZN/ZB.** Fleming-Liu-Nguyen (NY Fed SR 1188) find pre-auction pressure that "has
  not increased". Fermi about 0.1 bp a day on the stake (scout, assumed): below the bar. Noted, not registered.
- **Month-end rebalancing:** R472 NULL, R473 PARTIAL (funding ate it). Not re-proposed.

## CME settlement and roll plumbing (secondary sources only; CME pages returned 503 to the scout)
- **ES quarterly expiry to the SOQ, and the ES/NQ calendar spread over the roll.** Both rest on rules from search
  snippets, and neither is sized. Noted, not registered. Read CME's SOQ and roll pages in the browser if either rises.
- TAS rejected: no forced party.

## The owner's reach (matters only if R559 passes)
- CME's MNQ maintenance margin is 4,152 $, above the 2,000 € stake. I read it on the CME page on 12-16; it is in
  R559's PREREG.
- IBKR's intraday MNQ margin: not read (403 to the scout). Third-party figures of 100-185 $ are assumed.
- Capital.com FR's US Tech 100 CFD page shows "Marge 1.00%" and a spread of "1.8" (scout's quote). That conflicts with
  ESMA's 20:1 for major indices (5%); the current ESMA status was not read.
- If R559 earns a paper lane, I read IBKR's and the CFD broker's pages myself before any yield line. The CFD's price is
  the broker's quote, not the futures price.

## Triage (value × probability ÷ cost; base rates from `scripts/base_rates.py`, 12-16)
| row | P (family) | value if true (assumed) | cost | decision |
|---|---|---|---|---|
| FM1 pre-FOMC drift on ES, 2016-2026 | calendar 15%, lower for a decayed anomaly | 8 holds a year at ≥ 20 bp: ≥ 160 bp a year per notional | about 3 h, data held | register; next after R559 |
| GX6 hourly momentum by daily GEX quartile (Adams rung) | options 0% (0 of 14) | about 1 bp per hour-trade on Q4 days | about 3 h, data held | register; behind FM1 |
| Treasury auction ZN/ZB | events 8% | about 0.1 bp a day | data cheap | no |
| SOQ expiry and roll spread | plumbing, unsized | unknown | rules unread | no, until a rule is read |
