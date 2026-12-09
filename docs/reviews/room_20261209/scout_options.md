# Scout: crypto options plumbing (room 2026-12-09, family: options)

Scout for the breadth sweep. Not a decision. Numbers are quoted with path:line or marked "assumed". No Kraken, Hyperliquid,
Deribit, Bitfinex or Binance price or funding data after 2026-11-18 was fetched. Scratch: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/sweep1209/opt/`.

## 0. What the lab already has (searched first)

Searches: `scripts/seen_rounds.py --pages` for "expiry", "settlement", "option vault", "dual investment", "GEX",
"volatility risk premium", "fixing"; grep of `registry/methods.csv` and `docs/reviews/open_questions.md` for option,
vault, structured, dual, auction, BRR; `docs/methods/gex.md` headings and ladder.

- **Expiry and settlement windows:** covered. R289 (Deribit Friday 07:30-08:00 UTC, NULL) and R296 (`charm_expiry_v1`,
  NULL). `docs/reviews/room_20261130/scout_settlement.md` already did the cross-venue settlement table (CF, OKX, Deribit,
  Binance, Bybit, CME) and a 93-day OKX-Deribit gap of +0.14 bp mean (section 3). Its own size check: 0.3 bp against
  3-9 bp per side, so no trade. Registry: M303 TESTED (`registry/methods.csv:275`), M304 ETF fixing hour QUEUED (`:276`),
  M309 TESTED (`:281`), M317 TESTED (`:289`), M175 and M289 recorders unread (`:176`, `:261`).
- **Vol selling on a schedule:** covered. R408 abandoned; R409 (`registry/rounds.csv:195`) gross +44.0 bp/wk, net
  -12.2 bp/wk BTC (NW t -1.27, 295 weeks), as quoted in `docs/reviews/room_20261203/scout_option_flows.md` from
  `experiments/vrpsell_v2/FINDINGS.md:71`; R410 cost levers NULL; R411 DVOL minus realized vol, a measurement (+8.15
  vol points BTC, shrinking in 2024-26).
- **Dealer hedging and GEX:** covered at 5 rungs (`docs/methods/gex.md` section 4: R292, R295, R296, R416, R538, R539,
  R540, all NULL). Ladder rungs g (hedging venue: Deribit futures and perp), h, i, j, k, l, m, n are **open** (section 5).
- **Option vaults:** the only hit is `docs/reviews/room_20261203/scout_option_flows.md` card 4 (Deribit and on-chain
  weekly covered-call vaults), which found no primary vault document and ranked it low. The `Ribbon` hit in
  `registry/methods.csv:116` is the moving-average "ribbon" indicator (M115), not a vault. Lab vault tests are DeFi
  liquidity vaults only: R446 (HLP and LLP, stops only), R450 (Hyperliquid user vaults, -23.2%/yr), M285.
- **Dual investment and structured notes:** nothing found. `seen_rounds.py --pages "dual investment"` returned no
  hits; a grep of all of `docs/`, `registry/` and `research/` for "Dual Investment" and "structured note" returned
  none ("dual" matches only "dual momentum", `docs/reviews/room_20261201/miss_151_a.md:100`).
- **Thetanuts, Opyn, Rysk, Lyra:** nothing found in the lab (grep over `docs/`, `registry/`, `research/`).
- **Venue reach:** `docs/reviews/room_20261126b/scout_listing.md:4` lists the venues a French client can reach as
  "Hyperliquid (core and xyz/trade.xyz HIP-3), Aevo", and says "Binance is geo-blocked from this". Aevo's docs gave
  "None found" for its rules (`scout_listing.md:45`).

## 1. Primary sources fetched today (rules only, no prices)

| Source | What it says (quoted) | Fetched |
|---|---|---|
| Ribbon Finance docs, https://docs.ribbon.finance/ | "a Theta vault … sell[s] European options with weekly expiration. The sale value of these options, or 'premium,' is set through auctions and determines the vault return." | HTTP 200, 401 KB |
| Ribbon docs, DAO vaults | DAO vaults choose a "Strike Selection Methodology" and a "Tenor"; premium currency can be USDC or ETH | HTTP 200 |
| Rysk docs, https://docs.rysk.finance/ | "Counterparties bid in a fast on-chain auction and the best bid is selected." "if the strike is not reached the collateral is returned, and if it is reached the collateral is exchanged at the strike price." V8 "writes, settles and rolls positions at each expiry without user action" | HTTP 200, 407 KB |
| Thetanuts docs, https://docs.thetanuts.finance/ | Fetched; no rule text extracted yet (product pages are in subpages not reached) | HTTP 200, 438 KB |
| Lyra docs, https://docs.lyra.finance/ | API index only (`public/get_option_settlement_prices` listed); no rule text | HTTP 200, 234 KB |
| Binance Dual Investment FAQ (two URLs) | HTTP 202, empty body | not read |
| OKX dual-investment help (two URLs) | HTTP 404 | not read |
| Bybit dual-asset help (two URLs) | HTTP 403 | not read |

Not reached: the exact expiry clock of Ribbon and Rysk (their weekly-cycle subpages are not in the pages fetched), and any
dual-investment rule text. I did not bypass the Binance 202 or the Bybit 403.

## 2. Candidate questions

### C1. Retail dual-currency products: does the quoted yield beat the fair price of the option the client sells?
- **Question.** A dual-currency product has the client sell a cash-secured option (a fixed strike, a fixed tenor, an
  advertised APY). Does the advertised APY exceed the fair premium of that same option (Black-76 at the matched
  strike and tenor, on the venue's own IV or Deribit IV), net of the probability that the strike is crossed and the
  deposit converts?
- **Mechanism (who must trade, the rule).** The platform takes the other side and hedges its net book. Its hedge trades
  the spot or a perp at its own times and prices. Nothing in the product forces the platform to pay a fair premium: the
  spread between the advertised APY and fair value is the platform's margin, and it is set by its own pricing desk. That
  makes this an edge only if the platform pays above fair. The primary product terms were not reached (section 1), so the
  rule above is my reading of the product type, not a quote. **Unverified.**
- **Barrier.** The platform's own risk limits and its product caps. Unverified.
- **Lab's prior.** Nothing on this family. The nearest lab result is R409 (sold weekly ATM straddles, net -12.2 bp/wk), which
  means a seller's gross premium above fair was not enough after hedging costs.
- **Data needed.** (a) The product's advertised APY and its strike and tenor history, from the venue's public product
  list (not fetched; the Binance FAQ is blocked from here). (b) Fair value: Deribit option IV at the matched strike and
  tenor, from `data/deribit_trades/BTC` (blocks and flow, 2016-11 to 2026-09; the trade-IV field is used by M174 per
  `registry/methods.csv:175`).
- **Cheapest decisive observation.** One product, one tenor: the APY history against the Black-76 price of the same
  strike on the same day, using Deribit's trade IV. Count the share of product-weeks where APY is above fair.
- **Fermi size (assumed).** For a 2,000 EUR stake at an advertised yield of 8-20% a year (assumed; no product read):
  gross 160-400 EUR a year, against 111 EUR a year at 5.55% cash (2,000 × 5.55%). The conversion loss is not sized.
  Market size: not sized (no product caps read).
- **Reach for the owner.** Binance is geo-blocked from the owner's access list (`scout_listing.md:4`). The product is
  therefore not reachable unless an EU-accessible platform offers the same structure. Not checked.
- **Kill.** The fair premium at the matched strike is at or above the APY in at least 80% of product-weeks, or APY net
  of the conversion loss is below 5.55% a year.

### C2. Which venue hedges the crypto options book? Five GEX nulls may have been read on the wrong venue
- **Question.** The crypto dealer-flow tests (R292, R295, R296, R416, R538) read the Binance perp as the hedge venue. If
  the makers' hedge is on Deribit's own futures, do the flow-GEX signals show up on Deribit futures and not on the perp?
- **Mechanism.** The makers (dealers) must delta-hedge their option book, and the hedge is a trade on the venue where they
  quote. Alexander and Imeraj (Quant. Finance 2023) report that Deribit's market makers "only use the Deribit futures
  platform" for delta hedging. The source is a private remark that no one can check (`docs/methods/gex.md` section 2).
  Rule: Deribit options settle on a 30-minute TWAP of the index at 07:30-08:00 UTC (`scout_settlement.md`, Deribit
  support pages, 403 to my fetch; snippet only). **Primary quote for the hedge venue: not verified**, only the private
  remark.
- **Barrier.** The makers' own choice of hedge venue, and its fee tier. Unverified.
- **Lab's prior.** `docs/methods/gex.md` section 5 rung g: "Deribit public trades for BTC/ETH futures (not held) — open."
  Section 6: "If so, the crypto tests (R292, R295, R296, R416, R538) read Binance, which is not the venue where the hedge
  trades."
- **Data needed.** Deribit dated and perpetual futures trades, public history (`history.deribit.com` is the source of
  `data/deribit_trades/provenance.json`, `source` field), **before 2026-11-18 only**. Held: `data/deribit_trades/BTC/`
  (options blocks and flow); `data/deribit_perp_trades/` (perps). I did not confirm that the held perp folder holds dated
  futures; it likely does not (the dossier says not held).
- **Cheapest decisive observation.** Pull Deribit BTC futures trades for the same windows as R296 (Friday 07:30-10:00 UTC)
  and R540 (5-minute, 00:00 UTC), 2023-2026. Test the flow-GEX signal on the futures leg, then compare with the perp leg
  on the same days.
- **Fermi size (assumed).** Not sized here: futures volume is not held. The venue is the whole question.
- **Value.** Corrects the venue of five NULLs. If the futures leg shows the effect, the lab's whole GEX ladder is reopened at
  rung g. If it does not, rung g closes and the GEX family is closed on the hedge venue as well.
- **Kill.** The flow-GEX signal is null on the futures leg in the same windows, or the futures leg matches the perp leg
  within the placebo's error.

### C3. On-chain weekly option vaults: the auction sets the premium. Does the premium beat fair value net of fees?
- **Question.** A weekly on-chain vault sells European options through an auction or RFQ (Ribbon: "set through auctions";
  Rysk: "the best bid is selected"). Is the clearing premium above Deribit's fair value at the matched strike and tenor,
  net of the vault's fees and the hedge the bidder runs?
- **Mechanism.** The vault must sell each week at the auction price; the bidder (a market maker) must hedge its long option
  with its own flow. The premium is the vault's income and the bidder's cost. The edge exists only if the clearing price
  is above fair. This is the same flow as R409 (weekly sold options, Friday 08:00 UTC expiry on Deribit) on a different
  price-setting rule, so R409's net (-12.2 bp/wk) is the lab's prior on the gross.
- **Barrier.** The auction's bidders and the vault's own contract. Rysk states collateral "remains locked in Rysk smart
  contracts" and "no rehypothecation"; it is fully collateralized, so the vault cannot lever.
- **Lab's prior.** R409 (`registry/rounds.csv:195`) and R410 (cost levers, NULL). The vault edge is the same gross R409 had,
  minus the vault fee.
- **Data needed.** Auction or RFQ clearing results (on-chain; not fetched). Fair value: Deribit IV as in C1. Reach: Aevo
  is on the owner's list (`scout_listing.md:4`) but its rules were "None found" (`scout_listing.md:45`), so Aevo is not
  yet a data source.
- **Cheapest decisive observation.** One vault's weekly clearing premiums against the Deribit mid-implied for the matched
  strike, over the last 12 months, plus the vault's fee. Count the weeks where the net premium is above fair.
- **Fermi size (assumed; lab's own numbers quoted).** R409's gross +44.0 bp/wk (`scout_option_flows.md`, quoting
  `experiments/vrpsell_v2/FINDINGS.md:71`) times 52 weeks is about 23% a year gross, or about 458 EUR a year on 2,000 EUR,
  before hedge cost. Net after R409's hedge cost: -12.2 bp/wk, about -6% a year, or about -127 EUR a year. A vault edge
  would be the same gross less its fee (assumed 0-2% a year). Market size: not sized (no vault TVL read).
- **Kill.** The clearing premium is at or below Deribit mid-implied at the matched strike in most weeks, or net of fees
  below cash (5.55%).

## 3. Gate (not a candidate): the EU retail reach of US covered-call ETFs
Card 1 and 2 of `docs/reviews/room_20261203/scout_option_flows.md` (BAGY, BITY and the Cboe ATM buy-write indices) have
the payer right, but the owner cannot buy US-listed ETFs without a US broker. I did not check the EU rules (PRIIPs KID,
UCITS status) against a primary source. Before any of them is sized for a French client, that check comes first.

## 4. Ranking (value x probability / cost)

1. **C2** (hedge venue, Deribit futures). Value high for the lab (five NULLs reread on the right venue). Probability low:
   the options family has 0 passes in 14 decided tests (`docs/reviews/room_20261203/scout_option_flows.md`, from
   `scripts/base_rates.py`). Cost moderate (one public pull, before 2026-11-18).
2. **C3** (on-chain weekly vaults). Value small for a 2,000 EUR stake (R409 net negative). Probability low by the R409 prior.
   Cost low to read the clearing data. Reachable through Aevo only if its rules are verified.
3. **C1** (dual-currency products). Value would be the highest for the stake in euros, but the owner cannot reach
   Binance (geo-blocked), and no product rule was read. Cost high: the product data is not reachable from here.

## 5. What I could not check (weakest links)
- No dual-investment rule text: Binance 202, OKX 404, Bybit 403. C1 is a reading of the product type, not a quote.
- Exact Ribbon and Rysk expiry clocks: the weekly-cycle subpages were not in the fetched pages.
- Deribit's own futures settlement and hedge-venue text: Deribit support pages return 403 (snippets only, as in scout_settlement).
- No clearing or auction data for any vault was fetched. No fee schedule was read.
- The "Deribit makers hedge on Deribit futures" claim rests on one private remark (`docs/methods/gex.md` section 2).
- I did not check whether dated Deribit futures trades are in any held folder beyond the dossier's "not held".
