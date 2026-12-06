# Web research: outcome markets, tokenized stocks, tokenized treasuries (room 2026-12-04)

Scope: read-only web research and three public read-only API calls (Hyperliquid `/info`). No orders, accounts, credentials,
purchases, paywall bypass, or French-IP tests. Fetched 2026-12-06 (sandbox clock). Quotes are under 25 words; everything
else is paraphrase. Not legal or tax advice. `[S]` marks a secondary source (news, aggregator, blog); `[P]` a primary page.
Files read first: `docs/reviews/open_questions.md` (W1, row at line 27), `mechanism_map.md`, `december_decision_20261125.md`
(including the 12-03 addenda), plus `room_20261125d/scout_prediction.md`, `room_20261130/scout_tokenized_stocks.md`,
`room_20261203/scout_defi_rates.md` to avoid repeating them.

One correction to the brief: `docs/DIRECTION.md` contains no Polymarket, Kalshi or France line (grep, case-insensitive).
The owner-access note lives in `docs/LEADS.md:104`, `docs/LESSONS.md:675` and `research/intake/cards/SRC1103-028.md`. I
re-checked it against live pages below.

## 0. Bottom line

- **Best expected euros on this axis: HIP-4 (Hyperliquid) daily crypto binaries, maker side, about €500/yr at P 0.15.** That is
  the only candidate above the lab's own stake-1 estimate (€40-50/yr, `december_decision_20261125.md` §1), and it sits in a
  legal gray zone with 100% loss risk on thin books.
- **Everything on the tokenized-treasury axis (c) is worth under €60/yr at €2-10k.** The yield spreads are 0.3-1 point, not 10.
- **Tokenized stock price gaps are already inside costs** (Talos/Coin Metrics, June to 2 Nov 2026). W1 can now be run on
  public data, but a tradable edge for a French retail account is unlikely (P 0.08).
- **Kalshi and Polymarket structural biases (favourite-longshot, maker/taker) are real in the papers and closed to the owner.**
  Do not build a lane on them.

## 1. Access status for a French resident, checked today (do not assume)

| Venue or product | Status on 2026-12-06 | Evidence |
|---|---|---|
| Polymarket | **Blocked.** ANJ ordered French ISPs to block the site on 2026-07-16. The geoblock table lists FR as close-only (no new positions) on frontend and API. Polymarket is contesting the block in administrative court [S, Ouest-France, snippet only]. | [P] https://anj.fr/promotion-dune-offre-de-jeux-dargent-illegale-blocage-du-site-polymarket ; [P] https://docs.polymarket.com/api-reference/geoblock (fetched today; FR in "Regulatory-Restricted, Close-Only on Frontend and API") |
| Kalshi | **Restricted.** France is in the member-agreement restricted list; the ANJ says Kalshi also geoblocks. I could not open the agreement PDFs (fetch tool rejects PDF); the France line comes from the search-result text of the 11 Dec 2025 notice, the 16 Apr and 22 Jun 2026 notices only widen the clause, and the current agreement is dated 17 Jun 2026 and was not read. | [P] https://kalshi-public-docs.s3.amazonaws.com/regulatory/notices/Kalshi%20Exchange%20Notice%20(Updated%20Member%20Agreement)%20(11%20December%202025).pdf ; [P] https://anj.fr/plateformes-de-marches-de-prediction-des-sites-illegaux-en-france-qui-peuvent-presenter-des-risques ("Kalshi a également mis en place un tel dispositif") ; [P] https://help.kalshi.com/en/articles/14026044-can-i-trade-on-kalshi-from-outside-the-united-states |
| Hyperliquid HIP-4 outcomes | **Not blocked, not authorised.** France is not among the restrictions reported (US, Ontario, sanctioned areas) [S]. I could not read the primary terms (`app.hyperliquid.xyz/terms` returns almost nothing to my tool; the search snippet says no authority has approved the interface). I did not test access from France. | [S] https://www.datawallet.com/crypto/hyperliquid-supported-and-restricted-countries ; [P snippet] https://app.hyperliquid.xyz/terms |
| Limitless | Terms (updated 2026-09-15) exclude Russia, Belarus, Cuba, Iran, North Korea, Syria, Crimea/Donetsk/Luhansk; trading excluded for the US, "Republic of China", Ontario, Alberta. **France not named.** Operator is a Panama company; arbitration in Panama. | [P] https://docs.limitless.exchange/user-guide/terms-of-service |
| Myriad, Azuro | **Not verified.** Myriad's terms page returned empty to my tool (snippet confirms a "Restricted Person" list, content unread). Azuro is sportsbook infrastructure, which is the ANJ's gambling territory. | https://help.myriad.markets/myriad-terms-of-use ; https://azuro.org/ |
| Kraken xStocks (Backed) | **Reported available to EEA customers including France since 2026-08-18**, but Kraken's own French-locale page still says "Not available in the US, EEA" in its footer. Conflict stands. Kraken's EEA derivatives collateral table lists xStocks (SPYx, QQQx and others), which supports "available". | [S] https://tangem.com/en/news/investments/37826-kraken-unifies-us-stocks-xstocks-and-crypto-trading-in-europe/ ; [P] https://support.kraken.com/articles/collateral-currencies-eea ; [P] https://www.kraken.com/en-fr/xstocks ; [P] https://support.kraken.com/articles/anthropic-ipo-access ("Available in the EEA") |
| Ondo Stocks, USDY, OUSG | **Professional or qualified investors only in the EEA.** Ondo's legal page (lab scout, primary) and secondary sources agree. | `scout_tokenized_stocks.md` §1; [S] https://www.bitrue.com/blog/ondo-eea-access-tokenized-us-stocks ; [S] https://earnpark.com/en/posts/what-is-usdy-ondo/ |
| BUIDL | **Closed.** Qualified purchasers, $5M minimum. | [S] https://eco.com/support/en/articles/15254013-buidl-deep-dive-2026 |
| BENJI | Retail minimum reported at $20 [S]; EEA/France eligibility **not found**. A 21X (EU DLT venue) listing exists "on Franklin Templeton approval" for further jurisdictions. | [S] https://eco.com/support/en/articles/15254021-tokenized-treasury-kyc-requirements-2026-buidl-ousg-benji-access-tiers |
| Robinhood EU "Classic Stock Tokens" | Open to Robinhood Europe customers (all 30 EEA countries) but they are MiFID II derivative contracts held in the app. No on-chain price, cannot be moved. The newer Robinhood Chain Stock Tokens (Jersey) are open in 120+ countries excluding the US, Canada, UK, Switzerland, UAE; EEA status unclear and sources conflict. | [S] https://eco.com/support/en/articles/15083160-robinhood-tokenized-stocks-what-s-live-and-how-it-works ; [P] https://docs.robinhood.com/rhj/restricted-jurisdictions |
| Spiko EUTBL / USTBL | **Open and legally clean.** AMF-authorised UCITS money-market funds, tokenised, French sponsor. | [P] https://cdn.spiko.finance/legal_docs/EN/KID_EUTBL_EN.pdf ; https://www.spiko.io/spiko-euro |

**Regulatory frame that changed in 2026 (blunt):**
- **ESMA, 3 Jul 2026 (ESMA35-243228190-8148):** event contracts that are financial instruments are binary options under the
  existing national retail bans. Marketing, distribution or sale to retail is prohibited, and distribution to anyone needs an
  investment-firm licence. The duty falls on firms, not on the user. [P] https://www.esma.europa.eu/press-news/esma-news/esma-reminds-firms-existing-rules-and-obligations-under-binary-option-measures
  (the AMF relays it). A lawyer quoted by iGB says the scope reaches yes/no contracts on indices, FX, rates, commodities;
  crypto-price binaries are the most financial-looking and are not clearly outside it. [S] https://igamingbusiness.com/prediction-markets/esma-prediction-markets-free-ride-europe/
- **ANJ plus eight European gambling regulators (June 2026):** sports, politics and similar contracts are treated as illegal
  gambling; the ANJ fined-ad risk is €100,000 for advertising an unlicensed site. [P] https://anj.fr/declaration-de-9-regulateurs-de-jeux-dargent-europeens-allemagne-belgique-espagne-france-italie
- **What I did not find:** any text that sanctions an individual French user of an unlicensed DEX. I also did not find any that
  clears one. The lab's rule stands: geo-blocks are never worked around (`SRC1103-028.md` §2).
- **French tax treatment of outcome-contract gains and of token dividends (net of 30% US withholding) was not researched.** It
  changes every net figure below.

## 2. Ranking (P × €/yr ÷ hours)

| # | Candidate | P(real) | €/yr at €2-10k if real | Hours | Score | Access |
|---|---|---|---|---|---|---|
| 1 | C1 Idle-margin yield stack (HL supply rate vs tokenized T-bill vs Aave) | 0.90 | 25 | 3 | 7.5 | Open |
| 2 | A1 HIP-4 daily crypto binaries, maker side and settlement-window exits | 0.15 | 500 | 10 | 7.5 | Gray |
| 3 | B1 W1 refined: weekend token gap, xStocks vs perp and vs Monday open | 0.08 | 250 | 6 | 3.3 | Open for xStocks, closed for Ondo |
| 4 | C2 Spiko EUTBL as Morpho collateral, borrow EURCV | 0.15 | 60 | 4 | 2.3 | Open |
| 5 | B2 xStocks dividend multiplier lag around the ex-date | 0.08 | 150 | 6 | 2.0 | Open |
| 6 | A4 Limitless maker rebates on hourly/daily crypto markets | 0.05 | 150 | 8 | 0.9 | Gray |

P is my own estimate before any test, not a measurement. The euro column is a Fermi figure with the assumptions written under
each card. Rank 1 is cash management, not an edge; it is first because it is almost certain and cheap.

## 3. Candidates

### C1. Idle-margin yield stack (rank 1)
- **Rule and URL.**
  - Hyperliquid stablecoin borrow APY is 5% while utilisation is at or below 80%, then rises linearly to 100%. Suppliers
    get about borrow × utilisation × 90%. [S] https://blp.thankyoujeff.xyz/ (the page cites the official docs).
  - Live read of the public `/info` endpoint on 2026-12-06: USDC `supplyYearlyRate` **0.02546**, `borrowYearlyRate` 0.05,
    `utilization` 0.5659. Check: 0.05 × 0.5659 × 0.9 = 0.02547. No order, no key.
  - Tokenized T-bill sector 7-day APY 3.62% (6 Oct 2026) [S] https://eco.com/support/en/articles/15210582-top-tokenized-treasury-funds-2026-buidl-ousg-usdy-benji-compared ;
    BUIDL 3.70% over 30 days to 29 Oct [S] https://www.altrady.com/blog/cryptocurrency/blackrock-buidl-tokenized-treasury-2026 ;
    Aave USDC 4.41%, Compound USDC 5.27% on 12 Nov [S] https://altcoininvestor.com/weekly-yield-report-12-november-2026/ .
  - Kraken's EEA derivatives collateral page lists EUR and USD at 0% haircut, USDC 0.5%, EURC 1%, and no collateral interest
    on that page (not found). [P] https://support.kraken.com/articles/collateral-currencies-eea
- **Forced payer.** HL leveraged borrowers (portfolio-margin and manual USDC borrowers) pay the 5% floor. Above 80%
  utilisation the rate climbs steeply, so idle USDC collects convexity in leverage spikes.
- **Barrier.** None for the yield itself. The cost is account mode: the supply is automatic in portfolio-margin accounts and
  manual in standard or unified ones; whether the owner's stake account can be in that mode, and how it changes margin and
  ADL, was not checked. Tokenized T-bills cannot be posted as margin at HL or Kraken (not in Kraken's list).
- **French access.** Open (HL: gray, see §1; Spiko: clean).
- **Capacity.** Stake 1 is €2,000 with about half idle: €1,000 × (3.6% − 2.55%) is about €10/yr over HL's own supply rate,
  about €36 over 0%. At €10k, €50-180. Central estimate €25.
- **Data.** `POST https://api.hyperliquid.xyz/info {"type":"allBorrowLendReserveStates"}` is live only. History needs a
  recorder from now. Aave/Spiko yields from their public pages.
- **Cheapest falsification.** Log the HL USDC supply rate and utilisation hourly for 30 days (a one-hour script). Compare the
  average with the tokenized T-bill 7-day yield.
- **Kill.** After the 31.4% flat tax and any transfer cost, the gain is under €20/yr at the stake size, or the portfolio-margin
  mode raises liquidation risk on the Kraken/HL book. Then leave the cash where it is.
- **P 0.90. Hours 3.**

### A1. HIP-4 daily crypto binaries: maker side and settlement-window exits (rank 2)
- **Exact rule and URLs.**
  - Settlement: the contract pays YES if the linear interpolation between the two HyperCore mark-price updates around the
    settlement time is at or above the target. Recurring series: daily at 06:00 UTC (also 15-minute bucket series).
    [P] https://hyperliquid.gitbook.io/hyperliquid-docs/trading/contract-specifications.md
  - Fees: outcome trading charges fees only on closing or settling, "not when opening". No maker rebates. Deployer markets at
    fee scale 1.0 pay twice the spot rate. [P] https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md ;
    [S] https://docs.chainstack.com/docs/hyperliquid-hip4-outcome-markets-trading . The public `userFees` call for a zero-volume
    address returned spot taker 0.0007 and maker 0.0004, so fees are 4-7 bp, small next to the spread.
  - Question structure: exactly one outcome of a question settles YES; `mergeQuestion` and `negateOutcome` let a holder of a
    full set redeem USDC before settlement. [P] https://hyperliquid.gitbook.io/hyperliquid-docs/hyperliquid-improvement-proposals-hips/hip-4-outcome-markets.md
- **Forced payer.** Takers crossing wide, thin books; and holders of the losing side who must exit late, when makers pull depth
  from that side (Arrakis, first two weeks: depth piles on the winning side, the losing side thins). [S] https://arrakis.finance/blog/hip-4
  - Snapshot I took on 2026-12-06 08:40 UTC (2.7 h after the 06:00 settlement), via `l2Book`:

    | Market (strike) | Best bid / ask | Spread | Top-3-level depth, bid / ask |
    |---|---|---|---|
    | BTC daily (43,974; spot 43,964) | 0.48279 / 0.49334 | 1.1 c | $340 / $668 |
    | ETH daily | 0.52707 / 0.55989 | 3.3 c | $2.5k / $1.5k |
    | SOL daily | 0.52525 / 0.55748 | 3.2 c | $3.0k / $4.0k |
    | HYPE daily (59.168; mark 60.35) | 0.62021 / 0.69015 | 7.0 c | $3.3k / $4.6k |

    The BTC mid (0.488) is within about 1 c of a rough at-the-money fair value; the HYPE mid (0.655) is close to a lognormal
    value at about 4.5% daily volatility (my rough number, not measured). One snapshot is an anecdote, not a test. It says the
    spread, not a mispricing, is the visible cost. The 3-outcome bucket question (outcomes 60727-60729) had no book yet.
  - Arrakis (May 2026, 2 weeks): mean spread 360 bp, median 53 bp; a $1k trade took 2% slippage on the worst day; no
    institutional market maker found; algorithmic wallets 6% of wallets and 49% of volume; stat-arb taker wallets all above 50%
    positive 5-minute markout. It also reports HIP-4 prices 4-5x further from a Deribit-implied digital than Polymarket or
    Kalshi, with no sign or size given. [S] https://arrakis.finance/blog/hip-4
  - Volume: $158M in the 30 days to 17 Nov, $100M in November. [S] https://www.blocmates.com/articles/a-deep-dive-into-outcome-hip-4-prediction-markets-on-hyperliquid
- **Why the Kalshi maker/taker result is only a prior.** Bürgi, Deng, Whelan find makers earn more than takers and both show a
  favourite-longshot pattern [S] https://www.ifo.de/en/cesifo/publications/2026/working-paper/makers-and-takers-economics-kalshi-prediction-market ;
  Becker reports takers −1.12% and makers +1.12% a trade [S] https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7217640 (page 403 to my tool; figure from the
  search result). Both are Kalshi data, closed to the owner, and Kalshi has maker-friendly fees; HIP-4 has no rebates and has
  fast stat-arb takers.
- **Barrier.** No professional market maker yet (as of May). The real barrier for the owner is legal (§1), plus 500,000 HYPE to
  deploy own markets (not needed for trading). The 06:00 settle uses one interpolated mark, not a TWAP; the mark is a median
  of oracle-based and CEX-perp prices (`mechanism_map.md`, mark price row), which blunts single-venue manipulation. Settlement
  manipulation harms liquidity takers on contracts that settle on a single print (arXiv 2606.31675: Polymarket's 5-minute
  contracts, fixed by a 60-second average). [S] https://arxiv.org/abs/2606.31675
- **French access.** Technically open today (no block found), legally gray (§1). Use only the crypto-price recurring series.
  Sports, politics and company-event deployer markets (162 of 287 live outcomes on venue "out" at my snapshot) are exactly what
  the ANJ calls gambling. Do not touch them.
- **Capacity.** Top-3 depth $0.3-4.6k a side per market. A €2-10k stake can quote €1-2k across four markets; above that you
  are the book. Assumption for the euro figure: €2k a day filled at a gross half-spread of about 1.5 c, adverse selection
  takes about three-quarters, 31.4% tax: roughly €500/yr (range 0 to 1,500).
- **Data.** Free: `outcomeMeta`, `l2Book` (coin `#` + 10 × outcome + side), `settledOutcome` on `api.hyperliquid.xyz/info`; Deribit
  public option chain for a Breeden-Litzenberger digital (the Arrakis method). The lab already runs Hyperliquid recorders.
- **Cheapest falsification (about 10 h, €0).** Record the four recurring binaries at 1-minute resolution for 30 settlement
  cycles. (i) Paper maker: rest at the touch, count a fill when the book trades through, 60-second markout, minus the 4 bp
  maker fee. (ii) Taker: compare each mid with the Deribit digital and with a lognormal value from the HL perp. (iii) The last
  two hours: does the losing-side spread widen more than the fair-value move explains? (iv) Full-set test on the bucket
  question: best asks of the three outcomes summing below 1 minus fees.
- **Kill.** Paper maker net markout at or below 0.3 c per $1 filled, or its 95% interval includes 0, over 30 cycles; and no
  hour where |mid − fair| exceeds half the spread plus fees on more than 10% of hours.
- **P 0.15. €500. Hours 10.**

### B1. W1 refined: weekend token gap against perp and Monday open (rank 3)
- **What changed since `open_questions.md` W1.** The two blockers (no token price source, French eligibility not found) have
  partial answers.
  - **Price source.** StackFi publishes xStocks and Ondo token prices against the share, several times a day, since 2026-09-12
    (about 12 weekends), 14 tokens each, with CSV/JSON said to be under `/data/` and CC BY 4.0. [P] https://stackfi.io/ and
    https://stackfi.io/llms.txt . I did not find the raw file URL (`/data` returned 404); the per-token pages
    (`/tools/tokenized-stock-premium/<ticker>/`) carry the history. The six Ondo 24/7-mint names (NVDA, SPY, CRCL, TSLA, QQQ,
    GOOGL) are all tracked, so the W1 contrast can be priced. Quotes come from Jupiter, and 14 of 28 pools are under $50k.
  - **Mint rules.** xStocks mint and redeem only on business days when the US market is open; retail may redeem with the issuer
    above a $5,000 minimum (`scout_tokenized_stocks.md` §1; [S] tokenterminal pages repeat it). Robinhood's token window is
    Monday 02:00 to Saturday 02:00 CET [S] https://eco.com/support/en/articles/15083160-robinhood-tokenized-stocks-what-s-live-and-how-it-works .
  - **Existing evidence against a big gap.** One weekend (31 Oct 2026, 11 Robinhood tokens on their busiest USDG pool): weekend
    averages stayed between −0.22% and +2.29% of Friday's close, and the Robinhood-to-Ondo swap pools saw no usable discount.
    [S] https://dev.to/sulimanmukhtar/two-tokens-one-stock-the-weekend-arbitrage-nobody-ran-da5 . Talos: from June to 2 Nov, average
    spread plus slippage exceeded the observed gap even at $1k (cross-exchange net −15 bp, cross-wrapper +1 bp, before fees).
    [S] https://www.talos.com/insights/stock-market-that-never-sleeps-inside-the-premiums-and-liquidity-gaps-of-tokenized-equities .
    StackFi's own cost: round trip 0.25% for an xStock and 0.46% for an Ondo token on $1,000 (6 Dec).
- **Forced payer.** Weekend sellers and buyers of tokens whose supply cannot change (no mint or redeem Saturday-Sunday), for
  xStocks and Robinhood tokens.
- **Barrier.** Any hedge for a single name is the perp on trade.xyz or Lighter (the lab's R462 lane, +35.6 bp net on perps); a
  French retail account can reach the token only through Kraken xStocks or a Solana wallet.
- **French access.** xStocks via Kraken: reported yes (§1). Ondo: price visible, purchase closed to retail. **The mint-gate
  contrast (gated against 24/7-mint) cannot be traded by the owner**; xStocks are all gated the same way, so within instruments
  the owner can buy, W1's cause cannot be varied. What can still be tested and traded is token weekend move against the perp
  weekend move.
- **Capacity.** Pool depth for the 14 xStocks is $0.1-2.6M (StackFi, 6 Dec), so €5k a name is fine. Kraken's own weekend market
  exists only for 10 names on its 24/7 list.
- **Cheapest falsification (about 6 h, data held or free).** Join StackFi token readings to the lab's `data/xyz_wknd` perp
  bars (to 2026-11-10) and the Friday 16:00 / Monday 09:30 ET share prices. Per weekend and name: token gap minus perp gap.
  Group by Ondo 24/7-mint, Ondo 24/5-mint, xStocks.
- **Kill.** Token gap minus perp gap within 1× the xStocks round trip (25 bp) on at least 10 of 12 weekends, or no group
  difference beyond 10 bp.
- **P 0.08 (that a net-of-cost, tradable-by-the-owner gap exists; the lab's own P for "the gated group gaps more" is 0.2).
  €250 (10 bp net × €5k × 52 weekends). Hours 6.**

### C2. Spiko EUTBL as Morpho collateral, borrow EURCV (rank 4)
- **Rule and URL.** Spiko's integration lets holders borrow SG Forge's EURCV or USDCV against EUTBL or USTBL. [P] https://www.spiko.io/blog/spiko-morpho-sg-forge .
  Liquidation LTV for EUTBL is listed at 96.5% in one comparison table [S] https://protofire.io/guides/lending-against-tokenized-assets/ .
  Same source, Oct 2026: BUIDL 7-day yield 3.69% against Aave Horizon borrow cost of 3.25% (RLUSD/GHO) and 6.30% (USDC). It
  concludes a loop earns "a thin spread at best". Horizon is allowlist-only and not the owner's route.
- **Forced payer.** Borrowers of EURCV pay the Morpho rate-model APR; the carry is positive only while that APR sits below the
  fund yield.
- **Barrier.** Spiko holder allowlist (KYC), fund cut-offs, thin EURCV market, NAV-oracle and smart-contract risk, liquidation
  at high LTV.
- **French access.** The cleanest of all candidates: AMF-authorised UCITS, MiCA e-money stablecoin, ordinary wallet.
- **Capacity.** Unknown (Morpho EURCV market depth not fetched). At €5k equity, 5x leverage, a 0.3-point spread: about
  4 × 0.3% × €5k = €60/yr over holding the fund.
- **Data.** Morpho public GraphQL for market borrow APY history; Spiko NAV and yield from its pages. Neither was fetched; the
  Spiko EUR page showed 2.84% in a search snippet dated about March 2026 (stale).
- **Cheapest falsification (4 h).** Daily spread = EUTBL trailing yield − EURCV borrow APY for 90 days.
- **Kill.** Mean spread under 0.3 points, or negative on more than 30% of days.
- **P 0.15. €60. Hours 4.**

### B2. xStocks dividend multiplier lag around the ex-date (rank 5)
- **Rule and URL.** Dividends are reinvested through a multiplier, net of applicable withholding tax. The multiplier is
  published on-chain before the event and activates at 00:30 UTC on the day after the ex-date; venues are advised to pause the
  token around that time. [P] https://docs.xstocks.fi/docs/dividends-and-stock-splits . A secondary source says the net is 30%
  US withholding [S] https://tangem.com/en/learning-hub/post/buy-anthropic-stock-without-broker/ . Kraken's xStocks perps
  settle cash dividends as a funding payment at the ex-date and go post-only for structural events. [P]
  https://support.kraken.com/articles/corporate-actions-xstocks-perpetual-futures-faq . Robinhood Classic tokens credit cash.
- **Forced payer, hypothesis.** A token bought after the share goes ex-dividend but before 00:30 UTC still receives the
  multiplier step, so a naive pool that prices token = share × old multiplier undervalues it by about 0.7 × D / price for part
  of the day. The seller or an LP pays. The Robinhood/Ondo swap pool's stored ratio also stays stale until its admin updates it
  (same dev.to source as B1).
- **Barrier.** Venues pause around activation, which is the moment the correction happens. Dividends are 0.2-0.8% a quarter
  for most names, near the xStocks round-trip cost (0.25%).
- **Known cost, not an edge.** Withholding at the issuer's 30% against a 15% treaty rate for a direct French holder costs
  about 15% of the dividend (about 0.2%/yr on an S&P 500 ETF). It also rules out a "token against perp" carry that is neutral
  at the ex-date: the perp short pays 100% of D, the token holder gets about 70%.
- **French access.** xStocks via Kraken or a wallet: reported yes (§1).
- **Capacity.** €5k × 0.5% × 0.7 = €17 a name-event; 8-10 usable events a year in names yielding over 1%: about €150.
- **Data.** Ex-dates (issuer announcements), Solana pool OHLCV (public), StackFi's "shares per token after dividends" per
  token page, the multiplier from token metadata.
- **Cheapest falsification (6 h).** For every ex-date since 2026-09-12 on the 14 tracked xStocks, compute the token return from
  the ex-date open to activation + 1 h minus the share's ex-dividend return.
- **Kill.** Absolute excess under 25 bp (the round trip) on at least 80% of events.
- **P 0.08. €150. Hours 6.** Sister of MA-D1 (`open_questions.md`, perps NOT_PRICED); this one is the spot token.

### A4. Limitless maker rebates (rank 6)
- **Rule and URL.** Terms: [P] https://docs.limitless.exchange/user-guide/terms-of-service (France not excluded; fees and oracle
  chosen by the company; the company may change fees at any time). Fee design from a reproducible on-chain study [S]
  https://github.com/countRS-io/limitless-integrity : order-book taker fees 0.4-3% by probability, makers refunded, maker
  rebate raised to 100% of taker fees on daily, hourly and 15-minute crypto markets from 14 Apr 2026, paid pro rata to maker
  volume. I did not read the venue's own fee page.
- **Forced payer.** Takers, in particular wallet groups the study links to self-trading, which paid 75% of order-book taker
  fees from mid-February to September 2026 ($11.84M of $15.80M) and got $8.93M back from the rewards distributor.
- **Barrier.** The rebate pool is divided by maker volume, and 92-95% of Season 3 shares came from three wallet groups, so an
  honest small maker gets a small slice. The activity fell once the airdrop ended.
- **French access.** Terms silent on France; same ESMA/ANJ exposure as A1; no recourse (Panama arbitration).
- **Capacity and value.** Not sized; I would not deploy more than €500. €150 if real.
- **Cheapest falsification (8 h).** One hourly market for 7 days through the public API: effective rebate per $ of maker volume
  against the 60-second maker markout.
- **Kill.** Rebate under markout, or the rebate schedule changes before the 7 days end.
- **P 0.05. €150. Hours 8.**

## 4. Killed or blocked (do not spend hours)

| Idea | Why |
|---|---|
| Polymarket and Kalshi favourite-longshot and maker/taker lanes | Closed to the owner (§1). Also fragile: on Polymarket longshots lose 6.3 c per dollar equal-weighted but gain 4.1 c when grouped by parent event; absent in sports. [P] https://arxiv.org/abs/2609.12878 |
| Cross-venue same-event spreads with a Polymarket or Kalshi leg | One leg illegal for the owner. Reachable legs (HIP-4, Limitless) have different settlement rules: HL mark interpolation at 06:00 UTC against Polymarket's Chainlink TWAP. [S] https://docs.polymarket.com/concepts/resolution (search-result text) |
| Polymarket maker rewards | Same access block (`scout_prediction.md` Q1) |
| xStock against perp basis | Talos found gaps inside costs; StackFi warns the entry edge is widest exactly when the share reference is hours old. [S] https://stackfi.io/guide/tokenized-stock-basis-trade/ |
| USDY, OUSG, BUIDL for the owner | Professional or qualified investors only (§1) |
| Ethena sUSDe, Pendle PT loops | Not offered to EEA residents (`scout_defi_rates.md` Card 3) and 10-18% yields are credit and smart-contract risk, not a spread |
| Sports and politics outcome contracts on any venue | ANJ gambling territory (§1) |

## 5. Mechanism-map rows this adds or changes

- **New row proposed, "Stablecoin mint and redeem" (currently "not read"):** xStocks mint and redeem with the issuer only on US
  business days, $5,000 minimum, retail allowed with KYC; Robinhood tokens Monday 02:00 to Saturday 02:00 CET; Ondo 24/7 for six
  names; USDY now mints and redeems 24/7 for eligible non-US holders at a continuously accrued price [S] Binance Square item
  dated 11 Mar 2026. Gate: the issuer's KYC and eligibility.
- **Pre-listing perps row:** Kraken's EEA derivatives now list pre-IPO perps (PF_ANTHROPICXUSD, PF_OPENAIXUSD, up to 5x)
  [P] https://support.kraken.com/articles/pre-ipo-perpetual-futures-faq . That is a French-reachable regulated leg for the
  cross-venue watch (next name OpenAI). The watch trigger (spread above about 2% with a dated listing) is unchanged.
- **Closed-market oracle row:** Nasdaq's night session starts 2026-12-06 (9 p.m. to 4 a.m. ET, Sunday to Thursday), so the
  weekday-night gap narrows and weekends and holidays stay the frozen window [S] https://stackfi.io/llms.txt (guide list).
  Kraken's stock perps trade Sunday 8 pm to Friday 6 pm ET, so there is no Kraken weekend perp. Kraken's own pages disagree on
  24/7 against 24/5 for xStocks perps.

## 6. What I could not verify

- Kalshi current member-agreement text (PDF); Hyperliquid, Myriad and Becker pages (403 or empty); Azuro terms; Limitless's own
  fee page; StackFi's raw data URL; Kraken's real EEA xStocks eligibility for a French account.
- Current Spiko yields and Morpho EURCV market data; the exact ECB €STR and US 3-month bill today (searches returned no
  usable figure). The lab's 4.13% T-bill input is therefore not re-checked; the tokenized-bill sector yield was 3.6-3.7% in
  October.
- French tax treatment, and whether HL portfolio-margin supply is open to the owner's account.
- Everything is data from one day of pages and one order-book snapshot. Nothing here is a test result.
