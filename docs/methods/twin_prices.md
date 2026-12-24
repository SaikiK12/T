# Twin prices: one company, two listed shares (dossier, opened 2026-12-23)

**In one line:** the gap between two shares of one company wanders and comes slowly back, about half a percent of its distance a day on every market read. Near its habit nothing pays; far under it (800 bp or more) the rare share paid after costs in Brazil, mostly in shares that trade little, for whoever writes a price on the order. Bought only when it is also under the ordinary share, with whole places and cash, it paid again on Brazilian shares nobody had looked at (+2.5 bp a day of all the money, error 0.85; above the market, what a buyer with cash gets, +2.4, error 1.2 since 1995). In Korea the first rule is undecided. **Closed for our size on 2026-12-24:** custody eats Brazil at 2,000 €, and in Korea the gain sits in a few jumps that paper cannot prove.

Register rows TWIN1 to TWIN8, methods M609 to M614, lanes R581 ([findings](../../experiments/twin_shares_v1/FINDINGS.md)), R582 ([findings](../../experiments/twin_brazil_v1/FINDINGS.md)), R583 ([findings](../../experiments/twin_memory_v1/FINDINGS.md)), R585 ([findings](../../experiments/twin_korea_v1/FINDINGS.md)), R586 ([findings](../../experiments/twin_twice_v1/FINDINGS.md)). An adaptive policy in the sense of [adaptive_policy.md](adaptive_policy.md): what is understood (the gap comes back), what is believed and renewed each day (its habit), what a move costs.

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

**The speed, measured the same way on every window read** (share of its distance, cut at 2,000 bp, that a rare share gives back a day over the next twenty days, one day skipped; in brackets the error; after the reads):

| Korea 2020-26 | Brazil 2020-26 | Brazil 1995-2002, 2008-19 | Brazil 2003-07 | Owner's pairs 2020-26 | Owner's pairs 2010-19 | Korea's gaps with random signs |
|---:|---:|---:|---:|---:|---:|---:|
| 0.64% (0.16) | 0.62% (0.19) | 0.40% (0.10) | 0.30% (0.13) | 0.59% (0.20) | 0.56% (0.19) | 0.00% (0.07) |

So a place held at a distance D earns about 0.005 × D a day before costs, less as the gap closes: 7 bp a day at 1,400 bp. That is the size to write in the next protocol, for any gap that nothing closes by a date.

**What a gap pays someone with cash** (GAPS1, 2026-12-24; derived from William Bertram's cycle, simulated by `scripts/measure_twin_gap.py law`). Buy A standard deviations under the habit, sell at the habit, c for the two orders:

  **wait from one call to the next T = √(2π)·I(A) ÷ k; days held H = √(2π)·∫₀ᴬ e^(u²/2)·Φ(−u) du ÷ k; net a day held = (A·S − c) ÷ H.**

- **Checked:** k 0.5% a day, S 1,200 bp, c 150, A 1: 5.82 bp a day held by the formula, 5.91 simulated; 180 days held against 199; 0.42 call a year against 0.37 (the simulation looks once a day, so it buys and sells a little further out).
- **The width pays the costs, the speed makes the proof.** At two standard deviations:

| half of the gap comes back in | usual gap S | two orders | net a day held | days held | gain ÷ risk a year, one place |
|---:|---:|---:|---:|---:|---:|
| 139 days (all our twins) | 1,200 bp | 150 bp | 7.9 bp | 286 | 1.0 |
| 139 | 3,000 | 150 | 20.5 | 286 | 1.1 |
| 60 | 800 | 100 | 12.2 | 123 | 1.6 |
| 30 | 600 | 100 | 17.8 | 62 | 2.2 |
| 15 | 400 | 100 | 22.7 | 31 | 3.0 |

  A gap 2.5 times as wide gives 2.6 times the gain and the same ratio to risk: it needs as many years to be told from chance. The ratio grows with the root of the speed and of the number of gaps that move apart from each other. These are gaps of a perfect model: one level for good, nothing else moving.
- **The speed looks like one constant, about a twelfth a month, for gaps that no date closes** (a pattern in most of what we read, not a law): our twins 0.30 to 0.64% a day; British voting shares 1955-1970, 8.2% a month (Braggion, Giannetti, table read); American closed-end funds, half in 7.7 to 8.2 months (Dilip Patro, Louis Piccotti, Yangru Wu, 2017, [summary](https://ideas.repec.org/a/bla/jfnres/v40y2017i2p223-248.html) only); Korean preference shares 2000-2007, about 0.6% a day (Lee Woo-baek, table read).
  **One study disagrees:** Sujung Choi, 2024, 107 Korean shares, 2009-2023: 0.05% a day over five days, no more than chance; the same regression on our rows of 2020-2026 gives 0.30%.
- **So two families of gaps.** Those of opinion come back at that slow speed: only wide ones and many of them are worth a small account's orders. Those of plumbing (a conversion, a date) come back fast and are narrower than a private client's costs, unless the date is known and the gap is wide: mergers of two classes, wind-ups, tenders.

**The memory of a gap** (learning, on the three markets already read, 2026-12-24; `scripts/measure_twin_gap.py`, [output](../../experiments/twin_twice_v1/results/gap_law.txt)). The usual move of a gap over h days is

  **s × h^H, with H near 1/3 from one day to six months:** 0.33 in Brazil on 1995-2026 (0.31 to 0.35 in each of four windows), 0.35 to 0.43 in Korea, 0.18 then 0.27 on the owner's pairs since 2020 (quote noise flattens the first days).

- **Read it:** H = 1/2 is a free walk (nothing comes back), H = 0 a fixed level. A gap is neither: it comes back, ever more slowly, around no fixed level. In Brazil it moves by 274 bp in one day, 743 in 20, 1,365 in 125, 1,875 in 500. Statisticians write it d = H + 1/2 = 0.83; Ingolf Dittmann found 0.5 to 0.8 on ten German companies in 1998.
- **The habit that suits such a memory** (Carl Nuzman, Vincent Poor, 2000; used on volatility by Jim Gatheral, Thibault Jaisson, Mathieu Rosenbaum, 2018): the gap expected h days ahead is a mean of all the past closes, each weighing 1 ÷ ((s + h) × s^(H + 1/2)), s its age in days. No number in it is fitted on a gain.
- **Checked:** it explains 1.1, 2.8 and 4.5% of the moves over 20, 60 and 125 days in Brazil, against 1.2, 2.6 and 3.7% for the mean of 125, 250 and 500 closes; 2.4, 6.7 and 9.0% against 2.4, 6.0 and 7.9% in Korea; 2.4, 2.9 and 2.9% against 1.7, 2.3 and 2.2% on the owner's pairs. So the two are nearly one habit: three windows added up are a rough drawing of that curve, which is why no single window was the good one. Over 20 days Brazil's gaps make only 0.40 (0.08) of the move it expects, over 125 days 0.80 (0.10).
- **Not shown:** that a rule built on it earns more. The same shape could come from a mix of gaps with different speeds.

**Two levels pull a rare share:** its own habit, by 0.35% of the distance a day (t 6.3, above zero in 7 windows of 7), and the price of the ordinary share, by 0.06% (t 4.3, 6 of 7); 0.12% for a rare share 400 bp or more under its habit, 0.17% for one as far above it. So a rare share under both is pulled the same way twice; R586 tested it on new shares: under both +2.49 (0.85), above the ordinary share −0.06 (0.74).

**The cost, where no quote is published:** spread = K × volatility × (volatility × euros traded a day)^(−1/3), K = 6 (Albert Kyle, Anna Obizhaeva, 2016; checked on 13 years of Brazilian quotes, [rulebook](decision_rules.md), line 12b).

## What the field measured
| Who | What | Number | Read? |
|---|---|---|---|
| Abe de Jong, Leonard Rosenthal, Mathijs van Dijk, 2009 ([paper](https://static1.squarespace.com/static/531afe04e4b0b17f973f5962/t/531c9a1ae4b02c4ce2608a11/1394383386027/de+Jong%2C+van+Dijk+%26+Rosenthal+-+The+risk+and+return+of+arbitrage+in+dual-listed+companies+RoF.pdf)) | twelve twins, 1980-2002; long cheap, short dear; in at 10%, out at 5%, a year at most | after costs 14.2% a year while invested; abnormal 0.718% a month, 0.382% with one more day of delay | read |
| Ingolf Dittmann, 1998, published 2001 ([paper](https://www.econstor.eu/bitstream/10419/77326/2/1998-40.pdf)) | ten German companies with voting and non-voting shares; **never sells short:** always the class that is cheap by a rule learned on the first years, 1% a change | on the weeks kept aside, WMF +12.7% (333 weeks, 15 changes) against −30.4% for the better of the two classes held; Dyckerhoff +29.3% (227 weeks, 14 changes) against −15.8%; a wider band did less well (−9.3% and +12.2%) | read |
| Jörg Breitung, Christian Wulff, 2001 ([abstract](https://ideas.repec.org/a/bla/germec/v2y2001i4p419-434.html)) | German voting and non-voting shares | little evidence that a wide gap comes back faster, in proportion, than a narrow one | abstract |
| John Paul Broussard, Mika Vaihekoski, draft of 2010 ([paper](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2011-Braga/papers/0345.pdf)) | Finland 1988-2004, pairs by distance, more than half of them two shares of one company; out at two standard deviations | 4.465% a month the same day, 1.171% a day later; costs "left for future research" | read (draft) |
| Carl Westerberg, Fabian Zetterberg, 2024 ([thesis](https://www.diva-portal.org/smash/get/diva2:1868382/FULLTEXT01.pdf)) | 24 Swedish pairs A and B, 2003-2023, before costs | the six pairs a small investor can sell short: 9.46% in 21 years in all; the others 2,175% on average, stale prices in my reading | read |
| Paul Schultz, Sophie Shive, 2010 ([abstract](https://ideas.repec.org/a/eee/jfinec/v98y2010i3p524-549.html)) | American pairs | "appears to create abnormal profits after transactions costs" | abstract |
| Fabio Braggion, Mariassunta Giannetti, 2017 ([paper](https://www.ecgi.global/sites/default/files/2026-10/fin-375-2013_changing_corporate_governance_norms_evidence_from_dual_class.pdf), table 7) | British shares with and without votes, 1955-1970, 191 months | per point of premium, the voting class earns 0.082 less a month over the next quarter (error 0.020): the premium closes by about a twelfth a month | table read |
| Lee Woo-baek (이우백), about 2009 ([paper](https://kasba.or.kr/uploads/papers/NODE06081478.pdf), table 6) | 90 Korean pairs, 2000-2007, daily, five lags | the preference share takes back 0.6% of the gap a day, the ordinary one 0.3% the other way; about 0.27 of the 0.9 is the known bias of such a regression (from memory) | table read |
| Sujung Choi (최수정), 2024 ([paper](https://koreascience.kr/article/JAKO202426857763427.page), table 4) | 107 Korean preference shares, 2009-2023 | the five lags of the gap add up to 0.05% a day; "effective for one day" | read |
| John Paul Broussard, Mika Vaihekoski, 2022 ([paper](https://njb.fi/wp-content/uploads/2022/05/2_Broussard_Vaihekoski_1-22.pdf)) | Finnish gaps 1982-2018 | from 1993 "clearly lower and more stable" | parts |
| Hang Seng Indexes, live since 22 July 2013 ([factsheet](https://www.hsi.com.hk/static/uploads/contents/en/dl_centre/factsheets/hscahsie.pdf), [note of 2021](https://www.hsi.com.hk/content/dam/wpb/hsil/en_hk/blog/content/20210914T000000.pdf)) | 163 Chinese companies listed in Shanghai or Shenzhen (A) and Hong Kong (H); each month the index moves to the cheaper class when the price ratio leaves 0.97 to 1.03: **parity as the habit, nothing learned** | 22 December 2021 to 30 September 2026, dollars, no dividend, no cost: +28.3%; the same companies in both classes by size +13.7%, H alone +26.3%, A alone +15.5% (probably counted in yuan). Against both classes +1.1 bp a day (error 1.4) | read; levels from the chart of [its page](https://www.hsi.com.hk/en-hk/indexes/all-indexes/index-details/?seriesCode=hscahsi) |

Who gains without ever selling short? Dittmann, on two companies (above), and the Hong Kong index, for a rule whose habit is fixed at parity: the A shares have cost 20 to 40% more than the H shares since 2015 (note of 2021), so it holds H nearly all the time and earned what H earned. A habit that is learned is what makes it a strategy.

## What R581 taught (2020 to September 2026, read once)
- **The gap comes back** in 87% of 52 pairs over 20 days, a tenth of the distance; half of it takes six to eleven months.
- **The yardstick decides.** Against half of each class +1.83 bp a day net (error 0.69). Against the class that is easier to trade, the natural one to own, +0.67 (0.91). A place earns something there only while it holds the rare class.
- **The pay is at the far end, not at the very end.** Seen from the liquid share, since 2020, the rare one earned 13 bp a day over the next month when it stood about 1,000 bp under its habit, nothing within 300 bp of it, and lost 11 a day under −1,600 (five pairs that kept falling). A round trip costs 127 bp in the middle pair.
- **The gap of a rare class can also jump for good reasons:** Kelly's voting share tripled in a day when a buyer took control, Gray's swung by thousands of bp in 2025 and 2026.

## What R582 and R583 taught (Brazil, the exchange's own bid and ask, read 2026-12-23)
- **Far under its habit, the rare share paid after costs:** +2.76 bp a day of a whole place out (error 0.76) on 1995-2002 and 2008 to September 2026; +4.27 (0.88) before costs above the average rare class. The gain falls all along the distance, from +17 bp a day at −2,700 bp to −7 at +3,100.
- **Read both quotes before sending the orders.** Decided the evening before with one price on the pair: +2.95 (0.72). Traded at any price: +1.92 (0.84), the word falls to UNDECIDED, and on 1995 to 2019 nothing shows (+0.71, 1.04). Quotes in these shares can be 1,000 bp apart. A price on each order apart was not tested.
- **Mostly in shares that trade little:** above 1 million reais a day for the rare class, +0.98 (0.90) only. A third of the sum comes from days when a gap jumped by more than 1,500 bp. The rare class was a preference share in a fifth of the calls, and these made 37% of the sum (+9.46, 2.64); the votes +1.94 (0.80).
- **Memory of the habit.** On 2020 to 2026, years nobody had opened, the mean of three windows (125, 250, 500 closes) made +5.47 (1.03), never forgetting +1.87 (0.64), no more than the average rare share. On Brazil's older years never forgetting was ahead, unproven. One window at a time the order also turns over between the two periods: no single window is the good one.
  The formula of the best memory, N = √(3·(2·T·X + E)/P) closes (P: variance a day of what stays for good; X, T: variance and mean life of what comes back; E: noise of the quotes), does not tell which one earns more.
- **Cut the place when the gap moves a lot** (300 bp ÷ its usual move in 20 closes): one place of 2,000 € fell behind the common shares by 218% of its size at the worst in Brazil when never cut, 53% when cut; on the owner's pairs 65% and 19%.
- **Left for 2,000 €:** on the owner's pairs, in sample, +1.7% a year on top of the shares with five places of 400 € (error 0.6), +3.2% with two of 1,000 € (1.1), in 2 to 3 calls a year. **The number of chances is the limit:** since 2020, 6 calls a year on 56 pairs, 21 in Brazil.

## What R585 taught (Korea, preference shares, guessed quotes, read 2026-12-24)
- **UNDECIDED:** +2.70 bp a day of a whole place out (error 2.36) on July 2020 to September 2026. Six years above zero, then −7.7 a day in 2026.
- **The pairs are not independent bets there.** One move common to all preference shares makes 84% of the noise; in Brazil 1 to 13%. Before costs the rule beat the average rare share by +5.83 (1.07), every year.
- **A Korean preference share is a lottery ticket:** crazes at the daily limit, and a slow bleeding between them. The rule and the average share get the same crazes; the rule stays out of the bleeding.
- **The two memories tie there** (−0.03, error 1.14). How the order is passed was not tested: the quotes are guessed.
- Critic, second program, facts on the lines that died: [room page](../reviews/room_20261222/twin_critic_and_second_program.md), sections 3 to 5.

## What a buyer with cash gets, and why there is no paper lane (R584 stopped before its freeze, 2026-12-24)
- **The speed of a gap is not the buyer's gain.** The paper lane was to be judged on the part of its distance a rare share takes back a day by itself, 85 Korean pairs, July 2020 to September 2026: 0.52% (error 0.08), told in two years with two chances out of three (made-up worlds, program not kept). A critic split it: on the shares above their habit alone 1.91% (0.18), on those under it −0.33% (0.16) ([output](../../experiments/twin_twice_v1/results/cash.txt)). It comes from the dear shares, which fall, and nobody here can sell them short.

| Korea, move of the rare share above the market, bp a day (error) | as it is | each day counted for 300 bp at most |
|---|---:|---:|
| 1,500 bp or more above its habit | −27.5 (7.4) | −39.7 (2.8) |
| within 800 bp of it | +2.2 (1.6) | −5.3 (1.3) |
| 800 to 1,500 bp under | +10.1 (2.8) | −3.9 (1.7) |
| 1,500 bp or more under | +6.4 (4.1) | −12.8 (2.0) |
| **held by the rule (cheap twice, until the habit)** | **+7.5 (2.0), costs 2.1** | −3.0 (1.3) |

- **The whole gain of a buyer is in days above 300 bp.** 210 calls of 400 €, 106 days each: +578 bp a call above the market after costs, middle +69, 53% above zero, worst −9,571, best +15,229; without the ten best +148.
- **Paper cannot prove it in time:** if the gain is as large as on these years, 4 years for an even chance to see it at two errors, 7 for four chances out of five; at half the size 14 and 28 (with the noise of 2020-2026, days independent, every call taken). The money gate would refuse it anyway: 55% winners asked, 40% of loss at most, and one call fell 9,571 bp behind the market.
- So nothing was frozen, and no Korean price after 2026-09-30 was opened. It opens again with a lower custody fee in Brazil, a larger capital, or the owner's yes to the one-input money rule (RULE1).
- What a holder should know all the same: a rare share far above its habit gives back 27 bp a day. Who owns one sells it then.

## What R587 taught (Warsaw, new shares quoted apart, a gap closed by a date, read 2026-12-24)
- **UNDECIDED twice** ([findings](../../experiments/new_shares_v1/FINDINGS.md)): +261 bp a call (164) from the first gap of 3%, −27 (45) on the last day. A known date did not make the gap a gain for a buyer with cash.
- **A date closes the gap, it does not say which side moves.** Of a gap of 300 bp or more on the last day but one, the middle event gives the new share 12%, the rest is the ordinary share's fall. One company alone moves the average from 25% to 48%.
- **The part paid to a buyer with cash, family by family** (all after the reads): Warsaw, 12 to 48% on the last day; Korea's rare shares far under their habit, nothing without their jumps; Brazil's, about half on the shares read first, all of it on those of R586. Nobody pays for the dear side's mistake to someone who holds only cash.
- **So the next gap is chosen by its anchor:** the other price must be one that cannot come down to meet it, cash promised by a contract or a market far larger than the line itself.

## Data and access
- **Brazil:** the exchange's yearly files since 1986, free, bid and ask of the close, dead companies included (`scripts/run_twin_brazil.py fetch`). Interactive Brokers opened the market on 2025-12-11: 0.07% a trade, and a monthly fee that its pages do not agree on: 5 dollars on the Irish branch's [price list](https://www.interactivebrokers.ie/en/pricing/other-fees.php), 20 on a [help page](https://www.interactivebrokers.co.uk/support/faq/content/trade-stocks-b3-brasil-bolsa-1187290199).
  That is 53 or 211 € a year: too much for 2,000 €, 0.5 or 2.1% of 10,000 €.
  Its public list of Brazilian shares (397 codes, read 2026-12-24) lacks part of the rare ones: 8 of the 34 that R582's rule could have chosen since July 2026, 10 of the 24 smaller ones. On years already read the rule of R586 makes a third to a half of its number with the listed ones ([count](../../experiments/twin_twice_v1/results/access.txt)).
- **Korea:** 114 preference shares listed, 79 of them under their ordinary share, by 41% on average ([Asia Business Daily, September 2026](https://view.asiae.co.kr/en/article/2026091616445516646)). Interactive Brokers opened it on 2026-05-07 ([release](https://www.interactivebrokers.ie/en/general/about/mediaRelations/5-7-26.php)): preference shares allowed, no short sale; a purchase converts the cash itself, and the won of a sale stay to pay the next one, so a change inside Korea converts nothing ([help page](https://www.interactivebrokers.co.uk/support/faq/content/trade-stocks-korea-stock-exchange-28216713)).
  0.06% a trade, 4,000 won at least (2.60 €), custody 0.019% a year and no monthly fee on the same price list. Tax of 0.20% on each sale in 2026 ([EY](https://taxnews.ey.com/news/2026-0126-korea-enacts-2026-tax-reform-bill)). A call costs 144 bp of a place of 1,000 €, 300 bp of one of 400 €, before the spreads.
  Prices: [aikstockdata.com](https://aikstockdata.com) gives each share's daily close, high, low and volume, about 1,700 days to today, free, no account, licence for non-profit use with the source named; no bid and ask. The exchange's own site and the state's portal need an account.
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
| a2. The rare class only when it is far under its habit (800 bp), against the most traded share | **done, R582 in Brazil:** PAYS after costs with a price on the order, mostly in shares that trade little |
| a3. The same with a habit that never forgets | **done, R583:** PAYS, but 3.60 bp a day (error 1.10) less than the habit that learns on the same new years |
| a2b. The rare share only when it is under its habit **and** under the ordinary share, five whole places bought with cash, held until the distance is gone | **done, R586 (TWIN8), on Brazilian shares nobody had looked at** (1990-1993, and those that trade 15,000 to 100,000 reais a day since 1995): PAYS, +2.49 (0.85) of all the money; +2.39 (1.17) above the market for a buyer with cash, 1995-2026 |
| a2c. In and out by the move the memory law expects, instead of a fixed 800 bp | not started |
| a4. a2 and a3 side by side on paper: the owner's pairs at the bid and ask of the day, Brazil and Korea from their files | **stopped before the freeze, TWIN4, R584:** paper cannot prove a cash buyer's gain in time (section above) |
| a5. a2 in Korea, 85 pairs, July 2020 to September 2026 | **done, R585:** UNDECIDED, +2.70 (2.36) |
| a6. a2 between Shanghai or Shenzhen and Hong Kong, 163 companies | **blocked for data (TWIN6), 2026-12-24:** a fresh market of the same kind, both classes traded a lot, broker open, but no source found that lets a program collect the prices: Shanghai's and Shenzhen's come with doubtful rights, Hong Kong's from sites whose terms or robots.txt forbid it. Hong Kong's index shows the version that learns nothing |
| b. The dear class sold short: twice the gain, the company's risk gone, a loan to pay | not started; needs the cost of borrowing by line |
| c. Orders that wait inside the spread instead of paying it | not started; needs a venue with a book (Xetra, Stockholm) |
| d. Classes about to merge: the discount, the vote, the date | not started; five cases found since 2013, one a year at most |
| e. Holding companies against what they hold | not started, TWIN7: eight solid names with their ratios ([room page](../reviews/room_20261222/twin_critic_and_second_program.md), section 6); the gap has reasons of its own (debt, costs) |
