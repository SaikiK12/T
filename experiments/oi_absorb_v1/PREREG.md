# PREREG: oi_absorb_v1 (R1455). Buy after sellers fail inside an outsized option-OI strike zone

Never edited after the freeze. One read.

- **Registry id:** R1455. **Family:** micro. **Method:** M675 (parents M306, M289; rounds R349, R558, R559, R562).
- **Written:** 2027-01-02 (UTC). **Trials:** 1.
- **Owner:** reel of 2027-01-02, `https://www.instagram.com/reel/DhrCrkVpNHU/` (Reel 36).

## 0. What the lab already knows
- Absorption on the Nasdaq future: R558 WEAK on one week, **R559 NULL** (−0.69 bp a trade, 698 trades, nine unseen weeks). Round NQ levels: **R562 NULL**. Crypto absorption M306 / R349: **NULL**. Dealer gamma and signed option flow: seven tests, no pass (`docs/methods/gex.md`). PIN1 (bitcoin sticking to the crowded strike before Friday expiry) is still open and is a different rule.
- Reel 31 / SWEEP1 asked a swept wall on NQ and stayed blocked for book data. This page asks the reel's four rules on crypto, where option OI by strike and every perpetual trade are public.

## 1. The economic question
If a strike with far more option open interest than its neighbours holds as a floor, and a long is taken only after heavy selling inside that zone fails, does the trade beat cash after costs on 2,000 € at leverage 1?

Rule 24: if the reel's long (+62.5 NQ points, about 24 bp) were typical and costs 10 bp, one trade a day would be about 3 € a day. That size is assumed from one winning anecdote.

## 2. Mechanism (assumed until the read)
Who must trade: option holders and their hedgers clustered at a round strike, and impatient sellers hitting the perpetual. The reel's record is NDX 26,000 with 2,359 open contracts against about 9–10 on 25,990 and 26,010 (frames of Reel 36). The payer on BTC/ETH is the same shape only if Deribit or Binance open interest bunches the same way. Deribit's public API gives the current chain only, with open interest 8 hours late; Tardis first-of-month chain files are 1.9–12 GB a day and are not pulled. The free history the lab can read is Binance EOHSummary, hourly OI by strike, 2023-05-18 to 2023-10-23.

## 3. Barrier
None for a reader: the OI table and the tape are public. A copier pays the taker fee.

## 4. Size
Assumed: fewer than one signal a coin-day, tens of bp if real. Below 0.5% of capital a day unless the reel's hit rate survives costs.

## 5. What we see
Hourly OI by strike, and every perpetual trade with the taker side.

## 6. Data (named before the fetch)
- Binance option EOHSummary, BTCUSDT and ETHUSDT, `data.binance.vision`, 2023-05-18..2023-10-23. Snapshot known at hour end.
- Binance USD-M aggTrades, BTCUSDT and ETHUSDT, same days. `is_buyer_maker` true = taker sell.
- Trade venue for the euro line: Binance USD-M, regular taker 0.0500% a side ([fee page](https://www.binance.com/en/fee/futureFee), read 2027-01-02). Cash 2,000 €, leverage 1, EURUSD 1.08 assumed, notional 2,160 USD.
- Not used: NQ/NDX (no free OI history here), trade.xyz (owner 2027-01-01: no new lane that lives only on a young venue), Deribit Tardis day files (size).

GEX rounds already used this EOH window for gamma, not for this rule. Direction and gain of this rule on these days have not been computed.

## Rule (closed)
1. Each hour, sum call and put `openinterest_contracts` by strike. A strike is a wall when its OI is at least 20× each neighbouring listed strike. Zone: midpoint to each neighbour.
2. 5-minute bars from trades. Long only when the bar opens above the zone, the low stays inside the zone, sell volume inside the zone is at least twice buy volume, and the close is above the sell-volume node (price of maximum sell quantity).
3. Enter at the first trade at or after the bar close. Stop: 10 bp under the zone bottom. Target: the buy-volume node of the previous 4 minutes, only if it sits above the entry; otherwise no trade. Time stop: 30 minutes. First touch on the trade path wins. One position a coin.
4. Primary: BTCUSDT. ETHUSDT printed beside, not in the word.
5. Costs 1× / 2× / 3× of 5 bp a side. Fill on trades (L197).

## Word
One number a day: sum of net bp that day, 0 with no trade. **PAYS:** mean euro/day > 0, t ≥ 1.65 (one-sided 5% on ~159 days), and net without the five best trades still > 0. **LOSES:** mean ≤ 0. Else **UNDECIDED**. Printed beside: 2× and 3× costs, without the five best days, hit rate, ETH. No word leads to money.

## Forecast
Micro family pass share 9% of decided rounds (`scripts/base_rates.py --family micro --power 0.5`: P(pass) 0.15). Prior that this effect is real: 0.08, because R559 and R349 already closed nearby absorption rules and the reel is one selected winner plus an indicator sale. Power assumed 0.45. **P(PAYS) = 0.08×0.45 + 0.92×0.05 ≈ 0.08.** F1247 PAYS 0.08, F1248 LOSES 0.55.

## Stop
A null closes this translation only. Deribit OI on every day stays unopened. No new knob after the read.
