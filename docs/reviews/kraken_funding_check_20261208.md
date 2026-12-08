# Kraken's funding rule, read from its own prints (2026-12-08, descriptive, 0 trials)

**Why.** The lab's design-gap books rest on one reading: Kraken's perpetual funding has no interest term, so it does
not pin at a floor the way Binance's does (`docs/methods/carry.md:18-20`). That reading came from the absence of the
word on Kraken's page (`docs/reviews/room_20261207/reader_stockperp_funding.md:24`, "my reading of the page's
absence"). The brief for the Gemini agent listed it as the weakest link of card A1 (E3.5). The held prints can settle
it without a page.

**Data.** `data/kraken_hist/open/funding/` (provenance `docs/provenance/kraken_hist.json`): 178 PF_ contracts, hourly,
2025-11-17 09:00 .. 2026-11-18 02:00 UTC, 1,430,533 prints of the relative rate per hour. Nothing after 11-18 (the
sealed window) and nothing from `reserved/`. Script: `scripts/check_kraken_funding_rule.py` (prints only).

## Numbers
**1. No pin at an interest rate.** A venue that computes premium + clamp(interest − premium) prints exactly its
interest rate whenever the premium is small. At 0.01% per 8 hours, an hourly print would sit at 1.25e-5.

| Check | Kraken |
|---|---|
| Prints within 1e-9 of 1.25e-5 | 0.002% |
| Prints within 1e-7 of 1.25e-5 | 0.15% |
| Prints exactly 0 | 0.017% |
| Counts per 1e-6 bin, 0 to 3e-5 (all contracts) | 14,974, 14,769, … 10,914, **10,465** (the bin holding 1.25e-5), 9,985, … 5,257: a smooth decline |
| BTC, share within 1e-7 of centres 0.85e-5 .. 1.65e-5 | 0.75, 0.88, 0.76, 0.51, **0.57**, 0.46, 0.46, 0.33, 0.26% |
| ETH, same | 0.93, 0.65, 0.80, 0.49, **0.60**, 0.31, 0.42, 0.26, 0.28% |
| Median hourly rate, BTC / ETH | 3.50e-6 / 3.98e-6 |

**2. The cap moved from ±0.25% to ±0.5% an hour on 2026-06-02.**

| Month | Prints | At ±0.25%/h | At ±0.5%/h |
|---|---|---|---|
| 2025-11 (from 17th) | 50,951 | 283 | 0 |
| 2025-12 | 116,600 | 1,721 | 13 |
| 2026-01 | 117,609 | 2,539 | 5 |
| 2026-02 | 106,586 | 1,885 | 3 |
| 2026-03 | 119,654 | 2,801 | 0 |
| 2026-04 | 115,920 | 2,512 | 2 |
| 2026-05 | 119,782 | 2,209 | 24 |
| 2026-06 | 115,920 | 82 | 1,843 |
| 2026-07 | 119,988 | 0 | 593 |
| 2026-08 | 121,607 | 0 | 421 |
| 2026-09 | 122,532 | 0 | 187 |
| 2026-10 | 130,226 | 0 | 240 |
| 2026-11 (to 18th) | 73,158 | 0 | 78 |

The last ±0.25% print is at 2026-06-02 06:00 UTC; ±0.5% prints follow that day on every capped contract. Before it,
the 47 earlier ±0.5% prints are all PF_MELANIAUSD, which had its own wider cap. The prints at a cap are concentrated in
small coins (PF_MOGUSD 2,497, PF_NEIROUSD 2,017, PF_OPENUSD 716).

## Reading
- **Kraken has no interest floor, now measured, not inferred.** The density of prints passes through the interest
  level without a step, for all contracts and for BTC and ETH alone. Binance's prints pin at 0.01% per 8 hours for a
  large share of hours (the clamp binds in 36-45% of hours in He et al.'s sample, `carry.md:16`). The asymmetry the
  design-gap books trade is real on Kraken's side. R533 still holds: it does not prove that the asymmetry is why the
  books pay.
- **A rule change the lab had not recorded.** The cap doubled on 2026-06-02. The lab's only note on Kraken's cap is a
  secondary ±0.25% from a Kraken page for another product (`room_20261130/scout_funding_caps.md:34`). Every carry
  history that spans June 2026 (R525's window to 2026-09-30, R535's to 11-18) mixes two regimes on the capped coins.
  The forward lanes (R509 and after) are all in the ±0.5% regime.
- **What the cap change can move.** A cap binds only in squeezes, and only on small coins here. Funding beyond
  ±0.25% an hour is a payment of more than 6% a day, so the books' small-coin legs could pay or receive twice as much
  in a squeeze. That is a tail to size, not a mean to re-estimate.

## The page, read the same day
The room's reader (`docs/reviews/room_20261208/reader_funding_formulas.md`) fetched Kraken's linear perpetual
specification (support.kraken.com/gb/articles/4844359082772): the rate is the averaged premium times a multiplier,
with "Permissible range per 1 hours: [-0.5%, +0.5%]" and "no 'dampening' of rates", paid "Every 1 hour at the
end of the hour". No interest term in the formula paragraph. The page and the prints agree, and the page's range
is the post-June cap.

## Not checked
- Kraken's announcement of the cap change (its date is measured above, its wording is not read).
- Whether the "relative" rate in the held files is per hour for every contract (the step between prints is one hour).
- The premium itself: without the premium series, the check shows the absence of a pin, not the formula's exact form.
