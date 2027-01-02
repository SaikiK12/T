# FINDINGS: `resting_asia_weekend_v1` (R1454). PAYS by its word, at the edge once orders are served by real trades; two thin names carry it

**Word** ([read](results/read.txt), 31 December 2026, once; 37 week-ends, 28 February to 7 November 2026): **PAYS**, t 2.15 against a bar of 1.69.

| 2,000 euros, 30% of the capital a fill, after costs (cash 0.24 a day) | bp of the capital a week-end | t | halves | worst | euros a day |
|---|---|---|---|---|---|
| **The rule: 129 orders reached, 55% won** | **+59** | 2.2 | +46, +72 | −495 | **1.69** |
| **replayed on every public trade: served once 700 dollars have really traded past the price** | **+48** | 1.8 | +51, +46 | −495 | **1.38** |
| the same, without its three best week-ends | +24 | | | | 0.69 |
| served in part, by what traded past it, without MINIMAX and ZHIPU | +17 | 0.7 | +40, −5 | −495 | 0.49 |
| served in part, SK Hynix and Samsung alone | +10 | 0.6 | +33, −12 | −280 | 0.27 |
| served after 1,000 dollars; 3,000; 10,000 | +30; +20; +28 | 0.9; 0.6; 0.8 | | −669 | 0.85; 0.57; 0.80 |
| costs three times (minutes) | +40 | 1.5 | +34, +46 | −506 | 1.14 |
| *the same orders on Friday, Seoul and Tokyo open* | *−35* | *−0.9* | *−30, −39* | *−1,191* | *−0.99* |

- **What it says.** On paper, the orders that pay at week-ends on American shares pass on Asian ones too, but on dates whose whole moves the lab had already seen, and barely once each order must be served by real trades.
- **Where the gain is.** Two Hong Kong names that trade little, MINIMAX (+258 an order) and ZHIPU (+155). They already carried the learning nights of [R1426](../resting_asia_v1/FINDINGS.md), whose autumn then lost. SK Hynix, four fifths of the money traded there on Saturdays, gives next to nothing.
- **Why « 20 bp more » kills it in the read** (+7). Ten orders passed by less than 20 bp make 4,400 of the 7,300 bp earned by all. Asking for 20 bp removes the exact turns and keeps the rest: it looks at what follows (L196). The replay on [the dollars that traded](results/replay.txt) decides instead.
- **Beside the other waiting orders** (36 common week-ends, already seen): correlation 0.15 with the American shares, 0.34 with indices and metals.

## Checked
A critic with their own program: same headline, and two faults in my first count of dollars, which stopped at the first minute and gave no later chance to a dropped order. The full replay above repairs both; theirs, with some files missing, gave t 1.9 and 1.6. **Their probability that there is no real gain: 0.35; that it is under 1 euro a day: 0.55.** No stake.

## Next: nothing is opened now
The page promised a page for 2027. If the whole gain is real, about 50 week-ends are needed for four chances in five; if half is, about 190, for 0.7 to 0.85 euro a day. That is under the line of rule 24. **So the promise is kept without a lane:** our recorder keeps these contracts' minutes anyway, and their week-ends from 13 November 2026 on stay closed. If the share orders ([R1425](../resting_fwd/PREREG.md)) pay on 8 June, the same rule, served by 700 dollars really traded, is frozen that day for the week-ends since 30 January; if they lose, this is dropped with them.

## Forecast
F1245 PAYS 0.32 **yes**; F1246 LOSES 0.30 **no**.

## Correction (2027-01-02): the frozen serve rule is 1,000 dollars, not 700
The PREREG serves an order once the minutes that go more than 5 bp past it have traded **1,000 dollars** (`PREREG.md` line 13; same NEED as R1452). The frozen read used that rule on minute candles and said PAYS (t 2.15). The later replay on every public trade ([replay.txt](results/replay.txt)) at **1,000 dollars** gives **+29.9 bp a week-end, t 0.94, +0.85 € a day**: under the bar of 1.69, so **UNDECIDED**, not PAYS. The +48 bp / t 1.77 / 1.38 € line uses **700 dollars**, a threshold chosen after the read (L197). 1.38 € is not the frozen word. No stake.

Erratum (2027-01-02): the 1,000-dollar serve rule is `PREREG.md` line 12, not line 13.
