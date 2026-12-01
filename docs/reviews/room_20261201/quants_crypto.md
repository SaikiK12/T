# Where crypto quant firms and market makers earn money (room reader report, 2026-12-01)

Reader: crypto trading firms. Owner question: how real quants work, do we act the same, or are we dumb.

Short answer: the big money is in four places. Price gaps between venues, basis and funding, on-chain ordering (MEV), and spread on market making. The gaps that paid most were measured in 2017-2022. The papers say they are shrinking. Almost all the durable money needs capital on several venues, inventory, licences, or priority access to block builders. A retail account of EUR 2,000-10,000 with about 250 ms of latency is locked out of most of it. The one reachable source is basis and funding carry, and the evidence says it is smaller each year.

Ethereum block time is about 12-15 s, so 250 ms latency buys nothing on-chain. Source: Daian et al. footnote 2 (see table).

---

## 1. Numbers table

| Quantity | Value | Period | Source | Exact quote (under 25 words) |
|---|---|---|---|---|
| Potential cross-exchange arbitrage profit, all countries | minimum $2 billion (estimate, "potential", not realized) | Dec 2017 - Feb 2018 | Makarov & Schoar, LSE copy: https://researchonline.lse.ac.uk/id/eprint/100409/1/Makarov_Trading_and_Arbitrage_in_Cryptocurrency_Markets_2019_Final.pdf (PDF text, p.1) | "we estimate a minimum of $2 billion of potential total arbitrage profit" |
| Daily potential arbitrage profit | often more than $75 million | Dec 2017 - Feb 2018 | same, p.1 | "The daily amount of potential arbitrage profits was often more than $75 million" |
| Kimchi premium (US vs Korea price gap) | more than 15% daily average, 40% on some days | Dec 2017 - early Feb 2018 | same, p.1 | "was more than 15% and reached 40% for several days" |
| Same-country exchange gaps | typically do not exceed 1% | 2017-2018 | same, p.1 | "the price deviations between exchanges in the same country typically do not exceed 1%, on average" |
| Makarov sample | 17 exchanges (Kaiko data), BTC, ETH, XRP | 1 Jan 2017 - 28 Feb 2018 | same, Data section | "We focus our analysis on the period from to January 1, 2017, to February 28, 2018" (text has a typo, "from to") |
| Common share of BTC returns explained by signed volume | 80% | 2017-2018 | same, abstract | "The common component explains 80% of bitcoin returns." |
| Published citation | J. Fin. Econ. 135(2), 293-319 | 2020 | RePEc: https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:2:p:293-319 (search snippet, not fetched) | "Trading and Arbitrage in Cryptocurrency Markets" (journal title) |
| Perp-spot deviation, mean absolute | about 52% to 90% per year across cryptos | He, Manela, Ross, von Wachter, sample 2020-2024 | arXiv 2212.06888: https://arxiv.org/pdf/2212.06888 (full text, intro) | "The mean absolute deviation is about 52% to 90% per year across different cryptocurrencies" |
| Decline in the deviation | about 22 percentage points a year | Window not stated in the passage (sample 2020-2024, Table 2) | same, intro | "Deviations decline on average about 22 percentage points a year" |
| Arbitrage capital pivot | Alameda and Three Arrows "pivoted from such arbitrage activity around late 2021 to early 2022" | 2021-2022 | same, intro (news reports, not audited) | "both hedge funds seem to have pivoted from such arbitrage activity around late 2021 to early 2022" |
| Strategy Sharpe, retail costs | 3.35 (BTC perp) | Sample per He et al. (2020-2024) | same, intro. Author backtest | "a Sharpe ratio of 3.35 under high trading costs typical of retail investors" |
| Strategy Sharpe, market makers with no fees | up to 11.65 | same | same, intro | "up to 11.65 for highly active market makers who pay no such fees" |
| Strategy Sharpe after effective spreads | 3.27 (retail), 10.46 (market makers) | same | same, intro | "the corresponding Sharpe ratios remain 3.27 and 10.46" |
| Funding rate direction | long pays short, proportional to the gap | any | same, abstract | "long investors periodically pay shorts a funding rate proportional to this difference" |
| Binance share of BTC perp volume | about 49% (vs 0.2% Bitfinex) | 2020-2022 | same, Section on funding dispersion | "Binance accounts for approximately 49% of Bitcoin perpetual trading volume" |
| Funding rate shock | significant negative funding after FTX | Nov 2022 | same, Fig. 2 text | "The FTX collapse led to significant negative funding rates" |
| Perp volume | $101.9 bn per day (2022 median per day across exchanges, from text) | 2022 | same, Section on volume | "The median daily volume is $17.8 bn. (2020), $132.0 bn. (2021) and $101.9 bn. (2022)" |
| Carry level, BTC/ETH futures-spot | up to 60% p.a.; "averaging above 10% annually" | Sample not stated in what I could read | BIS WP 1087 abstract and contribution, https://www.bis.org/publ/work1087.htm (fetched HTML, see caveat in "What I could not read") | "can become very large (up to 60% p.a.)" |
| Carry risk | "spikes in margins and liquidations amid drawdowns" | same | same, abstract | "Engaging in the latter is risky due to spikes in margins and liquidations amid drawdowns." |
| Carry driver | scarcity of arbitrage capital in cash-and-carry | same | same, Findings | "the relative scarcity of 'arbitrage' capital taking the other side through a cash and carry position" |
| Pure-revenue DEX arbitrage (lower bound) | over USD 6M to date | to Mar 2019 | Daian et al., Flash Boys 2.0, arXiv 1904.05234: https://arxiv.org/pdf/1904.05234 (full text, intro) | "We experimentally determine a lower bound on this economy of over USD 6M to date" |
| Median bot profit vs revenue | 65% of revenue | up to Feb 2019; 138,948 pure revenue trades | same, Fig. 6 caption | "the median profit is 65% of the size of the pure revenue opportunity across 138,948 observed pure revenue transactions" |
| Ethereum block time (2019) | about 15 s | Mar 2019 | same, footnote 2 | "The average Ethereum block time is roughly 15s at the date of writing" |
| Total BEV (sandwich + liquidation + DEX arb) | 540.54M USD | 32 months: 1 Dec 2018 - 5 Aug 2021 | Qin, Zhou, Gervais, arXiv 2101.05511: https://arxiv.org/pdf/2101.05511 (full text, intro) | "BEV yielded 540.54M USD in profit, divided among 11,289 addresses" |
| Sandwich profit | 174.34M USD | 1 Dec 2018 - 5 Aug 2021 | same, Sec. IV.A | "Bancor, with a total profit of 174.34M USD" |
| Liquidation profit | 89.18M USD, 31,057 liquidations | 28 months (Aave, Compound, dYdX) | same, Sec. IV.B | "yielding a collective profit of 89.18M USD over 28 months" |
| Largest single-block BEV | 8,453.9 ETH (4.1M USD), block 11333037 | to 5 Aug 2021 | same, Sec. VI | "The highest single-block BEV we find is 8, 453.9 ETH (4.1M USD)" |
| CEX-DEX arbitrage profit, 19 searchers | 233.8M USD from 7,203,560 arbitrages | 19 months: Aug 2023 - Mar 2025 | Searcher concentration paper, arXiv 2507.13023 v3: https://arxiv.org/pdf/2507.13023 (full text) | "we estimate a total of 233.8M USD extracted by 19 major CEX-DEX searchers from 7,203,560" |
| Top-3 concentration, cumulative | 170.8M USD, about 73% of extracted value | Aug 2023 - Mar 2025 | same, Sec. 6 | "collectively capturing 170.8M USD, representing approximately 73% of the total cumulative extracted value" |
| Top-3 share, Q1 2025 | about 90% of extracted value | Q1 2025 | same, Sec. 6 | "jointly accounting for around 90% of the extracted value by Q1 2025" |
| Searchers active | 12 of 19 by Oct 2024; 11 by Q1 2025 | Oct 2024 - Q1 2025 | same, Sec. 6 and App. D | "The figure further reduced to 11 by Q1 2025" |
| Margin by integration | neutral searchers keep higher margins | 2023-2025 | same, abstract | "Neutral searchers, distributing flow among multiple builders, retain higher profit margins." |
| Private sandwich attacks | 2,932 attacks; $293,786 attacker profit; $409,236 victim losses | Nov-Dec 2024 | Mancino & Rezzoli, arXiv 2512.17602: https://arxiv.org/pdf/2512.17602 (full text, abstract) | "producing $409,236 in losses and $293,786 in attacker profits" |
| Concentration in private sandwiches | one bot nearly two-thirds of private frontruns | Nov 2024 - Feb 2025 | same, abstract | "A single bot accounts for nearly two-thirds of private frontruns" |
| Sandwich extraction, monthly (secondary) | about $10M in late 2024, about $2.5M by Oct 2025 | Nov 2024 - Oct 2025 | EigenPhi data as reported by Cointelegraph (index only, UNVERIFIED on the EigenPhi dashboard): https://cointelegraph.com/research/exclusive-data-from-eigenphi-reveals-that-sandwich-attacks-on-ethereum-have-waned | (not quoted; only a summary read) |
| Flow Traders group net trading income | EUR 485.8 million (2024: EUR 467.8 million) | FY 2025 | Flow Traders Annual Report 2025, https://flowtraders.com/media/itid3d0e/flow-traders-annual-report-2025.pdf (full text) | "We achieved a net trading income of €485.8 million" |
| Flow Traders crypto share of NTI | not broken out in the report I read | FY 2025 | same | (no figure; the report describes digital assets in words only) |
| Alameda credit access | $65 billion line of credit, plus exemption from automatic liquidation | 2022 | FTX examiner initial report (Cleary), copy at https://wallstreetonparade.com/wp-content/uploads/2024/06/FTX-Examiners-Initial-Report-Filed-with-Delaware-Bankruptcy-Court-May-23-2024.pdf (copy, checked against the docket only as "unverified") | "gave Alameda a $65 billion line of credit, and exempted Alameda from the automatic liquidation feature" |
| Alameda reported assets | $14.6 billion total, of which about $1 billion attributed to trading capital in a Q2 2022 balance sheet | Q2 2022 | same | "roughly $1 billion of Alameda's $14.6 billion in total reported assets" |
| FTX gross revenue on FTT buy and burn | about $462 million of about $1.5 billion gross revenue | 2022 | same | "approximately $462 million of its approximately $1.5 billion in gross revenue" |

Caveats on the table:
- The Makarov $2 billion and $75 million figures are the paper's own "potential" profit. They are not realized profit.
- The He et al. Sharpe ratios are the authors' backtest with their own cost model. I did not replicate them.
- The 22 pp decline is the paper's average. It does not say which window it covers.
- The sandwich decline row and the Virtu row (below) are from secondary sources and are marked UNVERIFIED.

---

## 2. Sources of money, one by one

For each: who pays, why, measured size, barrier, shrinking evidence, retail reach.

### 2.1 Cross-venue spatial arbitrage (price gaps between exchanges)
- **Who pays:** slow traders on segmented venues, and capital-controlled countries (Makarov). The gap is wider across countries than inside them, and capital controls limit the arbitrage capital (Makarov abstract: "highlighting the importance of capital controls for the movement of arbitrage capital").
- **Measured size:** potential $2 billion over Dec 2017 - Feb 2018 (Makarov's own estimate, "potential" amounts, not realized profit).
- **Barrier:** capital on both sides of the border, fiat repatriation, several KYC accounts.
- **Shrinking:** He et al. find the perp-spot gap "decline[s] on average about 22 percentage points a year" and link it to more arbitrage capital. The Makarov gaps were in 2017-2018, which is not the regime after 2021.
- **Retail reach:** low. The gap was a cross-border capital-control effect that closes once capital moves. There is no evidence in what I read that a EUR 2-10k account can capture it today.

### 2.2 Perp-spot basis and funding carry (cash-and-carry, funding)
- **Who pays:** levered longs pay shorts the funding rate, "proportional to this difference" (He et al. abstract). BIS describes a carry that can be "up to 60% p.a." with spikes in margin and liquidation risk.
- **Measured size:** BTC perp mean absolute deviation 52-90% per year (He et al.). BIS: up to 60% p.a., averaging above 10% annually (period not stated in what I read).
- **Barrier:** margin on two legs, which He et al. say ties up capital on each venue: "An arbitrageur exploiting a funding-rate differential must therefore fund and margin the two legs separately".
- **Shrinking:** 22 pp per year (He et al.). He et al. say Alameda and Three Arrows "seem to have pivoted from such arbitrage activity around late 2021 to early 2022" (citing news reports, not audited data).
- **Retail reach:** the only source with a retail-cost backtest: Sharpe 3.35 "under high trading costs typical of retail investors" (He et al., author backtest). Caveat: the risk is liquidation and negative funding (FTX shock).

### 2.3 Funding differentials between venues (illiquid venue vs liquid one)
- **Who pays:** the side that pays funding on the illiquid venue. He et al.: "Funding rates on a relatively illiquid venue such as Bitfinex can therefore be more sensitive to exchange-specific order flow".
- **Size:** not measured in the paper I read at venue level beyond the Binance/Bitfinex volume share (0.2%).
- **Barrier:** both legs funded (see 2.2).
- **Shrinking:** no direct evidence in what I read.
- **Retail reach:** possible in principle, but capital-limited. The account can run one leg well; the second leg needs margin on a second venue.

### 2.4 On-chain DEX arbitrage and pure-revenue (PGA) bots
- **Who pays:** liquidity providers and users of AMMs. Daian et al. describe "pure revenue" trades that "profit unconditionally in every traded asset."
- **Measured size:** over USD 6M to Mar 2019 (lower bound, Daian). Median bot profit 65% of revenue, 138,948 trades (Daian Fig. 6). Qin et al.: DEX arbitrage included in the 540.54M total but not split out in the text I read.
- **Barrier:** priority-gas auctions. Daian: bots bid up gas to get ordered first. A 12-15 s block time means a 250 ms edge is irrelevant.
- **Shrinking:** no time series for DEX arbitrage alone in what I read. Qin et al. data run to Aug 2021.
- **Retail reach:** no. The bots needed to be in the mempool with a gas bid faster than rivals.

### 2.5 Sandwich attacks (MEV on ordinary DEX traders)
- **Who pays:** DEX traders who accept slippage. Qin: sandwich profit 174.34M USD over 32 months, "Bancor, with a total profit of 174.34M USD".
- **Barrier:** priority ordering and builders. Mancino & Rezzoli: 2,932 private sandwiches in Nov-Dec 2024 with $293,786 attacker profit.
- **Shrinking:** secondary EigenPhi data: monthly sandwich extraction "close to $10 million" late 2024 to about $2.5M Oct 2025 (UNVERIFIED on the primary dashboard). The Mancino paper says private routing is a partial defence (40% of victims migrate within 60 days).
- **Retail reach:** no. It is also a harm to the users who trade. I am not proposing it.

### 2.6 Liquidation capture (Aave, Compound, dYdX)
- **Who pays:** borrowers who are liquidated. Qin: 31,057 liquidations, 89.18M USD profit over 28 months.
- **Barrier:** gas and block ordering, as in 2.4.
- **Shrinking:** no post-2021 series in what I read. Unverified.
- **Retail reach:** no.

### 2.7 CEX-DEX arbitrage and searcher-builder integration
- **Who pays:** on-chain traders whose price moves against the CEX price. The searchers capture the gap.
- **Measured size:** 233.8M USD, 19 months, Aug 2023 - Mar 2025. Top three: about 73% cumulative, about 90% by Q1 2025.
- **Barrier:** exclusive relations with builders, inventory on both venues, low latency, and capital. Neutral searchers keep higher margins; exclusive ones pass most value to builders.
- **Shrinking:** the set shrinks from 19 to 12 active by Oct 2024, then to 11 by Q1 2025. Concentration rises.
- **Retail reach:** no.

### 2.8 Market making (spread, inventory, ETP and venue flow)
- **Who pays:** liquidity takers, ETP buyers and sellers. Flow Traders: NTI EUR 485.8m for 2025, with net profit down 16% (snippet, UNVERIFIED in the PDF).
- **Measured size:** Flow Traders' crypto share is not broken out in the annual report I read. Virtu's market making segment covers crypto but does not split it out (10-K snippet, UNVERIFIED).
- **Barrier:** licences, balance sheet, counterparties, inventory risk, and an internal risk desk. Flow Traders describes its digital-asset work in words only.
- **Shrinking:** no crypto-specific series found in what I read.
- **Retail reach:** no for market making, but a retail account can use the bid-ask side by placing limit orders (a small edge, not a market maker's edge).

### 2.9 Privileged credit and exchange privilege (Alameda)
- **Who pays:** exchange customers. The examiner says Alameda had a "$65 billion line of credit" plus an exemption from automatic liquidation.
- **Barrier:** insider access. Not a repeatable source.
- **Shrinking:** the firm failed in 2022.
- **Retail reach:** no.

---

## 3. The three best and the three without a chance

### Best for a small account (in order of evidence)
1. **Spot-perp basis and funding carry on BTC or ETH, on one venue, with the spot leg held.** Evidence: He et al. Sharpe 3.35 under retail costs (author backtest). BIS: carry up to 60% p.a. Quote: "a Sharpe ratio of 3.35 under high trading costs typical of retail investors". Risk: liquidation and margin spikes (BIS: "spikes in margins and liquidations amid drawdowns"). Shrinking: 22 pp a year (He et al.), so expect less than the backtest.
2. **Funding differentials where the illiquid venue has more order-flow-driven funding (2.3).** Evidence: He et al. on Bitfinex. Constraint: both legs funded. Size: not measured in what I read.
3. **Cross-venue gap, only with capital on each venue and a fiat route that works.** Evidence: Makarov, $2 billion potential in 2017-2018. Constraint: the gap was capital-control driven and is old evidence. I rank this third because I found no post-2021 measurement.

### Without a chance (the evidence is against a small account)
1. **Block-ordering MEV (PGA, sandwich, liquidation).** Quote: "The average Ethereum block time is roughly 15s at the date of writing" (Daian). Priority is bought with gas and builder relations. Mancino: "A single bot accounts for nearly two-thirds of private frontruns".
2. **CEX-DEX arbitrage and searcher-builder integration.** Quote: "three searchers captured three-quarters of both volume and extracted value" (CEX-DEX paper). The top three hold about 73% cumulative.
3. **Privileged credit and exchange privilege.** Quote: "gave Alameda a $65 billion line of credit, and exempted Alameda from the automatic liquidation feature" (FTX examiner). No retail route exists.

---

## 4. Do we act the same, or are we dumb?

Reading only. The quants here do three things the papers show: they hedge the carry, they hold inventory across venues, and they buy priority where it exists. We do the first, in a small way. We do not do the others, and the evidence says we cannot at our size. The breakthrough question for us is therefore not "which gap" but "which flow is forced". Carry is forced by funding (longs pay, He et al.). Liquidations are forced by a lending protocol (Qin et al.). Both are shrinking or contested.

---

## What I could not read

- **Schmeling, Schrimpf, Todorov, BIS WP 1087.** I read only the fetched HTML page, and the summarizer's quotes are not checked against the page text. The PDF link returned a web page, not a PDF. The sample period and the after-cost returns are not in what I read.
- **Makarov & Schoar JFE 2020 article.** I read the LSE working-paper PDF in full, not the journal version. The journal page was not fetched.
- **FTX examiner Phase II report** (the trading and market-making P&L). I read only the initial report copy. No market-making P&L figure found.
- **Virtu and Flow Traders crypto split.** Virtu's figure comes from a search snippet of the 10-K. I did not fetch the 10-K.
- **EigenPhi sandwich series and the Dune/ZeroMEV dashboards.** Only a secondary article.
- **Qin et al. arbitrage split.** I could not map the arbitrage total (277.02M USD or 82.75M USD in the table) to a category with certainty. Unverified.
- **Concentration of total MEV profit by searcher (a Herfindahl index).** I did not find a paper that reports one. The CEX-DEX paper gives top-3 shares, not an HHI.
- **Kaiko, CCData or other exchange research with revenue numbers.** Not read.
- **Post-2022 cross-venue gap data.** None found. This is the largest hole for the cross-venue row.
- **Whether a retail venue offers rebates that match market-maker economics.** Not checked.
- **He et al. version date.** The PDF I read is arXiv v7 and shows "This draft September 2026". I did not check the version history.
