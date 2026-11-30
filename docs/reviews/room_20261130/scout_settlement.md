# Scout: option and futures settlement rules across venues (2026-11-30)

Scout for the room. Not a decision. Every number is either quoted from a primary page or fetched from a public API today, and the source is named next to it.

## 1. What the lab already knows

- **R289, Deribit's Friday 07:30-08:00 UTC window: NULL.** `experiments/clockflow_v1/FINDINGS.md`, the SETTLE block. The best reality-check p is 0.87. The best variant (weekly k1 fade, h120) gives +0.65 bp a day at 1x in validation, and its break-even is about 10 bp per side. It fails the bar and trades about one Friday in three per coin.
- **R296, expiry dose on the same window: NULL.** `experiments/charm_expiry_v1/FINDINGS.md`. Five trials. The largest validation |t| is 1.55. The reversal does not scale with the expiring position (slope t within ±0.6). Mechanism is not established.
- **Registry rows, all on this family:**
  - `registry/methods.csv:275` M303 (Deribit 30-min TWAP, TESTED).
  - `:276` M304, ETF fixing hour on BRRNY 15:00-16:00 NY, **QUEUED**, not run. It is the only row here that names CME's fixing.
  - `:281` M309, charm into expiry (TESTED, R296).
  - `:289` M317, expiry-hedge unwind (TESTED, R296 C/B).
  - `:176` M175, max-pain / gamma at the Friday 08:00 expiry (recorder since 2026-10-21, not yet read).
  - `:261` M289, expiry pinning in the 48 h before expiry (recorder, not read).
  - `:264` M292, fee map (tier costs, useful for the sizing step below).
- **Grep for "settle", "expiry", "TWAP", "BRR" in `registry/methods.csv`:** no row names OKX, Bybit, Binance or CF's options index. No row compares two venues' delivery prices on the same date. So the cross-venue delivery comparison in section 4 has not been done in the lab.

## 2. Primary-source table (what I could read)

Legend: **[F]** fetched from the primary page today; **[S]** only a search-result snippet from the venue or a third party (the page itself returned 403, 503 or timeout); **nf** not found.

| Venue / product | Settlement time (UTC) | Averaging window and length | Snapshot | Index constituents | Source |
|---|---|---|---|---|---|
| **CF BTC Options Settlement Rate (BTCOPTRR)**, the CF benchmark | 08:00:00 | TWAP, 30 min, "7:30:01 a.m. to 8:00:00 a.m. UTC" [F] | "Every 200 milliseconds" [F] | "CME CF Constituent Exchanges" (named in §7; names not in extracted text) [F] | `docs.cfbenchmarks.com/CF%20Options%20Settlement%20Rates%20Methodology.pdf`, v1.5 Sept 2026, §7 table, p.11 |
| **OKX BTC options** (USD and coin margined) | "expiry time at 8:00 (UTC+0)" [F] | "Time-weighted average price of the index price during the last 30 minutes before expiration" [F] | "taken at 200ms interval" [F] | nf | `okx.com/en-us/help/i-okx-options-introduction` |
| **Deribit BTC options and futures** | 08:00 (daily and weekly expiries) [S] | 30-min TWAP of the index, "as measured between 07:30 and 08:00 UTC" (futures page) [S] | 4-second snapshots per Coinbase mirror [S] | "median price"; "major indices always have at least three sources" [S] | `support.deribit.com/hc/en-us/articles/25944739377309` (Index Prices), `…/29734325712413` (Settlement). Both 403 to my fetch. |
| Deribit `public/get_delivery_prices` (API) | per day | "delivery_price: The settlement price for the instrument. Only when state = closed" [F] | n/a | n/a | `docs.deribit.com/api-reference/market-data/public-get_delivery_prices` |
| **Binance BTC options** | 08:00 (weekly, monthly, quarterly; "expiries occur at 08:00 UTC") [S] | "arithmetic mean of the Spot Price Index during the 0.5 hour preceding the expiration" [S] | nf | "BTCUSDT Spot Index" as the reference [S] | `binance.com/en-ZA/support/faq/cdee5d43b70d4d2386980d41786a8533` (FAQ, snippet). Binance's exercise endpoint returned "restricted location" to this host; not bypassed. |
| **Bybit BTC options** | 08:00 (third-party reproduction of specs only) [S] | "average index price 30 minutes before expiry" (Bybit help snippet) [S] | nf | "BIT Index" (third-party) [S] | `bybit.com/en/help-center/article/Introduction-to-Bybit-Options` (snippet). Bybit's options-settlement help page returned 503. Bybit PerpOptions uses a different clock (20:00 or 21:00 UTC), not the same family. |
| **CME Bitcoin futures and options (CF BRR)** | 16:00 London (BRR), per CME's FAQ snippet; Friday futures settle to BRRNY 16:00 NY [S] | BRR: 60-min TWAP "3:00 to 4:00 p.m. London time" from a 2017 methodology guide (dated) [S]. BRRNY: "one hour, from 15.00 to 16.00 New York Time" [S] | nf | "constituent exchanges" (not named in snippets) [S] | CME CF pages returned 503 or timeout; methodology PDF timed out. `cmegroup.com/trading/files/bitcoin-reference-rate-methodology.pdf` (not read). |
| **Dated futures on Kraken** | nf | nf | nf | nf | Not searched in this session. |

Read the table with care:
- The OKX and CF rows are primary. Deribit, Binance and Bybit rely on snippets and mirrors, so their window and clock are good to mark "to verify."
- Four venues (Deribit, OKX, Binance, Bybit, and CF's options index) appear to share the same 08:00 UTC, 30-min mean structure. That makes the "same window" claim strong and the "different rules" claim weak.
- The real disagreement in this family is the CME clock (16:00 London or NY), not the 08:00 UTC venues.

## 3. What I measured today: Deribit delivery vs OKX delivery, same date

Method (fetched today, no CME data needed):
- Deribit `public/get_delivery_prices`, index btc_usd, the last 120 daily dates: `scratchpad/dp_btc120.json`.
- OKX `public/delivery-exercise-history`, instType OPTION, uly BTC-USD, three pages of 100 records (2026-08-30 to 2026-11-30): `scratchpad/okx_d1.json`, `okx_d2.json`, `okx_d3.json`.
- For each date I took the median of OKX's per-instrument `px` (all instruments on a date carry the same `px`; the 2026-11-30 check gives min = max over 110 records).
- Gap in bp = (OKX / Deribit − 1) × 10⁴.

| Set | n dates | Mean gap | SD | Max abs | Notes |
|---|---|---|---|---|---|
| All dates | 93 | +0.14 bp | 0.36 | 1.02 (2026-11-05) | mean abs 0.30 bp |
| Fridays only | 13 | +0.28 bp | 0.21 | 0.67 (2026-09-04) | 11 of 13 positive; 2026-11-06 at 0.00 |

Caveats:
- The gap is between two venues' indices, and I assumed both are 08:00 UTC TWAPs of their own indices. The OKX 30-min window is from the primary page; Deribit's is from a snippet.
- The sample is 3 months, not years. Pages were capped at 300 OKX records, so the Friday count is 13, not a long series.
- A 0.3 bp mean sits below every cost in the lab: manual web 3-9 bp per side, API 8.5 bp per side (`experiments/clockflow_v1/FINDINGS.md`, cost section). It is not a trade.
- The sign is consistent (Friday mean positive, 11 of 13) but too small to be a payer.

## 4. Candidate questions

Each candidate states the payer, why it must pay, the data, a size, the cheapest observation and what kills it.

### C1. CME 16:00 London (or NY) vs Deribit 08:00 UTC on the same last Friday
- **Question:** On the last Friday of a month or quarter, does the CME BRR (or BRRNY) differ from the Deribit delivery price for the same date by more than the price drift across those hours would explain?
- **Payer and reason:** Holders of CME options or futures who must hedge across the 08:00-16:00 UTC gap. They pay the drift, not a rule. A rule gap only exists if the BRR-minus-Deribit mean is non-zero on expiry days and zero on other days.
- **Data:** Lab has no BRR series. Deribit delivery prices are fetchable (done today). CF BRR daily history: not fetched (CF pages 503).
- **Size:** Not sized. Fermi reading: the 8-hour BTC return sd is about 1.4% (daily vol assumed 2.5%, not measured). That is roughly 1,000 times the 0.3 bp cross-venue gap. So any BRR-Deribit spread is dominated by drift, and the test needs a mean, not a level.
- **Cheapest observation:** Pull CF BRR daily fixings for the last 24 last-Fridays (if CF publishes them to the public), compare to Deribit's same-date delivery, and test the mean against 8-hour drift on non-expiry days (placebo, same clock).
- **Kill:** The mean difference on last Fridays is within the placebo's sampling error, or its sign flips between 2024 and 2026.
- **Status:** Not sized. Worth one data pull, not a lane.

### C2. OKX vs Deribit gap on Fridays (the +0.28 bp mean)
- **Question:** Is the OKX-minus-Deribit delivery gap a settlement-day effect (larger on Fridays and monthly/quarterly expiries) that persists beyond 3 months?
- **Payer:** Hard to name. A price-taker who settles on one venue's index and hedges on the other. The payer must be paying a fee that exceeds 0.3 bp to exploit it. That is not the case for any retail or lab account (fees in `registry/methods.csv:264`, M292).
- **Data:** Done for 93 days. Extend to 2024-2026 (OKX history is paged by `after`; Deribit by `offset`).
- **Size:** 0.3 bp (measured, section 3). Capacity: not sized (no order book on delivery prices).
- **Cheapest observation:** Full OKX and Deribit delivery series from 2024-01, Friday vs non-Friday, Newey-West t on the signed gap.
- **Kill:** Friday mean below 0.5 bp or t below 2 over 2024-2026; or the sign flips in 2025.
- **Value if true:** Almost none for money; useful for the lab's own index checks (is the cross-venue index basis stable enough to trust a loader?).

### C3. A shared 07:30-08:00 window across venues (multi-venue expiry flow)
- **Question:** Because OKX, CF and (per snippets) Deribit, Binance and Bybit all settle on a 30-min TWAP ending 08:00 UTC, do expiry-hedge flows concentrate in the window on all venues at once, so that R289's null is a single-venue null?
- **Payer:** Dealers who hedge expiring options across several venues and must close the hedge in the window. This is the same payer as M303 and R296 (dealers' delta unwinding).
- **Data:** Perp klines (held, `data/klines_1m` is not in the listing; hourly `data/klines_1h` is); Deribit trades (`data/deribit_trades/BTC`, provenance in `data/deribit_trades/provenance.json`, 2016-11 to 2026-09 per `methods.csv:175`); `data/option_expiry` (five dates, 2026-10-29 to 2026-11-06, option parquet, not read: pyarrow is not installed).
- **Size:** Not sized. R296 already measured the expiring delta's effect on the perp: no slope (t within ±0.6).
- **Cheapest observation:** Read the five `data/option_expiry` dates (install pyarrow is needed, a change outside the repo, so ask first or use a local reader) and check whether OKX's expiring open interest, not only Deribit's, carries any signal. This is one measurement, not a new lane.
- **Kill:** R296's slope is null on Deribit flow alone and OKX flow adds nothing in the five dates.
- **Status:** Low value. It extends a NULL, so it earns a look only as the cheapest follow-up of R296.

### C4. ETF fixing hour (BRRNY 15:00-16:00 NY) vs the 08:00 UTC expiry
- This is M304, already QUEUED (`registry/methods.csv:276`). I only point to it here because it is the one candidate where the rule disagreement is a real clock difference (15:00-16:00 NY, which is 20:00-21:00 UTC) with a known payer (ETF authorized participants who create and redeem at the fix). Not run here; the daily ETF flow tables are not held.

### C5. Kraken dated futures
- Not researched. Next step: fetch Kraken's contract specification and settlement-index page (primary), then decide if it adds a clock or a constituent difference. Do not size yet.

## 5. What I did not check (weakest links)

- Deribit's own rulebook page returned 403; its window is from a snippet.
- Binance's exercise endpoint returned "restricted location"; not bypassed (legal limit). Binance's window is from a snippet only.
- Bybit's options page returned 503; its window is from a snippet and a third-party mirror.
- CME's pages (FAQ, methodology PDF, product specs) returned 503 or timed out. The CME 16:00 London and BRRNY windows are from snippets, and the 60-min BRR window is from a 2017 guide.
- CF's constituent exchange names were not in the extracted PDF text.
- Kraken: not searched.
- The 93-day OKX-Deribit gap is short. Extend before any use.

## 6. Recommendation for the room

- Most valuable single next step: C1's data pull. It tests whether CME's last-Friday fix carries a payer that the 08:00 UTC venues do not. It needs CF BRR daily history from a legal public source. If CF does not publish it openly, the lab cannot test C1 and should say so.
- C2 is closed for money by its size (0.3 bp against 3-9 bp costs). Keep the 93-day series as a data check only.
- C3 is an extension of R289 and R296. Do not open a lane on it; at most read the five `data/option_expiry` dates once pyarrow is available.
- No orders, accounts or credentials were used. Public endpoints only (Deribit and OKX market data). Scratch files are in the session scratchpad, not in the repo.
