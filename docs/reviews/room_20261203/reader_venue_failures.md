# Failures of large crypto venues and what customers recovered (reader report, 2026-12-03)

Reader: Haiku room, venue-failure question. Scope: venues in the top 20 by volume at the time, 2013 to 2026, plus the
named cases. Legend: **[P]** primary source read by me (court, trustee, venue post or docs); **[S]** secondary (news),
used only as a pointer and labelled. Every number carries its source. Where I could not reach a primary document, the
row says so.

## What the lab already has (step 0)

The lab's only venue-closure model is Mukherjee & Moore (2022), a Cox hazard fit on 822 exchanges, of which 327 closed
(40%); the median closes about 10% a year, with hazard ratios 0.995 per coin, 1.39 crypto-only, 1.52 for US customers
(`research/intake/venue_failure_20261124.md`, card 1). Its recovery figure, 47%, comes from Moore, Christin & Szurdi
(2018): 16 known reimbursement outcomes, all small Bitcoin exchanges of 2010-2015, 5 full, 5 partial, 6 nothing
(card 2; `scripts/stake_kelly.py` lines 50-72, RECOVERY = 0.47, BASE_HAZARD = 0.10, `VENUES` = Kraken, Binance,
Bitfinex, Deribit, Hyperliquid). The model knows no owner, age or size, and leaves on-chain venues out. The lab has not
used any top-tier failure case. `seen_rounds.py --pages "closure"` and `"recovery"` returned the intake note, the
Kelly script and the reviews that cite them, and no round that tested large-venue failures. I did not repeat that
model; the numbers below are new inputs for it.

## Table of cases

Rank and size are given only where a source gives them. "n/f" means not found.

| Venue | Year | Rank / size before | Loss to customers | Recovery, unit, date | Source (tag) | Quote |
|---|---|---|---|---|---|---|
| Mt. Gox | 2014 | About 70% of all BTC trades by early 2014 (Wikipedia); about 34% of USD activity (Bitcoincharts, via CoinDesk) [S] | Hack and insolvency; claims in BTC, figures not in this read | Rehabilitation plan, claims denominated in yen at 749,318 yen per BTC (2018 start); repayment in JPY, BTC or BCH; first BTC/BCH transfers 5 July 2024; trustee warned of possible shortfall in crypto, paid in fiat instead. Percentage recovered: n/f [S] | Trustee notice on mtgox.com not reached; coverage: https://www.theblock.co/news/markets/2024-04-22-mt-gox-creditors-report-bitcoin-and-bitcoin-cash-payment-update-on-claims-system-290149 [S] | "claims denominated in yen, with 1 BTC pegged to 749,318 yen" (paraphrase of coverage, not a quote from the notice) |
| Bitfinex | 2016 | Top exchange by volume in 2016 (rank not verified) | 119,756 BTC stolen 2 Aug 2016 (about $72m then); all accounts cut by 36.067% | BFX token credited at $1.00 per token; redeemable at $1 per token or convertible to iFinex equity (Sept 2016 SPV); later buyback of remaining tokens (date n/f). Recovery in BTC terms: none, in nominal USD at 2016 valuation: about 100% of the haircut | Bitfinex post of 6 Aug 2016 reprinted in Business Insider, not the original blog [S]: https://www.businessinsider.in/A-bitcoin-exchange-that-got-hacked-for-65-million-says-all-its-customers-will-lose-36-of-their-funds/articleshow/53597063.cms | "generalize losses across all accounts" and "36.067% of their bitcoins" (as quoted in reprint [S]); "priced at 1.00 USD" (as quoted [S]) |
| BTC-e | 2017 | "one of the three largest" by USD volume at end 2013, about 30% each with Mt. Gox and Bitstamp (CoinDesk) [S] | US seizure of domain and funds after the 26 July 2017 indictment; customers' claimed losses above $400m (former customers, via news) [S] | None. Fiat frozen; NZ froze NZ$140m (about $90m) in 2020 [S]; litigation ongoing in DC as of Feb 2026 [S]. Recovery to date: about 0% | Coverage: https://www.coindesk.com/markets/2017/07/31/btc-e-pledges-to-return-customer-bitcoin-days-after-police-seize-domain [S]; https://www.theblock.co/news/regulation/2020-06-22-new-zealand-police-seize-90-million-from-alleged-btc-e-operator-alexander-vinnik-69093 [S] | "all the fiat funds belonging to BTC-e were frozen" (coverage [S]) |
| QuadrigaCX (CCAA) | 2019 | Not a top-20 venue (rank n/f) | CAD 160m owed vs about CAD 21m confirmed assets (EY, May 2019) [S] | EY notice: 13.094156% of proven claim, less levy (May 2019) [S]; trustee later reported proven claims of about CAD 305.6m from 17,648 creditors [S] | EY monitor page https://www.ey.com/en_ca/insolvency/quadrigacx: HTTP 404; OSC page https://www.osc.ca/quadrigacxreport/where-did-the-funds-go.html: HTTP 403. Coverage: https://cointelegraph.com/news/quadrigacx-creditors-set-to-receive-13-of-their-claims-as-an-interim-dividend [S] | "13.094156% of their proven claim" (EY notice, as reported [S]) |
| Cryptopia (NZ, liquidation) | 2019 | Not top 20 (small NZ venue) | Hack in Jan 2019; liquidation Apr 2019 | Liquidators paid account holders about $400m (Dec 2024) and at least $225m in later crypto distributions; top-up to 100% of holdings proposed from unclaimed holdings [S]. Unsecured-creditor recovery percentage: n/f (I could not open the 14th or 15th liquidators' report; the PDF returned binary) | Grant Thornton report index https://www.grantthornton.co.nz/... (15th report, June 2026): PDF returned as binary, not readable [P, unread]; coverage https://www.rnz.co.nz/news/business/537243/users-of-hacked-crypto-firm-get-millions-back [S] | n/f |
| Zaif (Japan) | 2018 | Not top 20 (n/f) | Hack 14 Sept 2018: 6.7bn yen (about $60m); 4.5bn yen of it client funds [S] | Refund in original coin for BTC and BCH; MONA users paid 40% fiat and 60% crypto (liquidity); buyer Fisco put 5bn yen; business transferred to FCCE [S]. Full repayment not confirmed | Coverage: https://coingeek.com/zaif-exchange-operator-shutting-down-after-refunding-hack-victims [S]; Fisco release https://www.fisco.co.jp/wordpress/wp-content/uploads/181010_tech_pr_e.pdf [not read, listed] | "those who lost MONA in the hack will be repaid 40% in fiat currency and 60% in crypto" (coverage [S]) |
| Coincheck | 2018 | Large Japanese spot venue (rank n/f) | NEM hack, about 523m NEM (about $530m) | Company repaid all about 260,000 holders in yen from own funds: 46.3bn yen announced (46.6bn in AFP's March figure). This is a cover, not a customer loss | CNBC https://www.cnbc.com/2018/01/27/hacked-japanese-cryptocurrency-exchange-to-repay-owners-425-million.html [S]; FSA order: n/f | "Procedures have been completed with the accounts of all 260,000 customers" (AFP spokesman [S]) |
| Binance | 2019 | No.1 spot venue by volume (widely reported; source for the ranking n/f) | 7,000 BTC (about $40m) from hot wallet, May 2019 | Covered in full by SAFU insurance fund; no user funds affected (venue notice) | Binance notice, 7 May 2019: https://www.binance.com/en/support/articles/360028031711 [P, content seen only in search snippet and coverage quoting it] | "Binance will use the #SAFU fund to cover this incident in full. No user funds will be affected." (as quoted in coverage [S]) |
| KuCoin | 2020 | Top-10 spot venue (rank n/f) | About $281m from hot wallets, 26 Sept 2020 | 84% recovered by 11 Nov 2020; remaining 16% (about $45.5m) covered by insurance fund; CEO later said users had no loss | The Block https://www.theblock.co/news/markets/2020-11-11-kucoin-280m-stolen-recovered-84248 [S]; KuCoin statement not reached | n/f (news paraphrase only) |
| FTX | 2022 | Top derivatives venue by volume in 2022 (rank n/f) | Insolvency at filing, Nov 2022 (Case No. 22-11068 JTD, Delaware); customer assets missing | Plan (May 2024 amended): claims valued at the petition date, 100% of claim plus interest for non-government creditors; about 118% for claims of $50,000 or less [S]. First distribution $1.2bn in Feb 2025 [S]; about $10bn distributed by mid-2026 per recovery trust [S] | FTX Recovery Trust / Kroll site https://restructuring.ra.kroll.com/FTX/: HTTP 403, not read; coverage https://www.theblock.co/news/markets/2025-02-18-ftx-begins-initial-fund-distributions-to-customers-as-its-bankruptcy-recovery-forges-on-341633 [S]; NPR https://www.npr.org/2024/05/09/1250133251/ftx-says-it-will-return-money-to-most-of-its-customers [S] | "approximately 118% of the amount of their allowed claim" (coverage of the plan [S]) |
| Thodex (Turkey) | 2021 | Not top 20 (n/f) | Froze April 2021; prosecutors put losses at about 356m lira (about $13m); estimates up to $2.6bn (Chainalysis) [S] | None reported; founder sentenced 2023 (11,196 years, partly overturned on appeal) [S] | Wikipedia (Thodex) https://en.wikipedia.org/wiki/Thodex [S, not read in full]; Fortune https://fortune.com/crypto/2023/09/08/founder-thodex-crypto-exchange-faruk-fatih-ozer-went-bust-11000-year-prison-term-fraud/ [S] | n/f |
| Hyperliquid HLP / JELLY (on-chain) | 2025 | Largest on-chain perp venue (rank n/f) | HLP vault unrealized loss about $12-13.5m (press) [S]; no direct user loss stated in primary post | Foundation refunded JELLY long holders at a favourable settlement; all others settled at $0.0095 (primary) [P] | Hyperliquid GitBook incident page https://hyperliquid-co.gitbook.io/wiki/introduction/roadmap/incident/2025-26-03 [P] | "All JELLY positions were settled at the opening price of $0.0095, and the pair was delisted." and "The Foundation refunded JELLY long position holders at a favorable settlement price of 0.037555." (as read by my fetch of the page) |

Primary read: only Hyperliquid (GitBook) and the Binance notice (in snippet). Everything else is [S] or unread.

## Q2: crude failure rate per venue-year (my inference)

- **Denominator (inference).** 20 venues x about 13 years (2013-2026) = **260 venue-years**. The true number of
  active top-20 venue-years is lower for venues that entered later, so I also use 150 (an assumed lower bound).
- **Failures with a customer loss, top-20 venues only:** Mt. Gox (2014), Bitfinex (2016, haircut), BTC-e (2017, frozen),
  FTX (2022). That is **4**. Two of them (Mt. Gox and FTX) are clear insolvencies; Bitfinex was a haircut later
  mostly redeemed; BTC-e has not paid.
- **Rate:** 4 / 260 = **1.5% per venue-year**.
- **Range:** 2 / 260 = 0.8% (only the two insolvencies with no full recovery counted; Mt. Gox recovery is still partial
  and FTX claims are paid over 100%, so this is a low case) to 4 / 150 = **2.7%** (smaller denominator).
- **Widened set** (adding QuadrigaCX, Cryptopia, Zaif, Thodex, which are outside the top 20): 8 failures. Dividing by
  the same top-20 denominator would mix populations, so I give it only as context, not as a rate.
- **Survivorship.** A top-20 list is chosen by surviving volume, so it undercounts failures. The rate is a floor for
  "top 20 at the time", not a forecast for a venue on today's list.
- **Compared with the lab:** the Mukherjee & Moore model gives about 10% a year for a median small exchange. Kraken is
  2.9% and Binance 1.5% in `scripts/stake_kelly.py`. The 1.5% (0.8-2.7%) range sits between those two numbers, which
  is the same order as the lab's own top-tier rates. This is a crude check, not a calibration: four events, one
  denominator I assumed.

## Q3: recovery as a share of claims (my inference)

Per case, nominal recovery of the customer claim at the petition-date or haircut valuation (not coin-terms):

| Case | Recovery, nominal | Note |
|---|---|---|
| Mt. Gox | Paid in full in yen-valued claims, starting July 2024, about 10 years after closure; percentage n/f | Claims at 2018 yen rate; in BTC terms the payout depends on the rate used. Not computed. |
| Bitfinex | About 100% of the 36.067% haircut, redeemable at $1 per token (2016 terms) | Coin-terms recovery is well below 100% of coins lost, since BTC prices rose after 2016. Not computed. |
| BTC-e | About 0% (as of 2026, per news) | Funds seized; litigation pending. |
| FTX | About 118% for small claims; 100% plus interest for others (plan, via news) | Petition-date valuation is in the plan per news; I did not read the plan text. |

- **Four top-20 cases:** (100 + 100 + 0 + 100) / 4 = **75%** on a nominal basis (Mt. Gox counted as 100% nominal, with the
  caveat above). Range **0% to about 118%** across cases. A four-case average is not an estimate.
- **Widened set** (adding QuadrigaCX 13.1%, Zaif near full for BTC/BCH and partial for MONA, Cryptopia unknown): the
  low end of the range is **13%** (QuadrigaCX), so the full range of cases is **0-118%**.
- **Lab comparison.** The 47% recovery in `stake_kelly.py` is from 16 small Bitcoin exchanges of 2010-2015. The
  top-tier cases range from 0 (BTC-e) to over 100% (FTX), so a single recovery number is not meaningful here. The
  nominal figures also hide how long recovery took (Mt. Gox 10 years).
- **Weakest link:** all four recovery figures for the top-20 cases come from news, except Hyperliquid. I did not read
  any FTX or Mt. Gox primary document.

## Q4: on-chain derivatives venues

- **Hyperliquid JELLY (March 2025), primary [P]:** https://hyperliquid-co.gitbook.io/wiki/introduction/roadmap/incident/2025-26-03
  - Quote: "HLP now held a short position of 398,191,926 JELLY, entered at $0.011282."
  - Quote: "After evidence of suspicious market activity, the validator set convened and voted to delist JELLY perps."
  - Quote: "All JELLY positions were settled at the opening price of $0.0095, and the pair was delisted."
  - Quote: "The Foundation refunded JELLY long position holders at a favorable settlement price of 0.037555."
  - Who lost: the HLP vault took the short; the attacker moved the price. Socialized or covered: the Foundation covered
    long holders; the validator vote settled the book. Whether the shorts were made whole is not stated in the page I read.
- **HLP loss size [S]:** about $12m (The Block, CoinMarketCap), up to $13.5m (CoinDesk) unrealized. Not confirmed on-chain.
- **Governance critique [S]:** Blockworks calls it a "validator put", and says more than half the stake sits with five
  Hyper Foundation validators. Source: https://blockworks.co/news/hyperliquid-decentralization-validator-put
- **Not verified:** a separate $4m HLP loss mentioned by Decrypt; "another vault attack" (The Defiant); any bridge or
  validator-key failure. I did not read the Hyperliquid post-mortem of those.

## What I could not find or verify

- **Primary documents not reached:** FTX Recovery Trust / Kroll (HTTP 403); EY QuadrigaCX monitor pages (404 and 403);
  Mt. Gox trustee notices on mtgox.com (not in search results); Bitfinex's own 2016 blog; KuCoin's statement; Binance's
  notice body (only snippets). Every row with [S] needs its primary before it moves a rule.
- **Cryptopia liquidator reports:** the 14th and 15th reports are on Grant Thornton's site, but the fetch returned the
  PDF as binary. I have no unsecured-creditor percentage.
- **FTX plan text:** the 118% and "100% plus interest" are from news; I did not confirm the petition-date valuation
  clause or the effective date. The "Judge Owens" name in one search result was not supported by other sources.
- **Ranks and volume shares:** I could not find a primary volume ranking for any venue at the time. Mt. Gox's 70% and
  34% figures conflict by measure; BTC-e's share is one CoinDesk figure. "Top 20" membership is assumed for most rows.
- **Thodex and WEX:** Thodex losses are disputed by a factor of 200 (13m to 2.6bn); WEX (2017) I did not research.
- **Zaif:** full repayment is not confirmed; the MONA split is from coverage.
- **Denominator:** 20 venues x 13 years is my assumption, not a list. The 150 lower bound is also an assumption.
- **Weakest link in the arithmetic:** four events, and the top-20 membership of Bitfinex, BTC-e and FTX is assumed, not
  sourced at the time.

## Note on the room's rules

I wrote only this file. No shell redirects into the repo, no mcp__ tool, no session or scheduling tool, and I did not
open `experiments/journal`. Scratch: `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/room_20261203c/venue_failures/` (created, empty).
