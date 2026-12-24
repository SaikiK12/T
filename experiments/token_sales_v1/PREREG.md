# R588 `token_sales_v1`: a place in a public token sale, with the right to be paid back after the opening (FLOOR) or without it (PLAIN)

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-24, before any price, gain or sign was looked at on these lists; before the freeze a critic found nine faults, repaired here (missing winners counted as refunds in the money word, prices cut 16 months after an opening, one schedule misread, the right to a refund assumed), and a second program written from sections 3 and 4 alone gives the same gain on 400 made-up sales out of 400; 74 planted faults out of 74 are seen by the tests.
Code `scripts/run_token_sales.py`, tests `tests/test_token_sales.py`, terms `experiments/token_sales_v1/terms.csv`. Method M616, register row SALE1. The owner's subject: price gaps, here one whose other side cannot fall (rulebook line 12d, L147).

## 0. What is already known
- **In the lab: nothing on the mechanism.** `scripts/seen_rounds.py --pages` (2026-12-24, all branches): refundable, CoinTerminal, Seedify, token sale, launchpad, underpricing, winner's curse, IPO: no page on a token sale; `announce_v1` and Kiro's launchpool pages are about coins already quoted.
- **In the field.** Kevin Rock 1986: an issue is sold cheap because informed buyers take the good ones, so what a small buyer gets is the return weighted by the share received, Σ aᵢrᵢ ÷ Σ aᵢ, and aᵢ is small when rᵢ is large. Mario Levis 1990 (United Kingdom) and Matti Keloharju 1993 (80 Finnish issues) measured it (summaries only, not read in full). Hugo Benedetti and Leonard Kostovetsky 2021, Paul Momtaz: token sales of 2017-2018 (register row).
- **Seen before this page, so not blind:** AlphaMind Research, [The Refund Gap Report 2026](https://alphamind.co/assets/refund-gap-report-2026.pdf) (an interested party): 21 sales, for 16 of them the lowest price inside the refund window against the sale price: 11 under it (−1 to −83%), 5 at or over it (+1, +61, +100, +148, +281%). From memory, not looked up: several large open sales of 2025 opened far over their price (Plasma, Falcon Finance, Solayer). Published averages: first day of 2025 sales 0.96 of the price; 41 sales about −46% on 2026-03-31.

## 1. Question, mechanism, worth
- **Question.** Does the right to be paid back make a place in every such sale worth more than cash? And for a person who has cash and none of a platform's own token: on CoinTerminal, the one launchpad of the five that asks for none, and in the open sales without that right?
- **The mechanism, from its records.** [CoinTerminal's questions page](https://www.cointerminal.com/frequently-asked-questions) (read 2026-12-24): "Once a startup's Token Generation Event (TGE) takes place, users will have 24 hours to claim their tokens. If tokens are not claimed within this window, an automatic refund is triggered"; "There are 0 token staking requirements. Only winners pay, and they pay only a 25% fee on their won tokens"; "starting from October 2024, most upcoming projects… will support refunds": most, not all, and no list says which, so **the right is assumed for every sale of the five** and the same sales without it are told beside. [ChainGPT Pad](https://docs.chaingpt.org/our-ecosystem/chaingpt-pad/flexible-refund-policy): "Once claimed, refunds are voided", even for a first part; a buyer without tier pays 3% when claiming. Seedify, BSC Station and Red Kite refund by default (the report's table).
  France is not among the closed countries of either list ([CoinTerminal's terms, 5.2](https://www.cointerminal.com/terms-of-service), [ChainGPT Pad](https://docs.chaingpt.org/our-ecosystem/chaingpt-pad/public-sale-subscription)). CoinTerminal is run from Saint Vincent, without a European licence that I found.
- **Who pays:** the project. Its money waits in a contract until the buyers have seen the first price; founders told the report that 60 to 95% of it goes back. **Why it can last:** one place a person, small sums, an identity check: a fund cannot scale it.
- **The payoff.** One euro gives max(1, k·(u·p₀ + Σ wⱼ·pⱼ)): u is the part free at the opening, p₀ its price over the sale price, wⱼ and pⱼ the later parts, k what the platform's cut and the sale leave. Claiming voids the refund, so the option is worth something when u is large or p₀ far over 1. **With u = 20% and k = 0.73, the free part alone pays the stake only when p₀ is over 6.9.**
- **What can kill it:** small u; the later parts melt; the places are drawn by lot and the good sales are the crowded ones; no more sales; refunds not honoured.
- **Supply, counted before the freeze** (Chain Broker's calendar): 17, 13, 9, 8, 8 and 1 sales a quarter on CoinTerminal from the end of 2024 to the start of 2026. The calendar is no longer kept after January 2026; [ICO Drops' list](https://icodrops.com/category/ended-ico/) shows none on CoinTerminal from March to December 2026, and open sales on Sonar, Legion, Kraken and MetaDAO, two or three a month.
- **Why this now:**

| Work | P | € a year if true (assumed) | hours | P × € ÷ hours |
|---|---|---|---|---|
| **This read** | 0.12 | 300 to 2,000 | 3 | 12 to 80 |
| Brazil's receipts, who closes the gap | 0.10 | 50 to 200 | 6, data slow | 1 to 3 |
| TWIN7, a holding company against what it owns | 0.10 | 60 | 8 | 1 |

## 2. Data
- **Terms:** [Chain Broker](https://chainbroker.io)'s public pages (its robots file and terms allow reading), one page a project: price of the public round, date of the sale by launchpad, how the public round is freed, contract. Only the terms were kept by the program, nothing on what the token did. Open sales: the same, completed by hand from 88 rows collected by two readers, then 66 by a third, told to write no trading result. Three contracts and four listing dates were added from the creation date of the token's first pool (DexScreener).
- **Lists:** FLOOR, the 106 projects sold on the five launchpads that refund by default, 2024-10-01 to 2026-01-31 (56 on CoinTerminal). PLAIN, 62 open sales without a refund after the opening and without a token to stake: CoinList, Sonar, Buidlpad, MetaDAO, Legion, Kraken Launch, Kaito's launchpad, Republic, Coinbase, Jupiter, and the auctions of Zama and CAP.
  31 others were met and left out for want of a price, a date or a schedule (ten of Legion's, eight of Kaito's, five of CoinList's, four of MetaDAO's, four others); nine small MetaDAO sales, five of Legion's and CoinList's without a token found, the exchanges' own launchpads and the sites of Pump.fun and World Liberty were not looked for.
- **Prices:** DefiLlama's public host by contract (or by CoinGecko name with the same letters, first price after the sale), by the hour for ten days, by the day after; nothing after 2026-09-30. Private copy in the ignored folder `data/token_sales/`.
- **What the price means, checked without a level:** against Gate's and KuCoin's hourly candles, 34 PLAIN tokens: middle ratio 1.0005, first and last tenths 0.998 and 1.004, first price one hour after the exchange's first hour (middle), four at the ninth tenth. Only 4 FLOOR tokens could be compared (1.004); for 44 contracts of both lists the first price comes 3.6 hours after the oldest pool still listed (middle).

## 3. The rule in full
Columns of `terms.csv`: part, platform, slug, ticker, sale_end, price, schedule, key, listed, asked, raised, source. A history is a list of (time, price) in time order. Where these words and the code differ, the code holds. A month is 30.4375 days, a day 86,400 seconds.
1. **Schedule.** `schedule` gives u and the later parts (months after the opening, share). "100% unlocked" or "100% tge": u = 1. "X% tge": u = X. Then: "C months cliff" moves everything after it by C months; "N months vesting" (daily, linear or monthly), "rest in N months" or "Y% in N months": N equal parts at months C+1 to C+N; "Y% monthly" (with or without "vesting"): equal parts at months C+1, C+2…, as many as (1 − u) ÷ Y rounded; "N months vesting starting TGE" with no X: N equal parts, the first at the opening; a cliff alone, or "after N months (or years)": one part then. No X: u = 0.
2. **Opening** t0 = time of the first price. **Decision:** the last price at or before t0 + 12 hours (FLOOR) or t0 + 4 hours (PLAIN); p = that price ÷ `price`.
3. **No usable opening** when: no history, or no price in the two days before the decision; or t0 is more than 3 days after `listed`; or, for a FLOOR sale without `listed`, more than 60 days after `sale_end`; or t0 is more than 15 days before `sale_end`; or p is over 50 or under 1/50. The **month** of a sale is that of t0, or of `sale_end` without a usable opening.
4. **Later parts.** Part j, due at t0 + its months: pⱼ = last price at or before that time, not older than 7 days, ÷ `price`; no such price: 0. Due after 2026-09-30 23:59:00 UTC: the last price before that moment, under the same seven days.
5. **k** = 0.97, times 0.75 on CoinTerminal. **Claim fee** 0.03 on ChainGPT Pad, 0 elsewhere.
6. **δ, what later parts keep,** learnt on the other half (months before 2025-04 for those after, and the reverse): over the FLOOR sales of that half with k·p ≥ 1, Σ wⱼ·pⱼ ÷ Σ wⱼ·p (sums over all sales and parts).
7. **FLOOR, gain of one euro above cash.** Days locked L = (decision − `sale_end`) in days, not under 0, plus 1. If k·p·(u + δ(1 − u)) − fee ≥ 1, claim: **the choice uses only p, u and δ**; k·(u·p + Σ wⱼ·pⱼ) − fee − 1 − 0.005 − 0.000121·L. If not, refund: −0.005 − 0.000121·L. No usable opening: refund with L = 60.
8. **PLAIN, gain of one euro above cash:** k·(u·p + Σ wⱼ·pⱼ) − 1 − 0.005 − 0.000121·L, L without the added day. No usable opening: left out, and counted.

## 4. The numbers and the words
Error of a mean: sales opened in the same month are one piece: root of (Σ over the G months of (sum of the gaps to the mean)² × G ÷ (G − 1)) ÷ number of sales; t = mean ÷ error.
- **Mechanism** (106 FLOOR sales): PAYS when the mean is 2 errors or more over 0; NO when the mean plus 2 errors is under 1%; else UNDECIDED.
- **Money** (CoinTerminal, the N sales from 2025-04), euros a year above cash with a full place of 500 € in each. **It is a ceiling: places are drawn by lot and the odds are not published.** Two figures, because only 10 of the 26 have a usable opening:
  low = 500 · N · (mean of all, the unopened ones as refunds) ÷ 548 days (2025-04-01 to 2026-09-30 23:59) × 365.25; high = 500 · N · (mean of the opened ones) ÷ 306 days (2025-04-01 to 2026-01-31, the end of the list) × 365.25; each with the error of its mean. CEILING BELOW when high plus 2 errors is under 50 €; CEILING ABOVE when low is 50 € or more and 2 errors or more over 0; else UNDECIDED. Only the first one decides anything.
- **Plain** (PLAIN sales with an opening): PAYS at t ≥ 2, LOSES at t ≤ −2, else UNDECIDED.
- Told beside, without a word: each half; the sales with an opening alone; the mean without the best and the three best; claimed only when the free part alone pays (δ = 0, which nobody had to learn); the opened sales without the right to a refund; PLAIN by year, by the euro really received (Σ aᵢXᵢ ÷ Σ aᵢ, aᵢ = raised ÷ asked, where known) and by the euro asked; PLAIN if the unopened sales lost everything. Gains by sale in `results/sales.csv`, no price.

## 5. Costs
3% on each sale of tokens (thin markets); 0.5% of the stake for the network (2.50 € on 500 €); cash forgone 1.21 bp a day. Not charged: the token to stake on the four other launchpads, taxes, and the risk that a platform keeps the money.

## 6. Counts and power (before the freeze: `results/count.txt`, `results/power.txt`)
68 of the 106 FLOOR sales have a usable opening (12 start late, 26 have no price); 63 fall before 2025-04 and 43 after. CoinTerminal from 2025-04: 26 sales, 10 with a usable opening. PLAIN: 53 of 62. Free at the opening: middle 30% (FLOOR), 100% (PLAIN).

| Made-up market (400 each, `power` command, the code of the decision, the real list) | mean gain | mechanism PAYS / NO | money BELOW / ABOVE |
|---|---|---|---|
| cold: opening at 0.6 of the price, spread 0.5, −30% a month after | +0.3% | 0 / 40% | 80 / 0% |
| flat: 0.8, 0.7, −25% | +6.7% | 33 / 1% | 33 / 1% |
| mixed: 1.0, 0.8, −25% | +16.0% | 75 / 0% | 13 / 4% |
| warm: 1.2, 0.9, −20% | +32.1% | 91 / 0% | 5 / 10% |
| hot: 1.6, 0.9, −15% | +57.6% | 98 / 0% | 1 / 21% |

**Blind zones.** The money read can close, hardly open (one time in five at best). A few large gains make the mean: its error is too small when none of them is in the sample, and BELOW is then said wrongly (13% of the time in the mixed market). A winner missing from the price host counts as a refund in the mechanism. δ is one number a half, learnt on prices a buyer of that day had not all seen; the line with δ = 0 owes nothing to it.

## 7. Pre-mortem, then the forecast
It failed because: (1) the later parts melted, δ is near 0.1, and only sales free at once count; (2) CoinTerminal's 25% cut eats what was left; (3) one or two sales carry the mean; (4) the first months were the last weeks of a boom; (5) PLAIN: the gains sit in sales where a buyer got 3 to 15% of what they asked; (6) half of the small tokens have no history anywhere, and nobody can say what they did.
Reasons 1 to 3 and 6 are likely. Forecast after them: mechanism PAYS 0.30; money CEILING BELOW 0.40, ABOVE 0.03; PLAIN PAYS 0.45 (memory of 2025, see 0), LOSES 0.05.

## 8. What each answer leads to
- **Mechanism PAYS:** a watch rule, no stake now: there is no supply. The day a launchpad without staking holds three refundable sales in a quarter, a paper lane with the odds of each draw written down.
- **Money CEILING BELOW:** CoinTerminal is closed for this capital, whatever the odds.
- **PLAIN PAYS:** the number that counts is the one by the euro asked; if it is over cash without its largest sale, a paper lane on the next Kraken, Legion and Sonar sales open to France.
- **Anything else:** the row closes with its measured numbers, and the next anchored gap is taken.
