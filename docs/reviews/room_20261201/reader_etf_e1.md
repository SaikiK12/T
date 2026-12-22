# Reader report: MA-E1 (M304 ETF fixing hour, M491 EEA ETP premium to NAV)

## M304 ETF fixing hour

**STATUS IN THE LAB**
- `registry/methods.csv:276`: QUEUED, cheap 2. Data: "Y hourly klines; N daily US spot-ETF net flows (public tables, fetch needed)".
- `docs/reviews/open_questions.md:41` (MA-E1): "open, queued", choice P 0.15. `docs/archive/miss_audit_20261201.md:106`: calendar 2/13.

**EARLIER WORK**
- Named, never tested: `docs/archive/TRADER_TALKS.md:287` ("daily ETF flows need a fetch"); `docs/EDGE_MAP.md:322` ("Gaps: ETF fixing hour (M304)").
- Flow data blocked: `registry/methods.csv:421` (M514, BLOCKED): "Farside returned 403; no free source reached".
- Flow-as-direction killed only on secondary correlations: `research/intake/idea_wave4_20261111.md:212` ("secondary sources, UNVERIFIED").
- Adjacent 16:00 NY close test: R532 (`registry/rounds.csv:312`) is still REGISTERED/PENDING in the registry, but `docs/LESSONS.md:260` reports it NULL (slope −0.003, t −0.30). The registry and the lesson disagree.
- No round has measured ETF flows against BTC intraday returns.

**MECHANISM (quotes)**
- CF Benchmarks BRRNY page, March 2025 update (https://www.cfbenchmarks.com/blog/suitability-analysis-of-the-cme-cf-bitcoin-reference-rate-new-york-variant-as-a-basis-for-regulated-financial-products-march-2025-update, via WebFetch): "Transactions conducted on Constituent Exchanges are observed during a one-hour window from 15.00 to 16.00 New York Time"; "The one-hour window is divided into 12 partitions of equal length (five minutes each)". The CF methodology PDF gave no text, so these are from the blog, not the methodology.
- IBIT NAV sentence: not obtained. The 10-Q PDF gave no text; the 10-K (https://www.ishares.com/us/literature/annual-filings/ibit-1231.pdf) was not fetched. A search excerpt says NAV uses the BRR New York Variant (unverified).
- Paper (abstract quote, Mazur and Polyzos, *J. Alternative Investments* 27(4), 2025, DOI 10.3905/jai.2025.1.239, https://zuscholars.zu.ac.ae/works/7267): "capital flows to spot-bitcoin-ETFs emerge as a dominant single factor predicting bitcoin valuation effects." It does not analyse the 4 PM fix. No arXiv version found. Oefele (*Economics Letters*, 2025) finds the reverse direction (price drives flows), so the sign is open.

**DATA**
- Held: `data/klines_1h/BTCUSDT.parquet` (59,160 rows, to 2026-09-30 23:00 UTC; the last two months are missing).
- Window: 16:00 ET is 20:00 UTC (EDT) or 21:00 UTC (EST), so 15-16 ET is 19-20 UTC or 20-21 UTC. Map by the DST calendar.
- Daily ETF flows: not in `data/` or `docs/provenance/`.
- Tests: `https://farside.co.uk/btc/` returned 403 (one curl). The iShares IBIT product page returned 200, with no flow table.

**CHEAPEST OBSERVATION**
- Regress the window-hour return on same-day net flow (sign and size), 2024-01 to 2026-09, on `klines_1h`, with 2021-2023 as placebo and the other hours as controls (NW t). Kill: |t| < 2, or sign unstable across halves.
- Design caution: the registered row uses the prior day's flow, but the mechanism runs on same-day creations struck at the fix. Test same-day first.
- Blocker: the flow table. A tradable version needs a same-day flow forecast before the fix, which the lab does not hold.

**SIZE**
- Events: about 250/yr (one fix per trading day). Large-flow days: assumed 10-30/yr.
- Sourced liquidity: median hourly BTCUSDT quote volume 2025-01 to 2026-09 (`data/klines_1h`, Binance only) is USD 409M at 19 UTC and USD 366M at 20 UTC.
- Net flow on a big day: assumed USD 0.2-1bn, so 0.5-2.5 Binance hours of volume (all-venue volume assumed 2-3x Binance). Capacity is not the constraint; sign and decay are.

## M491 EEA ETP premium to NAV

**STATUS IN THE LAB**
- `registry/methods.csv:398`: BLOCKED, cheap 3. Data: "None. No free intraday ETP quote or iNAV source identified". Intraday quotes need the owner's purchase, per the row.

**EARLIER WORK**
- `research/intake/edge_loop_20261109.md:57` introduced it, prior "low". No round tested it.
- `research/intake/edge_loop_20261109.md:144-146`: FEDS note gives "a 0.1% median absolute premium for crypto ETPs in its 2024 sample, with a 19% maximum" (US sample, not EEA).

**MECHANISM**
- NAV timing creates the gap: an iShares search excerpt (unverified verbatim) says IBIT uses a 15:00-16:00 ET VWAP, while other ETPs may use the 16:00 price. Authorised participants close gaps by creation and redemption (lab row text, not re-checked).

**DATA**
- Held: nothing for EEA ETP prices or NAVs.
- Issuers: 21Shares shows a premium/discount chart on fund pages (search excerpt), not verified as downloadable. Tests: `https://www.21shares.com/` 302; `https://www.coinshares.com/` 301; `https://www.wisdomtree.eu/` 403. None answered with data.

**CHEAPEST OBSERVATION**
- One EEA BTC ETP, 60 days of daily issuer NAV against closing price, plus the round-trip spread. Kill: share of days with |premium| above spread plus 2x perp fee below 1% (the registry's kill row).

**SIZE**
- Events: at most one NAV per product per trading day, about 250/yr (convention; not verified per issuer).
- Median |premium| 0.1% (FEDS 2024, sourced) is below round-trip cost. The tail (19% max) is assumed to be a few days a year. Capacity assumed small. Closed on arithmetic at the median; only an EEA tail sample can reopen it.

## Not checked
IBIT prospectus NAV sentence, CF methodology PDF text, EEA issuer NAV files, and any intraday quote.
