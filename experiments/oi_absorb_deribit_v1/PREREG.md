# PREREG: oi_absorb_deribit_v1 (R1456). Reel 36 on Deribit hourly OI, forward read after 12 Friday expiries

Never edited after the freeze. One look, from 2027-03-27. No chain hour of the forward window is opened before that look. The old recorder hours stay unread.

- **Registry id:** R1456. **Family:** micro. **Method:** M676 (parents M675, M306, M289; rounds R1455, R349, R292, R289, R296).
- **Written:** 2027-01-02 (UTC). **Trials:** 1.

## 0. What the lab already knows
- R292 dealer gamma from Deribit taker flow: NULL. Median hedge 0.13% of BTC perp ADV per 1% move.
- R289 Friday 07:30–08:00 UTC settlement: NULL. R296 dealer unwind: NULL (t −1.55 to +1.32).
- M175 max pain: QUEUED, untested. M289 / PIN1: pin to the most-loaded strike in the 48 h before Friday expiry, untested. **This page is neither.** It is an intraday long after sellers fail inside a big-OI strike zone, on any hour.
- R1455 froze the same four reel rules on Binance EOH 2023. No R1455 statistic was computed.

## 1. What exists (checked 2027-01-02, dates and sizes only)
- Local Deribit chain recorder: started 2026-10-21, stopped 2026-11-07, never on GitHub. Digests: **90 hours, 12 days, 2026-10-21 to 2026-11-06**, many hours missing (only 2026-10-29 has 24). Three parquet files sit on `origin/codex/quant-runtime-state` (2026-11-07 04, 05, 07). **This is not 2.5 months.** Power on 90 patchy hours is too low to read.
- Deribit public API: current chain only; `open_interest` is 8 hours late. `history.deribit.com` does not serve `get_book_summary_by_currency` (HTTP 400). Metrics CSV is the current chart, not a history.
- Tardis free `options_chain`: first day of each month without a key. HEAD 2026-11-01 = 11.3 GB, 2026-12-01 = 12.2 GB, 2027-01-01 = 8.7 GB; 2026-11-02 = 401. Three first-of-month days, each a large download, need the owner's yes. Not pulled.
- Laevitas historical OI by strike: API key required (GET 400); v2 returns 402 Payment Required.
- Sharpe.ai hourly OI by strike: API key required (401); history from 2026-11-17.
- XOOMAR free CSV: 36 hourly snapshots, 2026-12-31 23:00 to 2027-01-02 10:00 UTC. Too short. Paid plans add history.
- Binance EOHSummary ended 2023-10-23.

No free public source gives a continuous Deribit OI-by-strike history the lab can read today. The honest path is the restarted hourly recording.

## 2. Question
On BTC (ETH beside), after Deribit shows a strike with OI at least 20× each neighbour, does a long taken only when heavy selling inside that zone fails beat cash on 2,000 € at leverage 1?

## 3. Data
- OI: hourly files of `scripts/record_deribit_chain.py` under `data/recorders/deribit_chain/<day>/<HH>.parquet`, from the restarted recording. Sum call and put `oi` by strike. Snapshot known at `ts`.
- Tape: Binance USD-M aggTrades BTCUSDT and ETHUSDT, fetched only at the look.
- Cost: Binance regular taker 0.0500% a side. 2,000 €, leverage 1, EURUSD 1.08 assumed.
- Window: 2027-01-03 00:00 UTC through 2027-03-26 23:00 UTC. Friday expiries in that window: 8, 15, 22, 29 January; 5, 12, 19, 26 February; 5, 12, 19, 26 March = **12**. A Friday counts only if that UTC day has at least 20 hourly chain files. The old 90 hours are not in the window.

## Rule
Wall: OI ≥ 20× each neighbouring listed strike; zone = midpoint to each neighbour. 5-minute bars from trades. Long only if the bar opens above the zone, the low holds the zone, sell volume inside ≥ 2× buy volume, and the close is above the sell-volume node. Fill on the next trade. Stop 10 bp under the zone bottom. Target: buy-volume node of the prior 4 minutes, only if above entry. Time stop 30 minutes. One position a coin. Primary BTCUSDT.

## Word
One look from **2027-03-27**. Fewer than 10 counted Friday expiries: no word. **PAYS:** euro/day > 0, t at or above Student's one-sided 5% bar, net without the five best trades still > 0. **LOSES:** mean ≤ 0. Else **UNDECIDED**. Printed beside: 2×/3× costs, without five best days, ETH. No word leads to money.

## Power
Twelve weeks of hourly OI is enough to count Friday expiries, not enough to promise a tight t. The rule needs a wall, a hold, and a failed sell node, so trades will be sparse. Assumed 20–50 BTC trades. After 10 bp costs, a small edge stays UNDECIDED. P(PAYS) 0.07. P(LOSES) 0.50. Micro family pass share 9%.

## Stop
A null closes this translation only. M175 and M289 stay queued. Tardis first-of-month files stay unpulled unless the owner says yes to the download.
