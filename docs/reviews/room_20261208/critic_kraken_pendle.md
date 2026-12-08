# Critic (Haiku): the Kraken funding page and Pendle's rung b route (2026-12-09)

Saved by Claude from the critic's hand-back; the critic returned its report rather than writing it. Its scratch checks
are `k.py`..`k6.py` in the session scratchpad (`critic_kp/`). It read only `data/kraken_hist/open/funding`, to
2026-11-18.

## What Claude verified, and what was applied (2026-12-09)
- **Re-run by Claude on the same files:**
  - 70 prints above ±0.5%: DEXE 59 (max 2.00%), ACE 6 (max 1.22%), KAIA 2, KAITO 2, LPT 1; by month 2025-11 1,
    2026-07 57, 08 8, 09 2, 10 2.
  - 90 contracts with a ±0.25% print, 86 of them with a ±0.5% print after 06-01. 10 first print on 06-02, and the
    latest first print is 2026-10-29.
  - PF_OPNUSD prints −7.79e-5 838 times out of 6,160.
- **The xUSD market's list record**, read by Claude: accounting asset USDC (`0xa0b8…eb48`), categories `stables` and
  `points`, expiry 2025-09-25.
- **Applied:** BLOCKING 1-3 to `docs/reviews/kraken_funding_check_20261208.md` and `docs/methods/carry.md`. BLOCKING 4-5
  and MINOR 5-7 to `docs/methods/pendle_pt.md`.
- **One correction to the critic and to the scout.** M508's row does not read its 404s as "failed and gone". It says
  they return 404 and names an archive rebuild as the remedy (`registry/methods.csv:415`). The dossier now says so
  (L099).

## Numbers, page 1 (`kraken_funding_check_20261208.md`)
| number | page | source | match? |
|---|---|---|---|
| 178 contracts, 1,430,533 prints, 2025-11-17 09:00 .. 2026-11-18 02:00 | :9 | script | yes |
| 0.002% within 1e-9; 0.15% within 1e-7; 0.017% exactly 0 | :19-21 | script | yes |
| 30 bin counts around 1.25e-5 | :22 | script | yes |
| BTC 0.57%, ETH 0.60% at 1.25e-5; medians 3.50e-6 / 3.98e-6 | :23-25 | script (8 other centres recomputed) | yes |
| monthly table, 39 cells | :31-43 | script | yes |
| last ±0.25% print 2026-06-02 06:00 | :45 | script | yes |
| 47 earlier ±0.5% prints, all MELANIA | :46 | script | yes |
| MOG 2,497 / NEIRO 2,017 / OPEN 716 | :47 | sums of the 0.25 and 0.5 columns | yes, by sum |
| "every capped contract" switches on 06-02 | :45 | 10 of 86 on 06-02 | **no** |
| "the page and the prints agree" | :67 | 70 prints above 0.5% | **no** |
| "more than 6% a day" at 0.25%/h | :60 | 0.25 × 24 = 6.0 | exact, not "more" |

## Findings, page 1
- **BLOCKING-1.** The cap dating is stated for every contract, and it is not. Only 10 of the 86 first print ±0.5% on
  06-02; AXS, JASMY, SAND and XPL never do. The same qualifier is needed at `carry.md:23`.
- **BLOCKING-2.** "The page and the prints agree" is false: 70 prints exceed ±0.5%, with DEXE at up to 2% an hour from
  2026-07-21 to 08-03. That is 8 times the old cap, not "twice".
- **BLOCKING-3.** "No interest floor, now measured" is stronger than the test, which checks one value (1.25e-5,
  Binance's level).
  - PF_OPNUSD prints −7.79e-5 in 13.6% of its hours (2026-03/04).
  - PF_SOONUSD prints near −9.46e-6 449 times (2026-01/02).
  - A pin at another value, or a partial pin with spread, is not seen.
- **MINOR.**
  - MELANIA's wider cap needs its evidence: 42 prints between 0.25% and 0.5%.
  - The MOG/NEIRO/OPEN totals are sums of two columns.
  - The eight other BTC/ETH centres are not in the script.
  - "Only on small coins" is a judgement: 116 contracts printed at ±0.5%.

## Numbers, page 2 (`pendle_pt.md`, rung b's route)
| number | source | match? |
|---|---|---|
| v1 38, v4 13, total 699, M508 668, gap 31 | scout; `methods.csv:415` | yes |
| v1 first created 2022-11-23 | not in the scout's files | unverified (Claude: timeStamp 1669200563 in `verify_pendle/v1.json`) |
| 120 days for `0x01d143a7…` | scout | yes (120 points) |
| 6 of 12 unlisted return history | scout | yes, one of the six has a single day |
| xUSD history 2025-07-11..09-24 | Claude's own read | end consistent with expiry 2025-09-25 |
| drpc LP totals | not saved by the scout | Claude's own probe, values in the dossier |

## Findings, page 2
- **BLOCKING-4.** "M508's 112 × 404 are therefore flagged markets, not vanished ones" does not follow from 6 of 12.
  Flagged markets are the survivorship case, not evidence against it.
- **BLOCKING-5.** "A rule that bought it lost nothing to the failure" holds only if the redeemed asset was left before
  November. A holder of the redeemed xUSD lost about 95%.
- **MINOR.**
  - Name the files behind "re-run by me".
  - "Markets created since 11-11 are one likely cause" is stronger than the scout. The page also omits 177 against
    160.
  - "6 return history" omits the one with a single day.

## Verdicts
- Page 1: not ready before the fixes. Every script number matches; three status claims were stronger than the evidence.
- Page 2: not ready before the fixes. The numbers match the scout and M508; two claims were stronger than the evidence.
