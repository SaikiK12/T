# Web research: cross-asset structural payers reachable from a EUR 2-10k EEA retail account (2026-12-04 room)

Read-only scout. It runs no lab statistic, places no order, uses no credential and buys no data. Public pages only,
fetched 2026-12-06 UTC (sandbox clock). Two PDFs were read by downloading them to `/tmp` and extracting text with the
repo's pypdf shim. Nothing was written to the repo except this file. Quotes are under 25 words; the rest is
paraphrase (content was rephrased for compliance with licensing restrictions).

**Read first, not repeated.** `research/intake/futures_reading_20261203.md` (CME carry, carry12, momentum, roll
front-running R529, EIA lead-lag R370, ES last-hour R528, BTC basis R501/R502 are tested, running or weak),
`docs/reviews/miss_audit_20261201.md`, and `docs/EDGE_SCOREBOARD.md` rows R235-R263 (US index calendar, FX and index
batteries, day-of-week, pre-holiday, chart rules: all NULL at discovery). I also read the method rows this axis
touches: M221 (month-end 4 pm fix, BLOCKED on data), M304 (ETF fixing hour, QUEUED), M491 (ETP premium, BLOCKED),
M494 (crypto index reconstitution, BLOCKED), M519 (S&P additions, BLOCKED), M522/R472 (month-end balanced-fund
rebalancing, NULL), M528/R473 (month-end Treasury rally, PARTIAL, funding removes the net edge), M565/R532 and
M523/R528 (leveraged-ETF close rebalancing), M463 (ex-dividend mismatch, BLOCKED).

## 0. Bottom line

- **Nothing here is a breakthrough at this account size.** The six candidates are worth EUR 50-400 a year each at
  EUR 5k, before any probability haircut. All three inputs of the score (P, EUR, hours) are my judgement.
- **Best expected value per hour: the month-end 4 pm FX fix (candidate 1).** It is free to test, the mechanism
  (month-end FX hedging by equity holders) is old and documented, and a third-party backtest on 2016-2026 shows
  +3.5 pips a trade net. That backtest is weak (p 0.07, unaudited blog) and the 2016-2026 window is now spent, so the
  lab must test on 2010-2016.
- **Two live events fall inside the next 12 days and need a decision before they pass:**
  Russell reconstitution after the close on Fri 2026-12-11, and the S&P 500 quarterly rebalance plus the Nasdaq-100
  annual reconstitution (with Anthropic's fast entry) at the close on Fri 2026-12-18. Candidates 2 and 3 can be paper-logged
  from public closes and next-day opens at near-zero cost, but only if the rule is frozen first (AGENTS rule 1).
- **Crowded (professionals already trade it, per the sources):** the Russell/S&P/Nasdaq close auctions (3), the
  Nasdaq-100 fast entry (2, press-saturated), Treasury auctions (4, funds already absorb it and the effect halved), the
  FX fix (1, dealer desks), ETF flows (6, public tape). The DAX family (5) is the least crowded but also the least
  documented after 2018.
- **Dropped without a candidate slot:** S&P 500 additions, crypto index reconstitution, month-end and quarter-end
  pension rebalancing, Bund auctions, tax-date and turn-of-year flows, short squeezes, ex-dividend mechanics, gold/oil
  roll, holidays. Reasons are in section 4.

## 1. Ranking

Score = P(real) x EUR per year / H. P(real) is the chance that the net edge is positive at the owner's size for the
next 12 months at no less than half the stated EUR figure, after costs and post-publication decay. EUR is for a
EUR 5k account, gross model, before the P haircut. H = hours for the cheapest falsification + P x hours to deploy.
The format follows `web_mm_fees.md`.

| Rank | Candidate | P(real) | EUR/yr at 5k | H | Score EUR/h | Crowded? | EEA route |
|---|---|---|---|---|---|---|---|
| 1 | Month-end London 4 pm fix, equity-hedge direction (FX CFD) | 0.20 | 400 | 6 + 0.2 x 3 = 6.6 | 12 | Yes, dealers | FX CFD, 30:1 |
| 2 | Nasdaq-100 fast entry, Anthropic into the 2026-12-18 close | 0.10 | 150 | 1.5 + 0.1 x 1 = 1.6 | 9 | Yes, press-saturated | Stock CFD 5:1 or direct |
| 3 | Reconstitution-day deletion reversal (Russell 12-11, S&P/Nasdaq 12-18, then every quarter) | 0.30 | 170 | 8 + 0.3 x 6 = 9.8 | 5 | Yes, funds and HFT | Direct US stock, MOC/MOO |
| 4 | Treasury auction price pressure on CME micro yield futures | 0.12 | 270 | 5 + 0.12 x 10 = 6.2 | 5 | Yes, funds absorb it | CME micro futures, unverified |
| 5 | DAX-family quarterly review promotions (STOXX) | 0.15 | 120 | 5 + 0.15 x 4 = 5.6 | 3 | Moderate | Xetra/Tradegate cash |
| 6 | US spot BTC ETF flows to next-day BTC (M304 variant) | 0.10 | 50 | 3 + 0.1 x 4 = 3.4 | 1.5 | Yes, public tape | MiFID perp or crypto CFD 2:1 |

- **Candidates 3 and 4 tie at 5.** I put 3 first because its event is five days away.
- **Candidates 3 and 5 have the most informative tests** (hundreds of names, many dates), even though their score is lower.
  Candidates 2 and 6 cannot be falsified statistically with what exists (n = 2 for 2; a confounded daily series for 6).
- **Scale check.** If all six were real, the sum would be about EUR 1,000 a year on EUR 5k. The expected value after P
  is about EUR 100-130. Cost minimums bind first: a USD 1 minimum order is 10 bp on a EUR 1k position, each way (the
  lab's `experiments/stock_carry_v1/PREREG.md:80` uses IBKR at USD 0.005 a share, min USD 1).

## 2. Access facts used throughout

| Item | Fact | URL | Quality |
|---|---|---|---|
| CFD leverage for EEA retail | 30:1 major pairs; 20:1 non-major pairs, gold, major indices; 10:1 other commodities; 5:1 single equities; 2:1 crypto. Negative-balance protection and margin close-out apply | [Central Bank of Ireland summary of ESMA decision](https://www.centralbank.ie/regulation/markets-update/article/markets-update-issue-14-2018/european-securities-and-markets-authority-(esma)/esma-to-renew-restriction-on-cfds-for-a-further-three-months) | Regulator summary, 2018 text. ESMA's 2026 statement widened the scope to derivatives that replicate CFDs ([ESMA35-243228190-8024](https://www.esma.europa.eu/sites/default/files/2026-02/ESMA35-243228190-8024_-_Public_statement_on_derivatives_in_scope_of_the_CFD_product_intervention_measures.pdf)) |
| Crypto perps for French retail | The other room file reports that the AMF amended its CFD decision on 2026-11-19 to cover crypto perpetuals (secondary, unverified); Bitstamp by Robinhood perps are MiFID | `web_carry_new.md:49-83` | Secondary |
| US stocks at an EEA broker | The lab assumed IBKR (EEA entity). US-listed ETFs lack a KID; single stocks are not KID-gated. I did not verify the owner's broker | `experiments/stock_carry_v1/PREREG.md:80`; `web_vol_options.md:65` | Lab note |
| CME micro yield futures at IBKR | Listed on IBKR's product page. EEA retail availability not verified | [IBKR](https://www.interactivebrokers.com/en/trading/cme-micro-treasuries.php) | Vendor page |

## 3. Candidates

### Candidate 1. Month-end London 4 pm fix, in the direction of the month's equity move (rank 1)

- **Rule and URL.** The WM/Reuters 4 pm London fix has used a 5-minute window since 2015-02-15. Before that it was a
  one-minute window (stated in [Krohn, Mueller, Whelan](https://www.paris-december.eu/sites/default/files/papers/2022/1868_phmueller_2022_complete.pdf),
  footnote on p. 7). The tested rule: on the last business day, sign of the S&P 500 month-to-date return at the prior US
  close; if positive, sell USD at 15:00 London and exit at 16:00; if negative, buy USD. Pairs GBP/USD, AUD/USD, NZD/USD,
  USD/CHF ([blog test](https://note.com/icekingkling/n/n15fec91b23ba), which cites a forexdetox Substack post, MPRA 58151 and
  a yuratrading page; the Substack URL is truncated in the page text and I did not open it).
- **Forced payer.** Asset managers that hedge FX on foreign equity holdings and trade at the fix. This is policy-forced
  on a fixed calendar, not rule-forced like an index trade. Melvin and Prins find that the month's equity move predicts
  the pre-fix currency move ([abstract](https://www.researchgate.net/publication/269288305_Equity_hedging_and_exchange_rates_at_the_London_4_pm_fix), snippet only).
- **Evidence and its quality.**
  - Krohn et al. (Journal of Finance 2024, G9 pairs, 1999-2019, Refinitiv ticks): on average the dollar basket rises about
    2.5 bp before each fix and falls about 2.5 bp after. They report the pattern in every one of 20 years. They do not report
    a month-end split in the text I read. Grade A for the daily pattern.
  - Evans (2014 conference paper, [Stern PDF](https://pages.stern.nyu.edu/~jhasbrou/SternMicroMtg/Old/SternMicroMtg2015/Papers/4ExEvans.pdf)):
    strong negative serial correlation around the fix, especially on the last trading day of the month. Snippet only.
  - Third-party backtest, 2016-10..2026-09, Dukascopy bid/ask, 480 trades (120 month-ends x 4 pairs): mean +4.93 pips
    mid, +3.54 pips net; profit factor 1.50; day-clustered p = 0.0735; last 30% of the period PF 1.25; PF at 1.5x spread
    1.41. The effect sits in GBP/USD (+9.02 pips a trade) and USD/CHF (PF 1.65); AUD/USD (+0.45) and NZD/USD (+0.35) are
    about zero. Years 2021 (PF 0.31) and 2024 (PF 0.36) lose; 2025 and 2026 win big. Median spread at 15:00-16:00 is
    1.00 pip and the per-trade cost is 1.39 pips. Grade D: an unaudited blog by a third party, variants were searched.
  - The fix window was lengthened in 2015 and the pre-registered studies find the 5-minute window "broadly effective"
    ([SSRN 4958561](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4958561)), so the mechanism has not been removed.
- **Barrier that keeps others out.** None for the trade itself. Dealers pre-position for client fix orders, so the
  edge is the residual drift before the fix. Crowded: yes, and the forexdetox note is public.
- **EEA access and cost.** FX CFD, 30:1 on major pairs ([source](https://www.centralbank.ie/regulation/markets-update/article/markets-update-issue-14-2018/european-securities-and-markets-authority-(esma)/esma-to-renew-restriction-on-cfds-for-a-further-three-months)).
  The hold is intraday, so no financing. Retail CFD spread at 15:00 London not checked; Dukascopy's 1.0 pip median is a proxy.
- **Capacity.** FX is not binding. At 30:1, EUR 5k supports about 1.5 lots; I model 1 lot-equivalent (about EUR 9.3 a pip).
- **EUR.** 12 month-ends x 3.54 pips x EUR 9.3 = about EUR 395 a year. About EUR 800 at EUR 10k. A single trade has a standard
  deviation near 10-15 pips (assumed), about EUR 110, 2% of the account.
- **Data held vs needed.** Held: nothing (M221 lists "N Dukascopy 1m"). Needed: 1-minute bid/ask, 15:00-16:00 London, on
  about 120 month-ends x 4 pairs (about 500 hourly files), plus the S&P 500 close series (FRED, free). Dukascopy's feed is
  free; I did not read its terms, and AGENTS rule 5 asks the owner's yes for large downloads. This pull is small. No price quote needed.
- **Cheapest falsification.** Freeze the blog's base rule with no variants (1 trial). Test it only on 2010-2016, a window the
  blog never saw. PASS: net mean > 0 at 1x with day-clustered t >= 2.0 and mean > 0 at 2x spread. Then paper-log 2026-12-31.
- **Kill criterion.** 2010-2016 net mean <= 0 at 1x, or t < 1.0, or the mean is positive only in GBP/USD and USD/CHF
  (a post hoc pair choice).
- **P(real) 0.20.** The daily mechanism is robust; the month-end version has p 0.07 on 120 events, one window, a blog author.

### Candidate 2. Nasdaq-100 Fast Entry: Anthropic into the 2026-12-18 close (rank 2)

- **Rule and URL.**
  - Since 2026-05-01, a new listing is ranked by full market value at the close of its seventh trading day. If it
    ranks in the top 40 index members, it is announced around day 10 and added after day 15 ([Yahoo summary](https://finance.yahoo.com/markets/stocks/articles/does-anthropic-join-nasdaq-100-000000439.html);
    [Invesco methodology note](https://www.invesco.com/content/dam/invesco/apac/en/pdf/insights/2026/june/invesco-nasdaq-100-index-methodology-updates-may-2026.pdf), snippet).
    Nasdaq's own rule page was not reachable (403 on nasdaq.com).
  - Nasdaq announced on 2026-12-03 that Anthropic (ANT) joins the Nasdaq-100 before the open on Mon 2026-12-21, with the annual
    reconstitution ([Nasdaq release via Yahoo](https://finance.yahoo.com/markets/stocks/articles/anthropic-pbc-join-nasdaq-100-010000958.html)).
    The index funds' trade is therefore at the Fri 2026-12-18 close, also the day of the S&P 500 quarterly rebalance
    ([CME Lite](https://www.cmelitegroup.com/knowledge-hub/sp-500-rebalance-russell-reconstitution-dates/)).
  - S&P declined to adopt a fast track for the S&P 500 on 2026-06-04 (Nasdaq.com article, snippet only).
- **Forced payer.** QQQ and other full-replication Nasdaq-100 trackers. Estimates differ: J.P. Morgan about USD 12.7B
  across index funds ([stockanalysis](https://stockanalysis.com/news/anthropic-nasdaq-100-confirmed-december-21/), citing Reuters);
  about USD 4.6B for QQQ-type funds alone at a weight near 0.8% ([cryptobriefing](https://cryptobriefing.com/anthropic-nasdaq-100-inclusion-qqq/));
  a Barchart headline says forced buying may be about half the headline figure ([barchart](https://www.barchart.com/story/news/9142756/anthropic-joins-the-nasdaq-100-after-a-record-93-5-billion-ipo-but-the-forced-buying-may-be-half-what-headlines-suggest)).
  Competing supply: up to 303M shares (about USD 37B at the 2026-12-03 close) become tradable on 2026-12-15 ([ainvest](https://www.ainvest.com/news/anthropic-joins-nasdaq-100-big-unlock-arrives-trading-days-earlier-2612/), secondary).
- **Prior observation.** SpaceX (SPCX) entered on 2026-07-07. It traded about 29% below its recent peak at entry
  ([Yahoo](https://finance.yahoo.com/markets/stocks/articles/spacex-joins-nasdaq-100-tuesday-060556738.html)), fell 5.65% by
  lunchtime on inclusion day ([MSN](https://www.msn.com/en-us/money/markets/27-billion-is-about-to-chase-spacex-into-the-nasdaq-100-and-smart-money-already-beat-you-to-it/ar-AA27qrlW)),
  and was down 11% from 2026-07-01 by 2026-11-19 ([24/7 Wall St](https://247wallst.com/investing/etf/2026/11/19/spacex-offers-a-clue-to-what-anthropics-ipo-could-mean-for-qqq-holders/)).
  One data point, wrong sign for a long-into-inclusion rule.
- **Barrier.** None, and none needed: the flow, the date and the size are in every financial outlet. The edge, if any, is
  net supply (unlock on 12-15 against index demand on 12-18), not the index bid itself.
- **EEA access and cost.** A single-stock CFD (5:1) or direct shares. CFD availability and borrow cost for a short on a
  one-month-old IPO: not checked. Spread: not checked.
- **Capacity.** Not binding for a EUR 5k position in a USD 90B+ IPO.
- **EUR.** One event, at most two fast entries a year (assumed): about EUR 150 a year (3% move on EUR 5k).
- **Data.** Held: none. Needed: ANT daily or hourly prices from 2026-11-19 (Yahoo, free). No price quote needed.
- **Cheapest falsification.** There is none statistically (n = 2). Freeze one rule before 12-15: record ANT at the 12-14 close,
  12-15 close, 12-18 close and 12-21 open, and compare with SPCX's matching days. Cost: about 1.5 hours, no money.
- **Kill criterion.** Absolute move from 12-15 close to 12-21 open under twice the quoted CFD spread: nothing to harvest.
  Do not turn two events into a rule.
- **P(real) 0.10.** The most crowded candidate of the six.

### Candidate 3. Reconstitution-day deletion reversal (rank 3)

- **Rule and URL.**
  - Russell: reconstitution takes effect after the close on Fri 2026-12-11; lock-down began 2026-11-30; the preliminary list
    was published 2026-11-13 ([Morningstar/Accesswire](https://www.morningstar.com/news/accesswire/1253676msn/vogenx-set-to-join-the-russell-2000r-russell-3000r-and-russell-microcapr-indexes);
    [Investing.com](https://www.investing.com/news/stock-market-news/angel-studios-stock-rises-on-russell-2000-3000-inclusion-5034155)).
    This is the first semi-annual cycle, so the December one is new ([CME](https://www.cmegroup.com/articles/2026/the-2026-russell-reconstitution.html)).
    125 companies join the Russell 2000 and 75 leave ([StockTitan](https://www.stocktitan.net/articles/russell-reconstitution-2026-december-preliminary-list)).
  - S&P 500 and Nasdaq-100: close of 2026-12-18 (see candidate 2).
- **Forced payer.** Index-tracking funds. About USD 12.2 trillion is benchmarked to Russell, and USD 217.2B traded at the
  close of the June 2025 reconstitution ([The Corporate Counsel, citing FTSE Russell](https://www.thecorporatecounsel.net/blog/2026/07/russell-rebalance-how-does-your-stockholder-base-change.html)).
  Nasdaq says its closing cross handled USD 334B in 1.63 seconds in June 2026 ([ainvest, secondary](https://www.ainvest.com/news/russell-reconstitution-hits-334-billion-cross-record-game-2606/)).
- **Evidence (the numbers that matter).** Dimensional, 10 US indices from S&P, Russell and CRSP, 2014-2023
  ([article](https://www.dimensional.com/us-en/insights/index-reconstitution-costs-continue-to-add-up-for-index-strategies)):
  - Over 20 days before reconstitution, additions and deletions earn about 4% in the direction of the index trade, then give
    back 5.7% over the 20 days after.
  - On reconstitution day, with 2019-2023 high-frequency data: deletions fall 30 bp relative to non-rebalanced stocks from
    4 pm to the close, then recover 63 bp relative by the next open. Additions rise 9 bp into the close and fall 13 bp by the open.
  - Grade B-: a manager's own sponsored research with no t-statistics in the page. A separate study of Russell migrating
    stocks, [also Dimensional](https://www.dimensional.com/us-en/insights/even-migrating-stocks-face-index-reconstitution-costs),
    sees volume at 10-12 times normal on the day. The [arXiv 2506.21775](https://arxiv.org/html/2506.21775v3) "several hundreds of
    basis points" claim comes from a stylised model and is not evidence.
  - Greenwood and Sammon find the S&P 500 addition effect has shrunk to under 1% ([section 4](#4-considered-and-dropped)).
    The 20-day pressure and reversal in the Dimensional data above is what remains.
- **Barrier.** The buyer of a deletion at the auction needs close-auction order access, small-cap inventory risk tolerance
  and a view on adverse selection. Hedge funds and high-frequency firms are the natural buyers (my inference; no source
  names them). Crowded: probably, but the pattern persisted in Dimensional's 2014-2023 data.
- **EEA access and cost.** Only direct US stock access reaches the auction price: market-on-close (MOC) to buy, then
  market-on-open (MOO) to sell. A CFD cannot take the auction price, and its small-cap spread (not checked, likely tens of
  bp) would eat the 63 bp. Buying at 4 pm instead captures about 63 - 30 = 33 bp relative. Commission at the lab's IBKR
  assumption: USD 0.005 a share, min USD 1, so a EUR 1k position pays 10 bp each way. I assume 5 names of about EUR 1k.
- **Capacity.** Not binding; capital is. Net is about 63 - 20 = 43 bp, so about EUR 21 per event on EUR 5k.
- **EUR.** 8 events a year (Russell 2, S&P and Nasdaq quarterly deletions, assumed) x EUR 21 = about EUR 170. That is
  gross of market beta (the 63 bp is relative to non-rebalanced stocks; the unhedged position also carries the overnight
  market move).
- **Data held vs needed.**
  - Held: none (no US stock-level data in the lab's methods rows; `data/` is absent in this checkout).
  - Needed:
    - Deletion lists with dates: FTSE Russell publishes preliminary and final lists as public PDFs (a Substack references
      them, I did not fetch them); S&P DJI press releases.
    - Official closes and next-day opens per stock, 2019-2026.
    - [Databento EQUS.SUMMARY](https://databento.com/docs/datasets/equs-summary) offers `ohlcv-1d`, but the dataset page says it
      holds only the 20:15 ET end-of-day summary, so I could not confirm that its open is the 09:30 auction price.
      The per-GB price was not retrievable (pricing page returned no match). For scale, the lab's R528 quote for ES hourly
      bars was USD 0.97 (`registry/rounds.csv`, R528 notes).
  - Paid alternative: ORTEX Index Membership History gives S&P 500, FTSE 100/250 and Russell 1000 adds and deletes with
    announcement and effective dates since 1964 ([docs](https://docs.ortex.com/v1.1-enterprise/docs/dataset-index-membership-history)).
    It is an enterprise API; I found no price. ORTEX's public trader plan is USD 7.99 for the first month and USD 149 a month
    after ([ORTEX](https://public.ortex.com/trader)). Not bought.
- **Cheapest falsification.** Freeze: buy every nonmigrating deletion at the official close on the reconstitution date, sell at
  the next official open, relative to size-matched stayers, 2019-2026. Effective sample is event dates (about 8 Russell and
  about 28 S&P/Nasdaq quarterly), not names. Paper-log 2026-12-11 and 2026-12-18 using public closes and opens now, before the
  rule is touched by data.
- **Kill criterion.** Date-clustered mean relative close-to-open return below 25 bp, or net below 15 bp after USD 1 per order
  on EUR 1k, or the effect absent on the 2024-2026 half.
- **P(real) 0.30.** The best-documented forced payer in the set, and a retail-sized trade does not move it. The EUR figure
  is small because capital, not capacity, binds.

### Candidate 4. Treasury auction price pressure on CME micro yield futures (rank 4)

- **Rule and URL.** US Treasury auction calendar (public). In a six-hour window around the auction, yields on the
  outstanding security rise before it and reverse after. Fleming, Liu and Nguyen, New York Fed Staff Report 1188, March 2026,
  revised October 2026 ([PDF](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf)); I read the full text.
  Original: Lou, Yan, Zhang, RFS 2013 ([LSE](http://eprints.lse.ac.uk/46329/)).
- **Forced payer.** Dealers must bid for and distribute each auction, so they cut inventory before it. The paper's order-flow
  evidence shows net pre-auction selling and post-auction buying.
- **Evidence.**
  - 1991-2024: six-hour yield pressure of 0.7-1.2 bp by maturity, about 25% of the 2-5 bp ten-day effect.
  - It fell from 1.32 bp in 2007-2014 to 0.56 bp in 2015-2024. The paper attributes the whole fall to investment funds
    absorbing more auction supply.
  - The paper says pressure "has not increased in recent years" despite dealer capacity concerns.
  - Grade A. Magnitude is small by construction.
- **Barrier.** None for the trade. The decay shows that funds, including hedge funds, already trade it.
- **Bund version is out.** Beetsma et al. find the pre-auction yield rise for Italian debt and "no or a smaller" effect for
  German debt ([CEPR DP9659](https://cepr.org/publications/dp9659)). Eurex FGBL has EUR 10 a tick ([Barchart](https://www.barchart.com/futures/quotes/GG*0/profile)),
  but the evidence points away from it.
- **EEA access and cost.** CME Micro Treasury Yield futures are USD 10 per basis point ([IBKR](https://www.interactivebrokers.com/en/trading/cme-micro-treasuries.php),
  [CME](https://www.cmegroup.com/education/courses/understanding-micro-futures-contracts-at-cme-group/micro-rates-products/yield-futures-overview)).
  EEA retail availability, KID status and the per-contract fee at the owner's broker are not verified. I assume USD 0.5 a side.
- **EUR.** 0.56 bp x USD 10 = USD 5.6 gross per auction, minus three assumed legs at USD 0.8 = about USD 3.2 net; about 90
  coupon auctions a year (assumed) = about USD 290, about EUR 270, on one contract.
- **Data held vs needed.** Held: CME ES hourly only (`data/databento/es_1h`). Needed: GLBX.MDP3 `ohlcv-1h` for ZT, ZF, ZN, ZB,
  2010-2026, Databento. The lab's R528 quote for the ES hourly pull was USD 0.97, so four roots is about USD 4 (my scaling,
  not a quote). Hourly bars blur a six-hour window, so this is a weaker test than the paper's one-minute data.
- **Cheapest falsification.** Freeze: short the contract from 3 hours before the 13:00 ET auction to the auction, then long to
  3 hours after (3 legs), 2015-2026, one root at a time. PASS: net mean > 0 at 1x at date-clustered t >= 2.0.
- **Kill criterion.** Gross mean under 0.5 bp (about USD 5 per contract) or t < 1.5 on 2015-2026; or net under zero at
  2x cost.
- **P(real) 0.12.** The effect has already halved; EEA access to the instrument is unconfirmed.

### Candidate 5. DAX-family quarterly review promotions (rank 5)

- **Rule and URL.** STOXX reviews DAX, MDAX, SDAX and TecDAX every three months (March, June, September, December), announced
  early in the review month (2026-03-04, 06-03, 09-03, 12-03), effective after the third Friday close
  ([STOXX Sept 2026 notice](https://stoxx.com/stoxx-announces-scheduled-adjustments-to-dax-blue-chip-indices-sep-3-2026/):
  next review 2026-12-03, September changes effective 2026-09-21). The December review moves Befesa into the MDAX and
  Suss MicroTec to the SDAX, with more SDAX changes effective 2026-12-21 ([Traders Union](https://tradersunion.com/news/stocks/show/4536176-stoxx-dax-index-december-review/), snippet).
  I could not open stoxx.com (Cloudflare block) and did not try to bypass it. Methodology guide: [DAX guide PDF](https://www.stoxx.com/documents/stoxxnet/Documents/Indices/Common/Indexguide/DAX_Equity_Index_Methodology_Guide.pdf) (not read).
- **Forced payer.** Passive trackers of each index trade at the close before the effective date. Tracker AUM relative to the
  stocks' free float is not checked. If net forced demand is under about 0.5% of average daily value, the lab's rule is to stop
  (`CLAUDE.md`, step 4 of the reflection).
- **Evidence.**
  - Ferdinand, "Forecasting index changes in the German DAX family": changes are predictable, yet post-announcement one-day
    abnormal returns reach +1.42% for promotions and -1.54% for demotions ([ResearchGate abstract](https://www.researchgate.net/publication/339345262_Forecasting_index_changes_in_the_German_DAX_family), snippet; sample years not seen). Grade C.
  - Euro STOXX 50, 1998-2015: cumulative abnormal returns for additions peak at 4.46% between announcement and effective date
    and then revert ([thesis, Academia](https://www.academia.edu/20270092/Study_on_the_effect_of_stock_inclusion_exclusion_from_the_Euro_STOXX_50_index_is_the_effect_permanent_and_can_it_be_explained_by_expectations_for_improved_corporate_performance)). Grade C.
  - Bektic, Khan, Koerber (2025, SSRN 5228822): 26 of 28 DAX 40 additions in 2010-2023 beat the DAX by 33.2% in the prior 12 months
    and trailed it by 36.1% over the next 24 months; they report an 18-month short against a long DAX ETF earns alpha after
    costs ([summary](https://paperswithbacktest.com/strategies/passive-investing-active-decisions-the-dax-index-inclusion-effect)).
    n = 26 and this is mean reversion after selection on winners, not a flow. Not a candidate rule.
- **Barrier.** Index-change forecasting is a known pursuit (Ferdinand's own title). Small-cap spreads and thin books limit size.
- **EEA access and cost.** Plain cash on Xetra or Tradegate at an EEA broker. Spread on MDAX/SDAX names and the owner's
  commission: not checked. I assume 40 bp round trip.
- **EUR.** About 12 promotions a year (assumed, to be counted) x EUR 1.5k x about 0.7% net = about EUR 120. The one-day abnormal
  return may be mostly the overnight gap, which a retail buyer at the open does not capture.
- **Data held vs needed.** Held: none for single German stocks (Yahoo daily is used by lab loaders for ETFs and indices; SDAX
  coverage not verified). Needed: review announcement dates and constituent changes 2015-2026 (STOXX press releases, free; my
  client was blocked, a browser may not be) and Xetra open/close. No price quote needed.
- **Cheapest falsification.** About 130 promotions in 2015-2026 give real power. Two frozen rules, one trial each:
  buy at the next open after the announcement and sell at that day's close; or hold to the effective-date close. Compare with
  the index.
- **Kill criterion.** Net mean <= 0 after 40 bp, or date-clustered t < 2, or the day-one abnormal return sits entirely in the
  announcement-night gap.
- **P(real) 0.15.** Documented, but old, and I could not see sample dates.

### Candidate 6. US spot BTC ETF flows to next-day BTC (M304 variant) (rank 6)

- **Rule and URL.** US spot BTC ETFs create and redeem at a NAV struck on the CME CF Bitcoin Reference Rate NY (15:00-16:00 New
  York) (`registry/methods.csv` M304). Daily net flows are published in the evening ([Farside](https://farside.co.uk/btc/),
  free table; its terms and scraping policy not read). Since 2025-07-28 in-kind creations and redemptions are allowed
  (Fabus et al. abstract, below).
- **Forced payer.** Authorised participants hedging creations and redemptions. The flow is mandated once investors buy or sell
  shares, but it is not a rule that fixes direction.
- **Evidence.**
  - Lim ([SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830)): flows explain 21% of daily return
    variation and predict next-day returns at Newey-West t = 3.12, with a feedback loop (returns cause later flows, coefficient 0.47).
  - Lim's other paper ([SSRN 6567058](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6567058)): next-day prediction at t = 2.26,
    no reversal up to 12 months.
  - Fabus et al. ([SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019)) re-time the data to 16:00 New York
    (386 sessions, 2024-01-11..2025-07-28, then an in-kind subsample). I saw the design, not the result.
  - Adjacent null: Friday ETF options flow does not predict the weekend, 60 weekends, lowest p 0.011 against a Bonferroni bar of
    0.0006 ([arXiv 2612.02319](https://arxiv.org/abs/2612.02319)).
  - Grade C-D: SSRN single-author papers and blogs; flows follow returns, so the "predictive" slope may be momentum.
- **Barrier.** None. Farside and SoSoValue are public, so every crypto blog trades this.
- **EEA access and cost.** BTC perp on a MiFID venue (Bitstamp by Robinhood perps; Coinbase EU futures) or crypto CFD at 2:1
  ([ESMA](https://www.centralbank.ie/regulation/markets-update/article/markets-update-issue-14-2018/european-securities-and-markets-authority-(esma)/esma-to-renew-restriction-on-cfds-for-a-further-three-months)).
  The AMF note of 2026-11-19 (secondary, per `web_carry_new.md:77`) puts crypto perps under CFD rules for French retail. Fee per leg not checked.
- **EUR.** About 60 high-flow days a year x EUR 5k x 0.25% gross = EUR 750 notional edge, less costs and half-size caution: EUR 50 (assumed).
- **Data held vs needed.** Held: Binance hourly BTC/ETH klines 2020-01..2026-09 (M565 row). Needed: daily net flows 2024-01..2026-12.
  Farside is free. SoSoValue offers a free key ([developer page](https://sosovalue.com/developer)), which needs an account, so
  the owner's call. No price quote needed.
- **Cheapest falsification.** M304 as written, plus Fabus's timestamp fix: next-day return from 16:00 NY to 16:00 NY on the
  sign of net flow, 2024-01-11..2026-12, then the post-2025-07-28 half alone.
- **Kill criterion.** Slope t < 2.5 on the full window, or the sign or size flips after the in-kind change, or net of 2x cost <= 0.
- **P(real) 0.10.** The lab's R532 (close-hour LETF reset) was NULL at t -0.30 on the same asset.

## 4. Considered and dropped

| Idea | Why dropped | Source |
|---|---|---|
| S&P 500 additions after the announcement (M519) | The abnormal return fell from 7.4% in the 1990s to 0.3% in the last decade (HBS revision) or 0.8% (NBER). After-hours spread would exceed that. Announcement archive still BLOCKED | [Greenwood-Sammon, HBS](https://www.hbs.edu/ris/Publication%20Files/23-025_563e45c6-df92-4d9c-ae05-608d4d0acab1.pdf); [NBER w30748](https://www.nber.org/papers/w30748) |
| Crypto index reconstitution (M494) | CoinDesk 20 reconstitutes quarterly and WisdomTree posts each change (BNB in January, TAO in April, LTC for AVAX in July 2026), which verifies the "free history" question. But no price evidence exists, only about 12 events of 1-3 coins, and I do not know that EEA MiFID perps list the small constituents | [WisdomTree July 2026](https://www.wisdomtree.com/lu/insights/blog/inside-the-july-2026-crypto-index-rebalance); [April](https://www.wisdomtree.com/gb/insights/blog/crypto-ai-enters-the-index-april-2026-rebalance) |
| Month-end and quarter-end equity/bond pension rebalancing (M522) | R472 NULL; underpowered on the perp's 8 month-ends; the paper's 17 bp falls under a 5.8 bp round trip plus funding | `registry/methods.csv` M522 |
| Month-end Treasury rally (M528) | R473 PARTIAL: U-period net +13.0 bp (t 0.95) and the perp's 20%/yr mean funding removes it. A UCITS-ETF hedge (R474) is running | `registry/rounds.csv` R473, R474 |
| Bund auction concession | Evidence for German debt is none or smaller (candidate 4) | [CEPR DP9659](https://cepr.org/publications/dp9659) |
| Tax-date and turn-of-year flows | Traditional turn-of-year effect confined to pre-1993 in index futures and cash; R235 TOM NULL | [Academia paper](https://www.academia.edu/22777260/The_Disappearing_January_Turn_of_the_Year_Effect_Evidence_From_Stock_Index_Futures_and_Cash_Markets), snippet |
| Short-borrow squeezes | Needs borrow and short-interest data: ORTEX trader plan USD 149 a month after USD 7.99 first month, not bought. Squeeze timing is not forecast by any rule I found | [ORTEX](https://public.ortex.com/trader) |
| Gold/oil roll and ETF mechanics | R529 (commodity index roll front-running) is in the lab queue; the futures reading says do not retread | `futures_reading_20261203.md` |
| Pre-holiday and session closures | R239 NULL (pre-holiday); R235 NULL | `docs/EDGE_SCOREBOARD.md` rows 56, 60 |
| Crypto ETP premium to NAV (M491) | Fed note: median absolute premium 0.1% in 2024; Authorised Participants close the gap. Low prior stays | `registry/methods.csv` M491 |
| Ex-dividend mismatch on equity perps (M463) | Blocked on a dividend calendar and venue funding history; Seo et al. call it not an arbitrage net of fees. No new source found | `registry/methods.csv` M463 |
| Leveraged-ETF close rebalancing | R528 and R532 cover it | `registry/rounds.csv` |

## 5. Paid or gated data flagged (nothing bought)

| Dataset | Use | Price found | Status |
|---|---|---|---|
| ORTEX short interest and borrow cost | Squeeze (dropped) | USD 7.99 first month, then USD 149 a month ([ORTEX](https://public.ortex.com/trader)) | Not bought |
| ORTEX Index Membership History | Candidate 3 lists, any index | No price found; enterprise API ([docs](https://docs.ortex.com/v1.1-enterprise/docs/dataset-index-membership-history)) | Not bought; free lists suffice for the first test |
| Databento EQUS.SUMMARY `ohlcv-1d` | Candidate 3 closes and opens | Pay-as-you-go per GB; figure not retrievable | Open-price semantics unverified. Owner's yes for any pull |
| Databento GLBX.MDP3 `ohlcv-1h`, ZT/ZF/ZN/ZB | Candidate 4 | Not quoted; R528's ES pull was USD 0.97 | Owner's yes |
| Farside, FRED, Yahoo daily, Dukascopy feed, STOXX press releases, FTSE Russell lists | Candidates 1, 3, 5, 6 | Free | Terms of Farside and Dukascopy not read |
| SoSoValue API | Candidate 6 | Free key | Needs an account, so the owner's call |

## 6. What I did not check, and what could invalidate this

1. **No broker was verified.** I do not know the owner's broker, whether it offers US MOC/MOO orders, CME micro futures, FX
   CFD spreads at 15:00 London, or Xetra/Tradegate costs. Every cost line is an assumption unless a URL sits beside it.
2. **Sites that returned 403 or a block:** nasdaq.com, etf.com, CNBC, Morningstar articles, stoxx.com (Cloudflare), SSRN,
   ResearchGate full text, the Bank of Canada page. I did not bypass them. For those I used search snippets or a mirror,
   so every figure from them is labelled snippet.
3. **Several December 2026 facts come from secondary news pages** (Yahoo, ainvest, Benzinga, 24/7 Wall St). ANT's fast entry,
   the USD 12.7B estimate and the 12-15 unlock should be confirmed against Nasdaq's release and J.P. Morgan's note before any
   rule is frozen.
4. **The EUR figures are my arithmetic** from stated inputs and are not lab measurements. The P values are judgement, not base
   rates from the registry. The lab's own base rates (`miss_audit_20261201.md` section 5) put calendar families at 15% and all
   families at 19%, which is in line with the P values above.
5. **Candidate 1's evidence base is thin on purpose.** The 2016-2026 backtest is one blog, one author, variants searched.
   The 2010-2016 test is the real first read.
6. **Candidate 3's 63 bp is relative to non-rebalanced stocks** and comes from the sponsor's own study. An unhedged retail
   position carries the market's overnight move too.
7. **Window risk.** Candidates 2 and 3 have dates on 2026-12-11 and 2026-12-18. Freezing a PREREG takes the owner's call and
   must precede any statistic. I froze nothing.

## 7. Sources (primary or best available)

- Krohn, Mueller, Whelan, FX fixings, JF 2024 (working paper): https://www.paris-december.eu/sites/default/files/papers/2022/1868_phmueller_2022_complete.pdf
- Fleming, Liu, Nguyen, NY Fed SR1188: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf
- Dimensional, reconstitution costs: https://www.dimensional.com/us-en/insights/index-reconstitution-costs-continue-to-add-up-for-index-strategies
- Greenwood, Sammon, The Disappearing Index Effect: https://www.nber.org/papers/w30748
- Beetsma et al., euro-area auctions: https://cepr.org/publications/dp9659
- Lim, spot BTC ETF flows: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830
- Third-party month-end fix backtest: https://note.com/icekingkling/n/n15fec91b23ba
- Nasdaq-100 fast entry and ANT: https://finance.yahoo.com/markets/stocks/articles/anthropic-pbc-join-nasdaq-100-010000958.html
- Russell and S&P dates: https://www.cmelitegroup.com/knowledge-hub/sp-500-rebalance-russell-reconstitution-dates/
