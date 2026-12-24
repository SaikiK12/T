# The twin-price tests read again by others: R582 and R583 (2026-12-23), R585 (2026-12-24), and two scouts' reports

Two Sonnet agents, neither of which wrote the test. One had the protocol and the prices and wrote its own program; the other compared the two result pages with their files. The critic's points were checked on the source before the pages were changed. The second program's numbers are its own report; I ran again only the order at any price and the line without Telebras.

## 1. The second program (its own words, shortened)
- **With its own reading of the words:** +2.17 bp a day of a whole place out (0.87), 438 calls; first look +0.90 (1.05); 2020-2026 alone +5.32 (1.37); never forgets, 2020-2026, +1.81 (0.59), 85 calls.
- **With the code's reading of each open sentence, one after another:** 434 calls of 434 the same, 432 within 1 bp, +2.758 (0.765); without the right days 2.345 (0.789); never forgets +1.87 (0.60), 79 calls.

| Sentence left open (its reading, then the code's) | Net after | Move |
|---|---:|---:|
| the cost and "half of it pays" tested at the close of t − 1, then on the quotes of the day of the trade | 2.95 | +0.79 |
| swing: middle size of a 20-close move, then root of the mean square | 2.66 | −0.29 |
| windows in market days, then in closes on which both classes traded, habit from 112 closes, ten days old at most | 2.81 | +0.14 |
| usual way back over 20 days, then over 125 days with two quotes, today left out | 2.80 | −0.01 |
| worth held inside the quotes only with both, then with one; 63 traded days together, then for each class | 2.80 | 0.00 |
| a dead share closed at each class's last price, then on the last common day | 2.76 | −0.04 |
| 60 days or 61; several classes of one company: the furthest, then the best surplus | 2.76 | 0.00 |

- **Taken back alone from the code's version, the first line gives +1.97 (0.84), and +1.56 (0.88) without the right days: UNDECIDED.** Verified with my own code: +1.92 (0.84) and +1.52 (0.87) when the order is decided the evening before and traded at any price; PAYS with a price or a ceiling on it (`experiments/twin_brazil_v1/results/fills.txt`).
- **The thirty calls that weigh most:** 26 could have been done; ELPL 2008 doubtful (6,000 reais traded on the day of the way out); not GETI4 2002 (neither traded nor bid at the end), TCSL 2010-11 (no quotes at the end), ALPA 2013 (the place larger than the day's trade).
- **Look-ahead:** none in the habit, the swing, the usual cost, the most traded class or the trade floor. Telebras 1998: the break-up is not followed; without that line +2.70 (0.78) (my run).
- **Not checked by it:** the files against the exchange's originals, the five-place and late lines, the worlds, the news behind the jumps.

## 2. The critic (about 300 numbers compared; all match to rounding except those below)
| Point | What was wrong | Done |
|---|---|---|
| B1 | "2020 to 2026, years nobody here had opened": R583 had read them one minute before | rewritten |
| B2 | the window 2003-2007 left out of the memory table, where never forgetting was ahead (+1.05, 1.22) | row added, and the 25 ordinary pairs |
| B3 | "the owner's two windows share the years of the third line": only the last one does | rewritten |
| B4 | "6 calls a year on 56 pairs" holds since 2020 only | dated, here and in the dossier |
| B5 | calls written as changes: a call is two changes, four orders | "calls" everywhere |
| B6 | "a memory of six months to two years": only the mean of three windows was tested, and single windows disagree between periods | rewritten in the page, the rulebook and the dossier; single windows computed on 2020-2026 |
| B7 | the headline showed the best of eight sizes on the owner's pairs | five places first, the others beside it, named as such |
| B8 | the skew of the calls (−0.7) hidden behind that of the days (−0.1) | both given |
| B9 | the split between votes and preference shares, and the bands above 1 million, left out | added |
| T1-T12 | 27 years, not thirty; +5.34 beside 51%; the chance floor of the weaker number (26%); +5.16 saved to a file; the loss of EUCA3; the curve of the long memory; the holder's lines; six best and worst calls; the three moves near a tripling; offers for one class; "−218%" explained; capacity marked as assumed | all done |

Eight of the nine blocking points leaned towards a cleaner story than the files.

## 3. R585 (Korea), before the freeze (2026-12-24)
- **The second program,** by the same agent as in section 1, so not blind, from the protocol's words on made-up prices: 315 calls of 315 the same, −2.416 (0.811) both. It named sixteen sentences with two readings; none moved the number by more than 0.31. They were settled in the page.
- **After the read,** the same program on the real prices: 335 calls, +2.704 (2.356), 16,343 place-days, as in the frozen run.
- **The critic** (Sonnet), two points to stop for: 1.1 bp a day for the dead shares may be too little, since a share that collapses is what the rule buys (the word is now printed again with 3.3); no order was written and the evening-before way was not read (both added). It also found that a line of the list of failures said the reverse of `count.txt` (Korea has more jumps than Brazil, not fewer), and nineteen changes of the code that no test saw; tests were added, 58 changes of 58 are now caught.

## 4. R585, after the read: the critic on the findings page (2026-12-24)
The numbers matched their files. The story did not. Each point below was computed again by me (`experiments/twin_korea_v1/results/after.txt`, part 6).

| Point | What the first version said | What the data say |
|---|---|---|
| B1 | the gain is a gain of crazes, so the payer is known: the crowd | the average preference share gets the same jumps (+4.73 a day against +4.72); the choice earns on the other days (+5.83, 0.97), where the average share bleeds 5.20 a day |
| B2 | the rule sells on the first close off the limit | it did so 2 times in 84; it leaves when the middle one of five closes is back at the habit |
| B3 | 2,000 € beside cash | the gain is over ordinary shares already owned: an addition, not another use of cash |
| B4 | not said | 52 calls closed within five days of an upper-limit close made 104% of the net |
| B5 | UNDECIDED was forecast for the first reason in the list of failures | the forecast came from the power; the list is something else |
| F1-F11 | 13,150 won taken as a start (one odd print); "falls all the way"; "nearly the same speed everywhere"; one of two pooled sums shown | corrected |

All the points leaned towards a cleaner story than the files, as in section 2.

## 5. Korean preference shares, facts (a Sonnet reader, 2026-12-23; p: page opened, s: search summary only)
- **Lines that died, 2020 to September 2026.** Expelled for too few shares after seven days of trading without a daily limit: Shinwon, KG Steel, Dongyang 3rd B on 2022-07-15 ([p](https://www.bizhankook.com/bk/article/24939)); Samsung Heavy, SK Networks on 2023-07-17 ([p](https://dealsite.co.kr/articles/106779)), DB HiTek, Hyundai BNG Steel, Heungkuk Fire 2nd B in the same batch ([p](https://www.bizhankook.com/bk/article/25787)); Hanwha 1st on 2025-07-15 ([p](https://www.newstomato.com/ReadNews.aspx?no=1268947)).
  Bought back or turned into ordinary shares: SsangYong Cement 2020 (offer 15,500 won, the rest cancelled at 9,297, [p](https://www.newstomato.com/ReadNews.aspx?no=1001023)), Lutronic 3rd C 2023 (s), Hanwha 3rd 2024, Samyang Holdings 2025 ([p](https://dealsite.co.kr/articles/147531)). The reader thinks the list 50 to 70% complete.
- **Rules.** Expelled under 100,000 shares or 1 billion won from October 2021, under 200,000 or 2 billion from October 2022, if it lasts two half-years. Under 500,000 shares: one auction every 30 minutes, always, since 2020-09-28. More than 50% above its ordinary share: three days of auctions, renewable, since 2020-12-07 ([p](https://www.kcmi.re.kr/kcmifile/webzine_content/weekly_jedo/5566/webzinepdf_5566.pdf)). No short sales from November 2023 to March 2025 ([p](https://fsc.go.kr/eng/pr010101/84220)).
- **Laws:** directors' duty to all shareholders in force 2025-07-22 (s); own shares to be cancelled within a year, in force 2026-03-06 ([p](https://www.lawtimes.co.kr/news/articleViewAmp.html?idxno=217411)).
- **Papers:** Jong-Bom Chay, Pan-Soo Moon, 2005; Gi-Seok Nam, Chae-Chang Im, 2009; Kee Chung, Jeong-Kuk Kim, 1999 (s); Heejin Yang, Doowon Ryu, 2021; Sujung Choi, 2024 (speed of return to December 2023). None gives a trading rule after costs.

## 6. Holding companies against the listed shares they own (a Sonnet scout, 2026-12-23), for TWIN7
Shares of the asset behind one share of the holding, from the companies' files unless said:

| Holding | Asset | Shares of the asset per share | Part of its value | Debt |
|---|---|---:|---|---|
| Compagnie de l'Odet | Bolloré | 304; about 408 when Bolloré's own stake in Odet is seen through | main one, share assumed | not read |
| Porsche SE, preference | Volkswagen + Porsche AG | 0.52 + 0.37 (share counts assumed) | 73% + 24% | 5.1 billion € |
| KBC Ancora | KBC | 1.0066 (summary) | assumed all | none |
| Financière de Tubize | UCB | 1.585 | about all | none at the end of 2025 |
| Solvac | Solvay + Syensqo | 1.526 of each, since December 2023 | about all | 150 million; registered shares, to check |
| Burelle | OPmobility | about 49.8 | 71 to 75% | inside its value |
| Prosus | Tencent | 0.99 | 69% | 7.1 billion $ |
| Naspers | Prosus | 1.21 | 97% | none |
| Christian Dior | LVMH | about 1.16 | about all | ending: tender at 95% of the value filed in January 2027 (summary) |

- Heineken Holding is already among the owner's 56 pairs. Exor, Industrivärden and Aker own too many things. Viohalco, Wilhelmsen, VIEL, Jardine, Vivendi: share of value not established.
- **Lost for good:** Rallye with Casino (2024), WCM with Klöckner (2006). Both had debt at the holding: screen on it.
- **Papers:** Owen Lamont, Richard Thaler, 2003; Mark Mitchell, Todd Pulvino, Erik Stafford, 2002 (82 negative stubs, 30% lose the link before closing); Bradford Cornell, Qiao Liu, 2001; Martin Eling, Frank Schuhmacher, 2005; An Rommens, Marc Deloof, Marc Jegers, 2004; René-Ojas Woltering, Christian Weis, Steffen Sebastian, Felix Schindler, 2017 (property companies, 10% a year before costs, 2005-2014). No study of a rule after its publication, none in Europe after costs.
- Some of the holdings' own reports print their discount from 2021 to 2026: not to be opened before a protocol.
