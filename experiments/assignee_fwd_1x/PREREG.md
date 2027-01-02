# PREREG: `assignee_fwd_1x` (R1459). R1435's volunteer at leverage 1: never more than 2,000 dollars held

- **Registry id:** R1459. **Family:** infra. **Method:** M656 (parents M656; rounds R1435, R1434).

**What it is for (rule 24).** If true, 0 to 1 euro a day on 2,000 euros from April 2027, on Kraken's derivatives account, at leverage 1. R1435 holds up to 4,000 dollars on a 2,000 stake (`scripts/run_assignee.py:24`, `OPEN = 4000`). This page asks the same rule with the hold capped at the stake. Cash on 2,000 euros is 0.24 euro a day.

## Where it comes from
[R1435](../assignee_fwd/PREREG.md) is frozen and unread: window 30 December 2026 to 31 March 2027, one look from 2 April 2027. Nothing of that window is opened here. The parent rule, the queue, the ask of the week and the charges are R1435's, imported unchanged. The only change is the dollars held at once.

R1434's autumn read is spent. How often 4,000 held would have bound on those days is not used to choose this rule: the cap is the stake, set before any new day.

## The rule
R1435's program, imported unchanged (BTC and ETH only, weekly ask, honest mark at 25 bp, sale 5 seconds after at real trades covering three times our dollars, 10 bp of fees, 2,000 dollars a lot), with one change:
1. **Hold cap:** 2,000 dollars held at once, first come first served. A lot whose dollars would take the dollars still unsold over 2,000 is skipped. No partial lot.
2. **Unchanged otherwise:** contracts, ask, presence, sale, window, stops.

When the same wrapper is given a hold of 4,000 dollars and the frozen cut (`cap_open`), it must match R1435's program. That equality is a test on made-up lots, not a second rule.

**Window:** 30 December 2026 00:00 to 31 March 2027 24:00 UTC, 92 days. Nothing of it exists as a read at this freeze. **Read once, from 2 April 2027:** `python scripts/run_assignee_fwd_1x.py look`, which stops if the page or a pinned file has changed, and stops before that date. `count` may print asks, lots and dollars by week, never a price after a lot.

## The answer (R1435's words, t by day, empty days counted)
- **PAYS:** 1.2 dollars a day or more, t ≥ 2, above zero without the five best lots and without the best day. **TOO SMALL:** the same under 1.2. **LOSES:** t ≤ −2, or one day that loses 400 dollars. **TOO FEW:** under 20 lots. **UNDECIDED:** the rest.
- Beside, no word:
  - costs ×1, ×2, ×3 of the frozen 10 bp (10, 20, 30 bp);
  - the same book in USD a day, and beside cash at 0.24 euro a day on 2,000 euros. EUR figures use the ECB euro reference rate of 31 December 2026, 1.0585 USD per EUR ([ECB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html));
  - without the five best lots, and without the best day;
  - a companion cost line at the measured 23 bp a side (`experiments/xfund_eea_fast/FINDINGS.md:45`) against the frozen 10 bp for both sides: 46 bp in and out.
- **PAYS leads to `lab.money.decide`**, and only with the same two yeses as R1435: the program is open to the owner's account, and a robot has shown on paper that it answers in under 5 seconds. Otherwise the money stays in cash. No order from the lab.

## Stops, read before the look
R1435's stops, unchanged: a change of Kraken's queue, 250 bp ceiling, taker charge or pool leaves out the days from the change, and under 45 days there is no word. Hours absent from Kraken's hourly record are counted on the look's first line.

## Power and forecast
Written before the freeze. No lot of the window was opened. Family infra: 2 passes of 3 decided (`python scripts/base_rates.py --family infra`). R1435 wrote P(PAYS) 0.24 on the same days at 4,000 held. At 2,000 held the dollars taken can only fall or stay, so the mean a day can only fall or stay, and PAYS needs 1.2 dollars a day.
- Prior that the 1x book still pays at that bar: lower than R1435's, because half the hold cannot raise the mean. Power if the edge and the lots stay and the cap rarely binds: near R1435's 0.78. If the cap binds on many lots, the mean sits nearer 1.1 and power falls toward R1435's halved-edge line (0.30).
- **P(PAYS) = 0.14, TOO SMALL 0.12, TOO FEW 0.12, LOSES 0.03, UNDECIDED 0.59.**
- Alpha of the word is not a single 5% test: PAYS needs the bar, t ≥ 2, and two trims above zero.
- **It failed because,** written before: (1) the cap skips the lots that made R1435's mean; (2) members cut their asks until nothing over 20 bp is left; (3) a great rush came and the resale cost 20 bp or more; (4) too few lots; (5) Kraken changed the rule.

## Evidence lineage
Parent rounds R1435 and R1434. Samples already seen: R1434's autumn and September, spent. Fresh sample: R1435's window, unread. `docs/GATES.md` SHA-256 `e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926`. One decision group: the Kraken assignment volunteer. This page does not open a reserved sample and does not authorize an order.

## What can make it wrong
- The skip rule throws away a second lot that a cut would have taken in part; the frozen 4,000-dollar book cuts.
- 23 bp a side is a Kraken carry-book measure, not a fill of this volunteer.
- R1435's own blind zones remain: access from a French account, speed, the race, a fill under the ask.
- Its days are shared with R1435: a coincidence of a good quarter would lift both.
