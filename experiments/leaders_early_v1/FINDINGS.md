# FINDINGS R591 / M619 `leaders_early_v1`: before 2020, the day's leaders are not seen to keep leading after the New York open

**Answer of the frozen rule: ABSENT.** Read once, 2026-12-24: R300's rule plus one filter (a price step of at most 0.2% of the price), on the 50 most traded Binance spot pairs quoted in bitcoin that pass it, 548 New York days from October 2017 to December 2019.

| Gain a day before costs, one unit long and one unit short | bp (t; error) | 2017 (from October) | 2018 | 2019 | Odds of a true gain of 36 to 72 bp against none | Chance of the rule, 0.45 before |
|---|---|---|---|---|---|---|
| **the frozen line: bought at the last trade before 10:00** | **−11.7 (−0.57; 20.6)** | +13.3 | −26.1 | −2.1 | 0.02 | 0.01 |
| one hour later (on the page before the read) | +34.2 (+1.66; 20.7) | +136.1 | +18.9 | +30.3 | 2.44 | 0.67 |
| *bought at the average price of the first hour (thought of after the read)* | *+2.0 (+0.10; 20.1)* | *+50.6* | *−9.9* | *+4.6* | *0.06* | *0.05* |

- On 2,000 € bought and 2,000 € sold: −2.34 € a day before any cost, 47% of days above zero, skew +0.4, best day +29%, worst −25%; 44% of the 27 months above zero, −47 € a month on average, worst −582 €, best +633 €. No yield is claimed: these coins could not be sold short then.
- **The two lines of the page disagree, by 46 bp, and all of it is the first hour:** the leaders lose 45 bp to the laggards in the hour after 10:00 (t −4.15; 21 more in the second hour; `results/after_read.txt`, made by `results/after_read.py`). The page had named one cause (the last trade of a riser is more often at the sellers'
  price). Buying at the average price of that hour removes 14 of the 46 bp and leaves 32: the last trade explains a small part at most. Hourly bars cannot say more.
- With the coins whose price moves by coarse steps: −25.8 (t −1.08), and +56.0 (t 2.37) one hour later. The price-step rule had been set on counts only.
- The hour-later gain rests on few days: +0.1 without its ten best, +62.4 without its ten worst, +29 without both.

## What it means
- **The rule as it is written did not pay before 2020.** Its reads on data that had no part in the choice are now four: the same 50 names from 2024 to September 2026, +72.7 (t 2.41, R300's page); 2020, +120.2 (missed its bar by a hair); ranks 51 to 150, +10.4 (t 0.91);
  2017 to 2019, −11.7 (t −0.57; +34.2 one hour later). Two are like the old gain, two are not.
- **By the page, this falls between the two decisions** (the frozen line says under one in four, the hour-later line does not): the adaptive version is not built, the card of the rule is not marked either, and **only the paper lane (R457) decides.**
- My own figure for "the rule has a true gain today": 0.30 (0.55 before R590, 0.45 after it). It is a judgement, not a calculation: the three lines above give 0.01, 0.67 and 0.05.

## What could make this wrong
1. Another market: spot, quoted in bitcoin, no short sale, few Americans. "Not then" is not "never".
2. The deviation was lower than feared (520), so the error is 21 bp: a true gain of half the old one, 36, is 2.3 errors away on the frozen line, 0.1 on the hour-later one.
3. The hour-later line needs no guess about the last trade, and it was on the page before the read; whoever trusts it more than the frozen line reads "undecided".

## What it closes, what stays open
- **Closed:** building anything more on this rule before its paper lane speaks.
- **Seen, not tested:** on these pairs, the leaders give back 45 bp in the first hour and 21 in the second. The perpetuals of 2021 to 2026 do not show it (−0.3 bp in the first hour on the 50 names).
- Forecasts: HOLDS no, UNDECIDED no, ABSENT yes, REVERSED no, above zero no, odds above 1 no.
