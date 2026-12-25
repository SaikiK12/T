# R1420: the week-end bet without the contracts whose home market is open while it is held

- **Registry id:** R1420. **Family:** calendar. **Method:** M642 (parents M563, M628; rounds R462, R530, R1400, R1416).
- **Question.** On the week-ends of [R1416](../xyzbal_fwd2/PREREG.md), does the same rule pay when it leaves out the contracts whose own market trades between the entry and the exit?
- **What it is for.** The bet nearest to a real stake. If true, about 1.2 to 2 € a day on 2,000 on the weeks already read, 0.3 on the last eight (cash 0.24); answer the day R1416 gives its last word (4 June or 27 August 2027, or 23 April if it stops), on trade.xyz. It adds no waiting and no cost.

## 0. What the lab knows
- [R1416](../xyzbal_fwd2/PREREG.md): R530's rule on 76 contracts, frozen, running since the week-end of 11 December. This page changes nothing in it.
- [R468](../asiaclose_v1/PREREG.md) looked at Asian contracts on week nights, [R1405](../two_clocks_v1/FINDINGS.md) at the same share with two clocks. No page asked whether the week-end rule should hold them ("home market", "Asian contracts": searched on 25 December).
- **How it was found.** By looking at the largest losers since mid-September (KORU, three times Korea, twice), after [R1419](../late_hours_v1/FINDINGS.md) had shown the fade. So the idea comes from these weeks; the list comes from a rule (the exchange's hours), not from the losers: EWZ, the worst of all, stays in.

## 1. Mechanism
- **The bet** sells what was pushed while nobody could hedge, and leaves once the outside price is back: Sunday evening, about three hours.
- **During those hours Seoul and Tokyo open** (19:00 New York in winter, 20:00 in summer), then Taipei, Hong Kong and Shanghai. What these contracts do then is that market's news of the day, not the return of a week-end push.
- **Rule for leaving out:** a primary listing (BABA has one in New York and one in Hong Kong), or more than half of a fund's shares, in Seoul, Tokyo, Taipei, Hong Kong or Shanghai: KORU, EWY, SKHY, DRAM (Samsung, SK Hynix and Kioxia about 54% in April 2026), EWJ, EWT, TSM, UMC, BABA, KSTR. And LYTE and TWST, whose outside price has come back only on Monday 04:00 since 11 December ([changes](https://docs.trade.xyz/perpetuals/changelog/market-parameters/12-11.md)).

## 2. Data
R530's journal, as R1416 reads it: each trade's own recorded net. The move of each contract stays measured against the middle of all of them.

## 3. Rule (one trial)
Take R1416's trades on the week-ends of its deciding look (15, 20 or 30), drop the twelve contracts, put equal amounts on the two sides of what is left: one number a week-end, bp of the gross after costs. A week-end left with one side is dropped.

## 4. Decision
- **PASS:** mean above zero at one-sided 2% (Student), 12 week-ends or more. **NULL:** the rest.
- **What each word changes.** R1416 decides first, with its own guard on the public opening of week-end trading.
  - R1416 allows a stake and this says PASS: the book proposed to the owner is the one without the twelve. This says NULL: the whole book, as R1416 says.
  - R1416 stopped at 15 (its mean zero or less): no stake, whatever this says.
  - R1416 NULL at 30 and this PASS: a small stake is discussed if the same guard, read on this book's week-ends, says STILL or NONE; with GONE or UNSURE, none without a new page.
  - Both NULL: no stake.
- One look only. If the platform changes the hours of other contracts, they stay as R1416 treats them.

## 5. Power and forecasts
Weeks already read ([design](results/design.txt)), after 7.85 bp a trade. Four-hour candles: in at 20:00 New York, out at midnight (an hour earlier in winter), so an hour later and longer than R530's own prices:

| | all contracts | home market shut |
|---|---|---|
| 39-40 week-ends, December 2025 to November 2026 | +26.4 bp (deviation 40, t 4.2) | +27.9 (33, t 5.3) |
| 1 May to 11 September | +29 | +28 |
| since 18 September, 8 week-ends | +2 | +5 |
| a small account, bp of capital a week-end | +46 (deviation 93, worst −222) | +47 (71, worst −139) |

The ten of Asia alone: −1 bp (deviation 130). Ten contracts taken out at random do as well once in 200. **It does not explain why the gain has faded since mid-September; it takes out noise.** A critic's own program gave the same table. KORU alone makes half of the calm (the account's deviation falls from 93 to 85 without KORU, to 83 without the nine others, to 71 without the ten), and all of the small difference since September (+7 without KORU alone, −2 without the nine others).

| gain left | R1416 passes | this passes | either |
|---|---|---|---|
| all | 97% | 99% | 99% |
| half | 61% | 59% | 67% |
| a quarter | 27% | 17% | 29% |
| none | 6.1% | 1.8% | 6.2% |

These draws leave out R1416's stop at 15 and its two extra conditions at 20, so its real figures are a little lower.

- **P(PASS) = 0.30; P(PASS while R1416 is NULL) = 0.05; P(its account swings less than the whole book's) = 0.85.** Family (calendar) 14%; lifted by the winter weeks read once (R1400) and ten fresh names (R1419); held down by the last eight week-ends.
- **It failed because…** (1) the gain on shares was over by September; (2) the public can trade at week-ends from January and nothing is left to give back; (3) the calm was luck of the weeks that suggested it; (4) five or six more contracts change hours; (5) too few sold contracts are left on calm week-ends.

## 6. What could invalidate a good result
It is the same money and the same Sundays as R1416: two passes are one piece of evidence. The gain, if any, is a paper fill at the recorded books.

`python scripts/run_home_shut.py look` runs once.
