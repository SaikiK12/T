# FUNDWK1 at prices one could take: leveraged funds against their share when New York is shut (R1408)

- **Registry id:** R1408. **Family:** calendar. **Method:** M633 (parents R1407, M525; rounds R1402, R1404, R530).
- **Date:** 2026-12-25, after R1407's read and its critic, before any price of these pairs in the recorded books is opened. **Trials:** 1 (one rule, three looks at growing data; the levels add up to 5.5%).

## Question
R1407 read 22 week-ends of MEXC never looked at: a fund worth two or three times a share, once it had drifted from its multiple, gave back 0.67 of the drift between Sunday 16:00 and midnight (+18.1 bp of all legs before costs, +12.1 after, t 3.1; +6 to +7 after costs from August). Two doubts are left: the prices were often a robot's small prints, and MEXC refuses French residents. **Does the same rule pay at the recorded books of the two platforms a French resident can use, trade.xyz (Hyperliquid) and Lighter?**

## Mechanism
Fair value is a multiplication: 1 + L × (the share's move). When New York is shut nobody can create or redeem the fund, nor trade the shares outside; a hurried order in one contract moves it alone. In R1407 the drift grew from Saturday to Sunday 16:00 and vanished in two steps, after 18:00 (New York's futures reopen) and after 20:00 (its overnight market opens). **Who is paid:** whoever takes the other side of the hurried order. **What keeps others out (assumed):** small size (a few thousand dollars), two margins, eight hours of waiting.

## Rule (R1407's, at quotes)
1. **Closure:** every stretch of more than one night between two sessions of New York; week-ends, and holidays alone (HOLI1: Thanksgiving, 18 January, 15 February, 26 March, 31 May, 18 June, 5 July).
2. **Reference:** the record of 20:00 New York after the last session. **Decision and entry:** the record of 16:00 on the eve of the next session. **Exit:** the record of midnight, or the first later one with both legs (120 hours at most; a case still open at a look is counted and printed, and the next look reads it). The robot writes at about seven minutes past the hour.
3. **Drift** = [fund's move − m × share's move] / (1 + |m|), between middles, in bp of one dollar over both legs; m = L(1 + a) / (1 + L a), a = the share's move from the close (16:00; 13:00 on 27 November and 24 December) to 20:00.
4. **Trade** against the drift when it is at least twice the cost seen in the entry record.
5. **Eight pairs:** trade.xyz MUU/MU ×2, SNXX/SNDK ×2, KORU/EWY ×3, SOXS/SOXL ×−1, TQQQ/XYZ100 ×3; Lighter KORU/EWY ×3, SOXS/SOXL ×−1, TQQQ/QQQ ×3.

## Costs
Each fill at the recorded cost of 1,000 dollars for the fund, 5,000 (trade.xyz) or 10,000 (Lighter) for the share; taker fee of the day on trade.xyz (0.9 bp a side), none on Lighter; hourly payments on trade.xyz. **Not recorded:** Lighter's payments, counted as zero. Seen on the seven closures since 13 November, no price read ([`results/check.txt`](results/check.txt)): every record present since each listing; there and back 2.5 to 9 bp in the middle, 14 for KORU/EWY on Lighter.

## Looks
| Look | Read from | Closures | One-sided level |
|---|---|---|---|
| 1 | 2027-02-09 | 14 (reopenings of 16 November to 8 February) | 1% |
| 2 | 2027-05-11 | 27 | 2% |
| 3 | 2027-08-10 | 40 | 2.5% |

These are R1404's days: the same week-ends are sealed until then (R463, R467, R479, R530 read other contracts or other forms of them; nothing here is told to those lanes, whose rules are frozen).

## Words
One number a closure: the mean of its trades after everything. **PAYS:** above zero at the look's level, ten closures with a trade at least. **FADED:** from look 2, a mean at or under zero. Otherwise **CONTINUE**; **UNDECIDED** at look 3. After a PAYS the next look is still read, and the later word counts.
- **PAYS:** gate 1. Small real orders are then proposed to the owner under AGENTS.md rule 6, through `lab.gate.go_real()`, after the margin and the listing are read on each platform's page. **FADED:** the idea closes at these costs.

## Power ([`results/power.txt`](results/power.txt), closures drawn from MEXC's since August, +12.8 bp before costs, 5 bp of noise added)
| Gain before costs, against MEXC's | cost 4 bp: PAYS by look 1, 2, 3 | cost 6 bp |
|---|---|---|
| the same | 93%, 100%, 100% | 70%, 99%, 100% |
| half | 8%, 30%, 50% | 2%, 4%, 6% |
| nothing | 0% (FADED 100%) | 0% (FADED 100%) |

The table gives every closure a trade. On trade.xyz only one of six week-ends of October and November had a drift of 10 bp on KORU/EWY (R1407, part B): with fewer closures traded, the odds are lower than these, and look 1 may not reach its ten.

## Yield to expect
R1407 at 1 to 2 dollars of legs per dollar of capital: 0.35 to 0.53 € a calendar day on 2,000 € over all months, about half of it since August; cash 0.24. **A small gain: this page asks whether it is real, not whether it is large.**

## Forecast
Trade.xyz's own books are thicker and better watched than MEXC's, and the drift there may be half, and MEXC's own had halved since August: P(PAYS at a look) 0.25; P(PAYS at look 1) 0.12; P(FADED) 0.35. (First written 0.42, 0.25 and 0.33; lowered before the freeze on the critic's reading of the power table.)

## It failed because (written before)
1. A maker on trade.xyz already quotes the fund from the share; the drift never reaches twice the cost.
2. MEXC's gain was its own robot's prints.
3. XYZ100 follows futures that reopen at 18:00, two hours before the shares: TQQQ/XYZ100 is not exact in between.
4. The drift is still there at midnight: trade.xyz's index of the fund moves only at 21:15 or at the opening.
5. SOXL and SOXS were listed in one venue two weeks apart, and their closes differ from the record of 16:07.
