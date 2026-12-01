# FINDINGS: xyz_div_premium_v1 (R537). trade.xyz's equity perp did not price the dividend in during the last session before the ex-date

**Verdict: NOT_PRICED** by the frozen rule (`PREREG.md`, "Decision"). The median r over 13 usable events is 0.13,
at or below the 0.25 threshold.
- **The run.** One run on 2026-12-01 at 17:34:54 UTC; PREREG `e66f1ffc`, all 26 inputs matched (`run.log`).
- **The freeze.** A first freeze minutes earlier was undone before any commit or read, because its id line failed
  the integrity check. That is disclosed at the top of the PREREG.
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
| Placebo (design 7 days earlier), median r | −0.089 over 12 usable; reported, decides nothing |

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
- **The xyz perp did not trade at a discount of about D/P during the last regular session before the ex-date.**
  - On the median event, about 13% of the dividend showed in the premium. No event reached half.
  - The placebo reads near zero, so the design itself does not invent a shift.
- **trade.xyz's own sentence is not borne out in these hours.** It says the effect "is reflected in pricing and
  funding through arbitrage". In the last session before the ex-date, the arbitrage had not done it.
- **This does not yet say a short earns D.** Pre-mortem 2 names the gap.
  - After 16:00 ET the xyz oracle follows the perp's own book (internal pricing). The premium is then blind, and
    pricing-in in those evening hours would not show here.
  - Binance's atom is at 20:00 ET.
  - The money question is therefore the xyz price path from the last regular hour to the ex-date open, against
    Binance's credit. Hourly xyz candles are fetchable; Binance hourly klines for these perps are held to 2026-09-30.
- **The size is small even if the gap is real.**
  - The gross per event would be about D. The median is 11.2 bp and the mean 18.2 bp, which BABA carries.
  - Assumed fees: about 19 bp for four taker legs, or about 7 bp with maker legs.
    - At taker, only 2 of the 13 events have D/P above 19 bp.
    - With maker legs, the median event nets about +4 bp.
  - About 30 events a year, at about one day of capital each. At the owner's scale that is a few hundred euros a
    year. That is assumed, not measured.
- **The class matters more than the instance.** Two venues price the same corporate action by different rules, and
  arbitrage did not close the difference within the session. That is the R507/R508 kind of gap, cross-venue settlement
  rules, on a small asset. The same check applies to splits: trade.xyz settles and reopens, while Binance has its own
  rule.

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
- **MA-D1 in the register:** answered for the premium. Open: the money path.
- **A money lane would need its own PREREG.** Short xyz at the last regular hour, long Binance, closed after the
  ex-date open, net at 1x/2x/3x. It would use xyz 1h candles, which are fetchable.
- **Its value is small at taker fees.** It is worth a lane only with maker legs, or as part of a wider book of
  cross-venue corporate-action gaps (dividends, splits, special dividends). In the choice table I score it, I do not
  pick it by habit.

## Trials
- 1. Program trials 9,785,822 after.
