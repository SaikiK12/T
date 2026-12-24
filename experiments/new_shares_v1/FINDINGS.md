# R587 `new_shares_v1`: findings (read once, 2026-12-24)

**EARLY: UNDECIDED. LATE: UNDECIDED. No money, and no paper lane in Sweden: section 9 of the [protocol](PREREG.md) asked for +100 bp a call in LATE, it is −27.**
Net a day on 2,000 €, places of 400 €, above the index of Warsaw: +0.16 € (error 0.10) over all years, −0.07 € (0.04) since 2011. The same money in cash earns 0.24 €. The gap is real, but on the last day it closes mostly by the fall of the ordinary share, which pays a holder who swaps and not a buyer who has cash.

## 1. The numbers, as frozen (`results/run.txt`; a second program, written from the page alone, finds the same 173 calls, days and gains)
| | EARLY: first gap of 3% or more | LATE: gap still open the day before the last |
|---|---:|---:|
| Calls, 2002 to September 2026 | 139 | 34 |
| **Gain a call above the market, after costs, bp (error)** | **+261 (164), t 1.6** | **−27 (45), t −0.6** |
| Middle call / calls above zero | −136 / 45% | −72 / 47% |
| Best / worst call | +9,761 / −4,513 | +1,024 / −576 |
| Without its three best calls | +92 | −91 |
| Since 2011 | −297 (170), 36 calls | −160 (109), 5 calls |
| Costs twice as high / bought at the day's high and sold at the low | +91 / −373 | −197 / −541 |
| Gap on the day of purchase, before orders | 715 | 517 |
| What a holder of the ordinary share gains by swapping, after two orders | +545 (112) | +347 (80) |
| The ordinary share's own move above the market, purchase to sale | −284 (172), 40% of the gap | −374 (88), 72% |
| Euros a year at 400 € a call, all years / since 2011 | +59 (37) / −27 (16) | −2 / −2 |

- **EARLY's gain is three calls and four years.** Three calls of 139 make 66% of the total. 2006 to 2009 give +48,440 bp, the 58 calls of the other years −12,124. Split after the read: 21 calls on shares under one zloty, +1,207 each (error 659), the 118 others +93 (143).
- LATE could see +300 bp nine times in ten; its error came out smaller than planned (45 against 68 to 73). A gain of +100 bp a call is 2.8 errors away from what was read.

## 2. Who closes the gap on the last day (after the read, `scripts/measure_twin_gap.py who`, `results/who.txt`; every event where both shares traded on the last day but one, chosen by the rule or not)
| Gap that evening | Events | Mean gap | then the ordinary share | then the new share |
|---|---:|---:|---:|---:|
| under 0 | 29 | −132 | +122 (90) | −11 (108) |
| 0 to 100 bp | 46 | +37 | +48 (64) | +86 (63) |
| 100 to 300 | 33 | +176 | +86 (79) | +262 (78) |
| 300 to 600 | 20 | +431 | −277 (61) | +154 (57) |
| 600 or more | 15 | +2,083 | −1,010 (279) | +1,072 (826) |

Above the index, before costs, to the average price of the first session after the conversion.
- **The part paid to a buyer with cash is small in the usual case and hangs on one company in the mean.** Gaps of 300 bp or more, 35 events: the middle one gives the new share 12% of the gap; all the moves over all the gaps 48%, and 25% without the widest gap (a new share under a third of the ordinary one). As a line, +0.84 of the gap (error 0.16) with every event, +0.21 (0.19) without the two widest: this read does not fix the part, it says it is not the whole.
- **The gap narrows and often does not close.** Lines of 31 sessions or more: 37% stand 3% apart twenty sessions before the end, 23% on their last day, after the exchange has named it.
- The dear side falling is also what the lab saw on part of Brazil's and Korea's two classes (L142, L146), and what Lamont and Thaler wrote of Palm in 2003, where the dear share could not be sold short. That nobody could borrow these Polish shares is assumed, not measured.

## 3. What could make this wrong
- **The cost is assumed:** 170 bp for the two orders. Read without any cost, after the fact, LATE is +143 a call (45): the two orders eat it. Doubled, −197. No fee and no half spread at all is not on offer to a private client.
- 34 calls of LATE, 5 since 2011: it speaks of 2004 to 2010.
- A refused registration cannot be seen in the prices; a purchase of 400 € can be a sixth of the day where 10,000 zlotys trade.
- If the new shares reach the account late, LATE sold three or five sessions after the conversion gives −219 (157) or −281 (110); EARLY +138 (190) or +215 (187).
- Warsaw only. Sweden has some twenty such lines today and was not measured.

## 4. Forecasts
F682 EARLY PAYS 0.12: no. F683 LATE PAYS 0.22: no. F684 LATE at +100 or more 0.42: no. F685 EARLY, the ordinary share closed the gap by half or more 0.50: no (284 of 715, 40%); in LATE it did (374 of 517, 72%).

## 5. What follows
- **For someone who already holds a small company's share** and sees its new shares quoted apart 3% cheaper or more: sell the one, buy the other. It gained 3.5 to 5.5% of the place, once, if the shares are delivered and carry the same rights.
- **For the search:** a gap is worth the part closed by the side one can buy. That part, not the width, comes first on the page of the next gap ([gap law](../../docs/methods/twin_prices.md)).
