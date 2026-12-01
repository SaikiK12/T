# Miss check B: "151 Trading Strategies", chapters 8-20 (FX to infrastructure)

Reader: room subagent, 2026-12-01. Scope: every numbered strategy in chapters 8-20 of Kakushadze and Serur. Only this report was written under the repo.

## Source read

- **Copy read:** arXiv:1912.04492, "151 Estrategias de Trading" (Spanish edition), 398 pages, full text: https://arxiv.org/pdf/1912.04492 (abstract page https://arxiv.org/abs/1912.04492). The arXiv comments say it is the complete version of the Spanish book, translated from the 2018 English edition (Palgrave, ISBN 978-3-030-02791-9), and point to SSRN 3247865 for the English text.
- **Read in full:** body text of chapters 8 to 20 (extracted text lines 5064-7800, PDF pages 95-146). Section numbers and strategy names below are the Spanish edition's, translated by me. I did not read the English text, so English numbering is unsure, though the TOC structure looks identical.
- **Springer copy:** https://link.springer.com/book/10.1007/978-3-030-02792-6 returned HTTP 404 to WebFetch, and the Springer PDF link timed out. A search snippet labels the Springer book "RETRACTED BOOK". I did not verify the reason. Treat the book as a catalogue of rules, not as evidence that they work.
- **Scratch copy:** /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/book151/arxiv_1912.04492.pdf (text: .../book151/arxiv.txt, cleaned chapters: .../book151/body.txt).
- **Lab files checked:** registry/rounds.csv (all 315 rows, titles and verdicts read), registry/methods.csv (rows for each family, read by id), docs/reviews/mechanism_map.md (read in full), docs/reviews/family_ledger.md (read in full), docs/reviews/open_questions.md (grepped). No experiments/*/journal/ folder was opened, and no recursive grep was run.

## Source codes

- S = structural or forced flow (a rule, mandate, index, tax or deadline makes someone trade)
- P = risk premium
- B = behavioural or price pattern
- A = arbitrage between related instruments
- "found" = a round or a methods row tests the same rule or mechanism on crypto; "partial" = a close analogue or a blocked/untested row only; "not found" = no lab match after searching the terms named in each row.

## Table (63 items: 62 numbered sections plus the three unnumbered chapter-20 approaches; 17.2 is a description, not an investable rule)

| # | Strategy (section) | Rule | Code | Crypto analogue | Lab rounds found (quote) or search |
|---|---|---|---|---|---|
| 1 | FX HP-filter MA crossover (8.1) | HP-filter spot, then MA crossover; long/short | B | spot trend on BTC/ETH | found: R229 "Fixed nine-horizon daily spot trend ensemble ... Val1x Sharpe1.261 vs matched1.227" (NULL); R237 "FX spot ... add nothing" |
| 2 | FX carry (8.2) | long high-rate currency forward, short low | P | perp funding carry; cash-and-carry | found: R190 "hedged funding carry on liquid perps ... Primary +12.7%/yr t3.80" (CONFIRMED); R275 "best gate+hyperliquid L14d th5% K20 +9.73%/yr t 12.70" |
| 3 | Cross-sectional carry, high-minus-low (8.2.1) | rank by forward discount; long top quantile, short bottom | P | cross-sectional funding-level sort | found: R302 "pick fund3 h1 top150 ... fails all three checks: valid -7.2 t -0.71" (NULL) |
| 4 | Carry on the dollar (8.3) | average forward discount of a basket, long/short USD | P | market-wide funding as a timing signal | found: R297 "Market funding response to up days ... does not time the market" (NULL); R207 "high market carry predicts BTC crashes ... Reversed" (NULL) |
| 5 | Momentum + carry combo (8.4) | minimum-variance weights over two return series | P | momentum + funding combo | partial: R228 "Static convex allocation among archived flow books" (NULL); R253 "ERC selected; validation Sharpe 1.529 vs 1.688" (NULL); no momentum+carry combo run |
| 6 | Triangular FX arbitrage (8.5) | cycle A→B→C→A; trade when the round-trip product exceeds 1 | A | same-venue triangular arb on spot pairs | partial: M247 BLOCKED ("no venue, latency, depth, stale-quote, leg-failure, inventory or withdrawal rule"); not tested |
| 7 | Roll yield (9.1) | long backwardation, short contango on futures | P | dated-futures basis, roll | found: R301 "Quarterly dated-futures basis cross-section ... fails all three checks: valid net 1x +1.2 bp/day t +0.16" (NULL); R529 index roll front-run (NULL per mechanism_map row "Index-fund rolls") |
| 8 | Hedging pressure, COT (9.2) | long low hedger-long share, short high; 6-month holds | S | hedger (miner, treasury company) positioning in CME BTC/ETH futures | partial: M220 COT speculator z-score (FX, BLOCKED); R211 "top_acct reversed ... contrarian" (NULL; traders, not hedgers) |
| 9 | Commodity diversification (9.3) | passive or tactical allocation to commodities | P | none for a crypto basket | partial: R253 static allocations (NULL); R228 |
| 10 | Commodity value (9.4) | long low P5/P0 (cheap), short dear, monthly | P | fundamental value (protocol fee yield) | found: M271 "Fee yield ... R282 NULL: rank IC -0.020 at 24 h (t -3.5)" |
| 11 | Commodity skewness premium (9.5) | long lowest-skew quintile, short highest | P | realized-skew sort | found: R238 "Eight cross-sectional features (... skew ...) ... All 16 fail discovery 2021-23" (NULL) |
| 12 | Valuation model, OU on log spot (9.6) | fit OU, trade futures away from model price | B | model residual on dated/perp futures | partial: R503-R506 CME commodity term-structure carry (REGISTERED, unread); no OU model tested |
| 13 | Futures hedge (10.1) | short futures against an exposure | P | BTC-perp hedge of alt book | found: R194 "BTC-hedged -25.4%/yr t-0.98 (hedge PnL -38.6%, hedge cost 18.3%)" (NULL) |
| 14 | Cross-hedge (10.1.1) | hedge with a proxy future | P | BTC/ETH perps hedging alts | partial: R194 (same hedge test, not cross-hedge ratios) |
| 15 | Interest-rate hedge (10.1.2) | duration hedge with rate futures | P | none (no crypto rate futures) | not found (searched: rate hedge, duration, futures hedge) |
| 16 | Calendar spread (10.2) | long near, short far (or reverse) | A | quarterly vs perp or quarterly vs quarterly | found: R301 (NULL); R335 "locked_carry_v1 ... USEFUL: BTC h3% 11 locks ... excess +6.08 %/yr" (DATA_PASS); R501 CME BTC futures vs perp (REGISTERED) |
| 17 | Contrarian reversal on futures (10.3) | weights -γ(R_i - R_m), weekly | B | cross-sectional reversal on perps | found: R245 "1-day and 7-day reversal books ... r1d/LIQ -17.5 bp/day t -3.73" (NULL) |
| 18 | Contrarian with volume and OI filters (10.3.1) | top half by volume change, bottom half by OI change, then reversal | B | volume/OI filter on perps | partial: R226 "trade count and mean print size ... All 6 fail discovery"; R245 liquidity terciles |
| 19 | Futures time-series momentum (10.4) | sign of past return scaled by 1/vol | B | crypto TSMOM | found: R242 "VOLTREND passed discovery ... failed validation (+2.0 t 0.52)"; R237 "TS12 ... t 1.00" (NULL) |
| 20 | Equity-tranche carry, index hedge (11.2) | long equity tranche, short index delta | P | none | not found (searched: tranche, CDO, CDS, index tranche) |
| 21 | Senior/mezzanine carry, index hedge (11.3) | short senior tranche, long index | P | none | not found |
| 22 | Tranche carry, tranche hedge (11.4) | long junior, short senior tranche | P | none | not found |
| 23 | Tranche carry, single-name CDS hedge (11.5) | long tranche, short CDS | P | none | not found |
| 24 | CDO tranche-curve trade (11.6) | flatten or steepen tranche spreads | A | none (funding term structure is not a tranche curve) | not found |
| 25 | MBS passthrough, swap hedge (11.7) | long MBS, pay-fixed swaps | P | none | not found (searched: MBS, mortgage, prepayment) |
| 26 | Convertible arbitrage (12.1) | long convertible, short h = Δ×C shares, daily rehedge | A | delta-hedged short options; BTC-treasury company converts (untested) | partial: R409 "delta-hedged short weekly ATM straddles ... 1x -12.2 bp/wk (NULL)"; R471 used MSTR/COIN/MARA/RIOT stocks, not their converts (NULL) |
| 27 | Convertible OAS relative value (12.2) | long higher-OAS convertible, short lower | A | none | not found |
| 28 | Municipal-bond tax arbitrage (13.1) | borrow, buy tax-exempt munis (interest deduction) | S | none | not found (searched: tax, muni) |
| 29 | Cross-border dividend-imputation arbitrage (13.2) | sell cum-div, rebuy ex-div, or stock loan to capture a tax credit | S | ex-dividend funding atom on equity perps | partial: M463 "Ex-dividend settlement mismatch on equity perps ... BLOCKED" (Binance atom on every matched ex-date; MEXC shows none on 16 of 67) |
| 30 | Put early exercise before ex-div, cross-border (13.2.1) | sell deep-ITM put before ex-date | S | none (no dividend-paying option underlying) | partial: M248 put-call parity "BLOCKED ... No option-chain history is held" |
| 31 | Inflation swap, fixed vs CPI (14.1) | pay fixed, receive CPI | P | none | partial: M290 CPI/NFP/FOMC release reactions, "UNTESTED" (CPI dates not held) |
| 32 | TIPS vs Treasury synthetic (14.2) | long TIPS + short inflation swap, vs short Treasury | A | none | not found (searched: TIPS, inflation swap) |
| 33 | Weather demand hedge (14.3) | CDD/HDD futures or calls | P | none | not found (searched: weather, temperature) |
| 34 | Spark spread (14.4) | short power, long gas at heat rate | A | none (miner power hedge, no data) | not found (searched: spark, electric; nearest R434 is WTI cross-venue, a different rule) |
| 35 | Passive distressed debt (15.1) | buy debt with spread > 1000 bp | P | none (claims on failed exchanges, not tested) | not found (searched: distress, bankrupt, default) |
| 36 | Active distressed investing (15.2) | umbrella: buy control of distressed assets | P | none | not found |
| 37 | Reorganization planning (15.2.1) | file a plan with the court | P | none | not found |
| 38 | Buy debt in circulation (15.2.2) | buy discounted debt, convert to equity | P | none | not found |
| 39 | Loan-to-own (15.2.3) | secured loan to distressed firm | P | none | not found |
| 40 | Distress-risk puzzle (15.3) | long healthy, short distressed by logit Pi, monthly | P | age and market-cap tails in crypto | partial: R282 "pass ['age', 'vol_mcap']" (PARTIAL); R298 "age h24 cover35 ... fails validation (t +1.03 < 2.0)" (NULL) |
| 41 | Risk-managed distress HMD (15.3.1) | scale by target/realized vol | P | vol targeting on crypto books | found: R217 "vol target same Sharpe, max DD 47->27% on holdout" (NULL); R225 vol target forward (RUNNING) |
| 42 | Real-estate diversification with REITs (16.2) | add REITs to a mix | P | none | not found (searched: REIT, real estate) |
| 43 | Real-estate intra-asset diversification (16.3) | spread across sectors and regions | P | none | not found |
| 44 | ... by property type (16.3.1) | as 43 | P | none | not found |
| 45 | ... by region (16.3.2) | as 43 | P | none | not found |
| 46 | ... by type and region (16.3.3) | 16 cells | P | none | not found |
| 47 | Regional property momentum (16.4) | buy past-winning metro areas | B | none | not found (nearest R237, generic momentum, NULL) |
| 48 | Real-estate inflation hedge (16.5) | property as inflation hedge | P | none | not found |
| 49 | Fix-and-flip (16.6) | buy distressed property, renovate, sell | P | none | not found |
| 50 | Money laundering (17.2) | description only; not an investable rule | n/a | none | not applicable |
| 51 | Liquidity buffer, cash (17.3) | hold cash to cover shocks | P | stablecoin cash buffer | partial: R415 "$10,000 ... one third each ... never rebalanced" (RUNNING); M483 |
| 52 | Repo (17.4) | borrow cash against collateral at the repo rate | P | CEX/DeFi lending; stablecoin borrow | found: M478 "USDC/USDT borrow and lending rates ... TESTED" (supply side; "Aave USDC supply paid about 4.7-5.0%/yr over 2023-2026"); R483 (benchmark) |
| 53 | Pawn loan (17.5) | cash loan at a discount to collateral | P | DeFi over-collateralised loans | partial: M478 (supply side only; borrow rates not captured) |
| 54 | Usury (17.6) | high-rate loans, often unsecured | P | none | not found |
| 55 | Neural net on BTC (18.2) | 15-min technical inputs, quantile classifier; long top, short bottom quantile | B | ML on perps (the crypto case itself) | found (ML family, not ANN): R304 "pick gbm h7 clean passes all three: valid +58.9 bp/day t 4.21"; R332 "NULL by rule: ... -16.5 bp/day in validation" |
| 56 | Naive Bayes sentiment on tweets (18.3) | Bernoulli NB on tweet words; sign of predicted BTC move | B | social sentiment on perps | partial: M103 "LLM sentiment screen ... BLOCKED" (no social archive) |
| 57 | Fundamental macro momentum (19.2) | rank countries on growth, CPI, FX, sentiment trends; 3-6 month hold | B | none across countries; generic TSMOM | partial: R237 (cross-asset TS12, NULL) |
| 58 | Global commodity inflation hedge (19.3) | commodity weight = max(0, HI-CI gap) | P | none | not found (searched: macro, inflation hedge; M094 BLOCKED, "macro series not held") |
| 59 | Global sovereign-bond cross-section (19.4) | rank country bonds on value, momentum, carry; long top, short bottom | P | none; only TLT | partial: R473 "TLT EOM rally ... U gross +24.7 bp (t 1.79), net 1x +13.0 (t 0.95)" (PARTIAL); no cross-section |
| 60 | Trading economic announcements (19.5) | long equities on FOMC days, bills otherwise | B | FOMC-day perp returns | found: R242 "FOMC +0.5 t 0.38 (24 events)" (NULL); R368 EIA releases "NULL, underpowered" |
| 61 | Infrastructure, buy and hold (20, unnumbered) | long-term holding for diversification | P | none | not found |
| 62 | Infrastructure as inflation hedge (20, unnumbered) | as above | P | none | not found |
| 63 | Infrastructure, stable cash flows (20, unnumbered) | brownfield projects for yield | P | staking / stablecoin yield | partial: R483 "carryhurdle_v1" (sUSDe and Aave as benchmark); M481 |

## Counts

By source code (63 items):

| Code | Items | Found | Partial | Not found | n/a |
|---|---|---|---|---|---|
| S | 4 | 0 | 3 | 1 | 0 |
| A | 7 | 1 | 2 | 4 | 0 |
| B | 10 | 5 | 4 | 1 | 0 |
| P | 41 | 9 | 9 | 23 | 0 |
| n/a | 1 | 0 | 0 | 0 | 1 |
| Total | 63 | 15 | 18 | 29 | 1 |

S items are 8, 28, 29, 30. A items are 6, 16, 24, 26, 27, 32, 34. B items are 1, 12, 17, 18, 19, 47, 55, 56, 57, 60. P items are the other 41, with 17.2 n/a.

## S- and A-type strategies with a crypto analogue the lab has not really tested

Ranked by how plausible a forced payer is. "Assumed" marks my own inference, not a checked fact.

1. **Ex-dividend funding atom on equity perps (13.2; M463, BLOCKED).** The forced payer is the venue's funding formula: Binance posts a funding atom of -D/(Mark-D) at ex-date minus one 20:00 ET, so a holder across the ex-date is charged by rule. Plausibility is high because the rule is written down. Data held: Binance atoms (data/fundingRate, 71 rows, 50 symbols, 2026-05..09) and MEXC TradFi funding. Data needed: the dividend calendar, and funding for HIP-3, OKX, Gate, KuCoin and Lighter equity perps, which are not held. Test first: whether every tradable venue credits the dividend (if so, the trade does not exist, per M463's own falsification rule).
2. **Hedger pressure in crypto futures (9.2; COT).** The forced payers are miners and treasury companies that must hedge output or balance-sheet exposure. Plausibility is medium-low, since public hedger disclosure is poor. Data needed: CFTC COT for CME Bitcoin and Ether futures (weekly, free; the repo holds CFTC zips for FX per M220 but none for crypto), plus Binance and Deribit open interest. Lab check: R211 and R212 used top-trader positioning, not hedger positioning.
3. **BTC-treasury company convertible issuance, hedge flow (12.1; assumed analogue).** Convertible arbitrageurs short the stock at issuance to hedge delta, and that flow is forced by the issuance date. Plausibility is medium and is inferred, not checked against filings. Data needed: SEC convertible issuance dates and sizes for MSTR, MARA, COIN and similar names, plus their stock or stock-perp prices (xyz, MEXC, Lighter). Lab check: R471 used these four stocks for the BTC weekend test (NULL), not their convertibles.
4. **Same-venue triangular spot arbitrage (8.5; M247, BLOCKED).** The forced payer is slower market makers, but the barrier (synchronized three-leg quotes and depth) is the whole question. Plausibility is low to medium. Data needed: synchronized three-leg spot quotes and depth on Binance and MEXC; not held.

Lower on the list, no crypto analogue worth a cycle: put early exercise before ex-dividend (13.2.1), spark spread (14.4), CDO curve (11.6) and the TIPS synthetic (14.2). The remaining S and A rows (13.1 muni arbitrage, the tranche carry set 11.2-11.5, the distressed set 15.x) have no crypto analogue.

## Notes and limits

- The found/partial call on each row is my judgment of how close the lab's test is to the rule. Partial means I did not find the same rule, only a neighbour.
- rounds.csv was read in full through the Read tool in parts. Some long rows were truncated in grep output, so I read those ranges directly.
- The Spanish edition's section numbers are used throughout. I did not verify the English numbering.
- No claim here depends on the book's own backtests. The book's results were not checked, and the retraction note above is unverified.
