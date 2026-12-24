# R590 / M618 `leaders_fresh_v1`: do the day's leaders keep leading after the New York open on the hundred names the rule never read?

Question of the owner (2026-12-24 15:11): « ce qui pourrait être le plus judicieux à faire en ce moment… avec des frais qui sont hyper bas. Et au
final, qu'est-ce qui marcherait ». R589 showed that low fees are not enough: the gain must still be there. This is the lab's strongest idea killed by fees.

## What is known before this page (all read on the 50 most traded names)
- **R300** ([findings](../intrars_v1/FINDINGS.md), M318, after Linda Raschke): at 10:00 New York, long the 3 names that rose most since 00:00 UTC, short the 3 that fell
  most, closed at 24:00 UTC. Best of 24 books on 2021-2023. Before costs +68.6 bp a day, then +72.7 on 2024 to September 2026; NULL at 8.5 bp a side (34 a day).
- **R392** read it on 2020, closed to every other test: +120.2 before costs, t 3.04 after them: missed its bar (p 0.0012 for 0.001).
- Its paper lanes R371 (Binance, MEXC) and R457 (Lighter, Hyperliquid) run since 10-29 and 11-12: not opened here.
- **Rebuilt today with a new program** (`results/seen.txt`): same gain within 1 bp on 95% of days, correlation 0.997. At Lighter's cost line (10 bp a day): +62.5 net
  (t 3.6), above zero every year; filled one hour later +63.9; a second program written from this page alone finds +71.8 before costs for +72.6, the same picks on 99.4% of days; +110 before costs on the third of days when leaders and laggards are far apart, +25 on the third when they are close.
- 32 faults planted one at a time in a copy of the program: the 12 tests see them all.
- Page search of 2026-12-24 ("relative strength", "New York"): no test of this rule on names under the 50th. A web search found no study of the same thing: bitcoin alone has
  one (Dehua Shen, Andrew Urquhart, Pengfei Wang, 2022, "Bitcoin intraday time series momentum", seen as a search summary only).
- **The mechanism is assumed:** American buyers arrive and buy what has already risen that day (attention), and holders of the weakest give up. No record shows it.

**Why this test.** Waiting for paper takes 500 days. The names ranked 51 to 150 are new to the rule: if it is a habit of traders and not an accident of 50 names, it must be there too.
They share their days with the 50 names, and the rule was picked on 2021-2023: so this is new evidence in names, not in time.

## The rule (`scripts/run_leaders.py`; nothing chosen here, all of it is R300's)
- **Data:** hourly closes, dollar volumes and funding of 862 Binance perpetuals, dead ones included, as held in `data/klines_1h`, `data/klines_1h_fresh`, `data/fundingRate`; 2021-01-04 to
  2026-09-30. 2020 enters no figure, not even a volume (reserved). New York days when the NYSE is open by R300's calendar (which keeps 9 January 2025, a day of mourning when it was shut).
- **Names:** at 10:00 New York, names that traded in the last hour are ranked by their dollar volume of the last 720 hours (from 2021-01-01 on: fewer in January 2021). Group A: ranks 51 to 100. Group B: ranks 101 to 150. In each,
  names that also traded in the hour before 00:00 UTC; at least 30, or no book that day. Contracts on shares and metals that Binance lists since 2025 are names like the others, as in R300.
- **Book of a group:** long the 3 largest moves from the last close before 00:00 UTC to the last close before 10:00 New York, short the 3 smallest, equal weights, one unit a side. Bought at that close, sold at the
  last traded close up to 24:00 UTC; funding settled in between is paid and received, to 24:00 even if a name stops trading before.
- **The money** is in two halves, A and B; all in one when only one has a book (counted before the freeze: B has none on 221 days, most of them in 2021).
- **Cost at Lighter:** four sides a day (in and out, long and short), each at bp = exp(9.36 − 0.458 ln(Binance dollars a day) + 0.32), the last term being half the variance of the points around the line, so that it gives the mean and
  not the middle cost; between 0.3 and 100 bp (`../zero_fee_book_v1/costs.csv`, column `mean_bp`: 166 names, 166 hourly books, 11 to 17 November 2026; a $1,000 market order; no commission). Nothing is added for a day's big
  movers: they cost 1.02 times their own mean (336 cases, hours the paper lane does not use: `results/cost_movers.txt`).

## The answer: every New York day, 2021-01-04 to 2026-09-30, read once
Mean gain a day of one unit long and one unit short, t with 5 lags:
- **PAYS:** net of cost and cash (1.21 bp), t ≥ 2.8, and above zero at twice the cost (cash not counted there).
- **REAL:** not PAYS, but before costs t ≥ 2.8: the effect exists outside its 50 names.
- **ABSENT:** the top of the 95% range before costs is under 36 bp, half of what the 50 names gave.
- **REVERSED:** before costs t ≤ −2.8. - **UNDECIDED:** the rest.

Also printed, no word attached: each group, years, to 2023 and from 2024 (years that had no part in choosing the rule), from July 2025, one hour late, thirds of days by the distance between leaders and
laggards (against the 250 days before), the gain that the 50-name book of the same day does not explain, and what the positions that moved by half or more, and the three largest names, make of the whole.
- REAL or PAYS says that the effect is there outside the 50 names; whether it says more than the 50 names' own days is read on the unexplained gain, and the results page opens with both.
- PAYS or REAL: the next page is an adaptive version (size by that distance and by each name's own cost), learned on the 50 names and judged on days not yet read. ABSENT: the rule is an accident of 50 names, and R457's prior falls. No money either way.

**Power** (`results/power.txt`; weeks of the seen book drawn at random, 30 bp of cost): if the gain is the same as on the 50 names, PAYS or REAL 95 to 99%; half of it, 25 to 36%; nothing, 0%, ABSENT 68 to 78%. The deviation is that of the 50 names; smaller names are probably noisier, so these are upper figures.

## It failed because…
1. In smaller names a jump comes back (thin books, last trades): the likeliest reason, and why the group B may show the opposite sign.
2. The names lose together with the 50: nothing new is learned (the last printed line tells).
3. Hourly closes are last trades: on a thin name, entering at the last trade flatters or hurts. The one-hour-late line is there for that (in winter it also carries the funding settled in that hour).
4. Many of these names are not on Lighter (170 of Binance's are, in November 2026: `costs.csv`), nor were they then: the cost is a line drawn through today's names, not a quote.
5. Shorts of small names could have been impossible or dear.
6. A share split changes the unit of a contract inside a day (KORU ×20.6 on 2026-07-15, CRWD ×3.9 on 2026-07-02, both before 10:00 New York: a wrong pick, not a false gain). Hourly jumps by two or more: 77 among all names
   in the window, looked at by size only.

## Forecast, written after the list above and before the freeze
Family xsec 14% (3 of 21). Lifted by one thing: the blind 2020 read. PAYS 0.12, REAL 0.25, UNDECIDED 0.38, ABSENT 0.20, REVERSED 0.05; before costs above zero from 2024 0.75; the
third of days with a large distance gains more than the third with a small one 0.65.
