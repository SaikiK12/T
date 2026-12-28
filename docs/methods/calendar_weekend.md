# The return of a price when its outside reference comes back (dossier, opened 2026-12-25)

Cards B1 to B3. One idea: a contract trades while the market it copies is shut; nobody can hedge it, so orders push it away; when the outside price returns, part of the push is given back.

## 1. The rule of the venue, and who pays
- **trade.xyz:** from Friday 20:00 to Sunday 20:05 New York (20:00 before 13 August 2026) the reference price follows the contract's own book, by an average of 30 minutes (one hour from 21 November 2025 to 30 April 2026, eight hours before). "When external inputs resume, the oracle reverts to the externally derived price on the next tick" ([page](https://docs.trade.xyz/perpetuals/mechanics/oracle-price), [changes](https://docs.trade.xyz/perpetuals/changelog/oracle-time-constant-updates)).
- **Lighter:** the same idea; the outside price came back later before mid-2026 (Monday 04:00 to 06:00, R465).
- **Who pays:** those in a hurry on a day when the other side cannot hedge a single share. It is the price of immediacy of Grossman and Miller (1988) and of Nagel (2012), at a place where it is dear ([reflection of 24 November](../archive/reflection_20261124_closed.md)).
- **Formula.** With W the contract's move since Friday, M the median of all contracts and ρ the share given back, the gain before costs of a trade is ρ·|W − M|. Over the four hours after the return, ρ was 0.28 last winter and 0.23 from May to September 2026 (slope over all contracts, last trades). It pays when ρ·|W − M| is above the round trip, 7.85 bp, so above 28 to 34 bp of push; the push traded was 127 and 145 bp on average.

## 2. What the lab measured
| Round | What | Answer |
|---|---|---|
| R462 | 76 American shares on trade.xyz, May to November 2026, plain fade, exit Sunday 22:00 | +42.4 bp a trade before costs (t about 4); held to Monday 10:00, same mean and three times the noise |
| R464, R432 | the same on indices, metals, energy, currencies | nothing for the sum of fourteen contracts; **copper alone gave it back 16 times of 16** (seen on 25 December in R464's own file) |
| **R1417** | copper alone, 13 week-ends never read, January to April 2026 | **UNDECIDED:** +43 bp net a trade, error 47, 11 trades ([findings](../../experiments/copper_weekend_v1/FINDINGS.md)) |
| **R1418** | copper alone on the recorded books, from 13 November 2026 | frozen; looks at 12 and 24 trades ([page](../../experiments/copper_weekend_fwd/PREREG.md)) |
| **R1419** | ten share contracts R462's list left out, 21 week-ends May to October 2026, never read, each against the middle of the list | **THERE** before costs: +56 bp (t 2.71); +20 after costs, UNDECIDED; 90 % from the bought side; the last five week-ends −4 ([findings](../../experiments/late_hours_v1/FINDINGS.md)) |
| **R1420** | R1416's bet without the twelve contracts whose home market trades while it is held (Asia), or whose outside price comes back only on Monday 04:00 | frozen, read with R1416's last word; seen weeks: same gain, deviation 33 against 40 ([page](../../experiments/home_shut_fwd/PREREG.md)) |
| **R1421** | the same Sunday bet with less money on a contract that traded a lot that week-end | **NO HELP:** −0.4 bp a week-end on 26: the number of trades does not tell news from pushes ([findings](../../experiments/busy_weekend_v1/FINDINGS.md)) |
| **R1422** | orders left waiting 2% from the fair price from Saturday to Monday 00:00 UTC, trade.xyz, 26 week-ends the rule had not seen | **PAYS:** +169 bp of capital a week-end after costs (t 3.6); the Sunday bet on the same ones +28 ([findings](../../experiments/resting_weekend_v1/FINDINGS.md)) |
| **R1423** | the same on Lighter, the same week-ends | **PAYS:** +119 (t 2.3), 41% from one week-end ([findings](../../experiments/resting_lighter_v1/FINDINGS.md)) |
| **R1424** | the same on trade.xyz over seven long week-ends never read | **PAYS:** +98 bp a hedged fill (t 4.1), account +182 ([findings](../../experiments/resting_holiday_v1/FINDINGS.md)) |
| **R1425** | one waiting purchase and one waiting sale at a time, closures from 1 January 2027 | frozen; one look from 8 June 2027 ([page](../../experiments/resting_fwd/PREREG.md)) |
| **R1426** | the same waiting orders on eight Asian contracts, 41 weekday nights | **LOSES:** −6.5 bp a night, after +76.9 on the summer that chose it ([findings](../../experiments/resting_asia_v1/FINDINGS.md)) |
| non-stock week-end read | the same waiting orders on the 14 index, commodity and FX contracts, 24 week-ends R464 had opened | **UNDECIDED:** +12.5 bp a week-end (t 0.76); FX and the two indices never filled at 200 bp ([findings](../../experiments/resting_ns_v1/FINDINGS.md)). The page was frozen as R1426 before that id was taken by the Asian nights; the register keeps R1426 for Asia. |
| R465 | Lighter's contracts | +45.3 and +35.6 bp; February to April −1.3 at that hour, +47.7 against the median |
| R466 | gap between the two venues on Sunday | 7.6 bp: too small |
| R468 | Asian shares, night closures | +87.8 bp, then +9.5: not kept |
| **R1400** | the balanced form on last winter's week-ends | **HOLDS**: +51.0 bp after costs, t 4.5; +35.8 at the next trade; doubtful in size ([page](../../experiments/xyzwinter_v1/FINDINGS.md)) |
| R1401 | the euro's and the yen's contracts one by one, 24 unread week-ends | undecided: +1.1 bp after costs (error 5.6), under cash ([page](../../experiments/fx_weekend_v1/FINDINGS.md)) |
| **R1402** | five near-twin pairs, the leader sold and the laggard bought two hours before the reopening | undecided: +3.8 (error 5.6) on 26 unread week-ends; gold and silver −7.0, the oils +23.1 ([page](../../experiments/twin_weekend_v1/FINDINGS.md)) |
| R1404 | the four pairs whose markets still shut, at recorded quotes | sealed; looks on 9 February, 11 May and 10 August 2027 |
| **R1405** | week nights: Korea's fund against Samsung and SK hynix, 20:00 to 04:00 UTC, March to September 2026 | PAYS on a replay: +35.0 bp a night (t 4.4), +22.6 from June; SK hynix's receipt −4.8 ([page](../../experiments/two_clocks_v1/FINDINGS.md)) |
| **R1406** | the fund alone, 13 nights of October and November never seen, then recorded quotes | look 1: −4.3 bp, CONTINUE; looks on 9 February and 11 May 2027 ([page](../../experiments/two_clocks_fwd/FINDINGS.md)) |
| **R1407** | week-ends: a fund worth two or three times a share against that share, eleven pairs of MEXC, 12 June to 6 November 2026, never seen | PAYS: +12.1 bp a week-end after costs (t 3.1), +6 to +7 from August; 0.67 of the drift given back; small prints, no fill proven ([page](../../experiments/fund_weekend_v1/FINDINGS.md)) |
| **R1408** | the same at the recorded books of trade.xyz and Lighter, holidays included | frozen; looks on 9 February, 11 May and 10 August 2027 ([page](../../experiments/fund_weekend_fwd/PREREG.md)) |
| R1415 | R530's trades with amounts in proportion to the relative move | gives no word: R530 was registered again the day it was frozen; its question is in R1416 |
| **R1416** | R530's rule from the week-end of 11 December 2026, amounts by size, and a guard for the day the public can trade shares at week-ends | frozen; looks after the week-ends of 23 April, 4 June and 27 August 2027 ([page](../../experiments/xyzbal_fwd2/PREREG.md)) |
| R463, R467, R469, R459 | paper, on new week-ends | sealed. R463 has the same clause as R530: week-ends from 11 December apart, not registered again |
| R530 | paper, one week-end | stopped by its own clause after the week-end of 4 December, no word |

## 3. What is known about its shape
- **The hour:** the return happens in the hours when the outside price comes back. For small moves, the other hours of the week-end give 7 to 19 bp before costs: the ordinary bounce of a thin book. **Not so for large ones (28 December):** a move of 200 bp away from the others already comes back inside the closed week-end, by about 130 bp a fill (R1422). The two may be one thing: what waiting orders take on Saturday is no longer there on Sunday evening.
- **Taking out the common move** (the median) cuts the noise of a week-end from 50 to 28 bp in R462's first sample and from 106 to 36 in its second (R530's page).
- **Thin contracts** may have carried last winter; in the summer of 2026 the busy ones paid as much.
- **What it costs now** (`scripts/measure_weekend_costs.py`, six Sundays from 15 November to 20 December, costs only): 1,000 dollars in and out cost 7.7 bp at the median on trade.xyz, fee included (mean 15.2). On the 49 names that Lighter also quotes, 5.0 there and 5.1 here: Lighter saves 1 to 2 bp on the large names and loses 5 to 60 on the thin ones. Sending each name to its cheaper platform gains half a bp. The cost is no longer the wall, and the platform is not the lever: the push and the share given back are.
- **When the choice is made four hours before the entry** the summer keeps its gain (+41.7 bp before costs) and the winter loses it (+8.9): a control to run on every new sample.
- **The larger the relative move, the more it gives back** (40 week-ends read, before costs): 26 to 36 bp under a move of 150 bp, 90 to 103 above. Amounts in proportion to the move gave +11.8 bp a week-end more than equal ones (deviation 18, t 4.1, the best of six ways looked at). R1415 asks it on R530's own week-ends ([page](../../experiments/weekend_size_fwd/PREREG.md)).
- **How far should an order wait? (our formula, 28 December; the 42 week-ends already read, both sides of all 76 contracts, nothing chosen from it.)** An order at a bp from the fair price is served λ(a) times a week-end and gives back the share φ(a) of its distance, for a cost c: gain = λ(a)·(φ(a)·a − c). The best a is where −λ′a/λ = (1 + φ′a/φ)·φa/(φa − c): stop moving away when the fills fall faster than the gain grows.

  | a, bp | 50 | 100 | 150 | 200 | 250 | 300 | 400 | 500 |
  |---|---|---|---|---|---|---|---|---|
  | fills a week-end, λ | 58.5 | 36.1 | 23.1 | 15.5 | 11.1 | 8.0 | 4.4 | 2.3 |
  | share given back, φ | 0.40 | 0.41 | 0.42 | 0.47 | 0.51 | 0.56 | 0.63 | 0.68 |
  | gain a week-end after 12 bp a fill | +469 | +1046 | +1184 | +1283 | +1284 | +1252 | +1045 | +770 |

  The top is flat from 150 to 300 bp (the equation says 230 to 250), so 200 was not a lucky number, and with few lines of capital the farther order earns more on each. **φ grows with a: the farther the print, the more of it was a push.** The nearest published formula is Bayraktar and Ludkovski's for a seller whose fills fall as a power α of the distance, s* = α/(α − 1) times the value of the unit ([2011](https://arxiv.org/abs/1105.0247)): their price never comes back, ours does.
- **Kraken costs too much for it** (its own book history, February to November 2026): 26 bp there and back since August, 71 before ([output](../../experiments/xyzwinter_v1/results/kraken_cost.txt)).
- **How much money it holds** (gains of 40 week-ends already read, each contract charged with the cost recorded for the size of its own order, [output](../../experiments/xyzwinter_v1/results/capacity.txt)): earnings of q dollars = q·(m − fee − c(q)). At prices our orders would not have moved, 2,000 dollars made 8.7 bp of capital a day and 100,000 made 6.5 (error 1.3); with half the gain, 3.5 and 2.4. In the winter alone 4.3 and 3.1. So the recorded costs alone would not stop a much larger stake; what a large order would do to the push it feeds on is unknown, and no history shows it.
- **Size for 2,000 €:** at most 2.6 times the capital in 30 contracts, one at most 0.15 of the capital, at 5 times leverage and not 10 (margin is held apart for each position; worst leg 19% against in four hours).

- **The common move is news, the relative one is mostly noise.** Shares against their median (R465, R1400), the euro against the yen (R1401), the two oils, the indices (R1402): the relative part came back by 0.4 to 0.8 and the common one not visibly. Exception: gold against silver on last winter's week-ends (0.09, error 0.31).
- **The minute of the clock:** on trade.xyz's hourly candles of 17 summer week-ends, four near-twin pairs give nothing until 18:00 New York and all of it by 19:00 to 20:00 ([output](../../experiments/twin_weekend_fwd2/results/hours.txt)). A rule must follow New York's clock, not UTC's.
- **A market that opens at the week-end was assumed to end it;** the CME opened gold on 24 July 2026 and silver on 11 September, and gave it up for oil in October. Looked at on 25 December: no sign of it on trade.xyz's two contracts, on 16 trades (section 5).

## 4. Rungs
a. plain fade at last trades: done. b. against the median: done, R530 on paper. c. **real books at the two instants, by contract** (recorded hourly since 11 November 2026 on `claude/xyz-books-data`, read by R530 itself): sealed with it. d. **resting orders all week-end: done on candles (R1422 to R1424), forward in R1425; on Kraken's real trades in R1427;** no order of ours has ever waited in that queue. (This rung was left aside on 25 December with a sentence of mine, that a filled order is the one the crowd pushes into. The data say the opposite when the push is large.) e. a share's push measured against its own sector or Bitcoin instead of the median: the companies tied to Bitcoin add noise, not gain (R1400). f. two venues at once (trade.xyz and Lighter): the same gain (0.92), so more room and less risk of one platform, no more edge.

## 5. What would kill it
**It has begun.** Watch, once a month and before every look:
- **Bruce ATS**, a private market for brokers, quotes American shares from Friday 20:00 to Monday 04:00 New York since 11 December 2026 ([announcement](https://www.marketsmedia.com/bruce-markets-launches-first-continuous-weekend-u-s-equities-trading/)); Moomoo, Clear Street and Alpaca first ([report](https://stockpil.com/us-stocks-first-full-weekend-bruce-ats)), Robinhood's customers "in the coming weeks" (January, says the press). No volume published.
- **trade.xyz** gets its outside prices back at 21:15 on Sunday instead of 20:05 for KORU, SOXL, SOXS, QNT, PURRDAT and USAR, and only on Monday at 04:00 for LYTE, TWST and WULF, since 11 December ([entry](https://docs.trade.xyz/perpetuals/changelog/market-parameters/12-11.md)). Neither trade.xyz nor Lighter names a week-end source for shares.
- **Seen in search extracts only, not read:** Nasdaq and NYSE Arca nearly round the clock on week days since 6 December (Sunday from 21:00); 24X wants the week-end in 2027; the New York exchange's market of tokenised shares has no date.
- **The books so far:** no change that can be told from nothing in the platform's costs on the two week-ends since ([costs only](../../experiments/xyzwinter_v1/results/bruce_cost.txt)).
- **The precedent does not say that an opening kills the return.** The CME opened gold (24 July 2026) and silver (11 September) at week-ends. On trade.xyz's two contracts, fading a week-end move of 20 bp or more gave +34 bp a trade before costs on the 16 trades since (t 1.6), against +23 on 70 trades of six contracts whose market still shuts ([descriptive, weeks already read](../../experiments/xyzwinter_v1/results/opening_precedent.txt)). Our pages had said "it ends it" without having looked. Too few trades to say it survives either; R1416's guard reads the week-ends since the public opening before any stake.

More places that quote single shares during the week-end, or market makers willing to carry them. Read first: the push |W − M| itself. The gain after costs fell from +47.5 bp in the summer to +22.2 in October and November (6 week-ends).
