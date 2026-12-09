# Critic of R551's FINDINGS (Haiku room, 2026-12-09), with my verification

The critic returned its report as a message and wrote nothing under the repo. It recomputed every number from
`results/markets.csv` with R549's own `summarise`, `position`, `null_draws` and `boot`, and opened nothing outside
R551's outputs and the two PREREGs.
- **Its verdict:** the numbers reproduce exactly, but the first draft was kinder than the data in five places. The
  OPEN verdict stands.
- **The FINDINGS was rewritten in place to answer it** (`experiments/pendle_pt_fix_v1/FINDINGS.md`). The first draft
  is commit `9a7efffdc`.

## Items, as returned, with my check
| # | Item | Critic | My check | In the FINDINGS |
|---|---|---|---|---|
| 1-3 | By-year rows, headline, year shares | OK | — | — |
| 2 | Capital-days total 19,496 is a sum of rounded years | MINOR | 19,496.8 | 19,497 |
| 4 | "Issuer's accounting value 0.97-1.00" on the 29 unpriced exits: reading 2 is the underlying's market price × the SY ratio, and par by default on 11 where the underlying has no price | ERROR | 11 of 29 have no `a_exit` (reproduced) | Relabelled; the 11 named |
| 5-6 | Reading 2 = reading 1 where priced; six priced losses | OK | — | Entry column added |
| 7 | xUSD's stale mark omitted (0.101 → 0.054) | MINOR | — | Added |
| 8 | 13 of the 29 are flagged markets (history 404), 7 of them at par by default | ERROR (omission) | 13 and 7 (reproduced) | Added |
| 9 | 0.42 of reading 1's null draws sit at the promise | MINOR | — | Added |
| 10 | "Could not have said PROMISING" overstated | MINOR | Yes: it needed a weighted E above 1 | Reworded |
| 11-16 | Units, rescaled E range, index-only rows, gates, new reads | OK / MINOR | — | "Identical market rows; the new reads have no counterpart" |
| 17 | The entry block source (DefiLlama for Blockscout) is a second change | MINOR | Yes; declared in the PREREG with the 90-time check | Listed as a second change |
| 18 | "Failures took 1.92" is a net figure | ERROR | Gross 2.23, gains 0.31, six priced failures 2.04 on reading 1 (reproduced) | Net and gross shown |
| 19 | "Below USD cash" has no interval; the 1.13 label | ERROR | Bootstrap by issuer on reading 2: 90% −1.88 to +2.71, P(< 1.13) 0.55, P(< 1.52) 0.67 (reproduced). The T-bill label is mine, with its source in `breadth_sweep_20261209.md:17-21` | "Cannot be told from cash or the bar", interval added, cash cited |
| 20 | "And a little less" softens a 70% shortfall | ERROR | Yes | Deleted |
| 21 | The flagged subset carries the sign: filter-entered 143 keep +2.03 on reading 2, the 60 flag-bound −2.55 | ERROR (omission) | +2.03 (promise 3.19) and −2.55 (promise 1.53), reproduced | A subset table; the sign is said to rest on the flagged markets; dropping them is called survivorship |
| 22-23 | Reading 2 is not an upper bound; reading 1's shortfall is mostly coverage | MINOR | 15.22 of 17.11 from the zeros (reproduced) | Reworded |
| 24 | Livret A unsourced | MINOR | Source is the sweep's cash correction | Cited |
| 27 | Invalidation list missing: par defaults, flagged exits, subset sign, interval, entry not a fill, census survivorship, CLOSED power, block source | ERROR (omission) | Yes | All eight added |

## What I take from it
- **The most useful finding is item 21.** The whole book's 0.84 sits between a +2.03 on markets with a history and a
  −2.55 on the flagged ones.
- **That changes the message.** "Below cash" becomes "cannot be told from cash or the bar, and the sign turns on how
  the delisted markets are treated". The deciding observation is a second exit price for the unpriced and flagged
  markets.
- **The errors went both ways on the strategy, and all made the story cleaner than the data.** The par defaults and
  "a little less" flattered the book; "below cash" without an interval was harsher than the data allows. Self-review
  4's pattern holds: unchecked prose drifts toward a single clean conclusion, whichever it is.
