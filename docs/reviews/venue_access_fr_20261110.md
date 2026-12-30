# Venue access from France, 2026-11-10

The owner asked (2026-11-10) that nothing be left for him to check. R439's and R440's FINDINGS said: "whether the
owner can hold positions on all five venues from France was not checked." This file checks it.

**How it was done.**
- One read-only Haiku agent searched the web.
- I then re-read the decisive pages myself: the venues' own terms, the AMF white list and the ESMA statement.
- Pages were read on 2026-11-10 through a fetch tool, which summarises. KuCoin's terms were also downloaded and
  matched word for word. Gate's and MEXC's pages refuse plain downloads (HTTP 403), so their wording comes from the
  fetch tool only.
- **This is not legal advice.** It records what each venue and regulator says about itself. Status: evidence, not a
  result. No frozen file was edited.

## Answer
**None of the four centralised venues in the carry books serves a French resident with perpetual futures.** Every
forward carry lane has at least one leg on one of them:

| Lane | Books' venues |
|---|---|
| R278 | gate+hyperliquid, binance+mexc, gate+mexc |
| R279 | KuCoin books |
| R294 | mexc+lighter |
| R390 | binance+gate |
| R440 | binance, gate, hyperliquid, mexc, kucoin |

The forward lanes still measure whether the edge exists. They do not measure a book the owner can hold from France.

## By venue
| Venue | France, by its own terms or notices | Regulator record | Read |
|---|---|---|---|
| **MEXC** | **Excluded.** Terms (last updated 13 Oct 2026), "Prohibited Jurisdiction" clause 1: no services and no registrations in France, its outermost regions included. | Not on the AMF white list. | Fetch tool, quoted |
| **KuCoin** | **Excluded.** Global terms (last updated 29 Oct 2026), Article 17(5): France is a "Restricted Location". | KuCoin EU Exchange GmbH holds a MiCA licence (Austrian FMA), passported to France from 27 Nov 2025 (AMF page dated 4 Dec 2025). It lists custody, exchange, placing and transfer, but no derivatives. | **Downloaded and matched** |
| **Gate** | **Excluded on the global platform.** User agreement, clause 2.5: France is a Restricted Location (also Germany, Spain, the Netherlands, Austria and Malta). | Gate Technology Limited holds a MiCA licence (Malta MFSA), passported to France from 30 Sep 2025 (AMF white list page dated 28 May 2026). It lists custody, trading platform, exchange, order execution and transfer, but no derivatives. | Fetch tool, paraphrased (no date found on the agreement) |
| **Binance** | **Stopped serving France on 1 Jul 2026.** Binance had no MiCA licence. Reports say French users lost spot, margin and futures and kept withdrawals only. | Not on the ESMA interim register as of an August 2026 report. A French application is reported; no decision found. | Secondary only (Cointelegraph, The Block, several others); Binance's own notice not read |
| **Hyperliquid** | **Not named.** Terms ([app.hyperliquid.xyz/terms](https://app.hyperliquid.xyz/terms), last updated 15 Jun 2026), clause 1.6: the US, Ontario and sanctioned territories. Clause 1.9: the user alone judges whether their own law allows it. Clause 1.7: outcome markets are closed wherever the law would ask for a licence nobody holds. | No authorisation anywhere. | Page read in the browser, 29 Dec 2026 |
| **trade.xyz** (share contracts on Hyperliquid) | **Not named, but a catch-all.** Terms ([trade.xyz/terms](https://trade.xyz/terms), 6 Sep 2026), clause 2.2: the US, Canada, the UK, sanctioned territories, and (e) anyone under the laws of a place where access "would be unlawful or would require us or any third party to obtain any license" not obtained. Whether French law puts a resident there is **not settled**. | No authorisation found; not searched. | Page downloaded and read, 29 Dec 2026 |
| **Lighter** | **Not excluded.** Terms (last updated 21 Dec 2026, read 29 Dec 2026) restrict the US, Canada, the UK, China, North Korea, Russia, Ukraine, Cuba, Iran, Venezuela, Sudan, Belarus, Myanmar, Syria and now Turkey. France and the EU are not named. No clause against collecting public data by program. | No authorisation anywhere. | Page downloaded and read |

## EU rules that apply to all of them
- **France, AMF decision of 1 August 2019 as amended on 19 November 2026, published 3 December** (read 30 December on a law firm's page, [ORWL](https://www.orwl.fr/en/crypto-perpetual-futures-france/), and in the
  [trade press](https://forextraders.com/forex-news/frances-amf-brings-crypto-perpetual-futures-under-retail-cfd-rules/); the AMF's own text not reached): perpetual contracts on crypto-assets offered to French retail clients follow the CFD rules.
  Leverage up to 10 on a trading venue of the EU, through an authorised investment firm; up to 2 elsewhere, still through an authorised firm; with no authorised firm the **offer** is unlawful. According to that firm a decentralised venue cannot
  qualify. **What it changes here:** the duty is on the platform, not on the client, but Lighter, Paradex, Hyperliquid and trade.xyz can be blocked or close to French residents at any time (one decentralised perpetual exchange was put on the AMF's
  blacklist on 27 February 2026), and trade.xyz's clause 2.2 (e) seems to point at France more than before (my reading). The decision names crypto-assets; share contracts already fell under the 2019 rules on CFDs. **OKX Europe Markets** (Malta, investment firm) and Kraken's European firm are the
  two places where our leads can be held under a licence. Leads on the other four carry this risk on their card.
- **France:** the MiCA transition ended on 1-2 July 2026 (AMF notices of 5 Feb and 6 Jul 2026). Unauthorised crypto
  providers must stop serving French clients. The AMF's crypto blacklist (latest 8 Oct 2026) names none of the six
  venues, but the list is not exhaustive.
- **ESMA, 24 Feb 2026 (ESMA35-243228190-8024):** derivatives sold as perpetual futures are likely CFDs when they meet
  the CFD definition. Retail CFD rules then apply: leverage caps, a risk warning, margin close-out and negative-balance
  protection. Trading on a venue or having a funding mechanism does not change that. The duty falls on the firm
  offering the product.
- **DEX use by a French resident:** a Paris law firm (Kohen Avocats, 7 Nov 2026) wrote that no text names Hyperliquid
  in France, but it is authorised nowhere. Using the interface does not make the user an offender. The user gets no
  investor compensation, no regulated leverage control and no custodian.
  - This is one firm's opinion, not a ruling.

## What it means for the program
1. **The confirmed carry edge sits on venues the owner cannot use from France.** R275, R437 and R439 earn +10 to
   +18%/yr on seen rows only because they include Binance, Gate, MEXC or KuCoin legs.
2. **The DEX-only book does not beat cash on seen rows.** These are the only venues found not to exclude France.
   - R288 hyperliquid+lighter: +3.53%/yr at 1x (NW t 7.34) against the 4.13% T-bill.
   - R288 dydx+lighter: +2.65%/yr, t 1.11.
   - dYdX's terms were not checked.
3. **The regulated EEA routes are already in the queue:**
   - M484/R430 OKX Europe X-Perps: NULL on BTC/ETH.
   - M487/R418 Kraken EEA: does not clear its frozen screen.
   - M488 Coinbase CDE against Kraken: execution capture only.
   - M490 cross-sectional alt X-Perp carry on OKX Europe: UNTESTED, the open lead.
   - OKX's own X-Perps guide says they are open to all 30 EEA countries, so France is included. Availability still
     "may vary" by residence and account, and the regulator records were not reached. See "OKX Europe X-Perps,
     checked later the same day" below.
4. **Paper lanes keep running.** They are the only way to learn whether the edge holds live. But a PASS on R278,
   R279, R294, R390 or R440 would not, by itself, give the owner a book they can hold from France. `lab.gate.go_real()`
   and the owner's own legal check decide any real use.

## OKX Europe X-Perps, checked later the same day
**How it was done.**
- One read-only Haiku agent searched the web.
- I re-read OKX's X-Perps guide myself through the fetch tool, which summarises:
  https://www.okx.com/en-eu/learn/what-are-x-perps-guide-for-european-traders (published 15 Apr 2026, modified
  29 Oct 2026, from the page's metadata).

**OKX's own guide says, quoted:**
- "X-Perps are available to eligible traders in the EEA, which includes all 30 European Economic Area countries."
  France is one of the 30. The page names no country, included or excluded.
- Requirements: "Be 18+ and reside in one of the supported EEA countries". The user also needs a verified account
  with KYC and must pass "a mandatory appropriateness test".
- "Both retail and professional clients can trade X-Perps."
- Caveats: "Availability may vary depending on your country of residence and account status." and "Certain services
  and features may not be available in your jurisdiction."
- "On X-Perps, you can trade with up to 10x leverage." "On X-Perps, the funding rate is settled every 8 hours."
- Seller: "OKX Europe Markets Ltd ("OEM"), which is authorised and regulated by the Malta Financial Services
  Authority", "Investment Services Licence Holder (Licence No. OEML-15905)."

**Not reached, so not verified:**
- OKX Europe's terms of service. The en-eu terms URL tried returns 404, so the restricted-country clause was not read.
- The MFSA register (HTTP 403).
- The ESMA MiFID register (captcha).
- REGAFI.
- So whether OEM's MiFID passport covers France is not confirmed from a register. It is only implied by the guide's
  "all 30" sentence.

**Read:** of every route checked, this is the only one where the seller's own page puts France in scope for perpetual
futures. R441 (crypto X-Perps hedged with OKX EEA spot) and R442 (stock X-Perps hedged with the stock at a broker)
test it on paper. Before any real use the owner still has to confirm in the app that their account can open X-Perps:
the appropriateness test and the account's country decide.

## What the France-reachable routes earned on paper (same day)
Each lane was frozen before its own statistic. Excess is over a 4% hurdle on the book's capital, at 1x costs.

| Lane | Book | Window | Excess, points | NW t | Verdict |
|---|---|---|---|---|---|
| R441 | OKX crypto X-Perp short, OKX EEA spot long | 83 days, seen | +1.37 | 0.62 | reported; forward to 2027 |
| R442 | OKX stock X-Perp short, stock long at a broker | 83 days | −4.50 | −4.65 | NULL (stop) |
| R443 | OKX X-Perps against Hyperliquid perps, by funding spread | 83 days, seen | −3.05 | −0.55 | reported; forward to 2027 |
| R444 | Hyperliquid spot long, Hyperliquid perp short | 679 days | −1.43 | −3.66 | NULL (stop) |
| R445 | R444 on HYPE and BTC only, fully deployed, spot backing the perp | 679 days, seen | +6.06 (2026: +0.15) | 3.67 | reported; forward to 2027 |
| R446 | Deposit in Hyperliquid's HLP vault | 2025-01..2026-11, APRs known | +10.30 (2026: +6.65) | 1.87 | reported; forward to 2027 |
| R446 | Deposit in Lighter's LLP pool (needs staked LIT) | 2025-01..2026-11, APRs known | +69.26 (2026: +6.80) | 3.16 | reported; forward to 2027 |
| R447 | LLP with its LIT stake, the stake hedged by a LIT perp short | 2026-01..2026-11, LLP seen | +6.04 | 3.94 | reported; forward to 2027 |

- **Read:** what is reachable from France earns about the T-bill, plus or minus a point or two.
  - The cross-venue spread (R443) is large before costs but flips within a week, so a two-venue round trip eats it.
  - The Hyperliquid-only carry (R444) is steady but leaves most of its slots in cash.
  - R445 removes the idle cash and assumes portfolio margin. Its +6 points come from 2025; in 2026 it earned about the
    hurdle. Its pairs were picked after R444, so only its forward read (2027-02-08, 2027-05-09) can decide.
  - R288's DEX-only cross-venue book (Hyperliquid against Lighter, both reachable) earned +3.53%/yr at 1x on seen
    rows, below the hurdle.
  - R446's vaults earned about +10.7%/yr each in 2026, so about +6.7 points over the hurdle, with no trading by the
    depositor. LLP's 2026 level has t 3.27 on its own. It is a short position in the venue's tail: LLP lost 5.35% on
    2025-10-11. LLP also needs 1 LIT staked per 10 USDC, so its book as measured leaves out that stake and its price
    risk.
  - R447 adds the stake and hedges its price with a LIT perp short on Lighter: +10.04%/yr on all capital in 2026.
    The staking reward and the short's funding make back most of the dilution.
- The +10 to +18%/yr carry books stay on venues that exclude France (table above).

## May a program copy their public data? (read 29 Dec 2026, L184)
| Source | What the page says | Decision |
|---|---|---|
| Derive | [Terms](https://www.derive.xyz/terms-of-use) 10.3: no storing or collecting by automated means without written consent | nothing copied; earlier copies deleted |
| Paradex | [Terms](https://www.paradex.trade/terms-of-service): no "data mining, robots, scraping" of the Services, APIs included; their guide invites trading programs | read by program without keeping a copy (owner, 30 December 2026) |
| Cboe | [Terms](https://www.cboe.com/terms): one personal copy of the site's materials, no storing or publishing without consent | recorder switched off; it had written nothing since 19 Nov; the public branch `claude/cboe-chain-data` waits for the owner |
| Kraken, EEA | [Terms](https://www.kraken.com/legal/eea-terms) section 11, for clients: no automated extraction from "Our Content", pricing data included; their [documentation](https://docs.kraken.com/exchange/guides/rest/api-keys) opens market data to programs without a key | documented public endpoints only, nothing republished |
| trade.xyz | Clause 4.1.5 covers the website only; prices come from Hyperliquid's API | unchanged |
| Hyperliquid | Only abuse and going round the rate limits are forbidden (3.1.8) | unchanged |
| Lighter | No clause ([terms](https://lighter.xyz/terms), 21 Dec 2026) | unchanged |
| OKX Europe, Pendle, Binance, Bitfinex, Deribit, Bitstamp, Orderly | Terms not reached | to read before the next new copy |

## Not checked
- Binance's own notice and restricted-country page.
- Whether clause 2.2 (e) of trade.xyz's terms covers a French resident.
- ESMA's MiCA register CSVs.
- dYdX's terms.
- Whether any venue blocks French IP addresses in practice.
- Whether a non-French entity of the owner's could use these venues (a legal question for the owner's adviser).

## Sources (read 2026-11-10)
- MEXC terms: https://www.mexc.com/terms
- KuCoin terms of use: https://www.kucoin.com/legal/terms-of-use
- Gate user agreement: https://www.gate.com/user-agreement
- AMF white list, Gate Technology Limited: https://www.amf-france.org/en/warnings/white-lists/daspcasp/gate-technology-limited
- AMF white list, KuCoin EU Exchange GmbH: https://www.amf-france.org/en/warnings/white-lists/casp/kucoin-eu-exchange-gmbh
- Lighter terms: https://lighter.xyz/terms
- AMF, 5 Feb 2026: https://www.amf-france.org/en/news-publications/news/amf-reminds-digital-asset-service-providers-transitional-period-allowing-them-continue-providing
- AMF, 6 Jul 2026: https://www.amf-france.org/en/news-publications/news-releases/crypto-assets-end-pacte-law-and-european-mica-regulation-transitional-period-establishes-new-role
- ESMA statement, 24 Feb 2026: https://www.esma.europa.eu/sites/default/files/2026-02/ESMA35-243228190-8024_-_Public_statement_on_derivatives_in_scope_of_the_CFD_product_intervention_measures.pdf
- Binance and France (secondary): https://cointelegraph.com/news/binance-eu-service-limits-july-1-mica-effect and https://theblock.co/post/406766
- Kohen Avocats, 7 Nov 2026: https://kohenavocats.fr/?p=2163381

## Addendum of 2026-12-22: the AMF's decision on perpetuals, and two EU-regulated venues
**What was read.** The AMF's product decision of 1 August 2019 as amended on 19 November 2026 (in force 3 December 2026),
the PDF in full. One Trading's and Bitstamp's own pages. A Haiku reader looked for country lists; what only the press says
is marked so. This is not legal advice.

**The decision (articles 1 and 2, annex I).**
- It names a new product, the "contrat perpétuel sur crypto-actif" (CPCA), and a "plateforme de négociation de CPCA": a
  trading venue of the EU, or one of another country "offrant à la négociation des CPCA" when that country has an
  investor-protection framework and a cooperation agreement with the AMF. It names no venue.
- Minimum initial margin for a retail client on a crypto-asset: **10% (10x) for a CPCA traded on such a venue, 50% (2x) for
  any other** (annex I, point 4). Shares 20% (point 5).
- On such a venue the duties fall on the investment firm that gives the client access (article 2.2). Positions are closed
  progressively at half the margin; losses cannot exceed the account.
- **For the lab:** Kraken's contract list (2026-12-14) marks 189 of 195 perps `mtf: true`, and 134 carry a 10% retail
  schedule. On the 55 others, count 2x. Hyperliquid was not on the AMF's blacklist export of 14 December; Aster and
  ApeX were.

**Two venues the lab had never compared.**

| | One Trading (Amsterdam) | Bitstamp Financial Services (Ljubljana; owned by Robinhood) |
|---|---|---|
| Licence | OTF, supervised by the AFM, MiFID II | MTF, supervised by the ATVP |
| Leverage, retail | up to 10x, after an appropriateness test | up to 10x |
| Fees, maker / taker | −0.5 / +1.5 bp by API; 10 / 20 bp in the app | −0.5 / +1.5 bp ("introductory") |
| Funding | every 4 h: r (0.179 bp) + the premium beyond ±5 bp, **halved on 2026-09-24 between 08:00 and 12:00 UTC**; its page gives the halved form without r outside the band | every 8 h: the premium beyond ±1 bp; no interest term |
| France, on its own pages | not named, neither in nor out; terms §6.2 keep the right to refuse countries; published in English, Lithuanian, Polish, Portuguese and Romanian | not named; "some countries: professionals only", the list was not found; its key information document exists in French |
| France, in the press | Revolut X, which routes to it, leaves France out at launch with Belgium, Germany, Spain and Italy (Cryptoast, The Paypers) | nothing found |

**Status:** access from France is not established for either. R566 found nothing to hold there today (0.90 bp a day of
capital, under the bill), so the question is not urgent.

Sources, read 2026-12-22: [AMF decision](https://www.amf-france.org/sites/institutionnel/files/private/2026-12/D%C3%A9cision%20d%27intervention%20sur%20les%20CFD%20du%201er%20ao%C3%BBt%202019%20modifi%C3%A9e%20le%2019%20novembre%202026.pdf),
[One Trading funding](https://docs.onetrading.com/futures/funding-rate-methodology), [fees](https://www.onetrading.com/fees),
[eligibility](https://support.onetrading.com/hc/en-gb/articles/34863040867729-Am-I-eligible-to-trade-futures),
[Bitstamp trading information](https://www.bitstamp.net/derivatives/perpetual-futures/trading-information/),
[fees](https://www.bitstamp.net/legal/fee-schedule/perpetuals-related-services/),
[Cryptoast on Revolut X](https://cryptoast.fr/revolut-x-futures-crypto-effet-levier-europe/),
[The Paypers](https://thepaypers.com/crypto-web3-and-cbdc/news/revolut-x-launches-regulated-crypto-futures-in-europe-via-one-trading).
