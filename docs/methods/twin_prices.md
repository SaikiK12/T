# Twin prices: one company, two listed shares (dossier, opened 2026-12-23)

**In one line:** the gap between two shares of one company wanders and comes slowly back, a tenth of it in a month; most of what a switch earns is only not holding the rare share while it is dear.

Register rows TWIN1 and TWIN2, method M609, lane R581 ([findings](../../experiments/twin_shares_v1/FINDINGS.md)). An adaptive policy in the sense of [adaptive_policy.md](adaptive_policy.md): what is understood (the gap comes back), what is believed and renewed each day (its habit), what a move costs.

## The mechanism
- **The two shares** carry the same company and nearly the same dividend (Volkswagen 5.20 and 5.26 €, KSB 26.50 and 26.76 €, Schindler equal, Swatch 5 for 1: company pages, read by a reader on 2026-12-23); they differ by votes, by index membership and by how much is traded.
- **Who pays (assumed):** holders who must own the class of the index, or the one with votes, and buy it at any gap. **Who closes the gap:** "one-sided trades correct most of them" (Schultz, Shive, 2010, abstract), so mostly holders who switch, not arbitrageurs.
- **Why it can stay open:** "no identifiable date at which the twin prices will converge" (de Jong, Rosenthal, van Dijk, p. 518). Selling the dear class short costs a loan and margin; in 2008 Volkswagen's gap moved by more than 3,000 bp on two days running.
- **What closes it with a date:** classes merged into one: Exor 2013, RWE 2019, Oriola and Vend 2025, BMW on 2026-06-30 (the preference share rose 6.7% on the announcement, newspaper). A right to turn A into B at any time puts a floor under A (Rockwool, some Swedish companies).

## The formula: what a switch between two shares can earn
Gap x = 10,000 x ln(price A / (ratio x price B)), less its habit, in bp. Take it as an Ornstein-Uhlenbeck process: standard deviation S (bp), speed k = ln 2 / half-life (per day). Always hold one of the two; change when the gap stands z x S on the wrong side; a change costs c bp (fees and half of both spreads).
Against holding half of each, one change earns 2zS / 2 − c, and the mean wait between two changes is √(2π) x I(z) / k, with I(z) = ∫₀ᶻ e^(u²/2) du. So

  **Y(z) = k (zS − c) / (√(2π) I(z)) bp a day; the best z solves c/S = z − e^(−z²/2) I(z), near (3c/S)^(1/3); then Y\* = k S / √(2π) x e^(−z\*²/2).**

- **Read it:** the gain is proportional to the size of the wandering and to its speed. Costs keep a share e^(−z\*²/2): 0.86, 0.79, 0.67, 0.45, 0.23 for c/S = 0.05, 0.1, 0.2, 0.5, 1.
- **Checked by simulation** (`tests/test_twin_shares.py`, and by hand on 2026-12-23): S 100, half-life 10 days, c 20: formula 1.87, simulated 1.88. My first version was twice too high: it counted the whole move of the gap, which only someone long one class and short the other earns.
- **What it says for one pair:** S 200 bp, half-life 60 days, c 30 bp: 0.7 bp a day. One pair alone is not worth the trouble; the gain comes from having many pairs and always sitting in the one furthest from its habit: a place there earns k x distance / 2 a day.
- The class of problem has a name: optimal switching of a mean-reverting asset; William Bertram, 2010, "Analytic solutions for optimal statistical arbitrage trading" (not read; the derivation above is mine).

## What the field measured
| Who | What | Number | Read? |
|---|---|---|---|
| Abe de Jong, Leonard Rosenthal, Mathijs van Dijk, 2009 ([paper](https://static1.squarespace.com/static/531afe04e4b0b17f973f5962/t/531c9a1ae4b02c4ce2608a11/1394383386027/de+Jong%2C+van+Dijk+%26+Rosenthal+-+The+risk+and+return+of+arbitrage+in+dual-listed+companies+RoF.pdf)) | twelve twins, 1980-2002; long cheap, short dear; in at 10%, out at 5%, a year at most | after costs 14.2% a year while invested; abnormal 0.718% a month, 0.382% with one more day of delay | read |
| John Paul Broussard, Mika Vaihekoski, draft of 2010 ([paper](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2011-Braga/papers/0345.pdf)) | Finland 1988-2004, pairs by distance, more than half of them two shares of one company; out at two standard deviations | 4.465% a month the same day, 1.171% a day later; costs "left for future research" | read (draft) |
| Carl Westerberg, Fabian Zetterberg, 2024 ([thesis](https://www.diva-portal.org/smash/get/diva2:1868382/FULLTEXT01.pdf)) | 24 Swedish pairs A and B, 2003-2023, before costs | the six pairs a small investor can sell short: 9.46% in 21 years in all; the others 2,175% on average, stale prices in my reading | read |
| Paul Schultz, Sophie Shive, 2010 ([abstract](https://ideas.repec.org/a/eee/jfinec/v98y2010i3p524-549.html)) | American pairs | "appears to create abnormal profits after transactions costs" | abstract |
| Fabio Braggion, Mariassunta Giannetti, 2017 ([paper](https://www.ecgi.global/sites/default/files/2026-10/fin-375-2013_changing_corporate_governance_norms_evidence_from_dual_class.pdf), table 7) | British shares with and without votes, 1955-1970, 191 months | per point of premium, the voting class earns 0.082 less a month over the next quarter (error 0.020): the premium closes by about a twelfth a month | table read |
| John Paul Broussard, Mika Vaihekoski, 2022 ([paper](https://njb.fi/wp-content/uploads/2022/05/2_Broussard_Vaihekoski_1-22.pdf)) | Finnish gaps 1982-2018 | from 1993 "clearly lower and more stable" | parts |

None of the texts read says what someone gains who never sells short.

## What R581 taught (2020 to September 2026, read once)
- **The gap comes back** in 87% of 52 pairs over 20 days, a tenth of the distance; half of it takes six to eleven months.
- **The yardstick decides.** Against half of each class +1.83 bp a day net (error 0.69). Against the class that is easier to trade, the natural one to own, +0.67 (0.91). A place earns something there only while it holds the rare class.
- **The pay is at the far end, not at the very end.** Seen from the liquid share, since 2020, the rare one earned 13 bp a day over the next month when it stood about 1,000 bp under its habit, nothing within 300 bp of it, and lost 11 a day under −1,600 (five pairs that kept falling). A round trip costs 127 bp in the middle pair.
- **The gap of a rare class can also jump for good reasons:** Kelly's voting share tripled in a day when a buyer took control, Gray's swung by thousands of bp in 2025 and 2026.

## Data and access
- **Lang & Schwarz TradeCenter** (ls-tc.de): one value a day per line since 2008 to 2025 by line, the middle of its bid and ask, both classes from the same maker. Private use only: the quotes stay in `data/twin_shares/`, ignored by git. `scripts/run_twin_shares.py fetch`, `spread`, `count`.
  - Do they carry the real gap? Against New York's closing prices to 2019 (`newyork`): Alphabet 0.96, News Corp 0.90, same day; what differs is a noise of one day, 10 to 18 bp to 2017, 27 to 64 in 2018 and 2019.
  - On seven year ends printed in the companies' own reports (Carlsberg, Dräger, 2019 to 2025) the site's gap is −123 to +240 bp away from the home exchange's. The American rare lines were compared with nothing.
  - **When to trade there** (2026-12-23, middle half spread): European lines 10 bp while their market is open, 39 bp after 16:30 UTC; American ones 97 bp in the morning, 42 bp once New York is open. A move inside a pair, fee included: 42 bp in the Nordic and Dutch pairs, 119 bp in the American ones.
  - The site's value of a day is its last one, about 23:00 in Frankfurt: Alphabet's results published after New York's close are already in it.
- **Trade Republic** lists both classes of 55 of the 56 pairs for France ([list](https://assets.traderepublic.com/assets/files/FR/Instrument_Universe_FR_en.pdf), read 2026-12-23; Roche's non-voting line is missing). 1 € an order: many sites, its own page did not open.
- **PEA:** the tax office bars "actions de préférence" of article L. 228-11, a French law ([BOFiP](https://bofip.impots.gouv.fr/bofip/1556-PGP.html), § 583). Whether German "Vorzugsaktien" pass is not settled by a page I read. Swedish, Danish, Finnish, Norwegian and Dutch A and B shares are ordinary shares: no doubt.

## Lab tests and next rungs
| Rung | State |
|---|---|
| a. Always in one of the two, places given to the pairs furthest from their habit, no short sale | **done, R581:** PAYS against half of each class, not proven against the liquid share |
| a2. The rare class only when it is far under its habit (800 bp), against the ordinary share | **next, TWIN2:** a lead seen on R581's years; to be read once in Brazil, at the exchange's bid and ask |
| b. The dear class sold short: twice the gain, the company's risk gone, a loan to pay | not started; needs the cost of borrowing by line |
| c. Orders that wait inside the spread instead of paying it | not started; needs a venue with a book (Xetra, Stockholm) |
| d. Classes about to merge: the discount, the vote, the date | not started; five cases found since 2013, one a year at most |
| e. Holding companies against what they hold (Porsche SE, Investor, Exor) | not started; the gap has reasons of its own (debt, costs) |
