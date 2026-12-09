# Reader: when UST and USDN failed (Haiku room, 2026-12-09), with my verification

Returned as a message, with nothing written under the repo. Its scratch, the paper copy and the price JSON, is in
the session scratchpad. The question was R550's: the first day each coin's market price fell below $0.90, and
whether it stayed there 7 days (R550's failure rule), from primary or scholarly records.

## What it found
| Coin | First day below $0.90 | First run of 7 days below $0.90 | Source and its standing |
|---|---|---|---|
| UST | 2022-05-09 | Not established from 05-09: CoinDesk reports a return to $0.90 on the morning of 05-10. From 05-11 to 05-17 every print is below 0.90 (05-14 unsampled) | Liu, Makarov and Schoar, "Anatomy of a Run" (Riksbank conference copy, PDF p.29): "Late on May 9, the withdrawals from Anchor accelerated, and the UST price dropped precipitously to $0.75. It hovered between $0.2 and $0.9 for a few days before completely imploding." The paper gives no first day below 0.90 and no run length. The prints come from DefiLlama's chart of `coingecko:terrausd` (secondary) |
| USDN | 2022-04-04 (a 2-day dip, close 0.7873) | 2022-12-01 (close 0.8795), and every print after it to 2023-09-04 is below 0.90 | DefiLlama's chart of `coingecko:neutrino` (a proxy of CoinGecko, about three prints a day). The dips of April, May and September 2022 each lasted 2 days or less. Rebrand to XTN: Forklog, 2023-02-01 ("USDN is gradually ceasing to exist as a stablecoin"). The Waves blog (Jan 6, 2023 by its search snippet) answered 403 and was not opened |

## My verification
- **The paper's quotes, on the PDF copy** (`pdftotext`, pages 5 and 29):
  - p.29: "UST price dropped precipitously to $0.75. It hovered between $0.2 and $0.9 for a few";
  - p.5: "The first signs of the run appeared on May 7, 2022" and "value of UST had declined to below $0.2".

  Both match the report. The NBER and SSRN copies refused automated fetches, so the Riksbank conference copy is the
  one read.
- **The breadth sweep's USDN line needs a correction** (`docs/reviews/breadth_sweep_20261209.md:39`): "$0.83 on
  2022-04-04" was a two-day dip, not a failure under R550's rule. USDN's durable failure starts 2022-12-01.
- **Not verified:** CoinDesk's 05-10 morning touch, and the Waves post.

## What it changes for R550 (disclosed in its draft before the freeze)
- **The reader read two coins' DefiLlama price charts** (`coins.llama.fi/chart`, UST and USDN). That is R550-adjacent
  data, read before the freeze. Both coins are in the frozen KNOWN list, and their failure was general knowledge.
- **The rule (0.90 for 7 days) is unchanged by it.** UST's stablecoin-API price is a set zero (`finalRes["terrausd"]
  = 0`), so R550 will report it as unmeasured whatever the chart says.
- **The coverage table can state the dates.** UST: 2022-05-09 first below 0.90, a run from 05-11 at the latest.
  USDN: a run from 2022-12-01.
