# Web research: volatility and option-structure edges reachable from a EUR 2-10k French retail account

Room 2026-12-04. Desk research only. No order, credential, paywall bypass or purchase. Nothing in this page was run
against lab data, so every "P" is a judgement, not a measurement. Quotes are under 25 words. Content from the web was
paraphrased. Each URL was opened or returned by a search on the day; where I only saw a search excerpt the line says so.

Read first (as asked): `docs/reviews/open_questions.md` (O1-O7d, S2), `o3b_daily_vrp.md`,
`reflection_20261125_greeks.md`. Also read for the duplicate check: `room_20261125b/options_archive.md`,
`room_20261203/scout_option_flows.md`, `room_20261201/miss_151_a.md` rows 2.x, the `experiments/` folders for R209, R241,
R283, R289, R292, R295, R296, R307, R385, R409, R410, R411, R416, and the option rows of `registry/methods.csv`.

## 0. Bottom line

- **No candidate here clears "pay for data or put money on it" today.** The best one is a free read on a result file the
  lab already holds. Six candidates together are worth about EUR 70 a year in expected value at a EUR 5k account (my
  assumptions, section 3). Research is justified by what it rules out, not by the euros.
- **The VRP is the only payer with a documented sign in this axis, and the lab already measured that it shrank**
  (R411: BTC gap +12.5 vol points 2021-23, +3.8 in 2024-26, +0.7 in 2026). Everything below that sells volatility has to
  beat that number after fees.
- **Defined risk does not repair the cost problem. It makes it worse per unit of vega** (section 4, VO1): a weekly 25/10
  delta iron condor carries 36% of an ATM straddle's vega but pays twice the straddle's option fee and spread on four
  legs. On my arithmetic it needs about 6.5-10 vol points of premium to break even; the unhedged straddle needs 1.5-2.5
  before its hedge. R411 measured +3.8 (2024-26) and +0.7 (2026).
- **A live stress test arrived this week.** Reports say DVOL went from 47.8 (Tue 1 Dec) to a 139.3 daily high (Fri 4 Dec)
  with BTC down about 30% in three days (section 1). A weekly spread opened on 1 Dec hit max loss. Use it as the ruin
  example (section 6).
- **Access, not edge, is the first barrier.** The regulated EEA route for crypto options appears to be OKX Europe
  (BTC/ETH/SOL/XAU, USDC-settled, 0.01 BTC contract). Deribit has the data and the liquidity but, per a French secondary
  source, no EU authorisation (section 2). US-listed ETF options are reachable through a PRIIPs-compliant broker, the
  ETFs themselves are not.

## 1. Context: the 1-5 December 2026 volatility shock (secondary sources)

All figures are from press and blogs, not from Deribit's own data. Treat as order of magnitude. Search results ran
to 5 Dec, one day past this room's date, so the table uses the latest items available.

| Date (2026) | Reported | Source |
|---|---|---|
| Tue 1 Dec | DVOL 47.8 at 13:00 UTC, BTC about $59,500 | https://cryptoticker.io/en/bitcoin-price-prediction-dvol-volatility-options-40000/ |
| Thu 3 Dec | BTC -11% to about $52k (Nasdaq: "plunged 11.22% to $52,262.76") | https://www.nasdaq.com/articles/crypto-market-today-dec-3-bitcoin-crashes-toward-50000-encryption-fears-spark-sell |
| Fri 4 Dec | DVOL daily high 139.3; 1-month 25-delta put skew 29.3%, "highest since the FTX collapse"; liquidations $3-8bn | cryptoticker (above); https://cryptobriefing.com/deribit-dvol-highest-since-may-2021/ |
| Sat 5 Dec | BTC low $40,700, DVOL 124.8; Dec-25 ATM IV 129%; $40k Dec-25 put cost about 10% of spot; Dec-25 "max pain" $65,000 against spot about $41.8k | cryptoticker (above) |
| Wed 9 Dec | Fed decision 19:00 UTC; CPI Thu 10 Dec | cryptoticker (above) |

Implications used below:
- DVOL averaged about 42 through early November (cryptobriefing). The lab's own R411 said the premium was down to +0.7
  points in 2026. A short-volatility book was collecting a thin premium into this move.
- The held data stops at 2026-09 (`experiments/dvolvrp_v1/results/days.csv` last row 2026-09-01; `data/deribit_trades`
  through 2026-10). Nothing from this episode is held. A forward log from now costs nothing (VO3).
- Max pain at $65k with spot at $42k is one more data point against pinning (section 5).

## 2. Access map for a French retail account (as of this search)

| Venue | Option product | France / EEA status | Source | Confidence |
|---|---|---|---|---|
| **OKX Europe Markets Ltd (Malta, MFSA)** | BTC/USD, ETH/USD, SOL/USD, XAU/USD options, USDC-quoted and settled, European, contract multiplier 0.01 (0.01 BTC per contract) | Offered to eligible traders in the 30 EEA states after KYC and a one-time appropriateness assessment. The page says option selling applies "if option selling is available to your account". Whether a retail EEA account can sell options, or net a spread in margin, is not stated | https://www.okx.com/en-us/learn/options-trading-on-okx-europe | Primary (OKX). Seller access unverified |
| OKX options fees | Fee = min(rate x notional, 7% of premium). The example uses maker 0.02%, taker 0.03% | The FAQ is the EEA fee page, but the rates are an example, not a stated EEA schedule | https://www.okx.com/en-us/help/trading-fee-rules-faq-eea | Primary, example rates only |
| OKX margin for sold options | Formula prices each short leg on its own (call: max(0.1, 0.15 - OTM%) x factor + mark) | Global help page, 2020 text updated Aug 2026. No spread netting appears. Could make a defined-risk spread tie up naked-option margin | https://www.okx.com/en-us/help/xiii-introduction-to-options-margin-calculation | Primary, not EEA-specific |
| **Deribit (Dubai, owned by Coinbase since Aug 2025)** | BTC/ETH options; USDC linear options, min order 0.01 BTC / 0.1 ETH; DVOL futures; no EU licence of its own | France is not on the restricted list and KYC passes. Docucrypto says AMF requires authorisation for crypto derivatives sold to French retail and Deribit has none, so use is a "grey zone, no recourse". Secondary and a commercial site | https://docucrypto.fr/plateformes/deribit ; min size https://www.stocktitan.net/news/COIN/deribit-introduces-linear-options-for-btc-and-odh692a2p016.html | Secondary. Deribit's own jurisdiction page (https://support.deribit.com/hc/en-us/articles/25944487427741-Restricted-Jurisdictions) returned 403 |
| Deribit fees | 0.03% of underlying per leg, capped at 12.5% of the option price (docucrypto). **Maker fee 0 bps on USDC linear options that do not expire on a Friday, through 31 Jan 2027**, taker unchanged | The lab's R409/R410 fee was an assumption; this is the first source for it. The insights page says effective 5 Nov, the support-page excerpt says 10 Nov | https://insights.deribit.com/exchange-updates/0-bps-maker-fees-on-linear-daily-options/ | Primary (insights page). Support fee page 403 |
| Deribit linear options settlement | From early April 2026, an ITM linear option is first settled into a futures position at the strike, which then cash-settles | Changes what "held to expiry" means for a spread. Not read in full | https://support.deribit.com/hc/en-us/articles/31424932728093-Linear-USDC-Options (search excerpt) | Excerpt only |
| Coinbase EEA | Regulated futures (MiFID Cyprus entity), 26 countries incl. France. No retail EEA options found | Options: UK professionals only found | https://www.coinbase.com/en-gb/blog/futures-contracts-europe ; https://www.coinbase.com/en-gb/blog/coinbase-expands-derivatives-access-to-uk-professional-investors | Primary, absence not proof |
| Bybit EU | No options or perps; MiFID application "made" | micalicense.com, mid-2026 | https://micalicense.com/ | Secondary excerpt |
| Binance | Lab's own venue note: stopped serving France 1 Jul 2026 | `docs/reviews/venue_access_fr_20261110.md` (secondary sources there) | | Secondary |
| **Interactive Brokers (EEA entity)** | Listed securities options, including options on US ETFs such as IBIT, are tradable by MiFID retail because option issuers publish KIDs. The US ETFs themselves are not (no KID). Assignment delivery of a no-KID ETF is not blocked, closing-only afterwards | https://www.interactivebrokers.com/support/faq/content/trade-option-having-underlying-restricted-40360001 | Primary. I did not check IBIT/XSP availability for a French account or option commissions |
| Eurex via a broker | EURO STOXX 50 options (OESX), micro contracts "5 to 25 times smaller" with multiplier 1; VSTOXX futures (EUR 100 per point); Variance Futures EVAR (EUR 1 per variance point, quoted in notional vega) | Retail access, KIDs and margin at a French broker not checked | https://www.eurex.com/ex-en/markets/idx/micro-product-suite ; https://www.eurex.com/ex-de/maerkte/vol/varianz-futures/evar/EURO-STOXX-50-Varianz-Futures-947962 | Primary for specs only |
| EU-listed UCITS products | Covered call: Global X Nasdaq 100 Covered Call (synthetic, swap on the Cboe Nasdaq-100 BuyWrite V2 index, about $800m, secondary), Euro Stoxx 50 and JPMorgan/iShares versions at 0.35-0.45% TER (secondary). Put-write: UBS Defensive Put Write (US and Euro). Buffer: iShares US Large Cap Moderate/Max Buffer (Mar, Dec), First Trust Vest US Equity Buffer (10% buffer, monthly series). Tail hedge: Global X S&P 500 Quarterly Tail Hedge (9% buffer after -3%, capped upside) | All have UCITS KIDs by construction | https://globalxetfs.eu/funds/qyld ; https://www.justetf.com/en/etf-profile.html?isin=IE00BM8R0J59 ; https://funds-europe.com/first-trust-launches-volatility-buffer-etf-in-europe/ ; https://www.blackrock.com/uk/professionals/en/products/349280/ishares-us-large-cap-max-buffer-mar-ucits-etf ; https://www.justetf.com/en/etf-profile.html?isin=IE000EPX8KB7 | Product existence primary or issuer pages; AUM and TER secondary |

French tax is not settled by anything I found. BOFiP BOI-BNC-SECT-50 (habitual traders in "instruments financiers à
terme": BNC, progressive scale) and BOI-RPPM-PVBMI-70 (occasional) cover financial contracts. The AMF analysis of crypto
derivatives (2021) is the link to crypto options. I did not establish which regime applies to a Deribit or OKX option for
a private person. Ask an accountant before any real stake.

## 3. Ranking

Score = P(real) x euros a year if real at a EUR 5k account / hours to the cheapest decision, times a tail haircut
(1.0 if the worst case is bounded by the premium or by an unlevered equity position, 0.5 if the strategy sells jumps).
Euros are my assumptions, stated in each card. "P(real)" means a net-of-cost positive edge of the stated size exists in
2027 at this account size. The lab's own base rate for the options family is 0 of 14 decided (`scout_option_flows.md`).

| Rank | Id | Candidate | P(real) | EUR/yr if real | Hours | Haircut | Score EUR/h | Needs money or data? |
|---|---|---|---|---|---|---|---|---|
| 1 | VO3 | Conditional VRP: DVOL level, jump and term slope, and a forward log from today | 0.25 (that the state rule helps sizing) | 100 | 2 | 1.0 | 12.5 | No. `days.csv` is in the repo |
| 2 | VO5 | Vol-control de-risk and re-risk flows (Nomura $250bn estimate) | 0.06 | 280 | 4 | 0.7 | 2.9 | No (ES hourly, VIX held per the register) |
| 3 | VO2 | Event-spanning daily options (FOMC, CPI, NFP) on BTC | 0.10 | 135 | 3 | 0.5 | 2.3 | No for FOMC. CPI/NFP dates are public |
| 4 | VO4 | UCITS buy-write and put-write ETFs against matched beta | 0.04 | 50 | 2 | 1.0 | 1.0 | Issuer NAV history, free |
| 5 | VO6 | Box-spread implied rate versus cash | 0.06 | 120 | 8 | 1.0 | 0.9 | Recorder chains, readability unproven |
| 6 | VO1 | Unhedged defined-risk condor or put spread, weekly or daily | 0.05 | 90 | 10 | 0.5 | 0.2 | Held trade flow, no quotes for wings |

Reading the table: VO3 ranks first because it is a filter on someone else's trade and costs two hours. It is not itself
a source of return. Expected value over all six at EUR 5k is about EUR 70 a year (25 + 17 + 13.5 + 2 + 7 + 4.5). EUR 70 on EUR 5k is 1.4% a year, so cash or T-bills at a short rate above that earn more
with no risk, and none of this is a reason to hold risk. The EUR 2k account makes
the same P look worse, because 0.01 BTC contracts, fees and the 7-12.5% premium caps do not scale down.

## 4. Candidates

### VO1. Unhedged defined-risk credit structures on BTC/ETH (put credit spread, iron condor), weekly or daily

- **Rule and source.** Short a 25-delta and long a 10-delta option on each side (or only the put side), same expiry,
  hold to expiry, no delta hedge. Deribit and OKX listings above. Evidence for the structure class: Vilkov et al. on SPXW
  0DTE (2016-2026): unconditional structures are "weak from an implementation perspective", tail losses large, but
  conditional put ratio spreads reach net Sharpe 0.93 out of sample
  (https://github.com/vilkovgr/0dte-strategies/blob/main/docs/paper/paper-annotated.md). Beckmeyer, Branger and Gayda
  (retail SPX 0DTE): single-leg trades lose, multi-leg trades "significantly more profitable"
  (https://wp.lancs.ac.uk/fofi2024/files/2024/04/FoFI-2024-146-Leander-Gayda.pdf, search excerpt).
- **Payer or premium.** Protective-put buyers and event hedgers pay a premium for crash insurance. Ahmed (SSRN 7046559)
  finds the VRP is a downside premium: put-side variance overpriced, call-side underpriced
  (https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7046559, abstract). Grith et al. find BTC's VRP is higher than the
  S&P 500's and is lower in high-volatility regimes (https://arxiv.org/abs/2410.15195). A third-party BTC note reports DVOL
  above realized on 72.99% of days, an always-short proxy with Sharpe 2.48 and skew -5.49
  (https://canlicapital.com/publication/crypto-vrp/v0.1.0/paper.pdf, search excerpt).
- **Why it persists, and why it may not.** Put demand is structural. But the equity analogue is gone: over 15 years
  "option alphas have become indistinguishable from zero" (Chicago Fed WP 2025-17,
  https://fraser.stlouisfed.org/files/docs/historical/frbchi/workingpapers/frbchi_workingpaper_2025-17.pdf, abstract).
  The lab sees the same shrinkage in crypto (R411).
- **The arithmetic that decides it (mine, Black-Scholes, flat vol 50%, 7 days, spot $52.9k, Deribit fee 0.03% per leg
  capped at 12.5%):**

  | | ATM straddle (R409) | 25/10 iron condor | 25/10 put credit spread |
  |---|---|---|---|
  | Credit, bp of spot | 552 | 141 | about 74 |
  | Net short vega, bp of spot per vol point | 11.0 | 3.9 | 2.0 |
  | Sum of leg vegas (what a half-spread is paid on), bp per point | 11.0 | 13.7 | 6.8 |
  | Option fee, bp of spot | 6 | 12 | 6 |
  | Break-even premium, vol points, at a half-spread of 1.0 / 1.5 / 2.0 points per leg | 1.5 / 2.0 / 2.5 | 6.5 / 8.2 / 10.0 | 6.5 / 8.2 / 10.0 |
  | Max loss, % of spot (width less credit) | unbounded | about 3.2% | about 3.2% |

  Break-even = (fee + half-spread x sum of leg vegas) / net vega. It assumes the premium is the same at every strike.
  A put-wing skew premium (Ahmed) would help the put spread and not the condor's call side. The straddle column is
  before the delta hedge, which was 69% of R409's cost. R409 measured an ATM half-spread of 0.9 points; I have no wing
  measurement. R411 gives +3.8 (2024-26) and +0.7 (2026) for DVOL minus realized, an ATM-type number. R409's hedged
  straddle was +44 bp a week gross (t 4.66). Removing the hedge removes that cost and most of the vega with it.
- **Barrier.** Access (section 2), margin mode, and the wing half-spread, which `vrpsell_v1` measured on six ATM quotes
  only. R410 found a resting maker sale was adversely selected ("maker sale does harm"). The Deribit 0 bp maker window
  on non-Friday linear options (to 31 Jan 2027) removes the fee on that side only and does not change adverse selection.
- **Capacity and worst case.** Contract 0.01 BTC is $420 at $42k and $595 at $59.5k. At a 3% weekly max-loss budget:
  EUR 2k allows about 3 condors (EUR 60 at risk), EUR 10k about 15 (EUR 300, about 0.15 BTC, near EUR 5.8k notional).
  If the premium is +8 vol points (R411's full-sample mean) and the half-spread is 1.0 point, the net is about +6 bp a
  week on notional, roughly EUR 35 a year on EUR 2k and EUR 180 on EUR 10k. At +5 points it is -6 bp; at +3 it is
  -14 bp. **Worst case by construction: the 3% budget each week, repeated.** Section 6 has the 1-5 Dec replay.
- **Data held vs needed.**
  - Held (per register): Deribit trade flow with IV, 2022-01 to 2026-10, BTC and ETH (`data/deribit_trades`, absent in
    this checkout, manifest REFETCH). This gives trade IV by strike, not quotes.
  - Needed: wing bid/ask. `data/option_expiry` is 9 days of BTC minute chains; `data/recorders/deribit_chain` is hourly
    from 2026-10-21 (unreadable here, pyarrow missing per `scout_settlement.md`).
  - Duplicates: none. R409/R410 are hedged straddles. `miss_151_a.md` rows 2.7-2.8 record put and call credit spreads
    as "not found". M249 (defined-risk short volatility) is BLOCKED on chains.
- **Cheapest falsification.** Step 0, 1 hour: measure the 10- and 25-delta half-spreads in vol points on the 9-day
  minute chain. If the 25/10 break-even in the table (6.5 points at 1.0) is above R411's 2024-26 gap (+3.8), stop
  there; no replay is needed. Step 1, only if it is not: replay the unhedged condor and put spread on every Friday and
  every non-Friday daily expiry in held trade flow, wings at trade IV plus the measured half-spread, fee 3 bp per leg
  capped at 12.5%. PREREG first (AGENTS rule 1).
- **Kill.** Step 0 break-even above 3.8 points. Or in step 1: net 1x mean at or below zero in 2024-26, t below 2, net at
  2x below zero, or worst week worse than -3.5% of spot.
- **Ruin.** Bounded to width times contracts if margin nets the spread. Unknown for OKX EEA. See section 6.
- **P(real) 0.05.**

### VO2. Event-spanning daily options: FOMC, CPI, NFP on BTC

- **Rule and source.** For each scheduled US macro release, compare the 1-day option premium that spans it with the
  realized move, and with the same weekday without an event. Fed IFDP 1376: the cost of insurance against price,
  variance and downside risk is higher for options that span CPI, FOMC, NFP and GDP releases
  (https://www.federalreserve.gov/econres/ifdp/files/ifdp1376.pdf, search excerpt, PDF not opened). The option-pricing
  literature treats these as deterministic-time jumps, strongest for CPI and FOMC, weaker for NFP
  (https://arxiv.org/html/2606.12872v1). Equity premium is also concentrated on FOMC/NFP/CPI days
  (https://www.hhs.se/contentassets/cf7ff598bd1a454cb69f7ad0d6c545e0/nov_14_equitypremiumevents.pdf, excerpt).
- **Payer.** Hedgers who buy protection into a known date. Both sides of the trade are defined: the buyer's loss is the
  premium. This is the one candidate where the ruin-free side (long straddle) is also testable.
- **Why it persists.** The date is fixed, the hedge demand is calendar-driven. Why it might not: BTC makers can price the
  event; the lab found makers priced the weekend correctly by 2026.
- **Barrier.** The same venue access as VO1. The 08:00 to 08:00 UTC window of `measure_daily_vrp.py` contains the
  12:30 UTC CPI/NFP and the 19:00 UTC FOMC release.
- **Capacity and worst case.** Long straddle: loss is the premium, about 190-250 bp of spot per day at 45-60% IV. At a
  EUR 5k account with EUR 3k notional, about EUR 60-75 per event, EUR 1,700-2,250 if all 30 events a year are bought.
  That cost per year is the expected drain if the premium is fair, so size small. Short side: defined spreads only.
- **Data held vs needed.** The O3b day table is built by a script (`scripts/measure_daily_vrp.py`) from
  `data/deribit_trades/BTC/flow` and Binance klines. No per-day file is stored, only the weekday summary in
  `o3b_daily_vrp.md`. The FOMC list is in `lab/sessions.py` (2021 onward). CPI and NFP dates are not held; BLS
  calendars are public.
- **Duplicates.** O3b (weekday only, no event split). R242/M191 (pre-FOMC drift in perps, NULL). M310 (vanna after
  FOMC, perps, QUEUED). M290 (release reactions in perps). None prices the option premium across the event.
- **Cheapest falsification.** Re-run the O3b statistic for event days against the same weekday, 2022-01..2026-10, n about
  35 FOMC + 60 CPI + 60 NFP. From O3b's SD (about 180 bp, derived from t 1.83 at n 248) the standard error at n 150 is
  about 15 bp, so a 30 bp excess has roughly even odds of being detected. Report FOMC and CPI apart from NFP.
- **Kill.** Seller side: mean (move - premium) above -16 bp (the 16 bp straddle cost in O3b) or t above -2. Buyer side:
  mean above +16 bp with t at least 2 would open a ruin-free long-straddle lead and is the only outcome that justifies
  a second read.
- **P(real) 0.10.** Buyer-side surprise: 0.04.

### VO3. Conditional VRP: sell only in a state where the premium has been paid, plus a forward log from today

- **Rule and source.** State variables known at the open: DVOL level, 3-day DVOL jump, DVOL against a 7-day IV (term
  slope). Outcome: the next 30 days' DVOL minus realized and the variance-swap proxy, both already in
  `experiments/dvolvrp_v1/results/days.csv` (columns coin, day, dvol, rv, gap, varswap; 3,824 rows, BTC and ETH,
  2021-03-25 to 2026-09-01). Grith et al. (arXiv 2410.15195) say BTC's VRP is lower in high-volatility states, which
  predicts that selling after a spike pays less. The Chicago Fed paper and the lab's R411 say the unconditional premium is
  small. The question is whether a state exists where it is not.
- **Payer.** The same as VO1, with a timing rule instead of a new instrument.
- **Capacity and worst case.** Not a trade. It is a gate for VO1/VO2 and for any covered-call or put-selling the owner
  already does. Value if real: avoids one max-loss week a year, about EUR 100 at a EUR 5k account.
- **Data held vs needed.** Held in the repo. Missing: a 7-day IV series (R409 trade flow has it) and anything after
  2026-09.
- **Duplicates.** R209 used DVOL minus realized to time perps (NULL). R411 measured the unconditional gap. R385 is a beta
  sort. Nothing conditions the premium on the DVOL state.
- **Power, stated first.** DVOL above 90 happened in a handful of episodes in the sample (my recollection: May 2021,
  June 2022, maybe Aug 2024). Non-overlapping 30-day windows with a 40% jump are perhaps 3-6. That cannot decide. The
  honest outcome is UNDERPOWERED unless the state is loosened to a 25% jump, which gives more events and weaker meaning.
  Do not read the 2021-26 number as proof either way.
- **Cheapest falsification.** PREREG the state and the outcome before opening `days.csv` (it is a held result, but the
  rule says register before any statistic). Two hours. In parallel, start a forward log now: DVOL, 7-day and 30-day ATM
  IV, 25-delta skew, and 30-day realized, for the next 30 days of this episode (zero cost, n = 1).
- **Kill.** Fewer than 5 independent episodes: report UNDERPOWERED and stop. With enough events: mean varswap after the
  state at or below the unconditional mean, or CI containing zero, kills "sell after the spike".
- **P(real) 0.25** that the read yields a usable state rule. 0.10 that it says "sell after spikes".

### VO4. EU-listed buy-write, put-write, buffer and tail-hedge ETFs against matched beta

- **Mechanism and source.** The Global X Nasdaq 100 Covered Call UCITS ETF holds equities and sells calls on the Cboe
  Nasdaq-100 BuyWrite V2 index synthetically via a swap (https://globalxetfs.eu/funds/qyld). The buffer and tail-hedge
  UCITS funds replicate an option collar on the S&P 500 (First Trust Vest, iShares, Global X links in section 2).
  Cboe's own buy-write roll rule (Thursday before the third Friday, 14:00 ET) is in the 2025 consultation quoted in
  `scout_option_flows.md` Card 2.
- **Payer.** Index-option buyers. Evidence says the premium is gone in equities (Chicago Fed above). So the prior is
  that these products give equity beta with a lower upside and a TER of 0.35-0.45%, not alpha.
- **Capacity and worst case.** Any size. Unlevered: you hold the equity downside minus the premium. A -35% index fall is
  about -EUR 1.7k on EUR 5k, less the premium collected. The tail-hedge ETF caps the loss after a first 3% and costs
  upside. No margin call.
- **Data held vs needed.** Not held. Issuer NAV histories are free. Index history for Cboe BXN/BXM is on Cboe's site
  (not fetched). `data/cboe` holds VIX-family series only.
- **Duplicates.** None for the products. `miss_151_a.md` marks covered call and BXM overwriting as "not found".
- **Cheapest falsification.** Regress each fund's daily NAV return on its underlying index and cash; alpha net of TER over
  the live history (at least 3 years). 2 hours.
- **Kill.** Alpha at or below zero, or t below 2, or fewer than 36 months of NAV.
- **P(real) 0.04.** Value: portfolio shape, which is not an edge claim.

### VO5. Vol-control de-risk and re-risk flows (the volatility-targeted rebalance)

- **Rule and source.** Volatility-target funds cut exposure when measured volatility rises and add it back when it
  falls. Nomura, as quoted in press on 2 Dec 2026, estimates funds managing about $250bn could generate $15.5bn of US
  stock demand in the week of 2 Dec and $47.4bn over the following month if volatility eases
  (https://econotimes.com/Nomura-Sees-47-4-Billion-in-U-S-Stock-Buying-If-Volatility-Eases-1782466, excerpt). The same
  family sold $108bn in March (https://www.investing.com/news/stock-market-news/volatilitylinked-funds-put-march-us-stock-selling-spree-in-the-rearview-mirror-4602422).
  Citadel Securities' 10% target model went from 96% to 35% equity between mid-October and December
  (https://hedgeweek.com/news/citadel-securities-sees-us-equity-rebound-as-hedge-funds-rebuild-exposure, excerpt). The
  leveraged-ETF leg is mechanical: a fund must trade beta(beta - 1) x assets x the day's return at the close
  (Trivedi, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6715359), predictable from public prospectus data.
- **Payer.** Rule-bound sellers after a spike and buyers after it eases. The vendor figures are sell-side estimates,
  not observed flows.
- **Fermi, the lab's own test (not completed).** $15.5bn over a week is about $3bn a day. I recall US cash-equity
  turnover at several hundred billion dollars a day but did not fetch it, so the ratio is roughly 0.3-1%, around the
  0.5% line in `reflection_20261125_greeks.md` section 2. The monthly $47bn is spread over many days and instruments.
  Fermi does not clearly kill this one; duplication with R283 is the likelier kill.
- **Barrier.** Anyone can buy a UCITS S&P 500 ETF. The trade is a timing bet on equity beta, not a capture of the flow.
- **Capacity and worst case.** Any size. Unlevered long equity: -35% to -55% drawdowns have happened, so EUR 1.7-2.7k
  on EUR 5k. With a stop at -10%, EUR 500, whipsaw risk.
- **Data held vs needed.** ES hourly 2010-2026, VIX/VIX3M/VVIX daily (`data/databento/es_1h`, `data/cboe`, per the
  register). Held. Needed: a vol-control weight series (rebuilt from realized vol, not the vendor's).
- **Duplicates.** High. R283 (`vixpanic_v1`) tested VIX above VIX3M plus VVIX top 5% as a long signal: 27 trials, NULL,
  with a lean on SPY/QQQ. R528 (ES intraday momentum, simple form) NULL. M499/M500 queued. The new element is only the
  weight-change trigger.
- **Cheapest falsification.** Build w = min(1.5, 10% / 20-day realized vol) from held ES bars, trigger on a 5-day fall in
  w of at least 50 points (the Citadel case), outcome = next 20-day return. Check `seen_rounds.py` on R283 first and
  decide whether this is a variation.
- **Kill.** Fewer than 8 events since 2011, or mean 20-day excess return below +1%, or hit rate below 60%, or no
  difference from R283's cells.
- **P(real) 0.06.**

### VO6. Box-spread implied rate against cash

- **Rule and source.** A long box (buy a call spread and a put spread on the same strikes) pays strike width at expiry.
  Its price implies a lending rate with no market risk. Winkel, Härdle, Zhou and Chen report that at-the-money short
  maturities in crypto options show "substantial risk premia" against the implied risk-free rate
  (https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5231776, abstract; the page returned 403 to my fetch). Eurex
  publishes a study of EURO STOXX 50 option box spreads (https://www.eurex.com/resource/blob/5356176/baa0b019de0e44cd4561347857a4014b/data/study_eurostoxx50_optionsboxspreads.pdf,
  excerpt only).
- **Payer.** Leverage demanders who finance through synthetic futures. The same payer as the lab's carry family (R335,
  L1), so the prior is shared with that family's costs.
- **Capacity and worst case.** Capital locked for the term. Worst case is the venue: loss of the posted amount (EUR 2-3k)
  if the exchange fails, plus any stablecoin depeg on USDC. No market risk. Four legs at 3 bp of underlying each is
  12 bp of the underlying, but the box width is only part of the underlying, so the fee as a share of the width can be
  large. The width must be wide.
- **Data held vs needed.** Needed: executable bid and ask for four legs at the same instant. `data/option_expiry`
  (BTC, minute, 9 days) and `data/recorders/deribit_chain` (hourly, 16 days) are the only sources and are not readable
  in this checkout.
- **Duplicates.** M248 (put-call parity, BLOCKED on chains). L1 compared perp funding with quarterlies and options-implied
  rates and found about zero. No box-specific round.
- **Cheapest falsification.** From the 9-day minute chain, compute the executable box rate for the nearest four
  expiries and compare with the USDC lending rate and the T-bill. 8 hours, most of it plumbing.
- **Kill.** Executable rate minus the T-bill below 150 bp annualised after fees on four legs, or no quote pair that
  holds for 5 minutes at size 0.1 BTC.
- **P(real) 0.06.**

## 5. Considered and closed (not given a slot)

| Topic | What I found | Why closed |
|---|---|---|
| **Crypto expiry pinning** (M175, M289) | Max pain on Dec-25 is $65,000 against spot about $41.8k (cryptoticker). Commentary calls max pain "not a force" (https://www.ainvest.com/news/max-pain-pins-bitcoin-gamma-2605/, excerpt). | The lab's own rule stops it: dealer net gamma was 0.13% of perp volume (R292) and expiring delta 0.13-0.47% of ADV (R296). No crypto pinning paper found. Equity pinning (Ni, Pearson, Poteshman) lives in single stocks (O2). No new access or payer here |
| **Dispersion** | Short index straddle, long constituents. Needs many legs. Profits attributed to index option mispricing that vanished (Quantpedia summary https://quantpedia.com/new-related-paper-to-237-dispersion-trading/, excerpt); March 2026 "broke" a popular dispersion trade (https://resonanzcapital.com/insights/after-the-correlation-shock-how-march-2026-broke-and-reshaped-a-popular-vol-trade, excerpt) | A EUR 2-10k account cannot carry 50 legs at four fees each. Crypto has no index option. BTC/ETH/SOL is three names, one factor. M236 stays BLOCKED |
| **Eurex EVAR variance futures** | Real contract, quoted in notional vega, EUR 1 per variance point | Retail access, minimum notional and liquidity not found. Equity VRP is gone (Chicago Fed). A short variance position has unbounded loss |
| **DVOL futures** (Deribit) | Cash-settled in USDC on the 60-minute TWAP of DVOL (https://support.deribit.com/hc/en-us/articles/31424954825373-DVOL-Futures, excerpt; page 403) | DVOL moved from 47.8 to 139.3 in four days. A short future has no cap. Grey-zone venue. Contract size and liquidity not read. A long future costs the roll but is capped |
| **Tail hedge** | Model carry of a rolled 1-month 10%-OTM put, flat vol: 17%/yr at 45% IV, 32%/yr at 60% (my Black-Scholes, no skew). After the crash a Dec-25 $40k put cost about 10% of spot (cryptoticker) | A hedge, not an edge. At EUR 2-10k, rolled puts cost more than any plausible expected payoff in a calm year. If wanted, buy a defined cheap put or hold cash. Never buy after the spike |
| **SPX/SPY 0DTE retail** | Retail loses on single-leg 0DTE; net implementable edge small and tail-heavy (Vilkov, Beckmeyer et al.) | Duplicates VO1's structure on a market the lab does not hold data for (M237, M446 BLOCKED) |
| **BTC covered-call ETPs (BAGY, BITY)** | Weekly 5% OTM call writing, from the scout's prospectus read | US ETPs have no KID. Flow size unknown. `scout_option_flows.md` Card 1 stands |
| **Weekend and Saturday gap** | Closed in 2026 (O3b, O7b) | Already answered. O7d is the open forward check |
| **Buffer ETF reset flows** | UCITS buffer funds (iShares, First Trust Vest) reset on a calendar | No flow size, no data, thin EU liquidity. Fails the 0.5% rule on SPY depth |

## 6. Ruin and tail risk, explicitly

**The 1-5 December replay (my arithmetic on press figures: spot $59,500, DVOL 47.8, low $40,700):**
- A weekly **naked short 25-delta put** opened on 1 Dec (strike about $57,000, premium about $610) would show about
  -$15,700 a coin at the low: **-26% of spot**. Fully cash-secured, that is -26% of the posted cash. Margined at
  3x, it is about -79%.
- A **25/10 put credit spread** (strikes about $57,000 and $54,800, credit about $420) shows about -$1,840, **-3.1% of
  spot, its maximum**. Defined risk held. At a 3% weekly risk budget it costs the budget in a single day.
- Two consecutive weeks of this regime cost two budgets, 6%. The sizing rule survives. The strategy's expected gain
  does not: a max-loss week costs about 320 bp of spot, while the expected net edge in VO1 is at best about +6 bp a
  week. One such week equals roughly a year of that edge.
- **A short DVOL future or variance swap** gains or loses per vol point. 47.8 to 139.3 is 91 points. There is no
  defined-risk version.

**What can still turn defined risk into ruin:**
1. **Margin mode.** OKX's published formula for sold options prices each leg on its own. If the EEA account cannot net a
   spread, the short leg alone sets margin and a liquidation can close the long wing first, leaving a naked short.
   Unverified for the EEA account (owner's act to check in the app).
2. **Exchange and venue.** Deribit has no EU authorisation per a French secondary source, and the lab's access
   note has no Deribit row. Loss of funds on the venue is up to 100% of posted capital with no recourse.
3. **Settlement mechanics.** Deribit linear options settle into a futures position first since April 2026. I did not
   read how that interacts with a spread at expiry.
4. **Liquidity at the wings.** In the move above the 10-delta wings are the first quotes to disappear; closing a spread
   before expiry may be impossible at any sane price.
5. **Sizing drift.** After a spike, a re-strike at the same deltas is wider: the 25/10 put-spread width goes from 3.6%
   of spot at 45% IV to 6.1% at 80% (my arithmetic, 7 days). A fixed contract count then carries about 1.7x the max
   loss. Size by width, not by contract count.
6. **Behaviour.** A calm year (DVOL near 42 until November) is when the sizing rule is hardest to keep.

**Rule of thumb for any VO1-style trial at this account size:** no leverage beyond collateral in USDC, no short
leg without its wing in the same order, max loss at most 3% of the account per week and 9% in total before a stop, and
no new position after DVOL jumps by more than 40% in three days until VO3 says otherwise. All of that is a design
note for a paper test, not a trading instruction. Real money needs the owner (AGENTS rules 5-6).

## 7. What I could not verify

- Deribit's fee page, jurisdiction page, DVOL futures page, linear-options page and the Coinbase-Deribit help page
  returned 403. Fees and settlement are from Deribit's insights page, search excerpts and a French commercial site.
- Whether an EEA retail account on OKX can sell options, net a spread in margin, or what the EEA option fee schedule is.
- Whether a French retail account can open IBKR option positions on IBIT or XSP, and the commission schedule.
- Retail access, KID and margin at a French broker for Eurex micro options, VSTOXX futures and EVAR.
- Chicago Fed WP 2025-17 and Fed IFDP 1376 were read as abstracts and excerpts. Vilkov et al. was read in the author's
  annotated draft (67k characters, searched for the abstract, tables 4-6 and the conclusion).
- Prices, DVOL and liquidation figures for 1-5 December are from news and blogs, partly AI-assisted (cryptoticker says so).
  BTC drop sizes differ across sources (11% on 3 Dec; 13-22% intraday on 4 Dec; 20.3% in 24h to 5 Dec).
- AUM and TER of the UCITS funds are from secondary sites.
- Nothing was run on lab data. The lab's `data/` folder in this checkout holds only two small directories, so every "held"
  line follows the register and the results files in `experiments/`.
- I did not add rows to `registry/web_searches.csv` (the one-file rule). The searches are listed below for backfill.

## 8. Searches and sources, for the registry backfill

Searches (2026-12-04/05): Deribit France access and MiCA; OKX Europe options; Bybit EU options; DVOL futures; PRIIPs and
US-ETF options at IBKR; UCITS covered-call; UCITS buffer; UCITS put-write and tail hedge; Eurex micro, VSTOXX and EVAR;
crypto VRP papers; 0DTE retail and Vilkov; crypto pinning; vol-control flows; leveraged-ETF rebalancing; event-day
options; box spreads; dispersion; French tax of financial contracts; DVOL during the December move.

URLs opened in full: okx.com options-trading-on-okx-europe; okx.com trading-fee-rules-faq-eea; okx.com options margin
help; okx.com simple options (en-eu, tokenised stocks; not offered in the EEA); okx.com BTC/ETH simple options
announcement (4 Dec, global); Deribit insights 0 bps maker fees; Deribit insights new fee schedule; docucrypto.fr
Deribit; interactivebrokers.com PRIIPs options FAQ; arxiv.org/abs/2410.15195; github vilkovgr 0dte paper;
cryptoticker.io DVOL article; cryptobriefing.com DVOL article.
