# Scout: rates, money-market and bond-index plumbing reachable from France (room 20261203)

Status: PARTIAL. Three candidate mechanisms with a primary source each. Two of the three primary sources were fetched as
text; one PDF rulebook could not be read and rests on search snippets. Nothing here is a trade, a size or a status word.
Sizes are labelled "assumed" unless quoted from a fetched source.

## 0. What the lab already did (step 1 checks)

Terms searched: auction, month-end, repo, T-bill, money market, ETF creation, STR, year-end, quarter-end, index extension,
bond index, cash rate, broker cash. `scripts/seen_rounds.py --pages ... --all` run for auction, month-end, repo, T-bill,
money.market, ETF creation, STR, year-end. Grep over docs/, registry/rounds.csv and research/ only.

Rates-family rounds and methods already tested (do not propose again as new):

- R473 `tlteom_v1` = M528, end-of-month Treasury rally as a long TLT position (Hartley and Schwarz 2019). Status
  PARTIAL. `registry/rounds.csv:260`. Run figures from that row: R gross +39.1 bp (t 4.15, n 197); U gross +24.7 bp
  (t 1.79); net 1x +13.0 bp (t 0.95); 2x +7.2; 3x +1.4; 2026 -51 bp over 10 months. Its cost is stated there as
  "5.8 bp round trip + 5.5%/yr funding" (xyz:TLT).
- R472 `rebalfront_v1` = M522, front-running balanced-fund rebalancing on SPY/IEF (Harvey, Mazzoleni, Melone). NULL by
  the frozen rule. `registry/rounds.csv:259`.
- R335 `locked_carry_v1`, R405/R406 `lockcarry_fwd`/`lockcarry_fwd2`: locked crypto cash-and-carry against the 3-month
  T-bill (M244). R405 abandoned (FRED User-Agent rejected); R406 running on paper. `registry/rounds.csv:151, 191, 192`.
- R475 `hip3stock_v1`, R478 `rollcarry_v1`, R480 `futroll_fwd`: stock-perp funding carry and futures-priced perp roll
  against the 13-week bill. `registry/rounds.csv:262, 265, 267`.
- M221 month-end London 4 pm fix: BLOCKED (Dukascopy 1 m not held). `registry/methods.csv:222`.
- M304 US spot-ETF fixing hour (BRRNY 15:00-16:00 NY): QUEUED, needs daily ETF flows. `registry/methods.csv:276`.
- M491 crypto ETP premium or discount to NAV: BLOCKED, no free intraday ETP quote or iNAV. Also
  `docs/reviews/room_20261130/scout_eu_etps.md` (EU ETP scout, PARTIAL, Xetra and issuer PDFs unreadable).
- M528 entry in `registry/methods.csv:435` (TESTED, same row as R473).
- Crypto-side rates plumbing: `docs/reviews/room_20261125d/scout_rates.md` (Boros, Aave, Ethena; not the bond family).
  Its Ethena supply test R488 (`registry/rounds.csv:275`) is NULL.
- Auction hits are crypto auction-market theory (`docs/AUCTION_AND_FLOW.md`, R290 `auction_v1` NULL at
  `registry/rounds.csv:108`), not Treasury or Bund auctions. Nothing tested a sovereign-debt auction.
- Month-end hits in `docs/EDGE_MAP.md:322` and `docs/archive/FOREX_AND_INDICES.md:61` refer to M221 (blocked).
- "T-bill" hits in `docs/reviews/room_20261201/*` (scout_lst_queue, spec_offer_board, miss_*) were not opened in this
  scout; they concern LST and offer-board topics per their filenames. Unchecked.
- Data held, rates-relevant (`data/macro/manifest.json`): `rrp` (RRPONTSYD, 2003-02-07 to 2026-11-30),
  `fed_funds` (DFF, to 2026-11-27), `curve_10y2y` (T10Y2Y, to 2026-11-30), `fed_assets` (WALCL, to 2026-11-25), `tga`.
  Also `data/tlteom` (TLT and IEF daily 2002-07..2026-11, per M528). No €STR series, no Treasury auction results, no
  euro government bond index or ETF prices held (checked `data/macro` and `data/` listing; `docs/DATA_SOURCES.md` has
  no ECB or Treasury-auction entry).

## 1. Candidate cards

### Card A. Treasury coupon auctions: dealers hold the supply, and are paid by later price appreciation

- **Mechanism.** Primary dealers must take a large share of each Treasury auction into inventory and sell it down over
  the following days. Who must trade: the dealer, which is constrained by its balance sheet and risk limits. Price set by:
  the auction clearing yield, then the secondary market. The payment to the dealer for carrying the inventory comes as
  price appreciation after the auction.
- **Primary source (fetched, text read).** Fleming, Nguyen and Rosenberg, "How Do Treasury Dealers Manage Their
  Positions?", Federal Reserve Bank of New York Staff Report No. 299, revised March 2024.
  URL: https://www.newyorkfed.org/research/staff_reports/sr299.html
  Quotes (from the fetched page):
  - "Treasury issuance is the main driver of dealers' weekly inventory changes."
  - "Dealers are compensated for inventory risk by means of subsequent price appreciation of their holdings."
  - "the increased participation of non-dealers (investment funds) in the primary market contributes to diminishing
    compensation for inventory risk taken on at auctions."
  The abstract does not give the size of the post-auction drift. The full PDF was not readable.
- **Second source (search snippet only, not fetched).** A New York Fed paper reports yields rising before an auction and
  reversing after it, attributed to limited dealer balance-sheet capacity. URL not checked against the page. Treat as
  a lead to read in full.
- **Barrier that keeps others out.** Retail cannot be a primary dealer. The return is paid to the side that holds
  inventory after the auction. A retail buyer after the auction is on the paid side only if it buys what the dealer
  sells. The compensation has shrunk since 2007-09 (same source), and non-dealer funds now bid at auctions, so the
  barrier is partly crowded.
- **Fermi size (assumed).** Gross drift per auction: a few basis points at most, unquoted. A retail position in a US
  Treasury ETF (TLT or IEF) carries the lab's own round-trip cost of 5.8 bp (R473 row). The drift must beat that cost
  at the frequency of the auctions (monthly 3-year, 10-year and 30-year, plus bills). Capacity: a retail account is
  not capacity-limited here; the barrier is cost and access.
- **Access for a French retail owner (not verified).** TLT and IEF are US-listed. The lab's own route for TLT is the
  xyz:TLT perp (R473). Whether a French broker offers the US ETF or the perp is not checked in this scout.
- **Data.** Held: `data/tlteom` (TLT, IEF daily 2002-07..2026-11). Not held: auction results with the high yield and
  when-issued yield (U.S. Treasury Fiscal Data API, free, not fetched), and intraday TLT (not held; auctions are at
  13:00 New York, so a daily close misses the event hour).
- **Cheapest decisive observation.** One script: list auction dates from the free Fiscal Data auction series (coupon
  auctions, 2002 onward), take TLT close on the auction day and the close five trading days after, and compare with
  the same windows on non-auction days of the same month. Kill: mean gross difference below 5 bp in both halves of the
  sample, or positive only in 2002-2008. Power is poor at daily resolution, so write the expected t before the run.
- **Lab overlap.** Adjacent to M528 (month-end Treasury rally, PARTIAL) and M522 (NULL). It differs in the payer
  (dealers at auction, not index funds at month-end) and in the clock (auction day, not last three trading days).
  Not a copy of R473, but the same instrument and cost.
- **Probability it passes (my judgement, labelled).** 0.10. Reason: the mechanism is real in primary sources, but the
  drift is shrinking, the cost (5.8 bp) is large against a few-bp gross, and daily data cannot see the event hour.

### Card B. Euro bond-index month-end extension (the euro analogue of the Treasury month-end rally)

- **Mechanism.** Index funds tracking a euro government or aggregate bond index buy the bonds that join the index at the
  monthly rebalancing date, and sell the bonds that leave. Who must trade: passive index funds, under a mandate to track
  the index at the rebalancing date. Price set by: the index rule (new issues in at month-end, with a settlement or
  issue-date cutoff), priced by the index's pricing rule.
- **Primary source (partial).** Bloomberg Index Publications, "Fixed Income Index Methodology":
  https://data.bloomberglp.com/professional/sites/10/Bloomberg-Index-Publications-Fixed-Income-Index-Methodology.pdf
  The PDF returned compressed binary (not readable). Its table of contents, as shown in search results, lists "timing of
  new issues", "index rebalancing dynamics" and "duration extension". The exact Euro Aggregate rule text was not read.
- **Recent rule change (search snippet, not fetched).** Bloomberg's 2025-2026 consultation outcome, at
  https://assets.bbhub.io/professional/sites/27/02_04_2026-2025-FI-IAC-Consultation-Results-Announcement.pdf , says new
  issues will be priced on the ask side across indices, with the change "targeted for the July 31, 2026 month-end
  rebalance", and that Bulgarian euro sovereign bonds were being removed from the Euro Aggregate in early 2026. The
  snippet is not a verbatim quote from the fetched text; confirm before use. A rule change at a known date is a clean
  event for a test.
- **Barrier.** Retail can buy a euro bond ETF on Euronext or Xetra, so the flow is reachable as a follow-on trade, not
  as the index fund. The index-extension payer is passive and does not care about price, which is the structural
  reason it can pay. Crowding: the lab's own US version (R473) was PARTIAL, with 2026 negative.
- **Fermi size (assumed).** Not sized. The euro aggregate's monthly new-issue volume is unquoted here. Capacity for a
  retail account is not a constraint at ETF size; cost is. Costs of a euro bond ETF round trip are not measured by the lab.
- **Data.** Not held: euro bond ETF prices, euro government index levels, new-issue calendars. Free candidates to check:
  ECB or national debt-agency issuance calendars (not checked), and Euronext or Xetra daily closes of a euro government
  bond ETF (not checked for a free download).
- **Cheapest decisive observation.** Once the data is found: last three trading days of each month against other days,
  for a euro government bond ETF, net of its quoted spread, in the same shape as R473 (gross mean, NW t, 1x/2x/3x).
  Kill: gross below the spread in both halves, or equal to the US R473 pattern (2026 negative, net t below 1).
- **Lab overlap.** Replication of M528 in another market. The lab's wide-not-stuck rule (rule 7) favours this kind of
  replication only as a portfolio of structural payers; a euro replication alone is a PARTIAL risk.
- **Probability it passes (my judgement, labelled).** 0.15. Reason: the payer is real and passive, but the US version
  was only partial, the euro data is not held, and a retail cost on a bond ETF is unmeasured.

### Card C. Euro reporting-date turn in €STR: banks cut offered rates on month-end and quarter-end (and year-end)

- **Mechanism.** On regulatory reporting dates, banks cut the rates they offer for euro overnight cash, to deter an inflow
  of liquidity. Who must trade: banks that must show a lower balance sheet on the reporting date. Price set by: the
  dealers' offered rate on the date, and the €STR published as a transaction-weighted median.
- **Primary source (fetched, text read).** ECB, "Euro short-term rate (€STR): Annual methodology review 2022" (the
  page is the HTML version of the 2022 review): https://www.ecb.europa.eu/stats/financial_markets_and_interest_rates/euro_short-term_rate/html/ecb.eamr2212.en.html
  Quotes (from the fetched page, section 2.1):
  - the 25th-75th percentile dispersion "was around 4 basis points for most of the year";
  - dispersion "peaking at 30 basis points at the 2021 year-end", against "11 basis points at end-2020" and "7 basis
    points at year-end 2019";
  - on regulatory reporting dates "banks tend to adjust their offered rates significantly downwards" (the wording in the
    fetched text; the ECB page is the source).
  The €STR year-end rate itself moved little: the 2020 review, as summarised in search, says about 1 bp. Use the fetched
  2022 HTML figures; the 2025 review PDF was not readable.
- **Barrier.** None needed for the payer; the question is which side a retail investor is on. The rate cut hits the
  party that places cash on the reporting date. A retail holder of cash through a broker or money-market fund is on that
  side, so the mechanism is a cost to the cash holder, not an income source.
- **Fermi size.** Not applicable: no retail trade is found that receives the dip. A money-market fund that lends at €STR
  and holds cash through the date could be a seller of this liquidity, but its access is not checked.
- **Data.** Not held: €STR daily series. Free route: ECB Data Portal (not fetched; series key to check before use).
- **Cheapest decisive observation.** Not worth running for the owner: the test would show whether a retail cash holder
  loses on the reporting dates, which is already implied by the quote. Only worth running if a retail product is found
  that lends cash at €STR (a euro money-market ETF), and then as a cost measurement.
- **Probability it passes as a retail income (my judgement, labelled).** 0.03. Reason: the reporting-date effect is
  documented, but it hurts cash holders rather than paying a retail trader.

## 2. Ranking (value times probability over cost, one line each)

1. Card A (Treasury auction dealer inventory). Value: US rates are the deepest market the owner can reach through a
   retail route; probability 0.10; cost low (Fiscal Data free, TLT daily held, one script). Highest score because the
   test costs little and the source is primary. Its weakness is the 5.8 bp cost against a few-bp gross.
2. Card B (euro bond-index month-end extension). Value similar to A; probability 0.15 but data not held and the rule
   text not read, so cost is higher. Read the Bloomberg Euro Aggregate rulebook (HTML or a text copy) before any test.
3. Card C (€STR reporting-date turn). Value to a retail trader is negative (it is a cost to cash holders). Park it: keep
   as a cost fact for the cash-at-broker question, do not test as income.

Not ranked (no primary source fetched): a year-end repo or RRP turn in US funding (`data/macro` holds `rrp` and `fed_funds`
to late November 2026, so the data exists; a primary source on the year-end RRP spike and its reversal was not fetched);
ETF creation and redemption at a fixed cut-off on Euronext or Xetra (blocked by M491-type quote gaps, and the Xetra
issuer PDFs were unreadable in `docs/reviews/room_20261130/scout_eu_etps.md`).

## 3. What I could not verify

- Fleming, Nguyen and Rosenberg (SR299): the fetched page is the abstract and a summary, not the full paper. The "price
  reversal before and after auctions" finding comes from a separate New York Fed paper seen in search only; I did not
  open it, and it is not cited with a quote.
- Bloomberg Fixed Income Index Methodology (PDF): not readable through the fetch tool. The Euro Aggregate rule text
  (new-issue timing, month-end extension, ask-side pricing) is not quoted here.
- Bloomberg 2026 consultation outcome: the ask-side pricing change and the Bulgarian removal are from a search snippet.
- ECB €STR Annual Methodology Review 2025 (PDF) and 2022 (PDF): PDFs unreadable; the 2022 HTML page was read.
  The 2020 "about 1 bp" year-end figure is from search only.
- Retail access: whether a French broker offers TLT, IEF, a euro government bond ETF, or any €STR-linked money-market
  ETF on Euronext or Xetra was not checked. The owner's venue list governs this.
- Fermi sizes: all capacity and gross-drift figures are assumed. No measured size is quoted from the lab for these
  mechanisms.
- Data: no €STR, Treasury auction results, or euro bond index or ETF prices are held in `data/`. Free sources named
  above were not fetched or checked for availability.
- I did not open any `experiments/*/journal/` folder and did not grep experiments/ recursively. Rounds and methods were
  read from `registry/` and `docs/` only.
