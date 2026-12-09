# Scout: EU plumbing a French retail client can reach (room 20261209)

Status: PARTIAL. Lab search done. Primary-source fetches mostly failed: the STOXX and Euronext PDFs returned
compressed binaries, and the STOXX HTML page returned 403. Service-public returned 404. Every rule below is
either a search snippet (labelled) or "not verified". No number here is measured unless the lab file is cited.

## 0. What the lab already has (searches run 2026-12-09)

- `scripts/seen_rounds.py --pages` for rebalance, index, ETP, closing auction, dividend, Livret, CAC, LEP,
  withholding, MSCI, Euro Stoxx, SBF. "MSCI", "Euro Stoxx" and "SBF" gave no hits.
- `registry/methods.csv` and `docs/reviews/open_questions.md` grep for the same keywords.
- Index effect: `docs/reviews/room_20261126b/scout_equity_events.md:8` quotes Greenwood and Sammon: the abnormal
  return of additions "has fallen". `:22` says M222 was "Skipped: data not free or effect decayed." No EU index test.
- Quarter and benchmark flow: `registry/methods.csv` (TLT month-end row, R473, found in the grep) tested the US Treasury benchmark
  flow. Lab verdict, `experiments/tlteom_v1/FINDINGS.md:1-9`: PARTIAL. U gross +24.7 bp (t 1.79), net 1x +13.0 bp
  (t 0.95) at the xyz:TLT perp cost. xyz:TLT longs paid about 20%/yr funding since listing. Its own text says:
  "Reopen only on a funded instrument (UCITS long-Treasury ETF) or with month-end xyz:TLT funding near base."
- Dividends: `docs/reviews/d1_dividend_audit_20261201.md:24` finds no HIP-3 dex credits a dividend as a funding row
  near ex-date. That is a perp audit. No cash-equity ex-date or withholding test was found.
- Crypto ETP premium: `registry/methods.csv:398` (M491) is BLOCKED: "No free intraday ETP quote or iNAV source
  identified." The same row cites a Fed FEDS note: median absolute crypto-ETP premium 0.1% in 2024 (max 19%).
  `docs/reviews/room_20261130/scout_eu_etps.md` (2026-11-30) read the Xetra rules and found no readable
  creation or redemption text.
- Closing-auction and Xetra ETP rows: `docs/reviews/room_20261130/scout_eu_etps.md` section 2 (PARTIAL).
- Livret: `docs/strategies/STRATEGY_BOOK.md:74` uses a 4.13% livret rate as the cost hurdle. I did not verify that rate
  on a primary page (the service-public fetch returned 404). The 5.55% bar comes from the task brief.

## 1. Candidate questions

### Q1. Does a quarterly index review move the closing price of CAC 40 or Euro Stoxx 50 names, and does a
passive fund's forced trade at the close leave a gap that a retail stake can collect?

- Mechanism: index funds that track the benchmark must buy the net weight change at the official close on the
  effective date. The constraint is tracking error. The price rule is the closing auction. The review dates are
  reported in a STOXX consultation summary (search snippet, not verified in full text): "fast-exit changes falling
  in March, June, September or December are implemented at the close of the third Friday of that month and are
  effective on the next trading day." Source: https://www.stoxx.com/documents/stoxxnet/Documents/News/2026/October/Results of Market Consultation on proposed changes to the EURO STOXX 50 Index and its derived indices.pdf (search snippet, PDF not read). The Euro Stoxx 50 methodology page was 403 on fetch.
- Lab coverage: index effect "small now" and M222 "data not free" (`scout_equity_events.md:8,22`). The lab has
  no EU closing-auction test. Rung not climbed: the EU index-review day, not the US Russell.
- Data needed: daily Euronext closes and volume for the top 40 names around 12 review Fridays (Mar, Jun, Sep, Dec,
  2019-2026), plus the constituent-change list. Not fetched. No public URL tested yet.
- Cheapest decisive observation: for the last 20 review events, the close-to-next-open return and the close-auction
  volume share, for added and deleted names, against the sector median.
- Fermi, per year, for 2,000 EUR: assumed. A few events a year, each affecting one or two names. Expected net on
  2,000 EUR: a fraction of a basis point of capital per day on average (assumed range 0-0.5 bp/day). Cash at
  4.13% (`STRATEGY_BOOK.md:74`) is about 1.13 bp/day. Market size: not sized (no AUM figure fetched).
- Kill: added-name abnormal return at the close indistinguishable from zero, or reversed by next open, net of the
  round trip (assumed 10-20 bp for retail). Also kill if the change list cannot be obtained for the 2019-2026 window.

### Q2. A UCITS ETF on the US long-Treasury benchmark: does the NY last-3-days benchmark flow show up in its next
EU-session price, and does it earn above cash?

- Mechanism: index-tracking managers buy long Treasuries into the NY close on the last trading day of the month
  (NY Fed, cited in the lab, `methods.csv` TLT row). The EU-listed ETF's NAV is set by the underlying bonds, which
  close later, so an EU session reprices the flow the next morning. Constraint: benchmark tracking. Price rule: the
  NY bond close, and the ETF's EU close and open.
- Lab coverage: R473 tested the US TLT perp (PARTIAL, see section 0). The lab named the UCITS ETF as the open rung.
  It has not been tested. Rung not climbed: the funded, EU-reachable instrument.
- Data needed: a UCITS long-Treasury ETF price series on an EU venue (not fetched; the ticker and its listing were
  not verified), and `data/tlteom` (held, TLT and IEF daily 2002-2026, provenance `tlteom.json`).
- Cheapest decisive observation: the ETF's EU open return on the first trading day after each month-end, against the
  TLT close move of the last 3 days, on the overlapping period.
- Fermi, per year, for 2,000 EUR: the paper's gross effect is about +25 bp a month (lab citation of the paper, not
  re-measured). Held only 3 days a month, that is about +25 bp per 3 invested days, and about 3%/yr if always
  invested. That is BELOW 5.55%/yr and below cash in the lab's own numbers. Assumed: even a full replication cannot
  clear the bar unless the stake is levered, and the lab's perp cost already killed the net. Market size: not sized.
- Kill: the ETF's next-open gap does not exceed the EU spread plus the fee over the same months, or the net per
  year stays under 5.55%. This is the most likely outcome. Record it as a rung close, not a method close.

### Q3. Crypto ETP creation and redemption premium on Xetra (or another EU exchange)

- Mechanism: the issuer's creation and redemption (CoinShares Physical Redemption, 21Shares in-kind redemption,
  per the 2022 final terms snippet in `scout_eu_etps.md` section 2, not current) allows an authorised participant
  to arbitrage a premium to NAV. Constraint: the AP's own cost. Price rule: the NAV at the valuation time.
- Lab coverage: M491 BLOCKED (`methods.csv:398`) for lack of a free intraday iNAV. The Fed median 0.1% premium is in
  that row. Rung not climbed: a free iNAV.
- Data needed: a free iNAV or daily NAV for one product (not found). Not tested.
- Fermi, per year, for 2,000 EUR: a median premium of 0.1% (lab citation) is below a retail round trip (assumed
  10-30 bp). Expected net: assumed negative for a retail stake.
- Kill: median premium under the round trip, as the Fed number already suggests. Keep as dropped unless a free
  iNAV appears.

### Q4. Cash-equity ex-date price drop against the gross dividend, for a French retail holder (tax and reclaim)

- Mechanism: the stock drops on ex-date by roughly the net dividend a marginal holder receives. Holders with a
  different withholding rate see a different net. Constraint: tax status. Price rule: the ex-date opening price.
- Lab coverage: perp dividend credit audit only (`d1_dividend_audit_20261201.md:24`). No cash-equity ex-date test found.
- Data needed: ex-dates and gross dividends for CAC 40 names, 2019-2026. Not fetched. No withholding-rate primary source
  read (not verified).
- Fermi, per year, for 2,000 EUR: assumed small. A capture trade earns a dividend yield of about 3%/yr only on the
  day held, so the per-day yield on the stake is well under cash after costs.
- Kill: ex-date drop at least equal to the gross dividend in the sample, net of the round trip. Low probability:
  the mechanism is well known and priced. Listed for completeness; the lab should not spend a cycle on it.

## 2. Ranking (value x probability / cost, assumed)

1. Q2 (UCITS benchmark flow): the lab already named its rung. It is cheap to test on held data plus one EU price
   series. Probability of clearing 5.55%: low (assumed under 10%), because the paper's gross is below the bar.
2. Q1 (EU review-day closing flow): the highest value if the change list is available. Cost: high (data not free),
   which is why M222 was skipped. Probability: assumed low, given the decayed index effect.
3. Q3 (crypto ETP premium): dropped unless a free iNAV is found.
4. Q4 (cash-equity dividend drop): low value and low probability.

## 3. What could not be checked

- The STOXX index guide, the Euro Stoxx 50 methodology page and the Euronext Trading Manual were not read in
  full. The closing-auction time (17:30-17:35 CET) and the review-day rule are search snippets only, not verified.
- The Livret A rate on service-public.fr was not read (404). The 4.13% figure is the lab's own citation.
- No ETP, index-change list or EU stock price was fetched. Every size above is assumed.
- The UCITS ticker for the Treasury ETF was not verified.
