# Scout: named research on subjects outside the lab's work (2026-12-22)

Labels on numbers: **[P]** read on the page by me; **[S]** from a search summary; **[C]** computed by me from a downloaded file; **[J]** my judgement.
"Lab" means `seen_rounds.py --pages` plus grep of `registry/methods.csv` and the 2026-12-22 room pages.

**Windows now spent by this scout** (they are not fresh for a later PREREG): the FOMC even-week premium 2014-2026, and the post-publication portfolio returns of the Chen-Zimmermann predictors listed in section 2.

## 1. Already in the lab (one line each, not counted)

- SPAC redemption, US closed-end tender offers, Euronext IPO tranches: left (`docs/reviews/open_questions.md`, room of 12-22).
- US odd-lot **issuer** tenders: ODD1, open, leaning no. UK trust cash exits: TRUST1/TRUST2. French offer floor: OFFER1 killed (0.54 bp/day against 1.21 cash).
- Balanced-fund rebalancing (Harvey, Mazzoleni, Melone): R472 NULL. Month-end Treasury rally: R473 PARTIAL. Pre-FOMC drift: R242 NULL.
- S&P additions (Greenwood, Sammon): M519 blocked, `room_20261126b/scout_equity_events.md`. Month-end FX fix: M221 blocked, `room_20261204/web_crossasset.md` (other branch).
- Also covered, not reopened: variance risk premium, unlocks, listings, gamma, LST, stablecoin lending, ETF flows, points, weekend gaps, funding basis-momentum (M171, funding only), MAX/skew on crypto (M180).

## 2. The measure that matters most: after publication [C]

Source: Andrew Y. Chen and Tom Zimmermann, "Open Source Cross-Sectional Asset Pricing", release 2026.10, returns to 2025-12.
Files read: https://huggingface.co/datasets/OpenSourceAP/CrossSection (`PredictorAltPorts_LiqScreen_VWforce.parquet` = VW; `..._Price_gt_5.parquet` = P5; HTTP 200; two other files answered 429 and were not retried) and `SignalDoc.csv` from GitHub (200).
%/month. LS = long-short. "Long - mkt" = long leg minus the US market (what a long-only holder gets), after publication year.

| Predictor (paper) | In sample LS VW | After LS VW (t) | After LS P5 (t) | Long - mkt VW (t) | Long - mkt P5 (t) |
|---|---|---|---|---|---|
| Dividend month (Hartzmark-Solomon 2013) | 0.27 | -0.03 (-0.2) | 0.07 (1.7) | -0.07 (-0.7) | -0.16 (-0.8) |
| Same-month seasonality (Heston-Sadka 2008) | 0.94 | -0.63 (-1.8) | 0.13 (0.8) | not run | not run |
| Spin-off (Cusatis et al. 1993) | 0.39 | 0.04 (0.2) | 0.04 (0.2) | 0.02 (0.1) | 0.02 (0.1) |
| 52-week high (George-Hwang 2004) | 0.66 | 0.04 (0.1) | 0.10 (0.4) | -0.15 (-1.7) | -0.36 (-3.2) |
| Lottery MAX (Bali et al. 2011) | 0.85 | 0.10 (0.2) | -0.40 (-0.8) | not run | not run |
| 12-month momentum (1993) | 2.22 | 1.26 (2.5) | 0.80 (2.6) | 0.32 (1.4) | 0.17 (0.7) |
| Announcement-return drift (1996) | 0.77 | 0.37 (2.3) | 0.65 (7.5) | 0.08 (0.7) | 0.18 (1.1) |
| Big-firm industry lead (2007) | 2.29 | 0.40 (1.4) | 0.58 (2.7) | -0.05 (-0.2) | -0.04 (-0.2) |
| Customer momentum (2008) | 1.09 | 0.51 (2.0) | 0.51 (2.0) | 0.18 (0.9) | 0.18 (0.9) |
| Share repurchase (1995) | 0.26 | 0.13 (1.1) | 0.20 (2.6) | 0.01 (0.3) | 0.08 (0.7) |
| Short interest x low institutions (2005) | 0.59 | 2.71 (2.3) | 3.01 (3.6) | 0.90 (1.0) | 0.09 (0.1) |

**Reading.** No long leg in this set beats the market after publication with t of 2 or more. What survives lives in the short leg, which this investor cannot run.
Weak link: years strictly after the publication year; no trading costs; P5 long legs are compared with a value-weighted market.

## 3. Rows

### A. Corporate events where the rule favours a small holder

**A1. US split-off exchange offers with odd-lot priority** (new: ODD1 covers cash buy-backs only)
- Research: no academic measurement found. Deal records by the author of My Money Blog (not named on the text I read); related: Ganor, "The Curious Case of Reverse Morris Trusts", Columbia workshop paper 2023 [S].
- Read: https://www.mymoneyblog.com/cummins-atmus-filtration-odd-lot-tender-exchange-offer.html ; .../lennar-millrose-properties-odd-lot-tender.html ; .../johnson-and-johnson-kenvue-odd-lot-arbitrage-deal.html (all 200).
- Who pays: the parent offers about $107.5 of subsidiary stock per $100 to retire its own shares; holders of 99 shares or fewer who tender all are not prorated.
- Rule: gain = n x (R x P_sub(sale) - P_parent(buy)) - costs, USD; n <= 99; R = shares of sub per parent share (capped).
- Numbers: Atmus 2024 +18.3% in 23 days, proration 6.99% [P]. Lennar/Millrose 2025 +7.4% in 19 days [P]. J&J/Kenvue 2023 about +7.8% in 10 days, proration 23.2% [P]. Medtronic/MiniMed Oct 2026: proration 18.29%, ratio stuck at its cap (the premium shrank) [S]; realised gain not found.
- After publication / replication: none found. The three gains are one blogger's chosen deals (selection).
- Frequency: about one large one a year [J]. SEC full-text "odd-lot" + "split-off", forms SC TO-I, 2015-2026: 8 companies; "split-off" alone: 17 [P].
- Cost, capacity: US commission, FX twice, price risk on the subsidiary until sale. Capacity = 99 shares (about $8k to $26k a deal).
- French resident: **doubtful, this is the wall.** Medtronic's filing says materials go to no EEA shareholder except "qualified investors" [S]; non-US holders must certify an exemption under home law [S]. IBKR says offers can exclude residents of named countries [S]. French tax of the exchange: not found.
- Data: SEC EDGAR full-text search (200 for the queries used; single filing pages 403); company press releases; prices: not found (Nasdaq API timed out).
- Lab: nothing with "split-off", "exchange offer".
- Cheapest test: read the EEA notice in the last three prospectuses (J&J 2023, Cummins 2024, Medtronic 2026). One hour. If retail EEA holders are excluded, stop.

**A2. Rights issues (droits préférentiels de souscription), bought and exercised**
- Clifford G. Holderness, Jeffrey Pontiff, "Shareholder nonparticipation in valuable rights offerings: new findings for an old puzzle", 2016, JFE 120(2). Read: https://ideas.repec.org/a/eee/jfinec/v120y2016i2p252-268.html
- Massimo Massa, Theo Vermaelen, Moqi Xu, "Rights offerings, trading, and regulation: a global perspective", LSE FMG DP727. Read: https://www.fmg.ac.uk/sites/default/files/publications/DP727.pdf
- Elias Rantapuska, Samuli Knüpfer, "Which investors leave money on the table?", 2008, Review of Finance 12(4): bibliographic record only [S].
- Who pays: holders who neither sell nor exercise; their rights lapse or are sold cheaply.
- Rule: theoretical right = (S - K) / (N + 1), EUR per right (N old shares per new one); edge = theoretical - DPS ask; plus the "à titre réductible" allotment x (S_listing - K).
- Numbers: participation 64%, transfer 7% of the offering to participants (US) [P]. Rights underpriced 15% on average, Finland 1995-2002 (Rantapuska-Knüpfer as cited in DP727) [P]. DP727: traded rights are illiquid and often underpriced [P].
- After publication / replication: an Australian study (Qinqin Xia) finds a price reaction of the opposite sign [S]; no post-2016 measure of the buyer's return found.
- Cost, capacity: DPS spreads are wide (AMF warns on market orders, 2025 [S]); capacity of a few thousand euros per deal; this suits a small holder.
- French resident, 2,000 EUR: yes, CTO or PEA (AMF pages on DPS [S]); réductible needs prior irréductible subscription (AMF page, 200 [P]).
- Data: AMF BDIF (200 per the room of 12-22) for operations and results; Euronext pages sit behind an anti-bot form (same source); a free DPS price history: not found.
- Lab: only `scout_small_capital.md`, "not searched".
- Cheapest test: 30 Paris DPS operations 2023-2026: daily DPS close against (S - K)/(N + 1), and the réductible service rate from each results release. Kill: median gap below the DPS spread plus 2 days of share risk.

**A3. French scrip dividend (paiement du dividende en actions): the free option of the election window**
- Isabel Feito-Ruiz, Luc Renneboog, Cara Vansteenkiste, "Elective stock and scrip dividends", 2018-2020 (ECGI paper; published version in J. Corporate Finance 64 [S]). Text not read (the PDF link returned an HTML page).
- Who pays: the issuer, which fixes the price (90% of the 20-day average less the dividend, Rémy Cointreau) before the holder chooses [S].
- Rule: option value per share = E[max(0, D/K x P_T - D)] EUR, K = reinvestment price, T = end of window (about 3 weeks).
- Numbers: take-up in shares 88.9% of capital (Verallia 2026), 76.8% of rights (Rémy) [S]. Value of the option: not found. Size [J]: dividend 3% x discount 10% = about 0.3% of the position per event.
- After publication: none found. Cost: share risk unless already held; rounding top-up per holder.
- French resident: yes, small and large alike. Data: issuer releases; no free list found. Lab: nothing with "scrip", "dividende en actions".
- Cheapest test: 20 French scrips 2023-2026: (P at window close / K) - 1. No trade needed to learn the size.

**A4. Merger arbitrage, US cash deals**
- Gaurav Jetley, Xinyu Ji, "The shrinking merger arbitrage spread", 2010, Financial Analysts Journal 66(2). Read: search summary of the CFA Institute page.
- Who pays: holders who sell at once to shed deal-break risk. Rule: spread = offer / price - 1; return = p x spread - (1 - p) x break loss.
- Published: median first-day spread 4.10-7.94% before 2001, 1.74-2.63% after [S]. Later: still declining to 2013 (Analysis Group) [S].
- French resident: yes (US shares). No small-holder advantage. Lab: French offers killed (OFFER1); US not tested.
- Cheapest test: not worth it before A1-A3. Data: SEC full-text search (200).

### B. Flow calendars outside crypto

**B1. FOMC even weeks**
- Anna Cieslak, Adair Morse, Annette Vissing-Jorgensen, "Stock returns over the FOMC cycle", 2019, Journal of Finance 74(5). Read: https://stern.nyu.edu/sites/default/files/assets/documents/cycle_paper_cieslak_morse_vissingjorgensen.pdf (200).
- Rule: excess return on days with floor((t+1)/5) even, t = trading days since the meeting. Published: the whole equity premium of 1994-2013 earned in even weeks [P].
- **After publication [C]** (Ken French daily factors 200; Fed meeting pages 200): 2014-2016 even minus odd +19.2 bp/day (t 3.0, matches the paper); **2017 to 10/2026 -4.3 bp/day (t -0.9)**, even ahead in 4 years of 10. Dead.
- French resident: irrelevant. Lab: not tested. Cheapest test: done.

**B2. Payment-day price pressure**
- Samuel M. Hartzmark, David H. Solomon, "Marketwide predictable price pressure", 2025, American Economic Review 115(9). Read: the working version https://www.acem.sjtu.edu.cn/sffs/2021w/pdfs/1.pdf (200).
- Who pays: holders who reinvest dividends on the day cash lands. Rule: market return on day t rises with aggregate dividends paid on t / market cap.
- Published: top quintile of payment days earns 4 times the lowest [P]; multiplier 1.5-2.3 [P] (1.9 in the AER abstract [S]).
- After publication: none found; 58 countries replicate inside the paper [S]. Cost: a discussant puts gross 6 bp against 3 bp round trip on the top 50 days [S].
- French resident: index future or CFD; about 3 bp x 50 days = 1.5% a year before financing [J]. Data: payment calendar not found free. Lab: nothing.
- Cheapest test: France or Europe payment-season days on a CAC ETF; low priority.

**B3. FX around the fixes**
- Ingomar Krohn, Philippe Mueller, Paul Whelan, "Foreign exchange fixings and returns around the clock", 2024, Journal of Finance 79(1). Read: WU Vienna conference version (200).
- Who pays: price-insensitive dollar demand at Tokyo, Frankfurt and London fixes; dealers are paid for inventory.
- Rule: long USD into the fix, short after, bp/day. Published: about 2 to 3 bp each side [P].
- **The paper's own Table X: a liquidity demander's reversal return turns negative after costs** [P]. Only the dealer side earns.
- French resident: CFD or spot FX, on the losing side. Data: Dukascopy (503 per the lab). Lab: `scout_free_data.md`, `web_crossasset.md`.
- Cheapest test: none; closed by the authors' own cost table (month-end variant stays M221).

**B4. Treasury auction cycle**
- Dong Lou, Hongjun Yan, Jinfan Zhang, "Anticipated and repeated shocks in liquid markets", 2013, RFS 26(8). Michael Fleming, Weiling Liu, Giang Nguyen, "Intraday price pressure and order flow around U.S. Treasury auctions", NY Fed Staff Report 1188, March, revised October 2026. Read: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf (200).
- Rule: yield rises before the auction, falls after, bp of yield.
- Published: implied issuance cost 9-18 bp of auction size [S]. **After: 0.7-1.2 bp of yield intraday, down 0.75 bp between 2007-14 and 2015-24 because funds now absorb supply** [P].
- Cost: lab's TLT round trip 5.8 bp. Lab: card A in `scout_rates_plumbing.md`, not run. **Lower its priority.**

### C. Public disclosure registers

**C1. European net short positions**
- Charles M. Jones, Adam V. Reed, William Waller, "Revealing shorts", 2016, RFS 29(12). Stephan Jank, Christoph Roling, Esad Smajlbegovic, "Flying under the radar", 2021, JFE 139(1). Read: Bundesbank discussion paper 25/2016 https://bundesbank.de/resource/blob/662740/c059f9ef7d97bcc95a88af71571f0244/472B63F073F071307366337C94F8C870/2016-07-08-dkp-25-data.pdf (200).
- Who pays: holders kept in the dark when a short stops just under the 0.5% public threshold.
- Rule: stock with a position resting just below 0.5% underperforms, %/month.
- Published: -1.0 to -1.4% a month [P] (needs the **confidential** 0.2% tier, which the public does not get); after a public disclosure, -5.23% over 90 days [S].
- After publication: none found. Cost: borrow and CFD financing on single stocks.
- French resident: as a short, by CFD only; as a long-only "avoid" filter, yes. Data: FCA file 206; AMF positions on data.gouv timed out. Lab: nothing tested.
- Cheapest test: event study of public threshold crossings 2017-2026 on French and UK names, net of index. Kill: less than -2% over 90 days.

**C2. Insider dealings (déclarations des dirigeants)**
- Lauren Cohen, Christopher Malloy, Lukasz Pomorski, "Decoding inside information", 2012, Journal of Finance 67(3). Read: NBER digest and abstract by search.
- Who pays: the seller to an insider whose trade is not on a calendar.
- Rule: "routine" = traded in the same month 3 years running; keep the other ("opportunistic") buys.
- Published: 82 bp a month value-weighted (long-short) [S]. After publication: none found. UK studies disagree across the crisis [S].
- Cost: small-cap spreads. French resident: yes, long-only, PEA possible. Data: AMF BDIF (200 per the room of 12-22). Lab: nothing tested.
- Cheapest test: French opportunistic **buys** 2017-2026, long leg minus CAC Small, entry the day after filing. Section 2 says to expect zero.

**C3. Congress trades**
- William Belmont, Bruce Sacerdote, Ranjan Sehgal, Ian Van Hoek, "Do senators and house members beat the stock market?", 2022, Journal of Public Economics 207. Chen and Sacerdote, NBER w35041, 2026 (first name not read).
- Published: no skill; after the STOCK Act, portfolios match or trail the market [S]. Dead. NANC/GOP ETFs exist; Lab: nothing.

### D. Betting and prediction markets

**D1. Kalshi favourite-longshot**
- Constantin Bürgi, Wanying Deng, Karl Whelan, "Makers and takers: the economics of the Kalshi prediction market", CESifo WP 12122, 2025. Read: https://www.ifo.de/DocDL/cesifo1_wp12122.pdf (200).
- Who pays: takers of cheap contracts. Rule: return = (y - p - c)/(p + c), y in {0,1}, p price, c fee.
- Published: contracts at 10c or less lose over 60%; above 50c small positive; average -22% after fees; bias weaker in 2025 [P]. Takers -32%, **makers -10%** [S].
- French resident: **no.** ANJ calls these platforms illegal in France (https://anj.fr/prediction-market-platforms-illegal-france-and-potentially-risky-users, [S]). Data: Kalshi API 200.
- Related: Oriol Saguillo, Vahid Ghafouri, Lucianna Kiffer, Guillermo Suarez-Tangil, "Unravelling the probabilistic forest", AFT 2025, arXiv 2508.03474 (200): $39.6M arbitrage on Polymarket, April 2024 to April 2025 [P]. Same bar.

**D2. Sports momentum and value**
- Tobias J. Moskowitz, "Asset pricing and sports betting", 2021, Journal of Finance 76(6) [S]. Effects too small to beat the vig [S]. Data: football-data.co.uk (206). Lab: Kaunitz-Zhong-Kreiner already in `quants_small.md`. Closed.

### E. Behavioural pricing

**E1. Salience** (Mathijs Cosemans, Rik Frehen, 2021, JFE 140(2)) and **prospect-theory value** (Nicholas Barberis, Abhiroop Mukherjee, Baolian Wang, 2016, RFS 29(11)).
- Rule: sort on last month's salience-weighted (or prospect-theory-valued) return; long low, short high, %/month.
- Published: US effect, stronger where arbitrage is hard; BMW also in most of 46 countries [S]. After publication: none found (not in the Chen-Zimmermann set). Lab: not tested on stocks; `CRYPTO_CROSS_SECTION_EVIDENCE.md` only.
- French resident: needs shorts. Expect the pattern of section 2 [J].

**E2. Attention** (Brad M. Barber, Xing Huang, Terrance Odean, Christopher Schwarz, 2022, Journal of Finance 77(6)).
- Published: -4.7% over 20 days for the stocks most bought on Robinhood [S]. After / replication: none found. Needs shorts and a retail-flow feed (none found free). Lab: nothing tested.

### F. Commodities, rates, volatility, cross-asset, insurance

**F1. Catastrophe bonds through a UCITS ETF** (new family for the lab)
- No single paper read; market measures by Swiss Re, Plenum, Artemis, AM Best, King Ridge [all S]. Product: KRC Cat Bond UCITS ETF (CATB), listed London, Xetra, Milan, since 2025-12-02 [S]. The HANetf page answered 403.
- Who pays: insurers and reinsurers that must buy protection for hurricane and quake capital.
- Rule: expected excess per year = spread - expected loss - fund fee - hedge slippage. Inputs [S]: spread 5.53% (July 2026), expected loss 2.31%, fee about 1.28% => **about 1.9% a year over cash, 0.5 bp/day** [J from S inputs].
- Published: index about 8.3% a year 2002-2015 (collateral included); 2022 -2.15%, about -10% just after Hurricane Ian; 2025 +11.4% [S].
- Independent / live: UCITS fund average (Plenum) +8.37% to 2026-11-27; CATB +8.2% USD to end-November [S]. **The multiple of expected loss fell from 3.7x (2024) to about 2.4x (2026)** [S]: the past return overstates the next one.
- Cost, capacity: TER and ETF spread; capacity no issue. Shape: short convexity, like the HLP vaults.
- French resident, 2,000 EUR: CTO, if the broker offers it with a French KID; **not verified**. USD exposure unhedged would swamp the premium.
- Data: artemis.bm loss page 403; fund NAVs from the issuer (not fetched). Lab: nothing ("catastrophe", "cat bond").
- Cheapest test: read the KID and factsheet (share currency, hedging, spread, fee) and the monthly NAV of one EUR-hedged UCITS cat fund since 2015 against EUR cash. Kill: excess below 1% a year, or no hedged retail class.

**F2. Commodity basis-momentum**
- Martijn Boons, Melissa Porras Prado, "Basis-momentum", 2019, Journal of Finance 74(1). Read: https://conference.nber.org/conf_papers/f89296/f89296.pdf (200).
- Rule: BM = 12-month momentum of the first contract minus that of the second; long high four, short low four.
- Published: 18.38% a year nearby (t 6.7), 4.08% spreading (t 6.4) [P]; authors put costs at 2.1% a year [P].
- After publication: none found. Who pays: speculators and intermediaries under volatility stress (authors' reading).
- French resident, 2,000 EUR: **no** (eight futures legs). Data: free multi-maturity history not found. Lab: funding version only (M171).

**F3. Hedgers against speculators**
- Wenjin Kang, K. Geert Rouwenhorst, Ke Tang, "A tale of two premiums", 2020, Journal of Finance 75(1). Replication: Maréchal, "A tale of two premiums revisited", 2023, J. Futures Markets 43(5): insurance premium smaller after financialization, liquidity premium unchanged [S].
- Rule: fade last week's non-commercial position change (CFTC). Data: CFTC zip 206. Same access wall as F2. Lab: CFTC used only in CAP1.

**F4. VIX futures basis**
- David P. Simon, Jim Campasano, "The VIX futures basis: evidence and trading strategies" (year and journal not read). Rule: short VIX futures in contango, long in backwardation.
- Published: 2007-2011 profitable after costs [S]. Independent: Quantpedia's out-of-sample page shows slightly negative [S]. Contract too large for 2,000 EUR [J]; Cboe archive 403 (lab). Not tested in lab under this name. Skip.

**F5. Cross-asset time-series momentum**
- Aleksi Pitkäjärvi, Matti Suominen, Lauri Vaittinen, "Cross-asset signals and time series momentum", 2020, JFE 136(1).
- Rule: equity position = f(past equity return, past bond return): bonds up predicts equities up; equities up predicts bonds down.
- Published: Sharpe 45% above plain time-series momentum, 20 countries, 1980-2016 [S]. After publication: none found. Turnover monthly, ETFs, so cheap.
- French resident, 2,000 EUR: yes (two UCITS ETFs, long/cash). Lab: "cross-asset momentum" appears in notes only, no test found.
- Cheapest test: US index and Treasury ETF, 2017-2026 only, one signal, long/cash, against the plain 12-month rule. Power is low (10 years, monthly) [J].

**F6. Lending fully paid shares** (no research paper; broker rule)
- IBKR pays 50% of the market rate; cash accounts need over $25,000 liquid net worth, margin accounts qualify; IB Ireland eligible. Read: https://www.interactivebrokers.ie/en/pricing/stock-yield-enhancement-program.php (200) [P].
- Value on ordinary large caps: near zero [J]. A free add-on, not a strategy. Lab: nothing.

### G. Newer crypto
- Fritsch and Canidio, "Measuring arbitrage losses and profitability of AMM liquidity", arXiv 2404.05803 (200): arbitrage losses exceed fees in many of the largest Uniswap pools [P]. A 2025 arXiv paper (2509.23222) finds fees about equal to losses in its sample [S]. No passive edge. Lab: LVR mentioned, providing liquidity blocked (M242).
- No other new crypto mechanism with a primary source was found in the searches made (tax-loss: Cong et al. 2023 measures harvesting, not a price effect [S]).

## 4. Five best [J]

Value is per year on 2,000 EUR (and at 20,000 or more where capacity allows). All P values are my judgement.

| Rank | Subject | P it pays this owner | Value per year if true | Test | What kills it |
|---|---|---|---|---|---|
| 1 | A1 split-off odd lots | 0.25 | 120-150 EUR; 500-1,500 at 20k | 1 h of reading | EEA retail excluded by the prospectus or the broker |
| 2 | F1 cat bond UCITS | 0.55 | about 40 EUR; 400 at 20k | 3 h | no EUR-hedged retail share; multiple keeps falling; one large hurricane |
| 3 | A2 rights issues (DPS) | 0.20 | 50-300 EUR | 10 h | spread eats the gap; réductible barely served; dilutive small caps fall through the window |
| 4 | A3 French scrip option | 0.60 (exists), small | 5-20 EUR; 50-200 at 20k | 3 h | option worth less than share risk and fees |
| 5 | C2 French insider buys, opportunistic only | 0.10 | 50-200 EUR | 12 h | long leg equals the market after publication, as in section 2 |

- **None is near the carry** (3-4 bp a day). F1 is about 0.5 bp over cash, A1 about 1.6-2 bp over cash as an overlay (7% once a year), if open at all.
- Order of work: A1's notice first (one hour settles it), then F1's documents, then A2.

## 5. Not verified
- Whether a French retail holder may tender in any recent split-off; French tax of it.
- CATB or any cat fund at a French broker, its hedged class and KID.
- Any post-publication figure for: rights, insiders, short disclosures, basis-momentum, salience, prospect theory, cross-asset momentum, attention.
- Blocked and not retried: UCD, Bank of Canada, NBER w30688 and w20815, AUT, NYU, CEPR PDF, SEC filing pages, HANetf, artemis (all 403); Hugging Face (429 on two files).
- Many first names, and some journal references, come from my background knowledge or from search summaries, not from a title page: check them before quoting.
