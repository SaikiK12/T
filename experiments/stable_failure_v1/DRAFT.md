# DRAFT PREREG (not frozen; becomes PREREG.md at the freeze): stable_failure_v1 (R550). How often a USD stablecoin issuer fails, per issuer-year

**Status: draft 1, 2026-12-09.** Not frozen and not registered. Rung d of `docs/methods/pendle_pt.md`. It is read
only after R549's run, because it shares R549's outcomes (the 2025-11 wave). No stablecoin price has been read for
this design.

## What the lab knows (approach item 0)
- R549 (`experiments/pendle_pt_v1/`) replays the agent's PT filter through the failures on 70 issuers. Its power
  table says a book of that size cannot estimate the issuer failure rate: that is why this rung exists.
- M192 (`registry/methods.csv`) names DefiLlama's stablecoin series and is BLOCKED for data. The lab holds no
  stablecoin price series (`data/defillama/manifest.json` has only `perps`).
- The reader's incident table (`docs/reviews/room_20261208/reader_pendle_pt.md:120-130`) lists xUSD, deUSD, USD0++,
  USDe's Binance print and USR, mostly from secondary sources.

## Question
Per issuer-year, how often does a dollar stablecoin of meaningful size fail durably, and is that rate above the
break-even rate at which a PT book at the agent's filter stops clearing the stake's bar (1.52 bp a day)?

## Mechanism (assumed until the API's own docs and code are copied here)
- A stablecoin's issuer promises redemption at $1. A failure is a run the issuer cannot meet, so the market price
  stays below $1.
- A PT on a yield-bearing dollar is a claim on that issuer at maturity (R549's exit rule). So the issuer's failure
  hazard is the PT book's loss rate, times the share of positions alive at the failure and the loss severity.

## Break-even (from R549's own numbers, filled after its run)
- A PT book's expected yield is Y_promised − h × s × L × (per-position scaling), in bp per capital-day.
- The break-even hazard per issuer-year is h* = (Y_promised − 1.52) / (s × L) in the same units, with Y_promised, s
  and L taken from R549's FINDINGS. They are written here before any stablecoin price is read.

## Data (fetched after the freeze)
- DefiLlama's free stablecoin API: the coin list (`/stablecoins`) and the historical prices (`/stablecoinprices`,
  "array of {date, prices}"), per the reader's report from the docs and source
  (`docs/reviews/room_20261209/reader_defillama_stablecoins.md`).
- Not established before the freeze: whether dead coins stay in the list and the prices, the series' start and
  resolution, and how a missing day appears. Prices are keyed by CoinGecko id, and "Assets without a gecko_id never
  have a price entry".
- A hard-coded price (`finalRes["terrausd"] = 0`) is a set value, not an observation: a constant 0 counts as missing.

## Rule (draft)
- **Unit:** an issuer-year. A coin enters year y if its pegType is peggedUSD and its circulating supply on 1 January
  of y is at least $10m. Years 2020-2025 are whole; 2026 runs to 2026-12-01.
- **Failure:** the daily price is below $0.90 for at least 7 consecutive days within the year. The first such run
  counts once; the coin leaves the population after it.
- **Missing prices:** a missing day breaks a run in the main reading; a second reading carries the last price over
  gaps of up to 7 days.
- **Classes:** the coins of R549's universe (by name, a list frozen with this file), and all other peggedUSD coins.
  DefiLlama's `pegMechanism` is used only if the field exists in the response: the reader did not find it in the
  docs or source.
- **Coverage, measured before any rate is read:** how many of R549's known failures (xUSD, deUSD, USD0, USR, USDX)
  are in the list, and how many have a price on their failure dates.
- **Estimate:** failures ÷ issuer-years per class, with an exact (Clopper-Pearson) 95% interval.

## Decision (draft)
| Condition | Verdict |
|---|---|
| The lower 95% bound of the deciding class's rate is above h* | **BAR_UNREACHABLE**: on the issuer rate alone, a PT book at this filter cannot clear the bar |
| The upper 95% bound is below h* | **BAR_REACHABLE**: the rate leaves room; R549's book question stays with R549 |
| Otherwise | **UNDECIDED**, with both bounds written |

The deciding class is the coins of R549's universe when they give at least 100 issuer-years, else all peggedUSD
coins (named in the verdict). If fewer than all five known failures are in the list with prices, the measured rate is a lower bound
(survivorship). Then BAR_REACHABLE cannot be given: the verdict is BAR_UNREACHABLE or UNDECIDED.

## Open before the freeze
- The reader's report on the endpoints and whether dead coins stay in the list.
- The size cut ($10m) and the threshold (0.90 for 7 days), set before any read; sensitivity at $1m and 0.95.
- A critic on this draft (rule 3).
