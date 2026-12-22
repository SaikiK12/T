# FINDINGS: xfund_eea_fast (R510), look 1

**PASS at 30 scored days, by the frozen rule.** The Kraken + Hyperliquid carry book still collects its funding out of
sample, after measured book costs. By the money mapping (`docs/archive/december_decision_20261125.md` §2) this read
releases stake 1, a calibration, on two conditions that only the owner can meet: their Kraken account has EEA
derivatives, and the money is money of which losing half at once is acceptable. **The read was not blind** (see "What
could invalidate this"). It does not settle the level, and it does not show that the stake beats cash.

- **Read:** `scripts/read_xfund_eea_fast.py --look 1`, run by `claude-december-reads.yml` on 2026-12-19 15:12 UTC
  (`docs/reviews/december_reads/R510_2026-12-19.json`). The four frozen files still match the PREREG's hashes.
- **Window:** the 30 scored days 2026-11-20..2026-12-19 (29 on time, 1 late). The table below was computed on
  2026-12-22 with the same frozen `series()`, cut at those 30 days. Later days were not opened.
- **The rule:** Newey-West t (lag 5) of fund_book ≥ 2.5, and cumulative net_book > 0. Got **4.54** and **+1.19%**.

## Numbers (bp of total two-leg capital a day, at 1x; `docs/reviews/december_reads/R510_look1_table.txt`)
| Series | Mean, bp/day | %/yr | NW t (lag 5) | Cumulative | Positive days | Worst / best day | Skew |
|---|---|---|---|---|---|---|---|
| **fund_book (decides)** | **3.66** | 13.3 | **4.54** | +1.10% | 28 of 30 | −8.7 / +10.2 | −1.27 |
| **net_book (guard)** | **3.97** | 14.5 | 2.96 | **+1.19%** | 20 of 30 | −23.7 / +28.1 | −0.18 |
| net_book, measured costs doubled | 2.91 | 10.6 | 1.75 | +0.87% | 20 of 30 | −30.3 / +28.1 | −0.41 |
| Funding, before costs | 4.72 | 17.2 | 6.24 | +1.42% | 29 of 30 | −1.7 / +10.2 | −0.09 |
| Price legs and fill gap | 0.31 | 1.1 | 0.32 | +0.09% | 16 of 30 | −28.5 / +25.4 | −0.24 |

- **On 2,000 € at 1x (the lab's yield convention):** net 0.79 € a day (fund 0.73 €), against 0.23 € for cash (1.13
  bp). The stake itself is capped at $2,000, which is 1,869 € at 1.0699 (2026-12-22): multiply by 0.93.
- **With the final close charged, 3.38 bp a day (0.68 €; 12.3%/yr).** The 30 days pay the opening of the book (17.5 bp on
  day 1: 19 inherited pairs and one entry) and every later swap. They never pay for closing the 20 pairs still held. This
  line charges 17.5 bp once more, an assumption.
- **Against cash:** the net's excess has an NW t of 2.12, the fund_book's 3.14.
- **Largest day:** 24% of the net total. Without it the net is 3.13 bp a day. Thirty days hold no full calendar month,
  so there is no worst month and no best-month share.
- **Path:** lowest cumulative net −0.13%, maximum drawdown −0.25%. The kill switch (−3%) did not fire; the workflow still
  reported PASS on 2026-12-21 at 32 days (`status.json`), which it could not do after a kill.
- **`lab.gate.go_real()`** on the 30 daily nets: pass (n 30, hit 0.67, worst day −0.24%).

| Days | Funding | Cost | fund_book | net_book |
|---|---|---|---|---|
| 1-10 | 5.23 | 2.80 | 2.42 | 2.75 |
| 11-20 | 4.95 | 0.38 | 4.57 | 6.55 |
| 21-30 | 3.97 | 0.00 | 3.97 | 2.60 |

- **Funding fell at the end:** 2.06, 2.57, −1.73 and 1.33 bp on the last four days, against 4.7 on average.
- **No trade decision after 2026-12-06.** I checked for a frozen feed: both venues were 97-100% fresh, and every decision
  came on time, at about 01:18 UTC. The held spreads stayed above the 2.5% exit, so the 20 slots stayed full.
- **Measured cost per leg-side, before fees:** Kraken 18.0 bp on average (33 records, up to 34.6), Hyperliquid 7.6 bp
  (35 records). With fees that is 23 and 12 bp, against the 7 bp R508 assumed.
- **Concentration:** by spread at entry, the largest of the 20 held pairs is 7% and the top three 20%. The journal
  books no funding per pair, so the realized share by coin is not measured.

## What the pass earns, by the rules written before the read
1. **The PREREG:** at most $2,000 of two-leg capital, through `lab.gate.go_real()`, placed by the owner. First the
   owner confirms Kraken EEA derivatives access, the contracts offered, leverage and margin (line 49).
2. **The mapping, §2 and the 11-26b block:** R510 is not blocked. The floor on P(null) for a pass exactly at the bar
   depends on the prior: 7.4% at mine, 20-27% at half of mine, about 5-12% at the family's base rate (11-26c). One pass is
   not decisive evidence.
3. **Stake 1, §3 and point 3 of the 12-15 addendum:** at most the smaller of $2,000 and 2,000 €; Kraken + Hyperliquid
   only; cross margin; Hyperliquid at most 1.5x; Kraken "1.5x only at the EEA 5% maintenance, otherwise 1x".
4. **My proposal inside that ceiling: 1x on both accounts for the first month.** The stake is there to measure fills and
   funding. At 1x each account is farther from a forced transfer, and the owner places every order by hand.
5. **If the edge is null,** the mapping prices stake 1 at a loss of about 60-100 € a year.
6. **A venue failure goes through every stop.** It takes that venue's deposit at once, about half of the stake
   (12-03b, point 3). Only money of which losing half at once is acceptable goes in.
7. **Stops, for market losses:** −25% of the stake; R509's kill switch; realized net under +0.5% a month two months
   running. A later FAIL of R509 ends it.
8. **Every day while it is live** (§3): each account's net long share, its distance to liquidation, and the funding
   received against the recorded funding. `scripts/stake_watch.py` runs every hour.

## The 20 coins held, checked on 2026-12-22
| Check | Result | Kind of proof |
|---|---|---|
| Kraken offers them to EEA clients | all 20 listed at 10x: XMR class B; FLOKI, SAND, ZEN class C; APE, ENS, KAITO, KAS, POPCAT, SAGA, TURBO, ZK class D; BIO, CFX, GOAT, IMX, MELANIA, NOT, SUPER, SYRUP class E | page: EEA contract specifications, updated 2026-12-18, read in the browser |
| Kraken maintenance | 5% for classes A-E (margin page of 2026-10-30, `proofs_20261214/card_A1_axes.md` row 10) | page |
| The same in Kraken's API | **11 of the 20 have no EEA schedule:** BIO, CFX, ENS, GOAT, IMX, MELANIA, NOT, SAGA, SUPER and TURBO carry only another entity's 50%/25%; SYRUP carries none | record: `derivatives/api/v3/instruments` |
| Active on both venues | 20 of 20 on each: none suspended, post-only, delisted or isolated-only | record: the same file; Hyperliquid `meta` |
| Named on Kraken's delisting page | none of the 20 (page updated 2026-11-30) | page: "Derivatives Contract Delistings", read in the browser |
| R526's entry filters on live books (01:11 UTC) | 20 of 20 pass, at $50 a leg | run: `scripts/stake_ticket.py --lanes R509 --passed R510` |
| Move to liquidation | 69% at 1x, 40% at 1.5x on both accounts, with the harsher 25% for the ten and an assumed 5% for SYRUP | run: the same ticket |

- **Where the page and the API disagree,** the EEA entity's page wins (row 10), but the margin shown on the order form
  is read before the first trade on one of the 11.
- The ticket is a snapshot. It is run again on the day the owner is ready.

## The level: what to expect, not what was seen
- **A 30-day mean has a standard error of about 9.5 points a year** (352 days, addendum 12-03b; the 30 days alone give
  8.7). With a prior of 5 ± 5% (assumed), 14.5% moves the belief to about 7.0% a year, and 12.3% (final close charged) to
  6.6%.
- **At 6.6% a year:** 1.8 bp a day at 1x (0.36 € on 2,000 €), before tax and before the cost of a venue failure (about 2%
  a year of the stake, 0.5 bp a day). Cash pays 1.13 bp (0.23 €).
- **So the expected gain over cash at 1x, after that failure cost and before tax, is about 0.1 bp a day: nothing that can be told from zero.** The bar for a stake
  at 1.5x is 5.55% with no recovery after a failure, 4.23% with the average one, and 2.9-7.9% across the model's
  inputs. 6.6% sits inside that range.
- **The level is probably falling.** The mapping uses a decay of about 30% a year. The pair's monthly level at 1x was
  +18.7, +18.7, +8.4 and +2.5% a year from August to November (12-03b). In this window the last ten days made 2.60 bp a day
  against 6.55 for the ten before.
- **Cash refreshed on 2026-12-22:** the 3-month bill pays 4.42% a year (FRED DGS3MO, 12-18), 1.21 bp a day, not
  1.13. The gain over cash above falls to about 0.05 bp a day: zero. The reasons to stake are the next line's.
- **What stake 1 buys** is real fills, real funding and the tax paperwork. It is not an income.

## What could invalidate this
- **Not blind.** On 2026-12-15 R527's per-lane split showed R509's level on 20 days, and the room's critic applied this
  rule to the first 26 days (`docs/reviews/room_20261215/critic_r527.md`). The rule and the mapping were frozen before
  and did not change, but the PASS was expected, and it is not independent evidence beside R527's.
- **One market regime.** All 30 days share one funding regime, and 19 of the 20 pairs are long Kraken and short
  Hyperliquid. If Hyperliquid's funding falls, they all fall together.
- **The price legs are noise here, not proof of safety.** Their daily sd (12.9 bp) is over three times the mean net. A
  sample without a venue failure, a forced deleveraging or a delisting cannot show their cost.
- **Paper fills.** Costs come from walking the live book at the decision, never from an order. Kraken's thin books are
  most of the cost.
- **Opposing evidence, not checked by me:** the summary of Kiro's pull request 107 reports a different walk-forward
  cross-venue funding book as NULL on 2026-09..11 (its text: −6.96% a year of excess, about 9% power). I have not opened
  its pages: they read Hyperliquid funding that R278 keeps sealed until 2027-01-20.
- **The dollar.** Hyperliquid's deposit is in USDC. A fall of the dollar against the euro is not hedged, and over a month
  it can be larger than the whole gain.

## Forecast
- F008 (2026-11-24): "R510 passes at its read", P 0.60. Resolved yes at look 1 (F300).

## Critic
Haiku, 2026-12-22 (`docs/reviews/room_20261215/critic_r510.md`): every number it recomputed matches; four blocking items
on the money wording.
- **Applied:** the venue failure and the set-aside rule, the three floors and the null loss, the decay and the monthly
  series, "a small expected gain" withdrawn, the dollar cap, the daily checks, the coins checked one by one, F300.
- **Half rejected:** B-1 said the 40% at 1.5x assumes a 5% maintenance where the EEA schedule is missing. The ticket
  takes the harshest retail tier it finds, 25% for ten of the eleven (`scripts/stake_ticket.py`, `_retail_first`). Only
  SYRUP is assumed.
