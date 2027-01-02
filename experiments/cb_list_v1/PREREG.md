# PREREG: `cb_list_v1` (R1455). Fade a Coinbase spot listing on the Binance perp that already trades

- **Registry id:** R1455. **Family:** events. **Method:** M675 (parents M280, M190, M155; rounds R188, R189, R271).
- **Written:** 2027-01-02 (UTC). Never edited after the freeze. **Trials:** 1. One read.
- **Window:** notices from 2021-03-09 to 2026-09-29. Prices after 2026-09-30 stay closed.

**In plain words.** Coinbase opens a USD spot book for a coin that Binance already lists as a USDT perpetual. Retail buyers on Coinbase can arrive after that notice. The rule does not forecast the coin: it sells the Binance perp and buys bitcoin, one hour-bar after the notice, and undoes both 24 hours later.

## What the lab already knows
- Binance's own new-perp listings, held 14 days: NULL (R188, R189). The holdout of listing events is spent for **Binance perp listing dates**.
- Every Binance announcement type as one family: NULL (R271). Coinbase notices were not in that family.
- Other venues' listing notices (M280) and the listing-announcement ladder on MEXC (M190) stayed BLOCKED: no catalog was held.
- Unlock shorts, delisting notices, funding settlements, Deribit Friday windows, ETF fixing, and commodity rolls are other events, already read.

## Who pays
Buyers who treat a Coinbase opening as a reason to pay up on a coin that already trades elsewhere. The constraint is the notice clock: the status page names the pair when the book opens. The barrier is latency and the squeeze if the listing is the start of a larger bid.

## Data (names and clocks only before the freeze)
- Event list: `experiments/cb_list_v1/events.csv`, built from CryptoMarkets' yearly Coinbase listing pages (2021–2026), which date each line by the start of Coinbase Exchange's status-page notice. The archive says it is partial. First notice per coin only. Stables, PAXG, wrapped BTC and liquid-staking receipts left out.
- Prices, funding, trades: Binance USD-M public dumps (`data.binance.vision`), hourly klines, monthly funding, daily aggTrades. No 2020 row.
- Coinbase help page, read 2027-01-02: trading starts in transfer-only, auction, then limit-only or full trading; the status page or @CoinbaseSupport posts the change. [page](https://help.coinbase.com/en/coinbase/trading-and-funding/advanced-trade/new-asset-listings)
- Binance USD-M regular taker 0.0500% (fee page and FAQ 360033544231, read 2027-01-02).

No return, funding sum or trade of these events has been computed.

## Rule
1. Notice time `T` from the event list. Entry at the first Binance hourly open at least 5 minutes after `T`. Exit 24 hours later, same clock.
2. Short the coin's USDT perp, long BTCUSDT, 1,000 EUR each, 2,000 EUR account, leverage 1. One position per coin: the first notice.
3. The perp must already have an hourly open at or before `T`. Otherwise the event is skipped (Coinbase listed a coin Binance did not yet trade).
4. Fill for the decided word: hourly open. Printed beside: first aggTrade at or after the same timestamps.
5. Cost 1x: four taker sides × (5 bp fee + 1 bp half-spread, assumed) = 24 bp. Funding of both legs over (entry, exit]. 2x and 3x multiply the 24 bp only.
6. Skip a coin with no USD-M file in the entry and exit months.

## Word
Event-level mean of `net_1x`. **PAYS:** mean > 0, Student t ≥ 2, mean at 2x > 0, mean without the three best events > 0. **LOSES:** mean ≤ 0. Else **UNDECIDED**. No word leads to money.

Printed beside: 2x, 3x, by year, hit rate, trade-fill mean and t, euros a day on 2,000 EUR = sum of event nets × 1,000 / calendar days from 2021-01-01 to 2026-09-30, cash 0.24.

## Power and forecast
Events family pass share 7% (`scripts/base_rates.py`). Assumed: about 80 priced events, 24 h residual sd about 8%, so 80% power needs about 2.5% mean. Coinbase openings of already-listed coins are widely watched, so π = 0.10. Power 0.35. α = 0.05. **P(PAYS) = 0.10×0.35 + 0.90×0.05 = 0.08.**

If the seen mean were +1% an event and 15 events a year, that is 15 × 10 EUR / 365 ≈ 0.41 EUR a day, under the 1 EUR bar. The test is still worth its cost: a cheap null on a payer nobody here has read, and a mean of +2.5% would clear 1 EUR a day.

## It failed because (written before)
1. The bid is already in the Binance price before the status-page notice (roadmap, X). 2. 24 hours is long enough for a squeeze. 3. Many notices name coins with no Binance perp. 4. The catalog misses notices. 5. Costs of 24 bp eat a fade of a few tens of bp.

## Stop
One read. No new horizon, no long-the-listing variant, no change of hedge after the number is seen.
