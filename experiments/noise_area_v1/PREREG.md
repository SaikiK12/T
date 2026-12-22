# PREREG: noise_area_v1 (R572). A published same-day trend rule, on the months and markets nobody here has opened

Written 2026-12-22, before any of the files read below was opened. Runner: `scripts/run_noise_area.py --frozen`. One trial, two decisions.

## 0. What is already known
- **The rule:** Zarattini, Aziz and Barbon, "Beat the Market" (Swiss Finance Institute 24-97, version of February 2025), read in full with the
  authors' own code. S&P 500 fund, 2007 to 2024: Sharpe 1.33 net at 0.0045 $ a share, skew +1.2.
- **Seen here (M587):** free one-minute bid quotes (HistData.com), S&P 500 and Nasdaq 100, 2011 to December 2024. On the S&P 500, the authors' market, the months match their
  table (correlation 0.94 on 161 months, mean 1.39% against 1.52%). With the rule of section 2, both indices in equal parts: **Sharpe 0.91, 4.7 bp of capital a day at 1x, 3.1 at 2x,
  1.5 at 3x** (idle cash counted at zero; a three-month bill pays 1.2), 28% of days up, daily skew 2.1, worst month −7.8%, best +11.9%, the best month 8% of the total. By year: +20,
  +21, −8, +9, +9, −12, −4, +39, +1, +20, +23, +21, +6, +14%.
- **Two faults of the source.** Its clock is New York's to 2018, then a broker's server on European summer time, an hour off in March and around the end of October; the runner reads it so,
  and refuses to start if the opening bursts of 2025 and 2026 do not agree. March to July 2023 are holes: those months are absent (2 have one session), and
  the first sessions of August use the averages of February.
- **What pays it** (`docs/methods/same_day_trend.md`): a book that holds the day's move earns half of (the day's move squared less the sum of its half-hours squared). In units of past
  volatility that ratio is 1.13 on both indices, for 1.04 and 1.02 needed.
- **Published, not seen here:** the authors' answer 13 gives Sharpe ratios on 12 equity index futures to September 2024, eight with their names hidden (0.16 to 1.09,
  mean 0.66, costs not stated). The DAX and the FTSE are probably among them. So the decision on the other markets is mostly a replication on markets the lab has not opened, not
  on fresh time; only the months after September 2024 are fresh for both.
- **The lab's nearest rows:** M212 (last half hour) and M213 (opening-range breakout), blocked since October for want of minute prices; R203, the
  same family on Bitcoin, net negative; R528, the last hour of the S&P 500 future, +0.8 bp a day after 1 bp, t 0.8.

## 1. Question and mechanism
Does an index that leaves the range usual for that time of day go on until the close, by enough to pay a small account's costs, after the paper came out and on other
markets? **Assumed mechanism:** those who bet on a return close with a loss all through a day that travels, and dealers short options and leveraged funds trade
with the move. On the seen years the gain is spread over the day (the last hour gives 2.2 of the 6.1 bp a day, gross, on the S&P 500), so the close is not the main source. Opposite: the published
years were the good ones, and the crowd that read the paper now pays for the move. **Barrier:** none; anyone can run it. That is the main reason for doubt.

## 2. The rule (the authors' numbers, not refitted)
- sigma(minute) = mean over the last 14 sessions of |price ÷ open − 1| at that minute. Upper band = max(open, last close) × (1 + sigma); lower band =
  min(open, last close) × (1 − sigma).
- Every 30 minutes, from 30 minutes after the open to 30 minutes before the end: long above the upper band and the day's average price; short below the lower band and
  the average price; flat otherwise. Out at the end of the session, never a night.
- Size = min(4, 2% ÷ volatility of the last 14 daily returns) of the capital. One market's result does not change another's; the book is the plain mean of the markets open that day.
- **Changes from the authors' code, all kept from M587:** the files hold no volume, so the average price is weighted by time; the volatility uses the last 14 days up to yesterday
  (their code stops a day earlier); no dividend is taken off yesterday's close (an index has none); and an order decided on a minute's last price is
  filled at the **next** minute's last price (what a person or a slow program gets). On the seen years that minute takes the Sharpe from 1.15 to 0.91.
- **Sessions** (local clock): 9:30 to 16:00 New York; 9:00 to 17:30 Frankfurt; 8:00 to 16:30 London. A day with a hole of more than 15 minutes is left out; so are half days.
- **Cost of one fill at 1x:** half the live spread at FTMO (its symbols page, 2026-12-22, 12:20 UTC, before New York opens): S&P 500 0.41 bp, Nasdaq 0.32, DAX 0.22, FTSE 0.30. No commission on
  indices there. On the seen years the rule breaks even at 1.3 bp a fill (S&P 500) and 1.7 (Nasdaq). At a size of 4 no margin rule was checked.
- **The Nikkei is out of the decision:** its fill costs 0.83 bp, more than half of what the rule can pay. It is reported.

## 3. What is read, once
| Read | Sessions | Seen before? |
|---|---|---|
| S&P 500 and Nasdaq 100, February 2025 to September 2026 | about 415 | by nobody here; after the paper |
| DAX and FTSE, January 2011 to September 2026 | about 3,800 | not here; probably in the authors' hidden table until September 2024 |

The DAX, FTSE and Nikkei files of 2010 to 2024 were downloaded and only their clock, ranges and holes were checked (no return, no sign). January 2025, in the authors' table, is in neither read.
The line of February 2025 is the date of the version read; the first version is of 2024 and the futures table stops in September 2024. The 2025 and 2026 files of every market are fetched after the freeze.
October to December 2026 stay unread.

## 4. Decision (t on monthly sums, at 1x unless said)
- **Other markets** (DAX and FTSE together): **PASS** if t is at or above the two-sided 5% critical value (about 1.97) and the mean at 2x is above zero; **REVERSED** if t is at or below minus that value; otherwise **NULL**.
- **After the paper** (S&P 500 and Nasdaq together): 20 months cannot prove a Sharpe of 1. So the read is a likelihood ratio between "the seen Sharpe, 0.91" and "zero":
  LR = exp(d·t − d²÷2) with d = 0.91 × √years. **SUPPORTS** at 3 or more, **AGAINST** at one third or less, otherwise **SILENT**.
  The seen Sharpe is a favorable one, so the same ratio is printed for half of it; that one decides nothing.
- **A paper lane is opened** only if the first is PASS, the second is not AGAINST and the mean after the paper is above zero. No money either way.
- No variant follows. A NULL closes this rule at these costs, not same-day trend in general.

## 5. Power, from the seen months of the US indices (drawn 20,000 times; the other markets are assumed to have the same spread of months and fills)
| True Sharpe at 1x | −0.4 | −0.2 | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|---|
| Other markets: PASS | 0% | 0% | 3% | 12% | 35% | 67% | 89% | 98% |
| After the paper: SUPPORTS / AGAINST | 2 / 57 | 4 / 47 | 7 / 37 | 11 / 27 | 17 / 19 | 23 / 13 | 32 / 8 | 41 / 5 |

**Blind zones:** a true Sharpe of 0.3 is missed three times in four on the other markets; the second read is silent more than half of the time whatever the truth; months are drawn as independent; a loss larger than any seen is
not in the draw.

## 6. Forecast
F570, other markets PASS: **0.22**. The authors' hidden mean (0.66) less costs (about 0.2) and less the late minute (0.2) leaves about 0.3 a market, 0.35 for the two; the family's
base rates are 0 of 20 (charts) and 15% (calendar). F571, after the paper SUPPORTS: **0.20**. F572, after the paper AGAINST: **0.25**.

## 7. Reported, not decided
Each market alone; by year; no delay and five minutes; 1x, 2x, 3x; both markets since October 2024; the Nikkei; days and months up, skew, worst day and month, best month's share; the
break-even in bp a fill. Then, on the daily results: what an FTMO ticket would have returned under its real daily and total loss limits (`scripts/prop_ticket.py`).

## 8. It failed because…
1. the paper's readers crowded it out; 2. Frankfurt and London do not close at the hour that forces the hedges: their afternoon follows New York; 3. free quotes are bid
prices from one broker, whose spread widens at the open and in panics, when the rule trades most; 4. one storm (a few weeks) carries the 20 months; 5. my late minute takes what was left.

## 9. Why this one, now
| Candidate | P | Value if true (assumed) | Hours |
|---|---|---|---|
| This rule (PROP3) | 0.2 | 300 to 700 € a year on 2,000 €, or a prop ticket with an edge | 2 |
| Age of the venue, not of the contract (EARLY2) | 0.15 | 50 to 150 € a year | 4, one venue at a time |
| Formulas of regret and pride on shares | 0.1 | 50 to 200 € a year | 8 and a data set |

## 10. Frozen with this page
Read by a Haiku critic before the freeze (six blocking points, all applied: the clock, the holes, the wording of what was seen, the changes from the authors' code, the shrunk
alternative). 24 tests, all computed by hand or on built sessions; 34 one-line errors put in the runner, all caught but one that changes nothing. sha256:
- `scripts/run_noise_area.py` a60c32ebf978c389447c0273347a360be99969d9df23faca9e5080c781266e3d
- `tests/test_noise_area.py` 30ded890128423f1d9f2ce63f8f409bbf9e27a0005814261327ad50f155dd100
