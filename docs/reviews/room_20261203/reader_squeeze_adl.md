# Reader report: squeeze and auto-deleveraging (ADL) risk of a two-venue perp carry pair

Room 20261203, reader: squeeze_adl. Accessed 2026-12-03. Scratch and fetched-quote file:
/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203b/reader_squeeze_adl/corpus/quotes_fetched_2026-12-03.txt

**Quote provenance.** Every quote below was returned by a summarising web-fetch tool, not copied from raw HTML.
They are near-verbatim but not byte-checked. The mechanical `verify_citations.py` pass should be run on them before
any rule moves on them. Where I could only see a search snippet, or a secondary source, I say so.

## What I read

| Source | URL | Accessed | Status |
|---|---|---|---|
| Hyperliquid docs: liquidations | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations | 2026-12-03 | fetched |
| Hyperliquid docs: auto-deleveraging | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/auto-deleveraging | 2026-12-03 | fetched |
| Binance FAQ: Auto-Deleveraging | https://www.binance.com/en/support/faq/360033525471 | 2026-12-03 | fetched |
| Binance FAQ: Futures Insurance Funds | https://www.binance.com/en/support/faq/360033525371 | 2026-12-03 | fetched |
| Binance FAQ: Leverage and Margin USD-M | https://www.binance.com/en/support/faq/360033162192 | 2026-12-03 | fetched (liquidation trigger only) |
| Gate help: ADL | https://www.gate.com/help/futures/futures-logic/22082 | 2026-12-03 | fetched |
| Gate help: liquidation (22081) | https://www.gate.com/help/futures/futures-logic/22081 | 2026-12-03 | HTTP 403, not read |
| Kraken Derivatives liquidation FAQ (Multi-M) | https://support.kraken.com/au/articles/4402283092244-Liquidation-FAQ | 2026-12-03 | fetched (Kraken Derivatives, not Kraken Futures) |
| Deribit LSP API guide | https://docs.deribit.com/articles/lsp-api-guide | 2026-12-03 | fetched |
| Deribit help: Insurance Fund, Risk Management | https://support.deribit.com/hc/en-us/articles/25944777576477 , .../25944721613341 | 2026-12-03 | HTTP 403, not read |
| Coinbase derivatives liquidations (Deribit-based product) | https://help.coinbase.com/en/coinbase/derivatives/global-derivatives-liquidations | 2026-12-03 | fetched, secondary for Deribit |
| Bitfinex help center / derivatives | https://support.bitfinex.com | 2026-12-03 | HTTP 403, nothing found |
| Chitra, "Autodeleveraging: Impossibilities and Optimization", arXiv:2512.01112v3 | https://arxiv.org/html/2512.01112v3 | 2026-12-03 | fetched (three chunks) |
| Chitra et al., "Autodeleveraging as Online Learning", arXiv:2602.15182v1 | https://arxiv.org/pdf/2602.15182.pdf | 2026-12-03 | PDF body unreadable, metadata only |
| The Block, Binance compensation (2025-10-11) | https://www.theblock.co/post/374278/binance-to-compensate-some-users-after-several-markets-depeg-there-are-no-excuses | 2026-12-03 | fetched, news (index only) |
| Binance/Oct 10 timestamp "21:20 and 21:21" | search snippet only (Yahoo/Decrypt syndication) | 2026-12-03 | not fetched |
| Baumgartner, Guettler & Kim (2022), Binance 19 May 2021 | search snippet only | 2026-12-03 | not fetched |

## Part 1. The rules

| Venue | Liquidation rule | ADL rule and ranking | Price at which the ADL'd position is closed | Source and quote |
|---|---|---|---|---|
| Hyperliquid | Market orders to the book first; partial: "only 20% of the position will be sent as a market liquidation order to the book" (positions above 100k USDC). Backstop: "a backstop liquidation happens through the liquidator vault"; cross positions "transferred to the liquidator". Maintenance margin "half of the initial margin at max leverage", between 1.25% (40x) and 16.7% (3x). | Triggers when "a user's account value or isolated position value becomes negative". Opposite-side users "ranked by unrealized pnl and leverage used"; sorting index "(mark_price / entry_price) * (notional_position / account_value)". Backstop positions get "no special treatment in the ADL queue logic". No insurance fund described. | "closed at the previous mark price against the now underwater user" | liquidations and auto-deleveraging pages above |
| Binance USD-M | Maintenance margin = "Notional Position Value * Maintenance Margin Rate - Maintenance Amount" (tiered); "failure to meet the requirements relating to Maintenance Margin may result in liquidation." Partial/full steps not found on a fetched page. | ADL is "the final step in the liquidation process", used when insurance funds cannot take a bankrupt position. Ranking for profitable positions: "PNL Percentage * Effective Leverage", with PnL% = "Unrealized Profit/abs (Position Notional)" and "Effective Leverage = abs(Position Notional) / (Account Balance + Unrealized Profit)". | "The profitable futures position will be closed at the Bankruptcy Price of the liquidated order" | Binance FAQ 360033525471, 360033162192 above |
| Gate futures | Not read (22081 blocked). Trigger for ADL: "liquidated due to insufficient margin". | Profitable: "Ranking Score = Return % / MMR"; losing: "Ranking Score = Return % × MMR". Same formulas in "the isolated margin mode" and "the cross margin mode". Positions with "MMR below 100%" excluded. Partial ADL: "the remaining portion is re-ranked for ADL". | "forcibly matched with the liquidated position at its bankruptcy price" | gate.com 22082 above |
| Kraken (Derivatives, Multi-M) | "A liquidation is triggered when the portfolio value of a derivatives margin wallet falls below the maintenance margin". Partial: "a percentage of the position(s) will be liquidated"; full: "the entire position will enter the liquidation process". Who executes: not stated. | Not found. The page does not mention ADL or an insurance fund. The legacy Kraken Futures Instant Margining page (not fetched, snippet only) describes assignment to a liquidity provider as a "backstop of liquidity". | Not found | Kraken FAQ above (Kraken Derivatives; not Kraken Futures international) |
| Deribit | Incremental. Via the LSP guide: "Deribit first attempts to transfer the liquidated position directly to one or more designated" LSP participants; otherwise "handed off to the standard, order-book-based liquidation engine". Coinbase mirror: "submits orders to the secondary market at the bankruptcy price" and "the insurance fund will take over the remaining unfilled amount" (secondary, Deribit-based product). | ADL only after LSP: "Only if no LSP participant has capacity does the position fall back to ADL". Profit/leverage ranking: not verified (Deribit help pages blocked). | Not the bankruptcy price. The LSP guide: "the instrument's reference price, adjusted against the liquidated/deleveraged position by a small spread"; "A short position transfers above the reference price, a long position transfers below it." | docs.deribit.com LSP guide; Coinbase page |
| Bitfinex derivatives | Not found. | Not found. | Not found. | support.bitfinex.com returned HTTP 403; search returned nothing Bitfinex-specific. |

**Notes to Part 1.**

- **Netting (c).** None of the fetched pages says anything about netting against another venue. Within a venue:
  - Hyperliquid liquidation moves "cross positions and cross margin" to the liquidator, so cross margin is per-account on that venue.
  - Gate states the same ADL formulas apply to "the isolated margin mode" and "the cross margin mode".
  - Deribit's portfolio-margin description (Coinbase mirror) says hedges "can stay open after liquidation stops".
  - Kraken notes isolated positions "will not be directly affected" if equity still covers both margin requirements.
  - The fetched Binance pages do not state whether cross positions in different symbols net.
  - No venue document I could read mentions another venue.
- **ADL price differs by venue.** Hyperliquid closes at the previous mark, Binance and Gate at the bankruptcy price, and Deribit at a transfer price near the reference price. This matters for the size of the hit. The lab must not assume one closure price across venues.
- **Insurance fund.** Binance says its funds cover "Any losses arising from a Bankrupt Position", but not ordinary trader losses. Hyperliquid's docs describe no insurance fund, only the liquidator vault. Kraken's Multi-M page does not mention one.

## Part 2. The events

**10 October 2025 (best primary source: arXiv:2512.01112v3, Chitra, not a venue post-mortem).**

- Liquidated notional: "ADL was used repeatedly to close $2.1 billion of positions in 12 minutes" (abstract). Section 9.1: "a 12-minute window (21:16–21:27 UTC) with $2,103,111,431 in liquidations across roughly 160 assets."
- Hyperliquid ADL count: "at least 40 recorded ADL events on Hyperliquid in a 10-minute period" (§1, start "at 10:21:00 UTC"). Footnote 4: "34,983 individual ADL executions across 19,337 distinct wallets and 162 tickers." The paper aggregates these into 5-second-gap waves; §9.1 gives T=16 waves for the window.
- Realized deficit (the amount ADL had to cover): "∑tDt≈$100.1M". Stylized queue overshoot: "$653.6M in equity dollars" (a model construct, not a measured close).
- Binance ADL count: not measured. The paper says "the account-level data for Binance's usage of ADL is not public." Its "Binance overutilized ADL far more than Hyperliquid" is a model-based comparison claim, not a count.
- Distance from mark for hit positions: not reported in the paper. The only price figures are stylized examples (9% trigger, 12% drop).
- Time conflict: §1 says "10:21:00 UTC", while §9.1 says "21:16–21:27 UTC". The second matches the Binance window and is likely correct, so the first is probably a typo. Not resolved.
- Secondary, unverified (search snippets, not read): an infographic reports "$641 million was force-sold at 21:19 UTC", with "$576 million absorbed off-book by the backstop and about $64 million sent to the order book". A news item says Hyperliquid had "over $10 billion" forced-closed (Substack, unclear method). The founder says ADL "generated hundreds of millions in net gains" for users. These figures conflict with each other and with the paper; treat them as leads only.
- Binance: compensation of about $283M was paid to users with futures, margin or loan collateral in USDe, BNSOL or WBETH "impacted by the depeg between 2025-10-10 21:36 and 22:16 (UTC)" (The Block). The compensation formula is "the difference between the market price at 2025-10-11 00:00 (UTC) and … liquidation price". The Block quotes Binance's own statement that "losses resulting from market fluctuations and unrealized profits are not eligible for compensation". The search snippet (not fetched) says Binance placed the price low at "21:20 and 21:21 (UTC)".

**19 May 2021 and 12 March 2020 (weak; no primary ADL counts found).**

- 19 May 2021: Baumgartner, Guettler & Kim (2022), "Bitcoin Flash Crash on May 19, 2021: What did really happen on Binance?", uses "73 million Bitcoin futures transactions" and finds a 40-minute gap in transaction-level reporting. It is about reporting, not ADL. Found only as a snippet; not read.
- 12 March 2020: the BitMEX ADL claim is disputed. BitMEX says "ADL was completely prevented" through its insurance fund. A Binance-hosted piece says ADL "began assigning losing positions directly to counterparties". CoinShares puts BitMEX sell liquidations at "$863m and $798m" on 12 and 13 March. Coin Metrics: BTC from "$5,800 to a low of $3,900". All secondary.

## Part 3. Inference for a carry pair (my reasoning, not a source)

The carry pair is long on venue A and short on venue B, each margined separately. In a cascade the two legs behave differently. The loser on one venue can be liquidated while the winner's gain sits as unrealized PnL on the other venue. Nothing moves that gain across venues in time.

**Scenario (i): losing leg liquidated while the winner's gain sits on the other venue.**

- Likelihood is set by the loser's distance to its liquidation price, the maintenance margin rate and the liquidation mode. Hyperliquid's takeover of the whole cross account ("the trader's cross positions and cross margin are all transferred to the liquidator") makes a loss on cross margin total on that venue. Binance's bankruptcy-price close with an insurance fund absorbs the gap, but the trader still loses the margin.
- Gap risk is largest where liquidation moves in one step. Hyperliquid's market-order-first rule and 20% partial are more graduated; the Deribit LSP route tries a transfer before the book.
- The pair's protection is the time it takes to move collateral. This is a parameter, not a venue rule.

**Scenario (ii): the winning leg is auto-deleveraged, leaving the other leg unhedged.**

- Likelihood depends on rank. Binance and Hyperliquid rank by PnL times leverage (Binance: "PNL Percentage * Effective Leverage"; Hyperliquid: "(mark_price / entry_price) * (notional_position / account_value)"). A hedge leg that is profitable and carries high notional against its equity ranks early.
- Gate's profitable-side score, "Return % / MMR", falls with leverage, so a low-leverage winning leg ranks lower there. Gate is therefore less likely to hit a low-leverage hedge leg than Binance or Hyperliquid, on its formula alone.
- Deribit's LSP-first rule should reduce ADL on its own winning leg, but only where an LSP participant has capacity. The capacity is not measured.
- Closing price differs: Hyperliquid closes at the previous mark, so the winner keeps profit only up to that point. Binance and Gate close at the bankruptcy price. The sign of the difference from the mark depends on side, and I did not verify it.

**Venue ranking (inference, from the rules above):**

- Liquidation step-risk: highest on Hyperliquid's backstop cross transfer, and on any venue with a single-step bankruptcy close.
- ADL on a winning hedge leg: highest on Binance and Hyperliquid, where profit and leverage (or notional over equity) drive rank. Lower on Gate for low-leverage legs. Deribit depends on LSP capacity.
- Venues with no rule read: Kraken Futures and Bitfinex. These cannot be ranked.

**What the lab must measure, and from which data.**

| Scenario | Parameter | Data needed |
|---|---|---|
| (i) | Adverse move from entry to liquidation price on venue A at leverage L: about (1/L − MM(L)) for isolated; MM rate from each venue's tier table | Venue mark-price highs and lows per leg (1-minute or finer), tier tables, entry prices, and the collateral-transfer lag in hours |
| (i) | Frequency that the loser's adverse move exceeds that distance within the transfer lag | Same as above, plus the 10 Oct 2025 and 2021, 2020 windows |
| (ii) | Winner's percentile in each venue's ADL score (Binance PnL% × effective leverage; Gate Return%/MMR; Hyperliquid (mark/entry)×(notional/account)) | Own position PnL, equity and leverage per venue; venue ADL-score formulas. The queue itself is not public. |
| (ii) | Gap between the ADL close price and the mark at the ADL timestamp | Venue trade tape around ADL events; the paper's wave data where available |
| both | Cross-venue collateral lag and whether either venue's margin is ever netted | Venue withdrawal and deposit timings; the rule that the lab's reading of Brunnermeier-Pedersen (2009) "margins on two venues do not net" should be checked against the paper itself (not done here) |

A sizing tool that models only closure hazard (stake_kelly.py) misses both scenarios. A squeeze state would need the loser's liquidation distance at leverage L, and an ADL-probability term keyed to the winner's rank.

## What I could not find

- Bitfinex derivatives: no ADL or liquidation documentation fetched (support site HTTP 403; search returned nothing).
- Kraken Futures (international): ADL rule and maintenance margin not found. The Kraken page I read is for Kraken Derivatives (US, Multi-M).
- Deribit's own insurance-fund and risk pages: blocked (HTTP 403). The ADL ranking for profitable positions on Deribit is unverified. The insurance-fund description rests on a search summary.
- Binance USD-M partial-liquidation steps: not found on a fetched page. Binance's Oct 10 post itself was not read; only The Block's quotation was.
- Gate liquidation page (22081): blocked.
- Hyperliquid's own written post-mortem of 10 October: none found. Founder statements are via news.
- Price distance of hit positions from mark on 10 October: not in the arXiv paper, not in any fetched primary source.
- Binance's ADL count on 10 October: not public per the paper.
- arXiv:2602.15182: PDF body unreadable; no measured content used.
- Baumgartner et al. (2022) and the 2020 BitMEX ADL dispute: snippets only.
- Time inconsistency within arXiv:2512.01112v3 (10:21 UTC vs 21:16–21:27 UTC) is not resolved.
- The Deribit and Coinbase liquidation descriptions rest on a mirror page. Coinbase's page may describe a different product.
