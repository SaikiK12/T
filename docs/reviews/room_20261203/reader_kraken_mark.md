# Kraken Futures mark price for PF_ perpetuals: reader's notes (room 20261203)

Read on 2026-12-03. Primary sources only: Kraken support pages (support.kraken.com) and Kraken's API docs
(docs.kraken.com). Quotes were extracted by a fetch tool from the live page, so each should be checked against the page
before it is used in a rule. "not found" means the primary pages I could read do not say it.

## 0. What the lab already has

- The decision price is the 1 h mark candle opening at t0. `scripts/run_passive_kraken.py:8` ("mid_t = Kraken's mark
  price at t (the 1 h mark candle opening at t)").
- The fetch uses `CHARTS = "https://futures.kraken.com/api/charts/v1"` (`scripts/run_passive_kraken.py:47`), and
  `candles("mark", s, "1h", a, b, H_MS)` (`scripts/run_passive_kraken.py:150`). The same function fetches trade candles.
- The first-trade gap is in `experiments/maker_latency_v1/FINDINGS.md:23`: "First trade (open of the t0 candle) against
  the mark at t0 | mean −10.1 bp, median −3.7, mean |gap| 35.3". Its caveat, `FINDINGS.md:51-56`: "The hourly mark
  sits far from the traded price on these thin coins" and "the candles cannot say whether the market was there before the
  decision." The lab planned R544 (`experiments/maker_seconds_v1/`) to read executions around 00:00 for this.
- `FINDINGS.md:87` notes that an order already marketable at t0 is counted as a maker fill at its limit on the first
  candle (`scripts/run_maker_latency.py:67-70`).
- `docs/reviews/room_20261126/kraken_incidents.md` (around line 84-88, section 4) found no documented Kraken mark/index
  divergence incident, and it relies on the Coin-M FAQ cap ("maximum premium or discount from the index ... is 1%").
  That is a cap, not an incident, and the page says the status history it read covered about two weeks.
- `seen_rounds.py --pages "mark price"` lists no earlier lab note on Kraken's mark formula itself. The hits are
  liquidation and matrix pages (`docs/reviews/room_20261125/matrix_margin_liquidation.md`,
  `docs/reviews/room_20261125/matrix_closed_market.md`) and the weekend venues note. So the formula is new to the lab
  in these notes.

## 1. Claims table

| # | Claim | URL or path:line | Exact quote (under 30 words) |
|---|---|---|---|
| C1 | Mark = index + 30 s EMA of (impact mid − index) | https://support.kraken.com/articles/4844359082772-linear-multi-collateral-derivatives-contract-specifications (updated 2026-11-13) | "Index Price plus the 30 seconds exponential moving average of the order book mid price" |
| C2 | Same, as a calculation | same page (Mark Price row) | "Calculation: Index Price + EMA_30seconds(Impact Mid Price - Index Price)" |
| C3 | Premium cap, perpetuals | https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea (updated 2026-11-13) | "The premium for perpetual contracts is capped at 1%." |
| C4 | Impact mid definition | same EEA page | "The Impact Mid is the median of the average entry price market-selling x value of contracts" (buy side continues; x value not quoted in full) |
| C5 | Index provider (2025 page) | https://support.kraken.com/articles/203053216-price-terminology (updated 2025-03-31) | "the price of the corresponding Index provided by CF Benchmarks, determined from aggregated data from multiple exchanges." |
| C6 | Index as CME CF (search snippet, not fetched) | Kraken derivatives help pages, via search | "The CME CF Index Price determined from aggregate data from constituent exchanges" (snippet only; page not opened) |
| C7 | Constituents of a small coin | https://support.kraken.com/se/articles/9551424898964-index-constituents-derivatives (updated 2026-11-18) | PF_STEEMUSD listed with two constituents, Binance and Gateio (fetched summary of the table) |
| C8 | Index weights and outlier rule | same page; search snippet of a changelog | Weights and exclusion threshold: not found. Snippet only: "The price difference threshold for exclusion from the index has been updated." (value not given) |
| C9 | Older mark definition (conflict) | https://support.kraken.com/articles/203053216-price-terminology | "the mid price of Order Book bounded by a range defined by the CME CF Index Price with anti-manipulation coefficient." |
| C10 | Older mark definition 2 (conflict) | https://support.kraken.com/articles/4871775312276-portfolio-management-derivatives (updated 2026-11-16) | "Mark Price = Index Price + Current Forward Premium or Discount" |
| C11 | Forward premium is mid vs spot | same page | "We calculate the current forward premium or discount as the percentage deviation of the instrument's current mid price." |
| C12 | Mark used for margin and liquidation (generic) | https://www.kraken.com/learn/last-price-mark-price-futures (dated 2025-12-03) | "Crucially, it is used to determine margin requirements, liquidations and to value any open positions." |
| C13 | Update frequency of mark | EEA and spec pages | not found (the 30 s EMA sets the averaging window; no update frequency or sampling rate is stated) |
| C14 | Funding is hourly, at the end of the hour | spec page (Funding Rate and Settlement rows) | "Every 1 hour at the end of the hour" and "settles every 1 hour at end of the Funding Period" |
| C15 | Funding rate = time-weighted average premium, per hour | spec page (Funding Rate row) | "the Funding Rate is computed as the time-weighted average premium, and standardised to a per-hour basis" |
| C16 | Funding premium sampling | spec page (Funding Rate Calculation row) | "Premium values calculated from minutely perpetual contract prices (60 observations)" and recorded "versus the Real Time Platform Ticker" |
| C17 | Funding coefficient | spec page (Funding Rate Multiplier row) | "n = 8 This is the coefficient used in the calculation of the funding rate." |
| C18 | Charts endpoint shape | https://docs.kraken.com/api-reference/candles/tick-types (search result for the futures charts path) | Tick types enum: "spot, mark, trade" (page): "Returns all available tick types to use with the markets endpoint." |
| C19 | Mark tick type meaning | https://docs.kraken.com/api-reference/candles/tick-types | not found (lists "mark" as an enum value, no definition) |
| C20 | Candle open definition | https://docs.kraken.com/api-reference/candles/tick-types and the charts pages | not found (the candle-open definition is not on any page I could read; the charts page at docs.kraken.com/api/docs/futures-api/charts/ returned 404) |
| C21 | Execution events: fields | https://docs.kraken.com/api-reference/market-history/get-public-execution-events | Field descriptions for markPrice, limitFilled, takerOrder, makerOrder, price: not found. Endpoint text only: "Lists trades for a market." |
| C22 | Execution field list (search snippet, not fetched) | https://docs.kraken.com/api-reference/account-history/get-execution-events (search result) | Schema lists "uid, makerOrder, takerOrder, markPrice, limitFilled, oldTakerOrder and usdValue" (snippet only; not confirmed on a fetched page) |
| C23 | Direction values | same search result | Buy and Sell (snippet only). Fetched public page: "`Unknown` is returned when the source value couldn't be decoded;" |
| C24 | Mark price events | https://docs.kraken.com/api-reference/market-history/get-public-mark-price-events | Endpoint text: "Lists price events for a market." The meaning of the price field: not found |
| C25 | Index of the futures docs | https://docs.futures.kraken.com/ (301 redirect) | Redirects to https://docs.kraken.com/api/ |
| C26 | 00:00 UTC rule for these contracts | spec and EEA pages | not found. The 00:00 UTC time is one of the hourly "end of the hour" points (C14); no separate rule for midnight was found |
| C27 | Index rebalancing, settlement at 00:00 | spec, EEA, constituents pages | not found |

## 2. The six questions

**Q1. Mark price formula.** Kraken writes it as "Index Price + EMA_30seconds(Impact Mid Price - Index Price)" (C1,
C2), with the impact mid as the median of the average entry prices of market-selling and market-buying a fixed value of
contracts (C4). The premium is capped at 1% for perpetuals (C3). Only the EMA window (30 s) is stated; the update
frequency is not (C13). Three Kraken pages still describe other rules: the 2025 price-terminology page (C9), the portfolio
page with index plus forward premium (C10, C11), and the Learn page, which is generic (C12). The spec page updated on
2026-11-13 is the most recent and most detailed, so I treat C1 as the operative rule. This is an inference from
recency and detail, and it should be confirmed with Kraken.

**Q2. Index price.** Two sources say CF Benchmarks / CME CF (C5, C6). The constituents of PF_STEEMUSD are only Binance and
Gateio (C7). So a small coin's index can rest on two spot venues. Weights and outlier thresholds: not found (C8). A
threshold change exists in a changelog, but its value was not read.

**Q3. Mark candle.** The charts endpoint takes tick types spot, mark and trade (C18). The definition of a mark candle and
its open (first mark value in the hour, or the value at the period start): not found (C19, C20). The lab's 35 bp gap
therefore cannot be checked against Kraken's candle definition yet.

**Q4. Execution events.** The public endpoint page gives no field descriptions (C21). The field list (markPrice,
limitFilled, takerOrder, makerOrder) and the direction values (Buy, Sell) are visible only in a search snippet (C22,
C23). Whether the execution price is the maker's limit price: not found. The lab should not take "price = maker limit" as
given until it reads the live schema or a sample execution where a resting order fills.

**Q5. 00:00 UTC.** Nothing found that makes 00:00 special for PF_ contracts. Funding and settlement are hourly at the end of
each hour (C14). Index rebalancing and any 00:00 settlement: not found (C26, C27).

**Q6. Funding (mark or index only).** The rate is the time-weighted average premium, standardised per hour (C15), with
the premium from 60 minutely observations of perpetual prices, recorded against the Real Time Platform Ticker (C16), and
n = 8 (C17). The spec's premium is built from the order book (impact mid), not from the index alone, so the funding
premium and the mark share the same book input. The exact premium formula is not written out in the page I could read.

## 3. What it implies for the lab (inference, not fact)

- If C1 holds, the mark is the index plus a 30 s average of the perpetual's own impact mid minus the index. On a thin
  coin the mark therefore tracks the perp's book, smoothed over 30 s, and the index term adds the 2-venue spot level
  (C7).
- A 35 bp mean gap between the first print after 00:00 and the mark (FINDINGS.md:23) is then not explained by the
  formula. A 30 s average cannot sit 35 bp off a book that did not move, so the gap points to the book moving after
  00:00 or to a late first print, which is the lab's own caveat (FINDINGS.md:51-56).
- A limit at mark × (1 ∓ hs) sits near the touch of the book when the mark equals the impact mid, since hs is half the
  quoted spread. That places it at the best quote, behind the queue, not outside it. It is inside the book only if the
  book has moved past it, which is the 35 bp case.
- Because the mark and the funding premium use the same book input (Q6), a mark that moves with the book cannot serve as
  an external reference for the book. A test of "limit at the mark" measures the book, not a separate price.
- The candle-open definition decides whether the t0 mark is at 00:00:00 or a value set later in the hour. Until it is
  read, the decision price is not pinned.
- Next cheapest check: R544's execution data around 00:00 (`experiments/maker_seconds_v1/`) against the mark candle. It
  separates "book moved" from "late print", and it also shows whether execution prices sit at the limit.

## 4. Not checked, and weakest links

- Quotes come from a fetch tool's extraction of the live page, not from a saved copy. Check each quote before it enters a
  rule.
- The index weights, the outlier threshold and the CF Benchmarks method were not read. Only the names and the 2-venue
  example were.
- The execution field list and the direction values are search-snippet only. The fetched public page did not describe
  the fields.
- No Kraken page defines the mark candle open or the mark update frequency.
- Three pages disagree on the mark formula. I used the most recent and most detailed one, and this is a judgement.
- The lab's own data was not re-checked in this read. The 35 bp figure and its signed split are quoted from FINDINGS.md.
- Kraken support pages are dated, and the spec page's date (2026-11-13) is the one I trust most. A page that changed
  after my read would not show here.
