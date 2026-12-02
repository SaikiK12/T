# Reader report: signed Deribit option flow and dealer positioning (crypto)

Scope: Alexander, Deng, Feng, Wan (arXiv 2109.02776 v2, 28 Mar 2022; the JFM 2023 version was not read); Alexander and Imeraj (Quant. Finance 2023, delta hedging, read in full from the Sussex figshare copy); Imeraj PhD thesis (Sussex figshare, read in full, 220 pp.); vendor and secondary sources for dealer gamma. Legal copies only. Page numbers are the paper's printed numbers unless marked "pdf p." (PDF page).

## Paper 1: Alexander, Deng, Feng, Wan

| Claim | Quote | URL | Page/table |
|---|---|---|---|
| Data are Deribit tick trades with a trade direction field | "our bitcoin option tick-by-tick data includes details about the trading direction (i.e. whether buyer or seller initiated)" | https://arxiv.org/pdf/2109.02776 | Sec. 2, p.9 |
| How the direction was obtained is not described | (no description of Lee-Ready or the exchange flag found in text; "Tardis or CoinAPI" is named as the source) | https://arxiv.org/pdf/2109.02776 | Table 1 note, p.8 |
| Net buying pressure is signed by initiator and weighted by |delta| | "the difference between buyer-initiated and seller-initiated option trades" ; Eq. (1) multiplies volume by abs. BS delta | https://arxiv.org/pdf/2109.02776 | Intro p.2; Eq. (1), p.17 |
| Market makers are not identified; "market maker" is a theoretical supplier | "the market maker's options supply curves slope upwards" | https://arxiv.org/pdf/2109.02776 | Intro, p.3 |
| Aggregate takers are net sellers of OTM/DOTM and net buyers of ATM | "Traders consistently sell DOTM and OTM options and buy ATM, DITM and ITM options over the entire period" | https://arxiv.org/pdf/2109.02776 | Sec. 5, p.19; Table 6 |
| Hourly order imbalance does not predict returns; it predicts implied and realised vol | "order imbalance during the hourly, daily or 5-day interval has no predictive power for returns over the next interval" | https://arxiv.org/pdf/2109.02776 | Table 5, pp.15-16. Coefficients (N, gamma2): IV 1-hour 6.36e-5***, IV 1-day 3.96e-5***; RV 1-hour 4.35e-7***, RV 1-day 9.94e-6***; returns 1-hour 8.4e-7 (n.s.) |
| Limits-to-arbitrage supported: lagged change in IV strongly negative | ATM call alpha5 = -0.458*** (2019), -0.426*** (2020), -0.395*** (2021) | https://arxiv.org/pdf/2109.02776 | Table 7, Panel A, p.25 |
| Volatility-motivated demand dominates directional demand | "Taken together, we can infer that volatility learning dominates directional learning" | https://arxiv.org/pdf/2109.02776 | Sec. 5, p.26; Table 8 |
| Timing: hourly regressions; daily results "available on request" | "We use implied volatility and net buying pressure measures at the hourly frequency" | https://arxiv.org/pdf/2109.02776 | Sec. 5, pp.23-24 |
| Maturity and time-of-day splits | short [1,7], medium [8,21], long >=22 days; directional demand strongest in Asian hours | https://arxiv.org/pdf/2109.02776 | Sec. 1 p.6; Tables 9-11, 13 |

Internal check (my reading of the pdftotext layout, not verified against the image): the text says ATM net buying pressure "shot up from 455 USD in 2017 to 94,818 USD in 2020", but in Table 6 Panel B the 94,818 figure sits in the 2021 call column (2020 call = 19,432). Treat the paper's annual figures as unreliable until checked.

## Paper 2: Alexander and Imeraj, delta hedging with a smile (Quant. Finance 23(5), 2023, DOI 10.1080/14697688.2023.2181205)

| Claim | Quote | URL | Page/table |
|---|---|---|---|
| Data are own hourly snapshots of Deribit order book via API, not trade prints | "take hourly snapshots of Deribit option market data ... all level one order book information" | https://sussex.figshare.com/articles/journal_contribution/Delta_hedging_bitcoin_options_with_a_smile/23494724/1 (PDF: https://ndownloader.figshare.com/files/41202854) | Sec. 5, pdf p.10 |
| No trade-side signing; no market-maker positions | (no signed flow or maker inventory in the hedging study; study uses 8-hourly and daily rebalancing) | same | Sec. 5, pdf p.10 |
| Deribit makers hedge only in Deribit futures (private correspondence, not data) | "personal correspondence with the Deribit option market makers indicates that they only use the Deribit futures platform for their delta hedging activities" | same | Intro/Sec. 5.3 (thesis p.88), pdf p.8 |

## Paper 3: Imeraj PhD thesis, "Trading Bitcoin Options" (Sussex, 2023)

| Claim | Quote | URL | Page/table |
|---|---|---|---|
| Block trades: min 25 contracts on Deribit options | "a block trade contains a minimum of 25 contracts" | https://sussex.figshare.com/articles/thesis/Trading_bitcoin_options/24610158/1 (PDF: https://ndownloader.figshare.com/files/43243263) | Footnote 3, pdf p.47 |
| Block trades of 25 BTC / 250 ETH | "Deribit also offers block trades of at least 25 bitcoin or 250 ether" | same | pdf p.70 |
| Long maturities are traded in block sizes, read as hedging | "some trades reaching up to 25 contracts (block trades) per transaction. This trading pattern implies that long-term maturities are likely used for hedging purposes" | same | pdf p.57 (thesis inference, no side data) |
| Maker-side direction is not signed in the thesis | (no buyer/seller initiation method found in the text) | same | not found, full text searched |

## Dealer-gamma sources (not peer-reviewed, labelled)

| Claim | Quote | URL | Page/table |
|---|---|---|---|
| Glassnode signs taker side from venue data and assumes the maker is a dealer | "We then make a clear modeling assumption: the maker on the other side of the trade is a dealer providing liquidity." | https://research.glassnode.com/gamma-exposure (redirect from insights.glassnode.com/gamma-exposure) | Section "A Flow-First Approach to GEX in Crypto" (web, no page) |
| Same source on why the equity heuristic fails | "A simple case where 50% of OI came from takers buying (dealers short) and 50% from takers selling (dealers long), ... the net dealer exposure is close to zero" | same | Section "Why the Equity Heuristic Fails in Crypto?" |
| Finance Research Letters 2026 on expiry and gamma proxy | "Bitcoin option expiration, gamma exposure, and intraday price reversals" (DOI 10.1016/j.frl.2026.110340), reported via news only | not seen | not seen. Secondary summaries only (CryptoSlate, altfins, securities.io); not verified |

## Hosts that failed or were not fully read

- insights.deribit.com/?p=55938: fetched, a listing page with no article body. The claim of a 31.6% / 36.5% gap between Deribit's direction label and an alternative method is NOT confirmed (not seen).
- blog.amberdata.io (Amberdata "3 top takeaways"): redirected to a Kaiko acquisition news page; not followed. The "around 30 heuristics" claim is NOT verified.
- sussex.figshare.com file URL returned 202/empty; the figshare API (api.figshare.com) and ndownloader link worked.
- Elsevier JFM version of Paper 1: not fetched (paywall; not attempted).
- Paradigm block-trade blog: found in search only, not read.

## Answers to the lab's two questions (inference)

**(1) Is "makers are dealers" reasonable on Deribit?**
- Inference: the only paper that explicitly makes the assumption is Glassnode's, and it states it as a modeling choice ("clear modeling assumption"). The Alexander et al. paper uses the taker/initiator sign as the demand side without testing who the maker is. The thesis reports, by private correspondence, that Deribit option makers hedge only on Deribit futures (pdf p.8), which says where they hedge, not whether they are net long or short options.
- Inference: no peer-reviewed source found that measures maker net option positions on Deribit. So the papers do not show that maker signs differ from taker-implied signs. They also do not show they match. The risk is in block trades (25+ contracts), which are negotiated off-book, and in the 2019-2021 window where Alexander et al. report aggregate takers buying ATM and selling OTM (Table 6), a pattern that a dealer-short-gamma story would also predict. Treat "makers are dealers" as an untested assumption for block and large trades.

**(2) Which horizon and target did the literature find signed crypto option flow to matter for?**
- Inference from Paper 1 (the only one with signed flow regressions): the strongest signal is on implied volatility and realised volatility at 1-hour and 1-day horizons (Table 5, with coefficients above). Returns show no effect from signed imbalance at 1h, 1d, 5d. Table 7 and 8 show ATM and OTM IV changes respond to hourly net buying pressure with alpha3/beta3 positive and significant.
- Inference: the horizon found is hours to a day, on IV, with volatility rather than direction as the dominant channel (p.26). The one claim of a returns effect (expiry-day reversal, Weiss et al. 2026) is not seen in full and cannot be used yet.
- Caveat: the 2019-2021 sample is pre-2022 only; the JFM version and any later data may differ, and the paper's own annual figures have at least one inconsistency (see Paper 1 check).
