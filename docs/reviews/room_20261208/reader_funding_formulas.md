# Reader report: funding formulas and ADL, Kraken / Deribit / Hyperliquid

Room 2026-12-08. Reader: Haiku 5.5. Fetch date for every outside page: 2026-12-08 (WebFetch, and WebSearch snippets where marked). Primary sources only; a blog or search snippet is marked as such.

## 0. What the lab already has (read, not repeated)

- `docs/reviews/room_20261207/reader_stockperp_funding.md` (2026-12-07): read the Kraken linear spec (support.kraken.com/gb/articles/4844359082772) and found "NO interest term" by absence; recorded the FAQ conflict (hourly vs "every 8 hours"); fetched Hyperliquid's funding page (0.01%/8h interest, ±0.05% clamp, 0.5%/h cap, hourly payment). It also recorded that the PF_ xStocks rows are in the linear table but that the formula's application to them is unconfirmed.
- `docs/reviews/room_20261130/scout_funding_caps.md` section 1: Hyperliquid row (clamp, 0.5%/h cap, hourly payment, 5-second sampling); Deribit row NOT verified (Deribit primary returned HTTP 403, snippets only: dead zone "+/-0.025%" or "+/-0.05%", conflicting). Kraken Futures row: "Futures spec page fetched: NF on all funding items".
- `docs/methods/carry.md` lines 1-40: Binance formula (HMRW eq. 7), and the lab's statement that Kraken has no interest term, citing `docs/reviews/approach_20261124.md` section 4. The lab's carry dossier does not yet hold Kraken's own formula page.
- seen_rounds.py: "Kraken funding" hits the room pages above and `audit_gemini_trading.md`; "dead zone" hits `scout_funding_caps.md`, `open_questions.md`, `mechanism_map.md`, `scout_rates.md`; "Hyperliquid funding" hits `scout_rates.md`, `scout_defi_rates.md`, `audit_gemini_trading.md`, `BENCHMARK.md`. No prior page holds Hyperliquid's ADL rule or Deribit's primary formula.

What this report adds: (a) Kraken's linear spec read in full for the funding, premium and cap paragraphs, plus its EEA twin with the same text; (b) the Kraken historical-funding-rates endpoint's field definitions, which give the unit of `fundingRate` (absolute, per contract, per hour) and `relativeFundingRate`; (c) Hyperliquid's ADL page, which the lab never had; (d) the Deribit dead-zone figure, which is still a snippet (primary 403), with the conflict reduced.

## 1. Kraken (multi-collateral linear perpetuals, PF_ symbols)

### 1a. Formula (quoted pieces, assembled)

Source: linear spec, https://support.kraken.com/gb/articles/4844359082772-linear-multi-collateral-derivatives-contract-specifications (fetched 2026-12-08). Same text on the EEA spec, https://support.kraken.com/br/articles/perpetual-contract-specifications-for-clients-in-the-eea (fetched 2026-12-08).

Assembled (quoted fragments, joined by the reader):
- Funding Rate = time-weighted average premium, standardised to a per-hour basis, then weighted by the multiplier.
- Average Premium = "the average of the mid 30 values recorded from the above 60 observations".
- Multiplier n: "A value of 1/n means that, ceteris paribus, it will take n hours to realize the Average Premium." Example in the spec: "if the Average Premium is 0.36% for the 1-hour period, then Funding Rate is equal to 0.045%". So n = 8 (0.36/8 = 0.045), consistent with the page's own example. The 8 is inferred from the example; the spec's own line that the funding rate is "weighted by the Funding Rate Multiplier" is quoted.

Written out (reader's notation, quoted terms in quotes):

    FR_hour = (1/n) × avg_premium_hour,  n = 8 (per the example), clamped to [-0.50%, +0.50%] per hour

- Interest term: NOT PRESENT. The only interest-related line in both spec pages is the fee note: "Conversion fees and interest may be applied in some instances", which is not a funding term. The absence is confirmed on two pages, but there is no sentence that says "no interest component", so "not present" is an absence finding, not a quote.
- Baseline rate: NOT FOUND.
- "Clamp" as a word: NOT FOUND. The clamp-like rule is quoted as: "Permissible range per 1 hours: [-0.5%, +0.5%]"; "The maximum funding rate per hour in any given period is 0.50%. The minimum is -0.50%."; example: "this 0.91216213% hourly rate is floored to 0.50% per hour, so that the maximum 8 hour realization will not exceed 4%."
- Dampener / dead zone: NOT PRESENT. Quoted: "there is no 'dampening' of rates done in this model"; "if a 1 hour computed rate is near 0, then it will pay out non-0 value even if it is de minimis."
- Premium cap: "The premium for perpetual contracts is capped at 1%." Fixed-maturity contracts: "1% for contracts with 1 day to expiry and 20% for contracts with 210 days to expiry and is linearly interpolated in between." (Source: the linear spec, same URL.)
- Mark fallback: "the above caps may not apply and the Mark Price will be equal to the Impact Mid Price" (linear spec). The index part of the mark sentence was garbled in the prior fetch; this fetch did not reproduce the full mark formula, so the prior reader's "Index + 30 s EMA of mid" is not re-confirmed here.

### 1b. Units of the historical funding endpoint

Source: https://docs.kraken.com/api/docs/futures-api/trading/historical-funding-rates (fetched 2026-12-08). Path quoted by the page: "/historical-funding-rates" (GET), base "https://futures.kraken.com/derivatives/api/v3". A search snippet gave a second path form, `/derivatives/api/v3/historicalfundingrates`, from the data guide; this was not fetched and the two forms disagree, so check the path before use.

Quoted:
- "Returns list of historical funding rates for given market."
- Each `rates` item: `timestamp` = "Start of the period to which the funding rate applies."
- `fundingRate` = "The absolute funding rate for the listed time period".
- `relativeFundingRate` = "The relative funding rate for the listed time period".
- Sorted ascending: "The list is sorted ascending by timestamp."

Unit, from the spec's glossary (same linear spec page, fetched 2026-12-08):
- "absolute rate: The amount of funding an account will receive by maintaining a 1 contract unit short position for 1 hour."
- "relative rate: The absolute funding rate relative to the spot price at the time of funding rate calculation."

So: `fundingRate` is cash per contract unit per 1 hour (absolute, not a percentage of notional); `relativeFundingRate` is that divided by spot at the calculation time. The endpoint page itself does not state the period; the glossary's 1-hour definition is the nearest primary statement. INFERENCE: the endpoint returns one row per hourly period on the linear spec, since the spec's rate period is 1 hour. Not checked against a live response (no data pulled).

### 1c. Interval: the hourly vs every-8-hours conflict, settled

- Linear spec (contract level, 2 pages: gb and br/EEA): quoted "Every 1 hour at the end of the hour"; "settles every 1 hour at end of the Funding Period, or when user changes net open position (whichever occurs first)". Payout: "Positions will immediately and continuously receive or send funding while open in the perpetual contracts."
- Kraken Perps FAQ, https://support.kraken.com/fr/articles/kraken-perps (not fetched by me; quoted by the 2026-12-07 reader): "every 8 hours" and "Funding expenses are applied periodically (e.g. hourly)". This is an app-level FAQ, not the contract spec.
- Resolution (reader's judgement): the contract spec governs the PF_ linear perps. Its interval is one hour, and the 8 is the rate-multiplier n, not the settlement period. This is an inference from the spec's two pages agreeing; the FAQ's "every 8 hours" is most likely a rate-scale statement, not the settlement clock. Confidence: high for the linear spec (two primary pages), medium for the xStocks PF_ rows (the table lists them; the funding paragraph is not a separate PF_ spec).
- US perps (different product): https://support.kraken.com/articles/us-perpetual-futures (fetched): "Payments are aggregated and settled as a single cash adjustment at 3:00 pm CT daily." Do not apply to the EU or global rows.

### 1d. Inverse (coin-margined) perps: not verified on a primary page

A search snippet (not fetched) gave: inverse ±0.25% per hour, n = 24. The Kraken inverse URL returned no funding text when I fetched it (https://support.kraken.com/be/articles/360022835911-inverse-crypto-collateral-perpetual-contract-specifications-derivatives, fetched 2026-12-08: "not found" on all items). Treat ±0.25%/h and n = 24 as UNVERIFIED.

### 1e. Not found (URLs tried)
- An interest / baseline / clamp / dead zone term in the linear or EEA spec: not found (both fetched).
- Kraken Futures classic spec (https://support.kraken.com/hc/en-us/articles/360022835911-Perpetual-Futures-Contract-Specifications): fetched 2026-12-08, returned a list of suspensions and delistings with no funding text. Hence the link above that the prior reader called "Futures spec page fetched: NF on all funding items" is confirmed for a different page.
- Pre-IPO perps (search snippet only, not fetched): "fixed hourly funding rate of 0.000625%". Out of scope for the xStocks PF_ rows; not verified here.

## 2. Deribit (linear USDC and inverse perpetuals)

### 2a. Primary pages: not reached
- https://support.deribit.com/hc/en-us/articles/31424939178397-Funding-Specifications: HTTP 403 (fetched 2026-12-08). Same as prior reader.
- https://support.deribit.com/hc/en-us/articles/31424969384605-Linear-Perpetual: HTTP 403.
- https://support.deribit.com/hc/en-us/articles/31424954847133-Inverse-Perpetual: HTTP 403.
- https://docs.deribit.com/articles/perpetual: HTTP 404.
- https://docs.deribit.com/api-reference/market-data/public-get_funding_rate_value (primary, fetched): describes "the funding rate (interest rate) value for a perpetual instrument over a specified time period" but gives no formula, no period, no dead zone. Not found on those items.

So every Deribit formula line below is from a search snippet of Deribit's own support pages (WebSearch, 2026-12-08, snippet only; the search returned these pages and quoted from them). They are not confirmed against a fetched page.

### 2b. Formula and dead zone (snippet-only)
- Premium rate: "Premium Rate = ((Mark Price - Deribit Index) / Deribit Index) * 100%".
- Dead zone / dampener: "If the premium sits within ±0.025%, the actual funding rate will be reduced to 0.00%." The snippet's example: mark 100,020 vs index 100,000 gives zero funding.
- Dampener outside the band: the dampener is subtracted from the premium (added when negative).
- Combined formula (snippet): "Funding Rate = Minimum (Maximum_Cap, Maximum (Minimum_Cap, (Maximum (0.025%, Premium Rate) + Minimum (-0.025%, Premium Rate))))".
- Interest term: the snippet calls the 0.025% a "funding dampener", not an interest rate. No separate interest term is named in the snippet. The reader's view: the "dead zone" is a premium dampener, not an interest rate. Not checked against the primary page.
- Cap (BTC): ±0.5% expressed as an 8-hour rate; ETH ±1% (snippet). Linear USDC cap: ±5% (snippet). These two caps conflict in scale and product; the snippet says both. Unresolved.
- Interval: the 8-hour rate scaled by "Time Fraction = Funding Rate Time Period / 8 hours"; "Funding is actually accrued continuously, not only at settlement" (snippet).
- Per-instrument overrides (snippet): OPENAI pre-IPO uses dampener ±0.2% and cap ±0.009%; linear perps dampener ±0.025% except PAXG ±0.1%.
- Conflict: the lab's scout (2026-11-30) recorded "±0.025% or ±0.05%". The snippet settles it at ±0.025% for the dampener on the snippet's linear-perp line; the ±0.05% in the lab's note has no source found here. Still needs the primary page.

Inverse: the snippet gives the same dampener and 8-hour-scaled cap text for the perpetual family, without separate inverse numbers. Not verified.

## 3. Hyperliquid perps

### 3a. Funding formula, interval, clamp, cap (primary, fetched 2026-12-08)
Source: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding

Quoted:
- "Funding Rate (F) = Average Premium Index (P) + clamp (interest rate - Premium Index (P), -0.0005, 0.0005)"
- Interest: "predetermined at 0.01% every 8 hours." The page says funding is paid hourly "at one-eighth of the computed rate", i.e. 0.00125% per hour.
- Clamp: ±0.0005 (±0.05%) as shown in the formula.
- Cap: "Funding on Hyperliquid is capped at 0.5%/hour."
- Payment: "The funding rate on Hyperliquid is paid every hour."

So: interest term YES (0.01% per 8h, i.e. 0.01%/8h); clamp ±0.05% on the premium-vs-interest difference; cap 0.5%/h; interval 1 h payment, 8h basis. No dead zone (the clamp is the only band). Note the 4%/h figure in the trade.xyz page is for HIP-3 deployers (see the prior reader §2c), and the core page's 0.5%/h is the number for the core product.

### 3b. Auto-deleveraging (ADL), primary, fetched 2026-12-08
Source: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging (the URL under trading/liquidations/ returned 404).

Quoted:
- When it triggers: "If a user's account value or isolated position value becomes negative".
- Who is chosen: "the users on the opposite side of the position are ranked by unrealized pnl and leverage used."
- Ranking index as quoted: "(mark_price / entry_price) * (notional_position / account_value)".

Reader's note: the page says the ranking uses unrealized PnL and leverage, with a single index formula. It does not state the sort direction in the text I received (higher index = deleveraged first is an inference from "ranked"). Not checked against the live page or code.

### 3c. Not found
- Hyperliquid's own statement of when ADL uses the mark (vs the oracle) and any per-coin exceptions: not found on the page fetched.
- The HIP-3 deployer's funding clamp/multiplier: see the trade.xyz page (prior reader §2a), not repeated.

## 4. Summary table

| Venue | Interest term (value) | Clamp | Dead zone | Interval | Cap | Confidence | Source |
|---|---|---|---|---|---|---|---|
| Kraken linear multi-collateral (PF_ rows; EU and global spec) | None found. Quoted: "Conversion fees and interest may be applied in some instances" (fee note, not funding). Absence on 2 pages. | No "clamp" word; per-hour bound [-0.50%, +0.50%] ("Permissible range per 1 hours") | None: "there is no 'dampening' of rates done in this model" | 1 h, "Every 1 hour at the end of the hour"; rate = avg premium / n, n = 8 (from example) | Hourly ±0.50%; premium cap 1% | High for the spec's content; medium for PF_ xStocks mapping | support.kraken.com/gb/articles/4844359082772 (and br/articles/perpetual-contract-specifications-for-clients-in-the-eea), fetched 2026-12-08 |
| Kraken historical funding endpoint | n/a | n/a | n/a | Units: absolute = per contract per 1 h; relative = absolute / spot | n/a | Medium: units from glossary; period of rows not stated on the endpoint page | docs.kraken.com/api/docs/futures-api/trading/historical-funding-rates, fetched 2026-12-08 |
| Kraken Perps FAQ | n/a | n/a | n/a | "every 8 hours" and "e.g. hourly" (conflict; app-level, not contract) | n/a | Low as a contract rule | support.kraken.com/fr/articles/kraken-perps (quoted by the 2026-12-07 reader; not fetched today) |
| Kraken inverse coin-margined | Not verified | Not verified (snippet: ±0.25%/h, n = 24) | Not verified | Not verified | Not verified | Low | search snippet; fetched page returned no funding text |
| Deribit linear USDC and inverse (snippet only) | Not a separate term in snippet; 0.025% is "funding dampener" | Combined min/max: cap ±0.5% per 8h BTC, ±1% ETH; linear ±5% (snippet) | ±0.025% (snippet; 0.1% for PAXG; instrument overrides) | 8-hour rate, time-scaled, accrued continuously (snippet) | ±0.5% per 8h BTC, ±1% ETH (snippet) | Low: primary HTTP 403 | support.deribit.com/hc/en-us/articles/31424939178397 (search snippet, 2026-12-08); primary 403 |
| Hyperliquid core perps | 0.01% per 8h | ±0.05% (±0.0005) on (interest − premium) | None (clamp only) | paid hourly at 1/8 of the 8h rate | 0.5%/h | High (primary fetched) | hyperliquid.gitbook.io/hyperliquid-docs/trading/funding, fetched 2026-12-08 |
| Hyperliquid ADL | n/a | n/a | n/a | triggers "If a user's account value or isolated position value becomes negative" | n/a | High for the trigger quote; medium for the sort direction | hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging, fetched 2026-12-08 |

## 5. Not found, and what was tried
- Deribit primary funding pages: HTTP 403 on support.deribit.com (Funding-Specifications, Linear-Perpetual, Inverse-Perpetual); HTTP 404 on docs.deribit.com/articles/perpetual.
- Kraken historical endpoint path: two forms (`/historical-funding-rates` vs `/historicalfundingrates`); the first was fetched, the second not checked.
- Kraken Futures classic spec (support.kraken.com/hc/en-us/articles/360022835911): fetched, no funding text.
- Kraken inverse spec page (support.kraken.com/be/articles/360022835911...): fetched, no funding text. The inverse numbers in the snippet have no fetched source.
- Hyperliquid ADL under trading/liquidations/: 404; the page is at trading/auto-deleveraging.

## 6. Method caveats
- The fetch tool returns text summarised by a small model. Quotes are as returned; they were not checked byte-for-byte against the live page. The Kraken spec's mark sentence was garbled in the prior fetch and is not re-quoted here.
- Deribit lines are search snippets, not primary text. They must be checked on the page before any use.
- The Kraken "n = 8" is inferred from the spec's own 0.36% -> 0.045% example; the spec does not say "n = 8" in one line here.
- For any money rule: check the exact line on the live page, and confirm which PF_ symbols run the linear spec's formula. The spec table lists the xStocks rows, but no sentence ties the PF_ xStocks rows to this funding paragraph.

## 7. What this changes for the lab's notes (reader's view, for the critic)
1. The "Kraken has no interest term" claim (lab's carry dossier, approach_20261124 section 4) now rests on two spec pages with the full funding paragraph quoted. The absence is strong for the linear spec; the sentence "no interest component" is not in the text.
2. The hourly vs 8h conflict is resolved for the linear spec: 1 h settlement, with 8 as the rate multiplier.
3. Kraken's historical endpoint gives absolute funding per contract per hour (per glossary). Any rate read from `data/kraken_hist` must be checked against that unit (absolute vs relative) before comparing with Hyperliquid's percentage rate. Not done here (no data read).
4. Hyperliquid's ADL trigger and ranking are now on a primary page; no lab note held them.
5. Deribit's dead zone is probably ±0.025% (snippet), not ±0.05%. Still open until a primary page is reached.
