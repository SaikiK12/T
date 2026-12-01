# Room 2026-12-01, reader 4: small independent traders and quants

Question: what do small traders (capital under USD 50k) do that has verified net profit evidence, and where does small size help?

Method: legal PDFs downloaded to scratchpad and read with pdftotext where possible. Quotes were checked against the extracted text. Where only an abstract page or a search snippet was available, that is stated. Anything not checked on a page is marked "unverified".

## 1. Numbers table

| Quantity | Value | Period / scope | Source | Exact quote (checked) |
|---|---|---|---|---|
| Share of Taiwan day traders who earn profit net of fees, average year | about 15% (all day traders) | Taiwan, 1992-2006 | [Barber, Lee, Liu, Odean, working paper May 2011, PDF](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf) | "about 15% of these day traders earn abnormal returns net of fees" |
| Same, restricted to traders with at least NT$600,000 day-trading volume | 13% | Taiwan, same | same PDF | "13% of day traders earn profits net of costs in the average year" |
| Aggregate net return of active day traders (top 500 group) | -6.8 bps/day net of fees (t = -9.02) | Taiwan, same | same PDF | "active day traders lose about 6.8 basis points per day net of fees" |
| Net return of top-500 prior-year ranked traders | 28.1 bps/day after fees (49.5 before fees) | Taiwan, same | same PDF | "the 500 top-ranked day traders go on to earn daily before-fee (after-fee) returns of 49.5 (28.1) bps per day" |
| Persistent winners | 1,000 of about 360,000 (under 1%) | Taiwan, same | same PDF | "only the 1,000 most profitable day traders (less than 1 percent of the total population of day traders)" |
| Brazil day traders who lost money (persisted at least 300 days) | 97% | Brazil equity futures, entrants 2013-2015 | [Chague, De-Losso, Giovannetti, IDEAS abstract of TD 525](https://ideas.repec.org/p/fgv/eesptd/525.html) (abstract only; full text not read) | "97% of them lost money, only 0.4% earned more than a bank teller" |
| Brazil: share who beat a bank teller's starting pay | 0.4% | same | same IDEAS abstract | same quote |
| Brazil: top individual's daily earnings | US$310/day, s.d. US$2,560 | same | same IDEAS abstract | "the top individual earned only US$310 per day with great risk" |
| Sports bets, closing-odds simulation | 3.5% return, 56,435 bets, 98,865 USD profit | 2005-2015, closing odds | [Kaunitz, Zhong, Kreiner, arXiv 1710.02824 PDF, Table 1](https://arxiv.org/pdf/1710.02824) | "Our strategy proved profitable in a 10-year historical simulation using closing odds" |
| Sports bets, real money | 8.5% return, 265 bets, USD 957.50 profit | 23 Apr to ~5 months later, 2016 | same, Table 1 | "a profit of $957.50 across 265 bets, equivalent to a 8.5% return" |
| Sports bets, account limits | accounts limited within months | 2016 | same, Sec. on real betting | "A few months after we began to place bets with actual money bookmakers started to severely limit our accounts." |
| Prediction markets (Polymarket): realized arbitrage profit | USD 40M (abstract); USD 39,587,585.02 (Sec. 7.4) | 1 Apr 2024 to 1 Apr 2025 | [Saguillo et al., arXiv 2508.03474](https://arxiv.org/pdf/2508.03474) | "We find a realized estimate of 40 million USD of profit extracted across both types of arbitrage" |
| Share of that profit taken by top 10 accounts | 20.7% (my computation: 8,184,861 / 39,587,585 from Table 1) | same | same, Table 1 | "The user with the highest profits generated a total of $2,009,631.76 through these strategies" |
| Polymarket profit by category | politics dominates; sports largely absent | same | same, Sec. 7.3 | "Politics dominates in extracted arbitrage." |
| Ethereum extractable value (MEV) across sandwich, liquidation, arbitrage | USD 540.54M over 32 months, across 11,289 addresses (about USD 48k per address on average, my division) | 32 months (calendar dates not read) | [Qin, Zhou, Gervais, arXiv 2101.05511 v5 PDF](https://arxiv.org/pdf/2101.05511) | "yield 540.54M USD of BEV over 32 months" |
| Largest single MEV instance | USD 4.1M | same | same PDF | "amounts to 4.1M USD, 616.6× the Ethereum block reward" |
| Bitcoin perpetual futures, no-arbitrage strategy, Sharpe ratio (backtest) | 3.35 at retail fees; 11.65 for market makers with no fees | Binance-type data; sample period not read | [He, Manela, Ross, von Wachter, arXiv 2212.06888 PDF](https://arxiv.org/pdf/2212.06888) | "the strategy generates a Sharpe ratio of 3.35 under high trading costs typical of retail investors, and up to 11.65" |
| Same paper, cause of deviations | limited arbitrage capacity | same | same PDF | "limited arbitrage capacity as an important force behind the large deviations we document" |
| Ethereum CEX-DEX searchers: exclusive deals | some run at negative net profit | recent, Ethereum builder market | [Rice/Consensys/Paradigm, arXiv 2507.13023 PDF](https://arxiv.org/pdf/2507.13023) | "exclusive searchers maintain lower margins, sharing most of their extracted value with affiliated builders" and "sometimes even operating at negative net profit" |
| Airdrop recipients: share of tokens sold on exchanges | up to 65.75% | nine airdrops, Ethereum and L2 | [Airdrops: Giving Money Away Is Harder Than It Seems, arXiv 2312.02752 PDF](https://arxiv.org/pdf/2312.02752) | "most of the proceeds (as high as 65.75%) have been sold via exchanges" |
| Kalshi retail longshots | contracts under 10c lose over 60% of money | Kalshi, over 300,000 contracts | [Bürgi, Deng, Whelan, CESifo WP 12122 (Jan 2026) PDF](https://www.ifo.de/DocDL/cesifo1_wp12122.pdf) | "investors who buy contracts costing less than 10c lose over 60 percent of their money" |
| Kalshi contracts above 50c | small positive return | same | same PDF | "contracts with prices above 50c earn a small positive rate of return" |

Unverified (not checked on a page; do not cite as fact):
- MDPI funding-rate paper (17% of observations with spread of at least 20 bp, 40% of top opportunities net positive). Source page blocked (HTTP 403). Only the search snippet.
- Öz et al., arXiv 2407.13931: three builders produced 80% of blocks, Oct 2023 to Mar 2024. Snippet only.
- Bartlett and O'Hara, Kalshi makers: 41.6M trades, makers win 63.4%. Snippet only, and not in the Bürgi et al. paper.
- Barber et al. published JFM 2014 version: 61.3 (37.9) bps. Snippet only. I read the 2011 working paper, which says 49.5 (28.1).

## 2. The cases

### 2.1 Retail and day-trader profitability

**Taiwan (Barber, Lee, Liu, Odean).** Full-population data from the Taiwan Stock Exchange, 1992-2006. The working paper says most day traders lose money. The top group is small and persists. Net of fees, the aggregate of all day traders is negative. The top 1,000 (under 1%) earn reliably positive net abnormal returns the next year. The 2011 draft says the top 500 by prior-year rank earn 28.1 bps/day after fees. The top 500 also make 43% of their trades as round-trip day trades (their Table 1 text).

- Lesson: the winners are a small, stable group. Persistence is the test, not a single good year.
- Lesson: costs decide everything. The winners cover a 30 bp sales tax and still earn net.

**Brazil (Chague, De-Losso, Giovannetti).** The IDEAS abstract (full text not read; SSRN and FGV copies were blocked) covers every person who started day trading in 2013-2015 and kept at it for at least 300 days. 97% lost money. The authors write that it is "virtually impossible for individuals to compete with HFTs and day trade for a living". They find no learning over time.

- Lesson: this is evidence that speed is not a small player's edge. It is also evidence that the courses selling day trading income are not supported by this data.

### 2.2 Sports betting (Kaunitz, Zhong, Kreiner, 2017)

The method uses closing odds to find bets priced above the "fair" probability implied by the odds. Simulated over 10 years, with 56,435 bets, the return was 3.5%. Real money over 5 months: 265 bets, USD 957.50 profit, 8.5% return. Three months of paper trading came before real money (line 649 of the PDF text).

The edge ended because bookmakers limited the accounts. The paper says that bettors had stakes cut and "manual inspection" of bets, and then were refused. The paper gives two timings: "a few weeks" in the abstract and "a few months" in the body. I cite the body. One bookmaker also closed its website and kept the bettor's EUR 90 (line 783-784).

- Lesson for a EUR 2,000 lab: the venue, not the market, sets the limit. A small book can be profitable for months and then be closed to it.
- Lesson: the paper is a single case with 265 real bets. It is not a sample of bettors.

### 2.3 Prediction markets

**Polymarket (Saguillo et al., 2025).** On-chain data over one year. USD 40M of arbitrage profit extracted. Top 10 accounts took 20.7% of the total. The paper notes bot-like behaviour in the number of bids. Politics markets dominated. Sports were "largely absent", which the authors call "maybe a less explored venue for arbitrageurs". That last phrase is their speculation, not a measured result.

- Lesson: most of the profit goes to a few fast accounts. Small size does not seem to change that.

**Kalshi (Bürgi, Deng, Whelan, 2026).** Over 300,000 contracts. The price bias is on the buy side: longshots under 10c lose over 60% of their money. Contracts above 50c earn a small positive return. Makers are described as "relatively well-informed traders who post offers". Takers accept their quotes.

- Lesson: a small account that buys cheap longshots is paying the bias. A small account that acts as a maker has a different risk profile. The paper does not show whether a small maker profits net of costs.

### 2.4 MEV, liquidations and builders

Qin, Zhou and Gervais (2021, v5) measure USD 540.54M of extractable value over 32 months, shared among 11,289 addresses. The largest single instance was USD 4.1M. Liquidations were USD 89.18M and arbitrage USD 277.02M (figure text). The "per address" average of about USD 48k is my division; the paper's distribution across addresses was not read, so I cannot say how concentrated it is.

The 2025 CEX-DEX paper says exclusive searcher-builder deals keep most of the profit with the builder. Some exclusive searchers run at a net loss.

- Lesson: this is a game of speed and of access to block builders. A EUR 2,000 account has neither.

### 2.5 Funding and perpetual arbitrage

He, Manela, Ross, von Wachter (arXiv 2212.06888, PDF downloaded) show no-arbitrage bands for crypto perpetual futures. They find Sharpe 3.35 for Bitcoin under retail fees and 11.65 for market makers with no fees. These are backtests. The authors attribute the deviations to "limited arbitrage capacity". This is the strongest primary evidence I read that a retail fee tier can still earn an edge, if the spread is large enough. Sample period and capacity in USD were not in the parts I read.

- Lesson: the edge exists at retail fees in the backtest. Whether it survives execution, funding and withdrawal limits is not shown here.

### 2.6 Airdrops

Recipients sell fast. Up to 65.75% of tokens were sold on exchanges, often in the first transfer. Sybil farmers are a documented problem. The paper does not show that airdrop farming makes net profit on average.

### 2.7 Crowd-sourced quant (Numerai)

I found no primary study of contributor returns. The search returned Numerai's own FAQ (stake-weighted meta-model, payouts by score) and practitioner blogs. These are unverified and are not used here. Numerai's own data, if it is published, would be the primary source.

## 3. Where small size helps, and where it does not

- **Capacity.** The strongest case is sports betting. A flat USD 50 stake was small enough to place for months. The paper says the bookmakers' stake limits, not market depth, ended the strategy. So size helped in the sense that the bets were small. It did not protect the account. (Kaunitz, Table 1 and the section on limits. The paper does not measure market depth.)
- **Capacity in arbitrage.** He et al. say limited arbitrage capacity makes deviations large. That is an argument that big funds cannot fill the gap. It is an inference, not a measured capacity for a EUR 2,000 account.
- **Speed.** Chague et al. say individuals cannot compete with HFTs. Polymarket and MEV show concentration among fast bots and builders. Small size does not give speed. This is the clearest negative.
- **Effort and access.** I found no primary measurement of the effort or operational cost of small players versus funds. Kaunitz is the only case where access is measured, and access was taken away by the venue.

## 4. What successful small players do that a lab like this might not

These are habits seen in the primary sources. They are not strategies.

1. **Test persistence, not one good period.** Barber et al. rank traders by prior-year profit. The persistent group is under 1%. The lab should log each lead's net return per year and check whether it persists.
2. **Measure net of costs at each cost tier.** Barber et al. show the winners cover 30 bp of tax and still earn. He et al. report Sharpe at retail fees and at zero fees. The lab should report every number at retail cost.
3. **Paper trade, then go small.** Kaunitz paper-traded three months before real money. This is a habit, and it is in the text.
4. **Benchmark against a market price.** Kaunitz used closing odds as the fair reference. He et al. use no-arbitrage bands. A lead with a named reference price is easier to test than a pattern.
5. **Expect the venue to act.** Kaunitz's accounts were limited within months. Doxxbet closed. The lab should plan for limits, withdrawal failure and counterparty failure, and keep balances on a venue it can exit.
6. **Do not compete on speed.** Chague et al. say individuals cannot compete with HFTs. The MEV and builder papers show the same concentration. The lab should look for flows that do not depend on speed (rule-driven, scheduled or forced flows).
7. **Know which side you are on.** The Kalshi paper shows the buy side of longshots loses. The lab should record whether each trade buys or sells liquidity.

## 5. What this means for the lab (short)

The evidence says most small traders lose, that a few persistent winners cover costs, and that the venue can cut a winner off. Small size is not a verified edge in speed, information or cost. The only verified small-size benefit is that a small account can stay under market-depth limits, and the venue can still close it. The lab's card-and-test approach matches the habits above (persistence, net-of-cost reporting, paper trading, named reference prices). The gap is persistence testing and an exit plan for venue limits.

## What I could not read

- Chague et al. full text (SSRN and FGV copies returned HTML or bot checks). Only the IDEAS abstract was read.
- Barber et al. published JFM 2014 version. I read the 2011 working paper.
- Saguillo et al. period and category profit shares beyond the text quoted above; the 2026 follow-up on NBA markets (arXiv 2605.00864) was not read.
- MDPI funding-rate paper (blocked).
- Öz et al. (arXiv 2407.13931), the Bartlett and O'Hara Kalshi maker paper, and the 2021 Qin et al. v2 (different figures than v5).
- Numerai: no primary data found.
- He et al. sample period and capacity in USD. The search snippet gave Sharpe 1.92 and 3.94; the PDF text says 3.35 and 11.65. I used the PDF. Search snippets were wrong on this point, so I did not use any snippet-only number.
- Kaunitz full appendix on the second sports dataset (not needed for the cases above).
