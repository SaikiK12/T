# FINDINGS: `people_norun_v1` (R1438). The repair was not seen on fresh days

**UNDECIDED, under 1.2 dollars a day: "no stake and no more time", as the page says.** 61 days, one in three from 1 October 2025 to 30 March 2026, Bitcoin and Ether on Paradex, read once: **−6.55 dollars a day on 2,000 (−33 bp), t −1.14**, 169 lots, 41% won, 23% of days above zero, skew −7.7, worst day −349, best +11; October alone made −343 of the −400 dollars; cash gives 0.28. **The repair: NOT SEEN** (−1.46 a day against the same order always there, t −0.58). Forecasts: UNDECIDED 0.64, HELPS 0.06 ([output](results/read.txt)). A second program, written from the page alone, found every number again before it opened the output.

| Always 20 bp, up to 2,000 dollars a lot | Seen days that gave the idea (Bitcoin, autumn 2026) | Fresh days (Bitcoin and Ether, 2025-2026) |
|---|---|---|
| Always there, dollars a day | +1.62 | −5.09 |
| With the repair | +3.48 | −6.55 |
| Lots taken during a run, bp a dollar | −7.7 (258 lots) | **+3.1** (229) |
| The other lots | +13.2 (385) | **−19.1** (169) |
| Crash day of 10 October 2025, always there / repaired | | −207 / −349 |

## Reading
- **The contrast that made the repair changed sign.** On seen days the lots of a run lost and the others gained; on fresh days the reverse. What the autumn showed did not hold; the page had warned that December carried it.
- On the crash day the repair took away a sale that gained 179 dollars on Ether and kept its worst losses, sales of Bitcoin during the rebound. Without that day: −0.85 a day repaired, −1.72 always there; both under zero.
- **What the losses are made of** (after the read, spent days, no claim): an opposite position taken elsewhere one to two seconds after the service does not remove the loss (−7.99 a day instead of −5.09).
- **Leaning: an older price costs more in our replay.** The same order, always there, dollars a day by how old Binance's price is at the trade:

| Distance | Fresh days: under 1 s | 1 to 2 s (the page) | 2 to 3 s | 4 to 5 s | Autumn: under 1 s | 1 to 2 s | 4 to 5 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| 6 bp | −16.7 | −93.6 | −157.6 | −291.9 | −8.1 | −16.2 | −29.5 |
| 10 bp | −1.7 | −20.7 | −40.5 | −91.3 | −0.9 | −5.6 | −13.1 |
| 15 bp | +0.8 | −6.9 | −15.6 | −34.2 | +0.9 | −1.3 | −4.9 |
| 20 bp | +0.1 | −5.1 | −6.6 | −17.5 | +3.0 | +1.6 | −1.5 |
| 30 bp | +0.7 | −2.8 | −2.0 | −6.8 | +1.5 | +1.4 | +1.0 |
| 50 bp | +2.3 | −2.6 | 0.0 | −0.9 | +3.8 | +3.5 | +3.3 |

- **From 6 to 20 bp, older is worse, in both ages of the venue** ([output](results/after.txt)); at 30 and 50 bp no order is seen. Under one second, 6 bp still loses (t −2.5 and −2.4) and only the autumn's 20 and 50 bp are clearly above zero (t 2.2 and 3.4). It says where the loss comes from, not yet that a fast robot gains.
- **A rule the pages quoted since R1436 and did not use:** the venue holds every person's order back 300 ms, "providing quote protection for RPI orders" ([rule](https://docs.paradex.trade/trading/rpi)). A robot whose whole loop (Binance's price seen, the order moved, the move in force at Paradex) stays under 300 ms would not be hit on a price older than the person's own order. That loop is not measured, and nothing protects against a move after the service. Our two seconds were a choice of prudence, not the venue's rule.

## What could make this wrong
- One day makes most of the loss; t is −1.14. Not a proof that the order loses.
- The venue's clock and Binance's are assumed equal; the column under one second leans on it.
- The old months belong to another age of the venue, with 5 to 50 times more trades.

## What follows
- The repair enters no other page, and this order gets no more time, as frozen. A faster order (price 0.1 to 0.5 second old) is another question, opened after this read and because of it: SPEED1 in the [register](../../docs/reviews/open_questions.md), first on days already read.
- The first launch of the read was cut by a time limit before it had printed or written anything; the second, unchanged, is this one. The page's link for its paper opens another article of the same authors; the right one is below.
- The paper behind the idea, now read in full (Cartea, Jaimungal, Ricci 2014, [open copy](https://ora.ox.ac.uk/objects/uuid:a43beae7-ed40-4848-b092-6aa1aef4ae96/files/m1969a15b75797755bb674aaeeb4db70b)): the order is moved away by the expected further move of the price (Corollary 4). Its table 1 is a simulation (+14.1 with the forecast, −3.8 without), never a measure on a market.
