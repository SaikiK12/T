# FINDINGS: `people_coins_v1` (R1441). The protected order pays on six smaller coins, and the pay was nearly gone by December

**PAYS as written.** SOL, HYPE, ZEC, BNB, XRP and PAXG on Paradex, 1 October to 27 December 2026, read once on 29 December: **+3.28 dollars a day on 2,000 (16.4 bp), t 4.63**, 69% of days above zero, skew +2.7, worst day −8.9, best +37.6; cash 0.28. **By month: +195, +85, +8 dollars.** No stake. My written chance was 28%.

*Résumé pour le propriétaire :* le même ordre protégé a aussi gagné sur six autres monnaies, mais ce gain s'éteint : 195 dollars en octobre, 85 en novembre, 8 en décembre. Le critique attend environ 0,50 dollar par jour en janvier. Rien à placer.

| 2,000 dollars, dollars a day | Read, 88 days |
|---|---:|
| **The rule** (price 300 ms old, hedge at Binance's price 2 bp worse) | **+3.28** (t 4.63) |
| Without the five best days / without SOL, the best coin | +1.89 / +1.96 (t 3.8) |
| Hedge at 5 bp each way | +1.29 (t 2.8) |
| Hedge ten seconds after | +3.62 |
| Price 0, 500, 1000 ms old | +3.33, +3.17, +3.06 |
| Half of what is printed / served only 2 bp beyond | +2.22 / +2.38 |
| Hedge at the close of Lighter's minute | +2.14 (t 1.5), worst day −94.9: see below |

By coin: SOL +1.32, ZEC +1.00, HYPE +0.64, XRP +0.32, PAXG +0.01 (5 services), BNB −0.01. The read: [read.txt](results/read.txt). A second program, written from the page alone, gives the same figures to the cent.

## Why it fades ([split by month](results/months.txt))
| A day | October | November | December |
|---|---:|---:|---:|
| Gain, hedge at 2 bp | 6.30 | 2.85 | 0.29 |
| Gain, hedge at 5 bp | 3.11 | 1.17 | −0.67 |
| Bought and sold by people, thousands | 255 | 160 | 68 |
| Services | 14.6 | 13.0 | 10.0 |
| Gain on what is served, bp | 6.7 | 6.0 | 1.3 |

People's dollars fell to a quarter, and what a served dollar keeps fell to a fifth. The last 30 days: +0.31 (t 0.65). The cause of the second fall is not known.

## The day at −94.9
It is 4 December (SOL −38.6, BNB −50.5). That column takes Lighter's price at the end of the minute, up to 59 seconds after the service, while Binance moved several per cent inside a minute. It is a fault of the comparison, not a measured loss; this was looked for after the read.
**R1440's program has the same fault in its fallback** (`scripts/run_people_fwd.py:113`, used at `:124`): when an hour was not heard, one leg is priced up to 59 seconds after the other. It adds noise, not a known sign. The frozen file is not touched; hours heard without a break are what protects that read.

## Range
The critic's range for a start in January 2027: −0.5 to +3 dollars a day, middle +0.5. The largest sum held at once was 6,567 dollars, so a 2,000 account would have to refuse some lots (not measured).

## What follows
The page asks for a sister rehearsal with Lighter's prices recorded. **It is on hold, for two reasons:**
1. **Paradex's terms** ([page](https://www.paradex.trade/terms-of-service), 15 February 2026) name their APIs among the Services and ask not to use "data mining, robots, scraping, or similar data gathering or extraction methods" on them, while their own guide invites traders' programs. I read that sentence only today, after six rounds of copies. Nothing more is copied from Paradex by program until its meaning is settled; R1440's first copy is not due before 16 February.
2. **December's rate** (0.29 dollar a day) is under the euro a day of rule 24.

If it is ever frozen, it must hold: 1.2 dollars a day on its own last 28 days, a cap on the lots held, both legs priced at the same second.

## What could invalidate this
- The hedge was never charged at a recorded Lighter price; at 5 bp December loses.
- Whether we would be first at our price, and how long an order waits inside Paradex, only a real order shows.
- The weeks are those already read for Bitcoin and Ether: new markets, not a new season.
