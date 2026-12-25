# Dossier: selling a coin before insiders receive their tokens (UNLOCK1, UNLOCK2)

Started 2026-12-25 (CLAUDE.md rule 16). Lane now waiting: [R1412](../../experiments/unlock_large_v1/PREREG.md).

## 1. What the field says
- **Keyrock, "From Locked to Liquidity: What 16,000+ Token Unlocks Teach Us"** ([page](https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/), read in full 2026-12-25; a market maker that is paid to hedge unlocks, so an interested author; no table, no error given). Prices against ether, 30 days before to 30 after.
  - "Token price impacts often start 30 days before the unlock event"; for large ones "the decline accelerating in the final week"; back to neutral within about 14 days.
  - The hedge: "Most firms, including ours, start hedging 1–2 weeks or even a month before depending on the size". It is the forced trade of our page: a contract sold ahead by whoever will receive the tokens.
  - Size: above 10% of supply does no worse than 5 to 10%; "frequency emerges as the more telling factor". Size is taken against supply, never against volume.
  - Who receives: the team worst (−25%), investors "slow, minimal price declines" (106 events), ecosystem funds +1.2%.
- No paper on SSRN or arXiv found by one search (2026-12-25).

## 2. What the lab measured
| Round | Rule | Result |
|---|---|---|
| R181 (2026-10-12) | which unlocks pay: tokens against daily volume | top third (0.82 day or more) +5.84% (138, t 4.06), bottom third +0.47%; in sample |
| R265 | every insider or private-sale cliff of 1% of supply or more, D−7 to D, 2021 to September 2026 | +3.24% an event (422, t 3.19); in sample |
| R286 | the same on 57 reserved events | −3.45% (t −0.87) |
| R266 | the same on paper from 21 October 2026 | stopped with its container on 6 November, 2 events; journal closed |
| R862 (Kiro) | do buyers of Kraken's contracts pay less before a cliff? | no deepening on 70 cliffs |
| **R1412** | only the large ones against volume, bitcoin bought against | seen +6.19% (131); **waits for its 20th and 45th new event** |

- **The threshold carries it, not the square-root law** (25 December, 415 seen events): fall = Y × daily volatility × √(tokens ÷ daily volume) gives Y near 0.5 (t 1.8) and explains 2% of the differences; the step at 0.82 day does as well (t 3.5), chosen on the same data.
- The gain falls on each of the seven days before the date, little before them, nothing after (seen events). Keyrock's 30 days are not in our numbers: +0.14% a day over the two weeks before the sale.
- A coin's first three large dates +8.3%, the later ones +3.3%. Coins listed today where a French resident can sell: +5.1%; the others +11.3%.

## 3. The ladder
a. every cliff, fixed window (R265, R286: failed on fresh data). b. **large against volume, hedged with bitcoin (R1412, waiting).** c. by who receives: team against investors (calendar holds the categories; untested). d. the sale placed where the hedge is: two to four weeks before, at a size read in the payments (Kiro's R862 sees none on Kraken).
e. options instead of the sale, small loss and large gain (UNLOCKVOL1: few of these coins have options).

**Next rung:** c on the seen events, as a description only, after R1412's first look; nothing before, so that the frozen page stays the one question.

## 4. Retained
- A calendar read today has been corrected since: use a copy dated before the trade (`unlock/<day>.csv` on `claude/xyz-books-data`, since 25 December 2026).
- One squeeze costs ten gains: 2020's four events lost 56% each.
