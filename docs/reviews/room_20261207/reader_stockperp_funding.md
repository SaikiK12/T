# Reader report: funding, mark and access rules of stock perps (Kraken xStocks perps; trade.xyz on HIP-3)

Room 2026-12-07. Reader: Haiku 5.5. Read date for every outside page: 2026-12-07.
Scope: rule and documentation pages only. No market data, no funding or price histories, no account or login.

## 0. What the lab already has (read before going outside)

- `docs/reviews/room_20261125/matrix_closed_market.md:224-238` (section 13, Kraken): product list, closed-window mark "not found", funding "unknown", EEA "unknown", hours conflict noted from a search summary only. Its D7 (line 349-352) says Kraken's closure rule is unpublished and the spec page was "not reached".
- `matrix_closed_market.md:15-37` (section 1, trade.xyz): oracle EWMA, tau 30 min, discovery bounds, funding ×0.5, clamp conflict 0.0003 vs 0.0005, cap conflict 4%/h vs 0.5%/h, EEA "unknown".
- `docs/reviews/reflection_20261125_census.md:22-34`: funding census. Kraken is listed as "floorless (premium only)". trade.xyz is listed as "xyz ×0.5" on the Hyperliquid floor.
- `docs/reviews/room_20261130/scout_tokenized_stocks.md`: Kraken xStocks "not available in the EEA [V]" (line 111 of `research/intake/idea_wave6_20261111.md`), Kraken's FAQ silent on it. Scout also noted Kraken's public REST has no xStocks pairs, so no data route through REST.
- The lab holds trade.xyz perp bars in `data/xyz_wknd` (38 stocks). Not used here.

What this report changes from the lab's state: the Kraken linear spec now gives a funding formula, a clamp and a mark formula (section 2). The Kraken xStocks page gives an explicit EEA exclusion. The trade.xyz funding page gives the formula and the clamp default in one place.

## 1. Kraken: funding, mark, closed-market rule

### 1a. Kraken linear multi-collateral contract spec (the closest primary rule; the PF_ xStocks rows are in its table)

- URL: https://support.kraken.com/gb/articles/4844359082772-linear-multi-collateral-derivatives-contract-specifications
- Page date: "Last updated: November 13, 2026". Read 2026-12-07. Primary (Kraken support).
- Table rows: `PF_AAPLXUSD` "Apple (AAPLx)", `PF_TSLAXUSD` "Tesla (TSLAx)", `PF_NVDAXUSD` "NVIDIA (NVDAx)", and other xStocks rows, first trading 06-Feb-2026 to 06-Jun-2026 for the core xStocks. Quoted.
- Funding: "Average Premium is calculated as the average of the mid 30 values recorded from the above 60 observations." Funding Rate Multiplier "n = 8"; the example divides the 1-hour premium by 8.
- Interest term: the page says the funding has no interest component. Quote: "The page does not mention an interest rate component." This is my reading of the page's absence, not a quoted line; treat as "not present".
- Clamp / cap: "Permissible range per 1 hours: [-0.5%, +0.5%]"; "is floored to 0.50% per hour"; max hourly funding 0.50%, min −0.50%.
- Interval: "Every 1 hour at the end of the hour (auto-roll and funding settlement)."
- Funding fees: "No fees are charged on auto-roll or funding payouts."
- Mark price: "Index Price plus the 30 seconds exponential moving average of the order book mid price" (the page then adds "minus the index price"). Quoted as returned; the sentence is garbled in the fetch, so I flag it as not checked byte-for-byte.
- Premium cap: "The premium for perpetual contracts is capped at 1%."
- Index price: not defined. Quote on the settlement side: "The settlement rate is calculated using observations of the underlying Real Time Index." For the rows named "24/7 Pyth Index" the index is Pyth by name; for the xStocks rows the table gives "Not stated".
- Closed market: the page has no closed-market text. The fallback is: "the Mark Price will be equal to the Impact Mid Price" when the index is unavailable (page's own wording, as returned).
- Dividends and splits (corporate actions): "a payment from short position holders to long position holders at the time of the cashflow event ex-date"; "realized as a discrete funding rate payment" (source 1c below).
- Caveat: the spec does not say the PF_ xStocks symbols use this formula. The table shows them in the same list. It is the best primary candidate, not a confirmed mapping.

### 1b. Kraken Perps app / Kraken Pro perps FAQ (conflicts on interval)

- URL: https://support.kraken.com/fr/articles/kraken-perps (page dated "Last updated: October 1, 2026"; read 2026-12-07; primary).
- "To keep prices in line with the market, traders pay (or receive) a small fee every 8 hours." and, on the same page, "Funding expenses are applied periodically (e.g. hourly)." Conflict, not resolved.
- "Perpetual futures on the Kraken App are only available for certain geographies (excl. US, UK, Canada, and Australia)." EEA and France are not named as excluded here. This page covers the app, not the xStocks product.
- "Kraken's perpetual futures let you trade with up to 50x leverage—depending on the asset and your region."
- "Besides funding rates, no other fees apply."

### 1c. Kraken xStocks perps, support articles (primary; read 2026-12-07)

- URL: https://support.kraken.com/ch/articles/xstocks-perps-kraken (page "Last updated: February 24, 2026").
  - "Trade stocks, S&P 500, Nasdaq 100, and Gold exposure around the clock, including weekends and holidays."
  - "xStocks Perps is only available in certain regions, with more coming soon!"
  - "xStocks Perps support up to 20x leverage."
  - Funding, mark/index, fees: not on this page.
- URL: https://support.kraken.com/articles/corporate-actions-xstocks-perpetual-futures-faq (primary). Quotes:
  - "We realize this economic value via a discrete funding rate payment."
  - Dividend: "a payment from short position holders to long position holders at the time of the cashflow event ex-date."
  - "xStocks not available in the USA. Geo restrictions apply."
  - Mark/index: not explained. Structural events: post-only is applied temporarily until "the adjusted index and mark price are updated".
  - Fees and leverage: not on this page.
- URL: https://support.kraken.com/gb/articles/market-hours-explained (search snippet only, NOT fetched by me). The search summary said xStocks spot trade "8:00 PM ET Sunday to 8:00 PM ET Friday", last updated 2025-12-23. Not verified on the page; treat as secondary.

### 1d. Kraken xStocks marketing pages (primary, Kraken's own, read 2026-12-07)

- URL: https://www.kraken.com/learn/futures-trading-what-are-xstocks-perps (undated section of a learn article; the publish date shown in the fetch is June 19, 2026).
  - Funding: "uses a funding rate mechanism to keep the perp price aligned with the reference price."
  - Reference: "Each xStocks perp is anchored to a reference price derived from the underlying tokenized equity."
  - Weekend: "Trading is available 24/7, including weekends and public holidays."
  - Off-hours: "Outside US market hours, the reference price continues to reflect real-time pricing from onchain trading."
  - Countries: "xStocks perps are available to eligible non-US clients in over 110 different countries." and "They are not currently available in the US (or to US clients), Canada, UK, or Australia."
  - Leverage: "xStocks perps support up to 20x leverage on Kraken Pro."
- URL: https://blog.kraken.com/product/xstocks/tokenized-equity-perpetual-futures (publish date Feb 24, 2026).
  - "This provides a continuous, real-time reference price even when legacy markets are offline."
  - xStocks "trade onchain 24/7, including weekends and public holidays."
  - "eligible non-U.S. clients in over 110 countries." France, EEA, Europe: not named.
  - "support leverage of up to 20x."
- URL: https://www.kraken.com/xstocks (product page; read 2026-12-07).
  - "xStocks not available in the USA. Geo restrictions apply."
  - "Not available in the US, EEA, and certain other regions." (The EEA exclusion. Primary.)
  - "Tokenized stocks. Trade 24/5." and "Access global markets 24 hours a day, Monday to Friday." (spot product, 24/5, conflicts with the learn page's 24/7 for perps.)
  - Fees: not visible in the fetched content.

### 1e. Kraken France / EEA access (perps)

- EEA: the xstocks product page says "Not available in the US, EEA, and certain other regions." This is the only primary line that names the EEA against xStocks. It conflicts with the learn and blog pages, which say "over 110 countries" without naming the EEA. The lab's scout note (the EEA exclusion) therefore rests on the product page.
- France: not found on any page I fetched. The search snippet of Kraken's French Pro page (pro.kraken.com/fr/perps/crypto-perpetuals) says Kraken "holds a number of futures regulatory licenses and is MiFID II compliant in France" and "up to 10x leverage for EU-based clients". Not fetched by me; secondary.
- EEA derivatives entity (search snippet only): "Payward Europe Digital Solutions (CY) Ltd", MiFID II. Not fetched; secondary.
- The EEA-specific contract spec article (pointed to by the linear spec) returned 404 when I tried. Not found.

### 1f. Kraken fees and leverage (summary)

- Fees: maker-taker, "a percentage of notional order value for matched trades" (linear spec), but no rates on any page I read. The xStocks spot conversion fee is "a fixed 1% trading fee applies when converting xStocks" (scout note, Kraken xStocks FAQ, not re-read today). Perp fee numbers: NOT FOUND.
- Leverage: xStocks perps up to 20x (1d, 2026-02 and 2026-06 pages). Generic linear perps up to 100x (linear spec). Kraken perps app up to 50x, region-dependent (1b). EU clients up to 10x on eligible pairs (search snippet, 1e, not fetched).

## 2. trade.xyz (HIP-3 on Hyperliquid): funding, mark, closed-market rule

### 2a. Funding (primary: docs.trade.xyz/perp-mechanics/funding; read 2026-12-07)

- Premium: `P = (0.5 × (impact_bid_px + impact_ask_px) / oracle_px) − 1`. Impact notional for current xyz markets is 1,000 USDC.
- Base: `F_base = P + clamp(r − P, −c, c)`; "P is the hourly average of premium samples."
- Interest: "standard `0.0001` input, or 0.01% per eight hours, except `EUR`, `GBP`, `JPY`, and `KRW`, which use `0`." Interest is NOT switched off for closure; no text ties it to market hours.
- Clamp: deployer-set, "an allowed range of `0` to `0.01`"; documented default `0.0003`. (The Hyperliquid core page gives ±0.0005; see 2c.)
- Multiplier: `F_xyz = funding_rate_multiplier × F_base`; "Active `xyz` markets list a multiplier of `0.5`."
- Interval: "pays one eighth of the computed rate each hour" (8-hour rate, paid hourly).
- Cap: "capped by HyperCore at an absolute value of 4% per hour."
- Payment: "The oracle price, not the mark price, converts position size to notional."
- Closed market: the funding page has no closed-market or weekend text.

### 2b. Mark / oracle / discovery bounds (primary: docs.trade.xyz/llms-full.txt, first 100k of 528k chars read; and docs.trade.xyz/perp-mechanics/oracle-price and /discovery-bounds; read 2026-12-07)

- Oracle when external inputs are unavailable: "the oracle advances via a continuous-time exponentially weighted moving average"; "It uses a time constant τ = 30 minutes"; "If insufficient depth exists on a side, that side's contribution is set to zero."
- Start of the closed period: "When external data becomes unavailable, the internal mechanism initializes from the last available external price."
- Reopen: "When external inputs resume, the oracle reverts to the externally derived price on the next tick."
- Discovery bounds: "restrict the mark price within ±(1/max leverage) of a reference price"; "the reference price for markets is initially based on the last externally derived oracle price" (internal sessions); "the reference price for the discovery bounds re-anchors to that bound"; "Once the configured maximum is reached, the bound becomes a hard cap until external pricing resumes."
- Zero-reset text: "A market with zero resets behaves as a static bound around the external close."
- Reopen of the bound: "the reference price reverts to the live externally derived price and all reset counters return to zero."
- Conflict kept open: the lab's note (matrix line 26) says a v2 changelog (2026-03-13) says the band is "enforced 24/7" and the ratchet is "an archive of the v1 design". The discovery-bounds page I fetched mentions no v1/v2. I did not reach the "Discovery Bounds v2" page text, so the current rule (ratchet vs static band) is UNRESOLVED. The sentence "A market with zero resets behaves as a static bound" is what the current page says.
- External close during closure: the lab's matrix (line 22) quotes "the external price remains fixed at the external close price"; not re-read today.

### 2c. Hyperliquid core funding (primary: hyperliquid.gitbook.io funding page; read 2026-12-07)

- `Funding Rate (F) = Average Premium Index (P) + clamp (interest rate - Premium Index (P), -0.0005, 0.0005)`
- Premium: "premium = impact_price_difference / oracle_price"; interest "predetermined at 0.01% every 8 hours".
- Interval: "The funding rate on Hyperliquid is paid every hour."
- Cap: "Funding on Hyperliquid is capped at 0.5%/hour."
- HIP-3: "For HIP-3 perps, a more responsive premium formula is used to allow deployers to express a larger range of funding behaviors."
- Conflict: the xyz page says HyperCore caps at 4%/h; the core page says 0.5%/h. Both are primary Hyperliquid-family pages. Unresolved here: the xyz page's 4% is the HIP-3 cap as stated by trade.xyz; the core 0.5% is the core cap as stated by Hyperliquid. Which one binds xyz:TSLA is not settled by the pages I read.

### 2d. HIP-3 deployer rules (primary: Hyperliquid HIP-3 page; read 2026-12-07)

- Deployer supplies the oracle: "the deployer is responsible for 'the oracle definition and contract specifications,' and for 'setting oracle prices.'"
- Mark: the only mark reference is settlement: a `haltTrading` action "cancels all orders and settles positions to the current mark price." No mark formula on this page.
- Funding, clamp, multiplier, closed-market: not covered on this page (they are on trade.xyz's page, 2a).
- Fees: "If the share is above 100%, the protocol fee is also increased to be equal to the deployer fee." Deployer fee share "between 0-300% (0-100% for growth mode)."

### 2e. Fees and leverage (trade.xyz Specification Index, via llms-full; read 2026-12-07)

- Fees: "Standard fees for all HIP-3 assets are currently 2x the usual fees on validator-operated perp markets." Lowest-tier base: 0.090% taker, 0.030% maker (doubled for HIP-3 per the quote above; my reading of the page's lowest-tier line, not a quoted pair). Growth mode: "all-in fees are reduced by ≥90% from the standard fee rate."
- Max leverage (single stocks): NVDA, INTC, AMD, COIN, HOOD, NFLX 10x; AAPL, TSLA, MSFT, META, AMZN, GOOGL 20x. Index perps: SP500 50x, XYZ100 30x. The table was truncated at 100k of 528k chars.

### 2f. EEA / France access to trade.xyz

- NOT FOUND. Not on the trade.xyz pages I read. Not on the Hyperliquid terms page (not fetched today).

## 3. What I could not find

1. The PF_ xStocks perp contract page with its own funding interval, clamp and index source. The linear spec table is the nearest primary. Whether PF_TSLAXUSD runs the linear spec's formula is unconfirmed.
2. A Kraken index definition for xStocks rows ("Not stated" in the table). The off-hours reference is "onchain trading" (learn page), not a formula.
3. Kraken's closed-market mark formula. The linear spec's EMA-of-mid mark, and the 1% premium cap, are generic, not closure-specific.
4. Kraken perp fee rates (maker/taker, numbers). The linear spec and FAQ give structure only.
5. France-specific Kraken eligibility list. The French Pro page was not fetched (search snippet only). The EEA-specific contract spec article returned 404.
6. The Kraken "market hours explained" page was not fetched; its 24/5 claim is from a search snippet.
7. trade.xyz: the rest of the 528k-char llms-full text (100k read), the "Discovery Bounds v2" page text, and the external-closed rule. The ratchet-vs-static-band question stays open.
8. trade.xyz / Hyperliquid terms for EEA/France.

## 4. Method caveat (how these quotes were obtained)

The fetch tool returns page text summarised by a small model. The lines above are quoted as the tool returned them. They are not checked byte-for-byte against the live page, and some are garbled (the Kraken linear mark sentence). For any rule that moves money, check the exact line on the page before use. The URLs, the read date and the quoted phrases are the citation.

## 5. Summary (6 lines)

1. Kraken funding (linear spec, PF_ xStocks rows not explicitly confirmed): average premium over 60 observations, ×8 multiplier, clamp ±0.5%/h, hourly at end of hour, NO interest term; FAQ also says "every 8 hours" (conflict).
2. xyz funding: F = 0.5 × [P + clamp(0.01%/8h − P, ±c)], c default 0.0003 (deployer range 0 to 0.01), interest 0.01%/8h (0 for EUR/GBP/JPY/KRW), hourly paid 1/8 of rate, HyperCore cap 4%/h per trade.xyz (core doc says 0.5%/h; conflict).
3. Closed market: xyz oracle = EWMA with τ = 30 min from last external price; interest and premium keep running; discovery bound ±1/max-leverage around the external close, ratchet vs static unresolved. Kraken: "trading is available 24/7" and "reference price continues to reflect real-time pricing from onchain trading"; no closure formula found.
4. Mark rules: Kraken mark = index + 30 s EMA of mid − index (premium cap 1%), index for xStocks rows "not stated"; xyz mark bounded by discovery bounds, oracle from deployer / impact prices with notional 1,000 USDC.
5. EEA/France: Kraken product page says "Not available in the US, EEA, and certain other regions" (primary, explicit); learn/blog say "over 110 countries" without France or EEA named; France NOT FOUND. trade.xyz EEA/France: NOT FOUND.
6. Fees/leverage: Kraken perp fee rates NOT FOUND (structure only), leverage up to 20x xStocks perps, up to 100x generic linear, EU 10x (secondary). trade.xyz: fees 2× standard (0.090% taker / 0.030% maker lowest tier), single stocks 10x–20x, SP500 50x, XYZ100 30x.
