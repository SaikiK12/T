# Scout: data for the forced-flow size on Hyperliquid (open question P1)

Room 20261203, scout: hl_liquidations. Accessed 2026-12-03. Scope: public docs, arXiv abstracts, and a few
public info-API calls. No account, order or download above 5 MB. Scratch: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/

**Quote provenance.** Quotes marked [F] were checked on a page fetched here, but the fetch went through a
summarising tool, so each quote must be re-checked byte-for-byte on the page before it moves a rule. Quotes marked
[A] come from an arXiv abstract page. Items marked [S] come from a search summary only and are leads.

## 1. What the lab already has

Seen-rounds search (`scripts/seen_rounds.py --pages`):
- "liquidation": room_20261125/matrix_margin_liquidation.md, room_20261126b/scout_liquidation.md,
  room_20261126/kraken_incidents.md, room_20261203/reader_squeeze_adl.md, room_20261202/inventor_forced_terms.md.
- "hyperliquid": room_20261126/hl_incidents.md, room_20261203/reader_squeeze_adl.md,
  room_20261126b/scout_liquidation.md, room_20261125/matrix_closed_market.md.

Prior reads that bear on P1:
- room_20261126b/scout_liquidation.md (section 0): "cascade and wick proxies on traded prices are dead (R206, R252,
  R303). Nobody has tested the flow of a takeover itself, or the trigger on mark price."
- room_20261202/inventor_forced_terms.md: the liquidation cascade term has size "0.02-0.05 assumed" and a proxy
  of "0.11 proxy (computed)"; the liquidated share "20-50%" is marked assumed.
- room_20261203/reader_squeeze_adl.md: the one liquidation stream held is Bybit (`data/rawtape/liq/`, one week).
  It is not Hyperliquid.
- room_20261126/hl_incidents.md: the 2025-10-10 ADL event (about 21:16-21:27 UTC) is in the incident list, with
  ADL at the "previous mark price" per the Hyperliquid docs.
- docs/reviews/open_questions.md:26 (row P1): "on Hyperliquid every position and its liquidation price are on-chain"
  is the premise to test. This scout finds that the premise is not established by any documented endpoint (section 2).

Hyperliquid data the lab holds (`ls data/hyperliquid`, 160 MB in total):
- `candles_1d/` (235 parquet files), `candles_1h/` (235), `funding/` (235), `manifest.json` (fetched
  2026-11-18T07:49:31Z from https://api.hyperliquid.xyz/info, source line in the manifest).
- No fills, no liquidation flags, no L2 book, no asset contexts, no user positions. The `vaults` folder that
  docs/DATA_SOURCES.md:24 lists is absent (also noted in room_20261126b/scout_liquidation.md section 0).
- Provenance: manifest.json has `coins` per symbol with `skip` status on the first entries. Nothing held here
  is a liquidation or depth record.

## 2. Claims table

| # | Claim | Source | Exact quote |
|---|---|---|---|
| C1 | The info API has no documented type that lists all users' positions or liquidation prices. clearinghouseState needs a user address. | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals | "Onchain address in 42-character hexadecimal format" (user field, required); "Lists all users: No" is the summariser's reading, not a quote |
| C2 | clearinghouseState returns a per-position liquidationPx field (sample only, no definition). | [F] same page | "liquidationPx": "2866.26936529" (sample response; the field is not defined on the page) |
| C3 | The documented info types are per-user or market-wide, and none lists users. Only allMids and allBorrowLendReserveStates are list-type. | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint | "allMids" returns "mid prices for all coins, not positions" (summariser paraphrase; check the page) |
| C4 | The historical archive has L2 book snapshots and asset contexts on S3, uploaded about monthly. | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data | "approximately once a month" and "There is no guarantee of timely updates and data may be missing." |
| C5 | Node fills are in S3 under hl-mainnet-node-data, in a by-block form. | [F] same page | "Fills are streamed via --write-fills --batch-by-block" (fills by block, from a non-validating node) |
| C6 | Requester pays for transfers from the archive bucket. | [F] same page | "the requester of the data must pay for transfer costs" (example uses --request-payer requester) |
| C7 | The archive has no candles or spot data; those must be recorded from the API. | [F] same page | "No other historical data sets are provided via S3 (e.g. candles or spot asset data)" |
| C8 | Fills carry an optional liquidation object: method "market" or "backstop". | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/websocket/subscriptions.md | "The FillLiquidation type: method: \"market\" \| \"backstop\"" ; WsFill has "liquidation?: FillLiquidation;" |
| C9 | The userFills WebSocket channel streams a snapshot then updates. | [F] same page | "Fills snapshot followed by streaming fills" |
| C10 | A userEvents channel carries liquidation events. | [F] same page | "WsUserEvent union: \"liquidation\": WsLiquidation" |
| C11 | Liquidation triggers on maintenance margin using mark price. | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations | "Liquidations use the mark price" ; "account equity falls below the maintenance margin" |
| C12 | Only part of a position is sent to the book at first. | [F] same page | "only 20% of the position will be sent as a market liquidation order to the book" ; "there is a cooldown period of 30 seconds" |
| C13 | Backstop takes over below 2/3 of maintenance margin, by the liquidator vault (an HLP component). | [F] same page | "drops below 2/3 of the maintenance margin"; "the liquidator vault" ("a component strategy of HLP") |
| C14 | ADL closes at the previous mark or oracle price against the underwater trader. | [F] https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging (via room_20261126/hl_incidents.md) | "Those traders' positions are closed at the previous mark price against the now underwater user" |
| C15 | The 2025-10-10 ADL closed $2.1 billion in 12 minutes. | [A] https://arxiv.org/abs/2512.01112 (Chitra, "Autodeleveraging: Impossibilities and Optimization") | "close $2.1 billion of positions in 12 minutes" ; date "October 10, 2025" |
| C16 | Same paper: profit lost by profitable traders, estimated. | [A] same abstract | "between $45.0M and $51.7M" (model estimate, not a Hyperliquid record) |
| C17 | 2602.15182 (Chitra et al.): production ADL over-liquidation up to $51.7M; best counterfactual overshoot $3M. | [A] https://arxiv.org/abs/2602.15182 | "We apply our model to the October 10, 2025 Hyperliquid stress episode." ; over-liquidation "up to $51.7M" (summariser) |
| C18 | Window 21:16-21:27 UTC, total $2.103B, decomposed into 16 ADL rounds. | [S] search summary of arXiv 2602.15182 | not verified on the page; the fetched abstract does not state the window |
| C19 | A 2026 preprint measures a liquidation cascade on the "on-chain fill log of a fully transparent venue": branching ratio 0.1-0.2, 63% of forced selling absorbed off-book by the backstop, 88% of post-onset selling in 30 min. | [A] https://arxiv.org/abs/2608.03616 (Garcia Seuma) | "63% of it was absorbed off-book by the venue's backstop"; "88% of post-onset forced selling landed within thirty minutes" |
| C20 | The same preprint does not name Hyperliquid in the abstract and does not give a liquidation count. The 62.6% figure from the search summary is not in the abstract. | [A] same | the abstract says "seven crypto-perpetual liquidation cascades from 2022 to 2025" |
| C21 | Book depth on Hyperliquid is available live from the API as L2 levels with size and order count. | [F-live] POST api.hyperliquid.xyz/info {"type":"l2Book","coin":"ETH"} (run here, 2026-12-03) | {"coin":"ETH","levels":[[{"px":"1573.5","sz":"28.4151","n":7}, ...]]} |
| C22 | Liquidity after the cascade: median quoted spread 9.4 bp at hour 21 UTC, p95 87.5 bp. | [S] search summary of Lim (2026), Journal of FinTech and Digital Assets | not verified; not a primary read |
| C23 | S3 bucket listing is not reachable from this session. | [live] HEAD on hyperliquid-archive and hl-mainnet-node-data returned HTTP 403 | (session network limit; not a statement about the bucket's access policy) |
| C24 | Hyperliquid's own liquidation, ADL and takeover rules are summarised in the reader's notes, and the exact wording must be re-checked. | room_20261126b/scout_liquidation.md section 1 | (see that file) |

## 3. Question-by-question answers

### Q1. Can anyone list all open positions with liquidation prices?
- **Not from a documented endpoint.** The info types on the endpoint page (C1, C3) are per user, plus allMids
  and reserve-level lists. No list-all-users or list-all-positions type appears on the page.
- clearinghouseState gives liquidationPx for a given address (C2). So a full snapshot would need the address list
  first. The address list could come from node fills (C5), which are per fill, so users appear there.
  That route is an assumption, not checked here: fill volume and the rate limit on per-user calls were not measured.
- **Archive:** the S3 buckets (C4-C7) hold L2 book snapshots (monthly, possibly gappy), asset contexts, node fills
  by block, and older node fills and trades. The page gives no start dates for any dataset. Positions are not
  described for any dataset. The archive is not confirmed to hold a per-user position snapshot.
- **Cost:** requester pays (C6) for the archive bucket. The page does not say so for hl-mainnet-node-data. Not
  verified.
- **Status:** the list of all positions with liquidation prices is **not found** as a public dataset.

### Q2. Historical liquidation events
- Fills carry a liquidation object with method "market" or "backstop" (C8). The page does not say "flag" in so
  many words, but the optional field appears on fills that are liquidations. The userEvents channel carries
  liquidation events (C10).
- A liquidation fill's exact field set in the S3 node-fills form was **not verified** (the page says node fills
  "match the API format" for the older fills, and not for the older trades). Start date of node_fills_by_block:
  **not found**.
- The userFills call on the HLP address returned an empty list in an earlier session (room_20261126b/scout_liquidation.md
  section 2). That is one address, one call, not evidence about the field.
- The 2025-10-10 event is in arXiv papers (C15, C17, C18), but the papers do not give a per-liquidation table in
  the abstracts we could read.

### Q3. Book depth history
- Live L2 book from the API is cheap and works (C21). Its level count per side was not measured here.
- Historical L2 snapshots: S3 under `market_data/[date]/[hour]/l2Book/[coin].lz4` (C4), uploaded roughly monthly.
  Frequency per snapshot and the depth kept are **not found** on the page. Pull one coin-hour, check the depth,
  before any plan depends on it.
- Local depth data for Hyperliquid: none (section 1).

### Q4. Primary measurements of cascades or clustering on Hyperliquid
- Chitra (arXiv 2512.01112, C15-C16): $2.1bn ADL in 12 minutes on 2025-10-10; estimated $45.0-51.7M excess loss for
  profitable traders, a model result. The data section is not in the abstract. Full text not read here.
- Chitra et al. (arXiv 2602.15182, C17): production ADL over-liquidation up to $51.7M; best counterfactual overshoot
  $3M. The summariser gives no data section. Full text not read here.
- Garcia Seuma (arXiv 2608.03616, C19-C20): the closest measurement of cascade mechanics (branching ratio 0.1-0.2,
  63% absorbed off-book by the backstop, 88% of forced selling within 30 minutes). It uses "the on-chain fill log
  of a fully transparent venue" (abstract). Whether that venue is Hyperliquid is **not confirmed** from the abstract.
  The 62.6% figure from the search summary does not appear in the abstract.
- Campbell, Hey, Moallemi, Nutz (arXiv, "Risk-Based Auto-Deleveraging"): the abstract covers "the October~10, 2025
  Hyperliquid ADL event" and says the risk-minimizing allocation "achieve lower expected shortfall". No numbers in the
  abstract.
- Clustering of liquidation prices (where the forced sellers sit) on Hyperliquid: **not found** as a measured
  study. Glassnode's liquidation heatmaps are industry material (a third-party source, not a fact about the market).

### Q5. Cheapest decisive observation for the size
The size is S(L, band) = |net forced trade in band| / depth(band), where the net forced trade is the sum of
liquidation fills in the band, on the side that must trade, after offsets, and depth is the resting size of the
book on the side that absorbs it, at the same time.

- **Data:**
  1. Liquidation fills for one coin over one window (node_fills_by_block, or a live userEvents recording), fields:
     time, coin, side, size, px, liquidation.method. Size: **not measured**.
  2. The L2 book at the same window (one archive snapshot per hour, or a live l2Book poll once per minute).
     Size: **not measured**. The live API response for ETH was returned in a single small JSON (the sample above
     shows 20-level structure; the count was not measured).
  3. Mark price at the same time (candles and the mark price in the funding data), to set the level L.
- **Calculation:** for each liquidation event, bin the fill size by distance from mark (0-0.5%, 0.5-1%, 1-2%).
  Divide the summed forced size in each bin by the book depth in that band (summed resting size within the same
  distance). Keep the ratio, and stop if it is below 0.5% (lab rule, L052, L053).
- **Size in MB:** not measured. The S3 bucket listing returned 403 from this session, so no object size was read.
  An estimate cannot be given without a file.
- **Cheapest observation:** one coin (ETH), one day with a known cascade (2025-10-10, 21:16-21:27 UTC), liquidation
  fills from the node fills archive if the file is reachable with requester pays, and the L2 snapshot for that hour.
  Compute the ratio per band. If the ratio is below 0.5% in every band, P1 stops at its first rung.
- **Kill result:** the ratio stays below 0.5% in every band for the event hour and its neighbours.

## 4. Weakest links
- S3 listing and object sizes were not reached (403). Every "not found" for the archive is a claim about the
  documentation page, not about the bucket.
- The liquidation flag: the docs show a field, the fill-level field set in the archive was not checked.
- Quotes from the Hyperliquid pages came through a summariser. Re-check each C-row on the page before use.
- The arXiv window (21:16-21:27 UTC) and $2.103B total come from a search summary, not the fetched abstract.
- No Hyperliquid liquidation record is held locally. Everything in section 3 is a plan, not a measurement.
- Assumed: per-user positions can be gathered from node fills and clearinghouseState calls. Not tested.
