# Bitstamp-by-Robinhood perps: independent re-check of `web_carry_new.md` C1/C3, and a recorder

- **Scope.** Public, unauthenticated GET requests only, paced at 1.4 requests per second or less (about 330 requests in
  total). No credentials, no login, no cookies kept, no orders. The Imperva bot challenge on the website pages was not
  bypassed. Run on 2026-12-06 UTC (sandbox clock).
- **Status of numbers.** Row counts and file hashes below are recording facts. No returns, no spreads against other
  venues and no performance statistic were computed. The only funding-value counts are the floor test in §1.4.
- **Files.** `scripts/record_bitstamp_perps.py`, `tests/test_record_bitstamp_perps.py`, this note. Data is in
  `data/bitstamp_perps/` (ignored by git through the existing `/data/` rule). Nothing else was edited, nothing committed.

## Verdict first

| Claim in `web_carry_new.md` | Result |
|---|---|
| Bitstamp lists MiFID perps; the lab has no entry | **Confirmed.** `grep -i bitstamp` over `docs registry research research_notes lab scripts experiments` finds no perp or funding entry outside the new memo. The census (`docs/reviews/reflection_20261125_census.md` §1) lists no Bitstamp row. |
| 24 perps | **Confirmed**: 24 `market_type == PERPETUAL` of 276 markets. |
| Funding history is the last ~100 prints, ~33 days | **Wrong.** 100 prints is the page size. `until_timestamp` pages back to the contract's first print (BTC: 2024-09-27, 2,052 rows). |
| No 0.01%/8 h floor | **Supported by the published prints, formula not read.** See §1.4. |
| Fees -0.5 bp maker / 1.5 bp taker | **Real but not the Robinhood route.** Robinhood EU's own page gives 2 bp + 0/2 bp. See §1.3. |
| A weekly snapshot is needed because history rolls | **No for funding, yes for order books.** See §4. |

## 1. Part 1: what I verified

### 1.1 Contract list
- `GET https://www.bitstamp.net/api/v2/markets/` returned 200 with 276 markets: 252 `SPOT`, 24 `PERPETUAL`, all
  `trading: Enabled`.
- Perp symbols: ada, aster, avax, brent, btc, doge, ena, eth, eur, ewy, gold, hype, link, lit, near, paxg, qqq, silver,
  sol, sui, tao, wti, xrp, zec, each as `<base>usd-perp`.
- Fields per perp include `contract_size` 1, `payoff_type` Linear, `max_leverage` (10 for crypto, QQQ and EUR; 5 for gold,
  silver, EWY, WTI, Brent), `asset_class`, `has_market_hours`, `isin`, `underlying_asset`
  (for example "Kaiko BTC Benchmark Reference Rate").
- Venue and regime: the Robinhood KID says the product is "traded on the trading venue operated by Bitstamp, finančne
  storitve, d.o.o." and is MiFID II ([KID](https://cdn.robinhood.com/assets/robinhood/legal/crypto_perpetuals_futures_kid_eu.pdf),
  read in full, 3 pages, no funding formula in it).

### 1.2 Funding-history endpoint and retention
- Documented in the API reference ([bitstamp.net/api](https://www.bitstamp.net/api/)): `GET /api/v2/funding_rate_history/{market_symbol}/`
  with `limit`, `since_timestamp`, `until_timestamp`. The reference says of the timestamps: "(for max 30 days old)".
  The live service does not enforce that for `until_timestamp`.
- Measured on `btcusd-perp`:

| Request | Result |
|---|---|
| no parameters | 100 prints, 2026-11-03 08:00 to 2026-12-06 08:00 (the source of the memo's "33 days") |
| `limit=100` | 100 prints |
| `limit=101`, `200`, `1000` | HTTP 400 "Cannot fetch funding rate history" |
| `since_timestamp` now-31 d / now-33 d | 93 / 99 prints, newest side |
| `until_timestamp` now-20 d | 100 prints ending 2026-11-16, starting 2026-10-14 |
| repeated `until_timestamp = oldest - 1` | 21 pages, back to 2024-09-27 08:00; last page 52 prints, then history ends |

- Result: the cap is 100 per request. Retention reaches at least 26 months for the oldest contracts. I did not find a
  retention limit. The memo's inference came from the default call.
- Prints sit on an 8 h grid with a 0 to 1 s jitter (`08:00:00` and `08:00:01` both occur), so the merge key is the exact
  Unix second.
- First prints per contract in the stored data (rows): BTC, ETH, SOL, XRP 2024-09-27 (2,047 to 2,052); DOGE, SUI 2025-10-30;
  ADA, AVAX, LINK, ENA 2025-12-05; HYPE 2026-03-04; ASTER, TAO 2026-04-02; PAXG 2026-04-29; gold, silver, QQQ, EWY, EUR, WTI,
  Brent 2026-06-08; LIT, NEAR, ZEC 2026-11-25 (33 rows each).
- Gaps in the history itself (not a recorder loss, the pages are contiguous): BTC, ETH, SOL, XRP have no prints from
  2024-10-27 to 2025-02-21 (2,816 h). ADA and LINK have none from 2026-01-06 to 2026-01-19 (320 h). ENA has none from
  2026-06-04 to 2026-06-08. The TradFi contracts and several alts show a few 16 to 40 h holes in June 2026.
  The closed-market skip is documented ("Funding is skipped when the underlying market is closed or outside of index
  publishing hours",
  [Robinhood FAQ](https://robinhood.com/eu/en/support/articles/perpetual-futures-frequently-asked-questions/)), which does not
  explain holes in crypto contracts. Cause unknown.
- Early-2025 BTC prints are large: 24 prints above 0.01 in absolute value, up to 0.136, clustered 2025-03-06 to
  2025-03-14. The API does not state the unit (fraction per 8 h is my reading). Treat the first months as a different
  regime (thin market, possibly institutional-only) before using them.

### 1.3 Order book, ticker and fees
- `GET /api/v2/order_book/{symbol}/` (default `group=1`) returns `timestamp`, `microtimestamp`, `bids`, `asks`, full
  depth (BTC 184 bids and 115 asks, small alts 11 to 62 levels). `GET /api/v2/ticker/{symbol}/` and `GET /api/v2/ticker/` (all
  276 markets) return `bid`, `ask`, `mark_price`, `index_price`, `open_interest`, `open_interest_value`.
  `GET /api/v2/funding_rate/{symbol}/` returns the current rate and `next_funding_time`. All answer 200 unauthenticated.
- The recorder's one real book snapshot (2026-12-06T09:15Z, walked half-cost in bp from mid, not a spread study): BTC 0.11 /
  0.20 at $1k / $5k, ETH 0.36 / 0.65, SOL 0.09 / 0.97, ADA 2.37 / 3.27, HYPE 3.47 / 3.47, TAO 2.98 / 4.60, ZEC 6.55 / 8.46,
  NEAR 4.80 / 6.40, WTI 4.73 / 6.74. The 25 full numbers are in the stored file. All 24 books filled both sizes inside the
  top 20 levels. One snapshot, one minute, so the memo's ranges are plausible but not confirmed as typical.
- **Fees: two schedules, not one.**
  - Bitstamp's own perps page (snippet only, the page is behind the bot challenge): "−0.5 bps maker rebate / 1.5 bps
    taker fee, with no maker volume tiers" ([page](https://www.bitstamp.net/perpetual-futures/)).
  - Robinhood Europe's help page (opened in full): "2bps (0.02%) Robinhood maker/taker fee plus a flat 0bp maker/2bps
    taker venue fee" ([fees](https://robinhood.com/eu/en/support/articles/perpetual-futures-fees/)). That is 2 bp maker and 4 bp
    taker for a Robinhood Europe client, and the KID shows entry and exit costs of 0.04% each. Liquidation: 5 bp.
  - A news item (secondary, not opened beyond its snippet) says Robinhood charges 0.005% plus a 0.005% venue fee,
    1 bp in total, through 2026-12-31 ([Yahoo Finance](https://au.finance.yahoo.com/news/robinhoods-crypto-perpetuals-rollout-puts-130100309.html)).
    That conflicts with the Robinhood page above, which states no promotion.
  - So the memo's "cheapest published fees of any EEA perp venue" depends on whether the owner can trade through
    Bitstamp directly. Via Robinhood Europe the maker leg costs +2 bp, not -0.5 bp. I could not tell which route is open
    to a French resident.

### 1.4 Does the funding formula have a floor?
- **Primary spec: not read.** The contract-specification page
  (`bitstamp.net/derivatives/perpetual-futures/trading-information/`) and the FAQ pages ("how is the funding rate
  calculated", "what is the funding rate") answered my script with an Imperva JavaScript challenge (212-byte body, no
  content). The fetch tool also returned no readable text. I did not try to defeat the challenge. The Wayback Machine
  has no copy of the spec page. The only text I saw from it is a search snippet: "Funding Frequency: Every 8 hours (see
  Section 1.5 for applicability outside of Index Publishing Hours)". It carries no premium or interest term.
  The API reference documents the funding endpoints but gives no formula. The KID and the Robinhood FAQ and fee page say
  the rate depends on the gap between product and underlying price, paid every 8 hours, and give no formula or interest
  term. **The formula, any interest term, any clamp, and any dead zone are unverified.**
- **What the published prints show.** A venue that adds a 0.01%/8 h interest term as a floor in the band would never
  print below 0.0001 while the premium sits inside ±0.05%. Stored prints (fractions as the API reports them):

| Contract | Prints | Exactly 0 | Negative | Below 0.0001 |
|---|---|---|---|---|
| BTC | 2,052 | 789 | 394 | 1,478 |
| ETH | 2,049 | 935 | 490 | 1,684 |
| SOL | 2,047 | 1,065 | 508 | 1,694 |
| ENA | 1,077 | 1,061 | 15 | 1,076 |
| WTI | 540 | 487 | 2 | 490 |

  Across all 24 contracts, zero and negative prints are common. So the published rate has no 0.01%/8 h floor term in
  the sense the census uses. That supports the memo's claim and refutes "no new floorless crypto venue is coming" as
  far as Bitstamp goes.
- **Two other things the prints say.** A large share of exact zeros (ENA 98%, WTI 90%, BTC 38%) looks like a dead zone
  or a rounding step, not a smooth premium. That is a guess until the spec is read. Whether prints are paid as published,
  and whether a cap applies (the largest in-sample value is 0.136), is also unknown.
- Answer: **no floor visible in the published prints; formula itself not verified; the spec page needs a rendered
  browser or a PDF copy from the owner.**

### 1.5 What I could not verify
- The funding formula, interest term, clamp and cap (§1.4), and the index and mark-price rules.
- The Bitstamp-direct fee page, tiers, and whether the -0.5 bp rebate applies to EEA retail accounts. I saw it only as
  a search snippet.
- Which route (Bitstamp direct or Robinhood Europe) is open to a French resident, appropriateness test outcome, and the
  AMF's treatment of a maker rebate. All still as `web_carry_new.md` left them.
- Whether the 2024-09 to 2025-10 history was an institutional-only market with different rules and liquidity. The API
  does not say. The memo's "launched 2026" is true for the general launch (blog title) but BTC, ETH, SOL and XRP print funding
  from 2024-09-27.
- Units of `funding_rate` (fraction per 8 h is assumed), and the cause of the history gaps in §1.2.
- Ticker fields, OHLC and mark/index history: ticker was read once by hand (BTC); the recorder does not store ticker, mark,
  index or open interest. The OHLC endpoint and its retention were not tested.
- Whether the memo's "-0.05% to +0.06% per 8 h" and its per-coin annualised means match the 13-month history. I
  deliberately computed no means.
- Idempotent re-run on the live API: tested offline only. You asked for one real run, so I did not repeat it.

## 2. Part 2: the recorder

`scripts/record_bitstamp_perps.py`, run as `.venv/bin/python scripts/record_bitstamp_perps.py`. Standard library only.

- **Layout** under `data/bitstamp_perps/`:
  - `contracts/contracts_<UTC>.json`: perp list, a new file only when the list changed.
  - `funding/<symbol>.csv`: columns `contract,time_unix,time_utc,funding_rate`, one file per contract, sorted, merged by
    `(contract, time_unix)`. The rate is stored as the API's own text.
  - `books/books_<UTC>.json`: per run, top 20 bid and ask levels per perp, best bid and ask, mid, spread in bp, and the walked
    buy, sell and half-cost in bp for $1k and $5k. The walk uses the full returned book. A size the book cannot fill is
    stored as null with `insufficient_depth`, never as zero.
  - `manifest.json`: fetch time, and per file bytes, rows, sha256, first and last time, and a log of every run (requests,
    pages and rows added per contract, errors).
- **Never deletes history.** Funding CSVs are the union of disk and API and stored values win on a conflict (reported as a
  warning). A merge that would shrink a file refuses to write. Snapshot files are created exclusively and never
  overwritten. A malformed CSV stops that contract without touching it. An unreadable manifest is renamed aside, not removed.
  A lock file prevents two concurrent runs. Files are replaced through a temp file and `os.replace`.
- **Incremental by default.** If a CSV exists, paging stops at the first page that reaches back to data already held (one
  request per contract). `--full-refetch` pages to the start and the merge stays idempotent.
- **HTTP discipline.** GET only, one fixed API host, symbols checked against `[a-z0-9-]+`, `limit` capped at 100, at most
  one request per 0.7 s (the flag refuses anything below 0.5 s), 400 request budget per run, 3 attempts with backoff
  on 429, 5xx and network errors, 8 MB body cap, no credentials or cookies.
- **Tests**: `.venv/bin/python -m unittest tests.test_record_bitstamp_perps`: 31 tests, all offline, pass. They cover perp
  filtering, paging, idempotent re-run, rolled windows, empty API reply, conflicts, malformed CSV, bad rows, the book
  walk against hand-computed values, thin and crossed books, the manifest hashes, pacing, budget, retries and the
  `.gitignore` rule. I did not run the whole `tests/` suite (other agents have uncommitted work in this tree). The new
  test is not registered in `research/test_manifest.json` (an untracked file another agent owns, outside this task's
  scope).
- **Limits.** The recorder does not store ticker, mark, index, open interest or candles. Pacing and the request cap are
  checked against a fake clock, not wall time. The real run's rate was 1.43 requests per second.

## 3. Part 3: the one real run

Started 2026-12-06T09:15:59Z, finished 09:19:14Z. 280 requests, exit 0, no warnings, manifest hashes re-checked against
the files with no mismatch. Size 1.2 MB.

| Item | Result |
|---|---|
| Contracts | 24 perps (`contracts_20261206T091559Z.json`, 24 rows) |
| Funding rows | **21,713** over 24 files |
| Book snapshot | 24 books, all status `ok`, none short of depth at $5k |
| Files in manifest | 26 (1 contracts, 24 funding, 1 books) |

Funding rows per contract: BTC 2,052; ETH 2,049; SOL 2,047; XRP 2,047; SUI 1,202; DOGE 1,201; AVAX 1,093; LINK 1,056;
ENA 1,077; ADA 1,055; HYPE 829; TAO 744; ASTER 736; PAXG 662; WTI 540; EUR 539; QQQ 539; Brent 538; silver 537; gold 537;
EWY 534; LIT 33; NEAR 33; ZEC 33.

The 280 requests were 1 contract list, 231 funding pages with data, 24 funding requests that came back empty or 400
(the recorder pages until it gets an empty answer, so a full pull costs one probe per contract that a "fewer than 100
rows" stop would save), and 24 order books. A repeat run costs 1 + 24 + 24 = 49 requests.

## 4. Is a scheduled snapshot justified?

- **Funding: not for preservation.** History reaches the first print of every contract through paging, and one run now
  holds all of it (21,713 rows). A snapshot cannot lose anything that a later run can still fetch. The memo's reason (rolling
  100-print window) is wrong. A run is still worth doing for freshness, and one page of 100 prints covers 33 days, so
  a monthly run could not miss prints. Retention beyond today's span is untested: if Bitstamp starts trimming, the CSVs
  already hold the past.
- **Order books: yes.** The API has no book history, so costs at $1k and $5k can only be measured going forward. The
  lab's cost model for a Bitstamp leg has one point observation today. A series is the one thing that cannot be rebuilt.
- **Proposed cadence** (a host with a persistent disk, since `data/` is ignored by git and a CI runner would lose it; no
  workflow added):

  ```
  50 7,15,23 * * *   cd /path/to/T && .venv/bin/python scripts/record_bitstamp_perps.py
  ```

  - Three runs a day, ten minutes before each funding print (00:00, 08:00 and 16:00 UTC), when a funding trade would enter
    or exit.
  - Each run is 49 requests (1 + 24 + 24), about 35 s at the 0.7 s pace, about 147 requests a day.
  - Growth: a books file is about 58 KB, so about 64 MB a year, plus the manifest run log (about 11 KB per run today,
    rewritten each run). A run log trim, or a weekly `books` pack, becomes worth doing after a year or so.
  - A weekly cadence would also satisfy funding. If three runs a day is more than wanted, `50 7 * * *` (one book at the
    08:00 print) is the minimum that still builds a cost series.
- **Not decided here:** whether the series is worth the attention. `web_carry_new.md` gives C1 a P(real) of 0.20 and the
  cost of the recorder is one cron line; a pre-registered use of the series (what counts as a sufficient cost sample)
  would need a lane and a PREREG, which this task did not create.

## 5. Corrections for `web_carry_new.md` (not edited)

- C1 "returns only the last 100 prints" and the "cheapest no-regret action" (weekly snapshot): wrong, see §1.2 and §4.
- C1 and C3 "33 days" windows were the default page, not the available history. A 12 to 26-month sample exists for 10 crypto
  contracts and a 6-month sample for the seven TradFi contracts, so the fading-premium reading in C3 can be re-looked at
  with 5 more months of data. That re-look is a lane, not part of this task.
- C1 fees: add the Robinhood Europe route (2 bp + 0/2 bp).
- The "launched 2026" statement: general launch yes, first funding prints 2024-09-27.

## 6. Addendum, 2026-12-06 (after the formula page stayed walled): what a cross-section of live prints says

- **The specification is still unread.** A headless browser got HTTP 403 on
  `bitstamp.net/derivatives/perpetual-futures/trading-information/`, as scripts did. I did not try to defeat the wall.
  Searches for the formula return other venues' pages. Robinhood's glossary says only "funding payments occur every 8
  hours". The formula, any interest term and any clamp remain **unverified**.
- **One cross-section, all 24 perps, 2026-12-06 (a Sunday), same minute:** instantaneous premium
  (mark - index) / index against the current `funding_rate` print. Stored at `/tmp/bs_cross.json` (not a repo file).
  - **No +0.01% floor is visible in the crypto contracts.** A floor with a 0.05% clamp would print about +0.0001 for any
    premium between -0.0004 and +0.0006. Crypto prints instead track a damped premium: LIT premium -0.00088 / print
    -0.00044, NEAR -0.00066 / -0.00055, ADA -0.00053 / -0.00036, SUI -0.00070 / -0.00023, DOGE -0.00014 / -0.00019.
    Print over premium runs 0.02 to 1.3 with no stable ratio, which is what an average over the 8-hour window would
    give against an instantaneous premium.
  - **Small premiums print as exactly 0 or near it** (BTC -0.00017, LINK -0.00004 print 0; SOL -0.00031 prints
    -0.000006), consistent with a dead band of a few tenths of a basis point on the averaged premium. Not pinned.
  - **HYPE is the one contradiction:** premium -0.00080, print +0.000508 (opposite sign). The window average may differ
    from the instant, or the rule differs. Unexplained.
  - **The seven TradFi contracts print exactly 0 today, and the markets are closed on a Sunday.** The Robinhood FAQ says
    funding is skipped when the underlying is closed. So the "87-90% zero share" the earlier sections quote for WTI and
    the other TradFi contracts is mostly closed-market zeros, not a design property. R549 and R550 use only the 13
    crypto coins, which trade 24/7, and their zero share (35%) is not a closure artifact.
- **Reading:** consistent with no interest floor on the crypto contracts, inferred from behaviour, not from a rule.
  It still supports treating the R549/R550 gap as a floor-versus-no-floor contrast, which R533 showed cannot be told
  apart from venue identity. The prediction that would separate them is the forward gap during a period when
  Hyperliquid's premium is far from its floor.
