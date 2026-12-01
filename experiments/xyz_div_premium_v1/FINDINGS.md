# FINDINGS: xyz_div_premium_v1 (R537). In the last four session hours before the ex-date, trade.xyz's equity perp showed about an eighth of the dividend in its premium

**Verdict: NOT_PRICED** by the frozen rule (`PREREG.md`, "Decision"). The median r over 13 usable events is 0.13,
at or below the 0.25 threshold.
- **The run.** One run on 2026-12-01; PREREG `e66f1ffc`, all 26 inputs matched (`run.log`).
  - The run followed the freeze commit `82ab442b` (17:34:54 UTC) in the same shell command. `results/summary.json`
    bears the same second, so git alone cannot order them to the second.
  - The hash check at the start of the run shows the content was fixed.
  - The unit tests (8 OK) ran before the freeze. `run.log` does not record them.
- **The freeze.** A first freeze minutes earlier was undone before any commit or read, because its id line failed the
  integrity check. It is disclosed at the top of the PREREG, but that note is wrong on the time: it says "about
  17:45 UTC". The first freeze was a few minutes before the refreeze at 17:34. The undone freeze is in no commit.
- **The data was on disk before the freeze.** The premium fetch finished at 17:33:12 UTC (its manifest). That was by
  design, since data is fetched before a PREREG lists its hashes. My statement that I read no premium row before the
  freeze cannot be checked from the files.
- **No P&L was computed.** This lane measures whether the dividend is priced in, not a net return.

## Numbers (`results/summary.json`, `results/events.csv`, `results/placebo.csv`)
| Item | Value |
|---|---|
| Binance atoms found on the ten names, 2026-05..09 | 16 |
| Usable | 13. Not usable: MU 07-06, whose 1.5 bp atom is under the floor; GLW 08-31 and LRCX 09-23, which have no xyz market |
| D/P of the usable events | median 11.2 bp, mean 18.2 bp; 12.1 bp without BABA (92.3 bp) |
| **Median r** | **0.127**; bootstrap 80% interval 0.035 to 0.291 |
| Events with r ≥ 0.5 / r ≤ 0.25 | 0 / 8 of 13 |
| W − B per event (bp, in event order) | +4.2, −0.8, −3.4, −2.2, −15.9, +1.1, −7.3, −0.1, −2.4, −0.3, −3.3, +2.1, −5.7 |
| Events with W − B < 0 | 10 of 13 |
| Placebo (design 7 days earlier), median r | −0.089 over 12 usable; its own reading under the same rule is also NOT_PRICED (reported, decides nothing) |
| Real against placebo (critic's bootstrap) | P(real median ≤ placebo median) about 0.08; sd of r 0.26 real, 0.45 placebo; median W − B −2.2 bp real, +1.2 bp placebo |
| The window, in clock time | Rows stamped 17-20 UTC. The data fit each row averaging the hour before its stamp, so W covers about 12:00-16:00 ET. The PREREG says "13:00-16:00 ET", which is wrong by one hour. Either way it is inside the regular session |

- **The events, with their r.** The full table is in `run.log`.
  - AAPL 05-11: −0.45
  - MSFT 05-21: 0.04
  - NVDA 06-04: 0.29
  - GOOGL 06-08: 0.36
  - BABA 06-11: 0.17
  - META 06-15: −0.12
  - AVGO 06-22: 0.45 (base 10 days)
  - AAPL 08-10: 0.02
  - MSFT 08-20: 0.13
  - GOOGL 09-04: 0.05
  - NVDA 09-10: 0.29
  - META 09-21: −0.27
  - AVGO 09-21: 0.31
- **BABA, the largest dividend** (92 bp). The xyz premium fell 15.9 bp in the window, about a sixth of D/P.

## What it says (my reading; only the verdict line is decided)
- **In the last four session hours before the ex-date, the xyz premium did not sit about D/P below its baseline.**
  - On the median event, about 13% of the dividend showed in the premium, and no event reached half. That is a
    magnitude reading.
  - The sign leans toward partial pricing: 10 of 13 events fell below their baseline.
  - The placebo does not separate cleanly from the real events. Its median is −0.09 against 0.13 for the real ones,
    with P about 0.08 that the real median is not above it. So "about an eighth, and maybe some" is the honest size
    of the effect, not "zero".
- **trade.xyz's own sentence is not borne out in these hours.** It says the effect "is reflected in pricing and
  funding through arbitrage". In this window most of it was not yet in the premium.
- **This does not say a short earns D.**
  - **The hours not measured.** The window does not cover the rest of the session before 12:00 ET, the hours after
    16:00 ET, or the night before the ex-date open. Binance's atom is at 20:00 ET.
  - **The evening oracle.** A reader's report of trade.xyz's oracle page says that when US markets are closed, the
    oracle advances by an internal moving average. I have not checked that on the page. The critic finds that the
    premium keeps moving after the close, so "blind" was too strong. What the premium means in those hours is unknown.
  - **The money question** is the xyz price path from the last session hour to the ex-date open, against Binance's
    credit. Hourly xyz candles are fetchable; Binance hourly klines for these perps are held to 2026-09-30.
- **The size is small even if the gap is real.**
  - The gross per event would be about D. The median is 11.2 bp and the mean 18.2 bp, which BABA carries.
  - Assumed fees: about 19 bp for four taker legs, or about 7 bp with maker legs.
    - At taker, only 2 of the 13 events have D/P above 19 bp.
    - With maker legs, the median event would net about +4 bp, but only if a short captured the full D. That is the
      open money question above, so +4 bp is an upper bound, not a measurement.
  - About 30 events a year, at about one day of capital each. Even at that upper bound, 30 × 4 bp on a stake of
    2,000 € (`docs/STATUS.md:90`) is about 24 € a year. All of these numbers are assumed.
- **The class.** Two venues treat the same corporate action by different rules, and within this window the price did
  not reflect the difference. I first called this "the R507/R508 kind of gap", but R507/R508 rest on a funding
  formula without an interest term, which is a different mechanism; the comparison is withdrawn. Per the first
  reader's report (not checked by me), trade.xyz settles and reopens on stock splits. A wider book of corporate-action
  gaps would start there.

## Forecast (`registry/forecasts.csv`)
- F061, P(NOT_PRICED) 0.29: resolved 1 (F062).

## What could invalidate it
1. **Evening pricing-in.** Pre-mortem 2: the premium cannot see pricing-in after 16:00 ET. The design ruled that
   window out on purpose.
2. **An adjusted oracle on some names.** If trade.xyz's external price were already dividend-adjusted, a priced D would
   read as r ≈ 0. Nothing documents that, and the oracle history cannot be fetched.
3. **Thirteen events, one sample period** (May-September 2026). The 80% interval tops out at 0.29, just above the
   threshold.
4. **The premium's definition** is the venue's own impact-price premium. Read against the mid, the numbers could
   differ.
5. **D/P from the Binance atom.** The atom matched Seo et al.'s five values within rounding (audit note), but the
   dividend amounts were not checked against an issuer's calendar.

## What follows
- **MA-D1 in the register:** NOT_PRICED by the frozen rule in the measured window; leaning "mostly not priced in the last session hours". Open: pre-mortem items 1 and 2 (an adjusted oracle; evening pricing-in) and the money path.
- **A money lane would need its own PREREG.** Short xyz at the last regular hour, long Binance, closed after the
  ex-date open, net at 1x/2x/3x. It would use xyz 1h candles, which are fetchable.
- **Its value is small at taker fees.** It is worth a lane only with maker legs, or as part of a wider book of
  cross-venue corporate-action gaps (dividends, splits, special dividends). In the choice table I score it, I do not
  pick it by habit.

## Trials
- 1. Program trials 9,785,822 after.

## Corrections after the critic (`docs/reviews/room_20261201/critic_r537.md`)
All twelve items were checked against the files and accepted. Eight ran toward a cleaner story.

| # | Finding | Change |
|---|---|---|
| 1 | "After 16:00 ET … the premium is then blind" was unsourced, and the premium keeps moving after the close | Rewritten as unknown, with its source a reader's report |
| 2 | "During the last regular session" overstated a four-hour window | Title and reading name the window |
| 3 | The PREREG's "13:00-16:00 ET" is wrong; rows average the hour before the stamp | Stated in the numbers table (the PREREG is frozen) |
| 4 | The run time was a file time, in the same second as the freeze commit | Stated |
| 5 | The PREREG's "about 17:45 UTC" first freeze is wrong; the data predates the freeze | Stated; the time note in the frozen PREREG stays as written |
| 6 | The placebo's own verdict is also NOT_PRICED, and its separation is weak (P about 0.08) | Both stated |
| 7 | "+4 bp net with maker legs" assumed full capture | Labelled an upper bound |
| 8 | The R507/R508 comparison was wrong | Withdrawn |
| 9 | "Answered" before the open pre-mortem items | "Leaning" wording |
| 10 | The splits rule was unsourced | Attributed to the reader's report |
| 11 | 10 of 13 events have W − B < 0, omitted | Added |
| 12 | "A few hundred euros" gave no capital | About 24 € a year at the 2,000 € stake, at the upper bound |
| W | Power used hourly noise (3.8 bp) while the statistic's per-event sd is 5.1 bp; the prior used a lane-pass rate as the chance a gap exists | Noted here; the frozen rule is unchanged |

