# PREREG: `resting_holiday_v1` (R1424). The same waiting orders on the seven long week-ends of 2026, never read

- **Registry id:** R1424. **Family:** calendar. **Method:** M646 (parent M644; rounds R1422, R1423).
- **Written:** 2026-12-28 (UTC), after [R1422](../resting_weekend_v1/PREREG.md) and [R1423](../resting_lighter_v1/PREREG.md) both said PAYS, before any price of these week-ends was opened, except the first four hours of the three Friday closures, inside the average of R1422's and R1423's control. Never edited after the freeze.

**In plain words.** Every lab page on the week-end return left out the week-ends with an American holiday. Seven of them sit in the files, three closed days instead of two. If waiting orders are paid because nobody can hedge while New York is shut, they must be paid there too.

## The rule
R1422's, unchanged but for the length: orders 200 bp from the fair price (the last trade before the closure, moved by the middle contract), placed again every four hours from the first closed day at 00:00 UTC for 72 hours instead of 48; filled 5 bp beyond; closed at the last trade before 04:00 UTC on the day the overnight market is back. On two closed days this program gives R1422's own fills, one by one.
- **The seven** (trade.xyz's own list of closures, equities and overnight, [page](https://docs.trade.xyz/perpetuals/specifications-and-schedules/holiday-closures.md)): Martin Luther King (17 to 19 January), Presidents (14 to 16 February), Good Friday (3 to 5 April), Memorial Day (23 to 25 May), Juneteenth (19 to 21 June), Independence Day (3 to 5 July), Labor Day (5 to 7 September). Closures of one day (Christmas, New Year) and early closes are left out.
- **Contracts:** R462's 76, those alive seven days before: 17, 23, 27, 37, 48, 53, 67.

## The answer
One number a week-end: **the mean of its fills, with the ideal hedge, after 11.85 bp of costs; 0 without a fill.** If none of the seven has a fill, there is no word. This asks about the mechanism, not about an account: seven numbers cannot carry the noise of the unhedged account (R1422's own would need twice as many). The account is printed with no word.
An Opus critic of R1422 found that this measure could be faked by a book whose half-spread is near 100 bp at the exit; the data show about 10, and 11.85 is charged.
- **PAYS:** above zero at the one-sided 5% bar of Student's law with six degrees. **LOSES:** mean zero or less. **UNDECIDED:** anything else.

## Power and forecast
Drawn from the 42 week-ends already read (mean 97, deviation 77 after costs): all of the gain real, PAYS 86%; half, 50%; a quarter, 27%; none, 7% (LOSES 49%).
All 0.35, half 0.40, a quarter 0.15, none 0.10: **P(PAYS) = 0.55, P(LOSES) = 0.10.** Higher than the family's 14% for one reason: two reads of the same day on 26 week-ends the rule had not seen.

## It failed because (written before)
1. A third day gives the news more time: on Good Friday the American jobs report comes out while the market is shut. 2. Few contracts in winter: one fill weighs a whole week-end. 3. The two reads of the day were flattered by a fault nobody has found; then this one, with the same program, is flattered too: it is no check of the program. 4. Futures trade for half a day on most of these holidays, so the hedge exists and the push is smaller.

## What each word changes
- **PAYS:** the forward page takes the holidays in, about seven more long week-ends a year.
- **UNDECIDED:** they are recorded and printed beside.
- **LOSES:** they stay out, and the forward page's chance is lowered.

No stake from this page.
