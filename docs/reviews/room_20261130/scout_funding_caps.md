# Scout: funding caps, clamps, intervals and premium construction across venues

Date: 2026-11-30. Scout role: candidate questions only. No test, no size, no money decision in this file.

## 0. What the lab already knows (checked, not repeated)

- `docs/reviews/mechanism_map.md`, row "Funding formula": floor venues (Binance, Gate, KuCoin, Hyperliquid, Aster)
  share the 0.01%/8h interest term with a ±0.05% clamp; floorless venues differ. The row has no cap or interval entry.
- `docs/reviews/approach_20261124.md` section 4 table, row "Funding formula: interest term, clamp, dead zone, interval,
  cap": status "proven in sample; forward running". The cap and interval parts are not mapped.
- `registry/methods.csv:318` (M282, web-deep 2026-11-03): OKX steps 8-4-2-1 h on cap prints; KuCoin moves to 1 h on a
  cap print; Gate returns 1 h markets to 4 h after 16 settlements; automatic switches carry no notice. This already
  covers most of the interval-switch question. This scout adds primary quotes and a held-data count.
- `registry/rounds.csv:160` (R354): Binance formula rebuilt at T-1h, clamp ±0.05%. Used for a settlement-hop test.
  knows interval labels matter.
- `registry/rounds.csv:298` (R518, running): HIP-3 deployers set different per-asset funding multipliers, interest and
  clamp for the same ticker across dexes. This is the closest existing cap-disagreement test.
  rule, not a funding cap.
- Gap: no row or round asks whether a cap that binds on one venue but not another forces a payer.

## 1. Primary-source table
Legend: Q = quote from a fetched primary page (fetched 2026-11-30). S = search snippet only, not verified on the page.
NF = not found on a fetched primary page. NF* = page could not be fetched (HTTP error), so the cell is unknown.

| Venue | Cap / clamp rule | Interval and when it changes | Premium construction | Source |
|---|---|---|---|---|
| Binance (USDT-M) | Q: "clamp (interest rate - Premium Index (P), 0.05%, -0.05%)". Q: "Binance reserves the right to update the funding rate floor and cap". Cap value per contract: NF | Q: "fixed at 0.03% daily by default", i.e. 0.01% per 8h. Q: "divided by (8 / N)". Q: "will adjust the settlement frequency from every eight hours or every four hours to every one hour". Revert: Q "less than or equal to the absolute value of 0.025% for 16 consecutive cycles" | Q: "Impact Margin Notional (IMN) = 200 USDT / Initial margin rate at the maximum leverage level". Sampled "every 5 seconds"; 5,760 points per 8h, time-weighted | https://www.binance.com/en/support/faq/introduction-to-binance-futures-funding-rates-360033525031 |
| Bybit | S: upper/lower limit = (IMR - MMR) x 0.75 capped at MMR, by lowest risk tier. S: "switches to hourly settlement" when a limit is hit. Current per-pair value: NF* | S: 8h default (00:00, 08:00, 16:00 UTC). Dynamic change "without separate announcements" | NF* | Page returned HTTP 503. Snippets only: https://www.bybit.com/en/help-center/article/What-is-Funding-Rate-and-Predicted-Rate |
| OKX | Q: "clamp ... 0.05%". Cap: Q "Premium index = [Max (0, Impact bid price - Index price) - Max (0, Index price - Impact ask price)] / Index price". | Q: "Supported values are N in {1, 2, 4, 8}". Q: "escalated by one level at a time" when the rate reaches cap or floor. Revert: Q "within +/-0.20% (20 bps)" at every settlement over the preceding 12 hours, checked at default-schedule times | Q: "Impact value = 200 x Max leverage allowed for this perpetual". Average is "a weighted moving average of the premium index over the last settlement interval" | https://www.okx.com/help/perps-funding-fee-mechanism (fetched; the cap level per contract is not on this page) |
| Gate | Q: "Clamp(8-Hour Interest Rate - Average Premium Index, -0.05%, 0.05%)", then "-fmax, fmax". fmax per contract; S: BTCUSDT example ±0.3%. Q: "Traditional finance products have lower funding rate limits". | Q: default 8 h. Q: switch to 1 h "when the funding rate hits its upper or lower limit at settlement ... without advance notice". Q: revert to 4 h when "absolute value ... is below 0.025% for 16 consecutive settlements" | NF (not on fetched page) | https://www.gate.com/help/futures/futures-logic/27569/funding-rate-and-funding (fetched) |
| KuCoin | Q (announcement 2026-07-24): "clamp ( Interest rate - Average premium index, 0.05%, -0.05% )", then cap and floor applied after "/ ( 8 / N )". Per-contract caps S: SAMSUNG/HYUNDAI moved ±2% to ±0.5% (July 2026) | Q: "N represents the funding settlement interval (in hours)"; effective 08:00 UTC 2026-07-24. S: from 2026-08-17 USDT/USDC contracts switch to hourly once cap or floor is hit. Revert rule: S "16 hourly settlements within 0.025%" (M282 notes this) | NF on announcement; interest value NF | https://www.kucoin.com/announcement/en-revision-of-the-funding-rate-formula-for-kucoin-perpetual-futures-2026-07-24 (fetched) |
| Hyperliquid | Q: "clamp (interest rate - Premium Index (P), -0.0005, 0.0005)". Q: "Funding on Hyperliquid is capped at 0.5%/hour." (S search claimed 4%/h; not confirmed, and the fetched page says 0.5%) | Q: 8h basis, "funding is paid every hour at one eighth of the computed rate". Interest 0.01% per 8h | Q: "The premium is sampled every 5 seconds and averaged over the hour." HIP-3 dexes: impact-based premium, per-asset multipliers (R518) | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding (fetched) |
| Deribit | S: dead zone "+/-0.025%" or "+/-0.05%" (sources conflict). S: cap ±0.5% per 8h (BTC), ±1% (ETH). Primary: NF* | S: premium is "mark price minus the Deribit index". S: funding accrues continuously (CFTC description). Primary: NF* | Settlement window: 30-min TWAP 07:30-08:00 UTC (lab M303) | Page returned HTTP 403. https://support.deribit.com/hc/en-us/articles/31424939178397-Funding-Specifications |
| Kraken Futures | Premium cap 1% (S, from a Kraken MTF/Pro page, not the Futures spec). Hourly rate range [-0.25%, +0.25%] per hour (S, Inverse Coin-M spec) | S: hourly settlement on Inverse Coin-M / MTF; Kraken Pro page: hourly for UK/EU/global, 8h for US. Held data: 209 contracts with funding_ms = 3600000 (data/kraken_hist/contracts.csv) | S: mark = index + EMA30s(impact mid - index) | Futures spec page fetched: NF on all funding items. Snippets: https://support.kraken.com/hc/en-us/articles/360022835911-Perpetual-Futures-Contract-Specifications and https://support.mtf.kraken.com/hc/en-us/articles/360008643453 |
| Bitget | NF* (not fetched in this pass) | NF* | NF* | Not searched. |
| dYdX | NF* (not fetched in this pass; the lab's mechanism map has cross 0 and isolated 0.125 bp/h from the indexer) | NF* | NF* | Not searched; lab source `research/intake/library_20261119/deriv.md` |
| Lighter, Aster, Bitfinex | NF* (not fetched in this pass) | NF* | NF* | Not searched. Lab notes: Aster floor venue (mechanism_map.md) |

Revert rules converge. Binance, Gate and KuCoin all use "16 consecutive settlements within 0.025%". OKX uses 12 hours
within ±0.20%. The cap levels and whether the cap is applied after 8/N scaling are where the venues differ.

Weakest links: Bybit, Deribit, Bitget, dYdX, Lighter, Aster and Bitfinex are not verified on a primary page. Hyperliquid's
cap has a conflicting number (0.5%/h fetched, 4%/h in a snippet). Per-contract cap tables are not on any fetched page.

## 2. Held data (counts only, no sizing)

- `data/fundingRate/*.parquet` (900 coin files, columns t, interval_h, rate; read with `/home/user/T/.venv/bin/python -I`):
  - 318 of 900 coin files show more than one interval_h value (for example 0GUSDT: 4 h on 1821 rows, 1 h on 1801;
    1000XECUSDT: 8 h 5281, 4 h 420, 1 h 229).
  - 585 coins have a max |rate| of at least 0.5%. Several repeat an identical print many times, which is the shape a
    cap leaves: MYXUSDT 0.02 on 36 of 4283 rows; COAIUSDT 0.02 on 27 of 3013; FUNUSDT 0.02 on 16 of 2823; FILUSDT 0.0075
    on 35 of 6527.
- `data/kucoin_hist/contracts.csv`: funding_ms 14400000 (4 h) for 431 rows, 28800000 (8 h) for 282, 3600000 (1 h) for 4.
  This is a single snapshot, so it does not show switches.
- `data/kraken_hist/contracts.csv`: funding_ms 3600000 for all 209 rows (hourly).

## 3. Candidate questions

### Q1. Does the interval switch on a cap print change what is paid, or only when?

- **Hypothesis:** The switch to hourly settlement is a payment-timing change, not a level change. Under the 8/N rule
  (KuCoin 2026-07-24; Binance "divided by (8 / N)"), a rate pinned at the cap pays the same per-8h total whether it
  settles 1 or 8 times a period.
- **Opposite:** The switch changes the integrated payment. Causes: the cap is applied after scaling (KuCoin), the
  premium averages over a shorter window, or the revert rule (16 settlements inside 0.025%) keeps the venue on hourly
  settlement for a long tail.
- **Payer and why:** If the opposite holds, the payer is the side that holds the position through the switch and the
  revert tail. It is forced because the switch happens without notice (Binance, Gate, KuCoin), so a hedger cannot
  re-time its position.
- **Data:** `data/fundingRate/*.parquet` (interval_h, rate). Its 318 coins with switches are the sample. Check with the
  rate times 8/interval_h against the 8h lump on the same coin.
- **Cheapest observation:** For each switch event in the held Binance data, sum the hourly prints over the 8h window
  and compare with the 8h lump under the same formula. Zero difference means the switch carries no transfer.
- **Kill:** The sums match within rounding across all switch events.
- **Value if true:** An interval switch would be a known transfer date, and the timing could be priced.
- **Size:** not sized.

### Q2. A cap that binds on a lower-cap venue while a wider-cap venue prints the full premium

- **Hypothesis:** When the premium exceeds venue A's cap but not venue B's, the longs on B (the uncapped venue) pay the
  full premium and the longs on A pay only A's cap. A hedge long A / short B collects the gap.
- **Opposite:** Caps move together, or both venues cap the same coin on the same hour, so the gap is zero.
- **Payer and why:** Longs on the uncapped venue, who chose the leverage. Their demand pushed the premium above A's cap.
  The barrier is capital and cross-venue margin, and the venues can change caps without notice (Binance and Gate both
  reserve that right).
- **Data:** Hyperliquid funding (`data/hyperliquid/funding`, 0.5%/h cap, fetched) and Kraken funding (`data/kraken_hist/raw`,
  hourly, with its cap quoted only in a snippet). Verify the Kraken cap on its primary page before any use.
- **Cheapest observation:** Count hours where the same coin's rate is at A's cap while B's is below it, over the
  common listed coins, and the run lengths.
- **Kill:** Pinned hours on A are almost always pinned on B too, or the gap closes within one settlement.
- **Value if true:** A capped-leg gap of a known width, with a named payer.
- **Size:** not sized. No gap has been measured and the Kraken cap is unverified.

### Q3. Long runs at a per-contract cap on a single venue (the pinned episode)

- **Hypothesis:** A coin pinned at its cap for many consecutive settlements is a stable one-sided payment. Longs pay the
  cap while the premium stays above it, and the spot-perp gap does not close quickly because the cap caps the
  arbitrage's payoff too.
- **Opposite:** Pinned episodes are short (one or two settlements), so the cap only clips the peaks and the transfer is
  small.
- **Payer and why:** Longs in the pinned coin. Their demand sets the premium. The barrier is that the cap limits the
  short's income, so the spot hedge is worth less than the carry.
- **Data:** `data/fundingRate/*.parquet`. The repeated-cap counts in section 2 are the starting list. Run lengths were
  not computed.
- **Cheapest observation:** For each coin, the run-length distribution of consecutive prints at the modal |rate| (exact
  equality). Also check whether a cap-print run precedes a switch to hourly settlement.
- **Kill:** Median run length is one settlement.
- **Value if true:** A carry with a visible ceiling, measured by episode, not by a formula.
- **Size:** not sized. The per-coin cap values are not confirmed on a primary page.

### Q4. Impact notional sets how thin a book can be moved in the premium sample

- **Hypothesis:** A premium computed from a fixed impact notional (Binance: 200 USDT / initial margin at max leverage;
  OKX: 200 x max leverage, in value terms) is cheaper to move on thin coins where the notional is a larger share of
  depth. The venue with the smaller notional prints spikes on the thinnest coins.
- **Opposite:** The impact notional is large enough that the premium is set by the book's depth, not by a few orders.
- **Payer and why:** The side that receives the spike: the holder of the position whose settlement uses the spiked
  average. The barrier is the cost of moving the book in the sample window (every 5 seconds for Binance, Hyperliquid
  averages hourly).
- **Data:** `data/premiumIndexKlines_1h` (Binance premium index, hourly) and `data/okx_xperp/mark_1d.parquet` (daily
  mark). Neither gives OKX's impact premium at the sample frequency, so this needs a new pull.
- **Cheapest observation:** Compare Binance's hourly premium index against the hourly mid-to-index gap from klines on
  the 20 thinnest coins, and see whether the gap exceeds the premium on many hours.
- **Kill:** The premium index tracks the mid-to-index gap closely on thin coins.
- **Value if true:** A manipulation-cost rule, usable as a filter on pinned coins (Q3).
- **Size:** not sized.

Checks not done: no edit outside this file; no commit; no experiments/*/journal/ read; no accounts, orders or
credentials; no login or bot-check bypass. Parquet read with the lab's venv pyarrow, with `-I`.
