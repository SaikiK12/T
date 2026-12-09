# Second critic of the R550 draft (Haiku room, 2026-12-09), with my verification

- **What it read:** `experiments/stable_failure_v1/DRAFT.md` (draft 2), `scripts/run_stable_failure.py`, the tests,
  the first critic, the DefiLlama and UST/USDN readers, `base_map.csv` and the probe's printed structure. It opened
  nothing under `results/probe/` beyond names, and read no price. It returned its report as a message.
- **Its verdict:** not freezable, about 20 blocking items. Draft 3 answers them (the table at its end).

## The probe's printed structure (from the probe log, 2026-12-09)
- **list:** `peggedAssets` list[477] of {id, name, symbol, gecko_id, pegType, priceSource, pegMechanism,
  circulating, …}; `chains` list[217].
- **coin:** the first 12 keys of the body (id, name, address, symbol, url, description, …). The `tokens` key was past
  the 12-key print. I checked it on three coin files' keys, which is metadata, not values: `tokens` is a list of
  {date: int, circulating: {peggedUSD: int}}.
- **prices:** list[2166] of {date: int, prices: {gecko_id: float}}.
- **Totals:** 365 dollar coins, no failed coin request, probe sha256 4612f60d…, 174 MB.

## Items, with my check
| Critic's items | Its verdict | My check | Draft 3 |
|---|---|---|---|
| 1-4 entry, runs, carry, dating | OK | — | Exposure ends at the run's start (written) |
| 5 quote-stop trigger missing from the draft | BLOCKING | Yes: the 30 days were only in code | Written |
| 6 carry-only failure keeps exposure | BLOCKING | Yes (`exit` was the main reading's) | Each reading ends at its own failure |
| 7 envelope promised, not built | BLOCKING | Yes | Withdrawn |
| 8 one quote counts as measured | MINOR | Yes (`len(px) > 1` was on the whole series) | Two quoted days in the window |
| 10-11 days with no quote counted as survival | BLOCKING | Yes: the loop added every day from entry to the end | Quoted days only; unquoted coin-years reported |
| 12 a coin with no file silently dropped | BLOCKING | Yes (`supplies.get(id, {})`) | `run` refuses |
| 13 UST left out of both sides | BLOCKING | Yes | UST bound sensitivity |
| 14-16 class and issuer keyed on symbols, wrapper issuers | BLOCKING | Yes: 20 symbols repeat among the 365 dollar coins (list metadata); the issuer column names the wrapper's protocol | By base address, from the coin files |
| 17 renamed coins | BLOCKING | Yes: USDN's symbol is shared by four coins | By DefiLlama id |
| 18-20 ALIASES unused, no issuer dedupe, cluster unit | BLOCKING | Yes | The unit is the coin, said so |
| 21-22 counts, Mock-USDG | MINOR | 53 distinct base addresses, 50 symbols; the mock is the row whose token calls itself Mock-USDG | Fixed; 52 base addresses |
| 23 Garwood | OK | — | — |
| 24-25 bootstrap guard, NaN in JSON | MINOR | Yes | Fixed |
| 27 `tokens` key unverified | BLOCKING | Checked on three files' keys (above) | `parse_supply` raises without it |
| 28-29 dates, second probe | MINOR | One clean probe | — |
| 30-35 blind zones | MINOR | — | A blind-zone section |
| 36-37 coverage and unmapped share not produced | BLOCKING | Yes | Produced |
| 38 second event class with no frozen dates | BLOCKING | Yes | Withdrawn |
| 39 "inside the h* range" undefined | BLOCKING | Yes | 2.6-14.5% at the bar |
| 40 "no price read" contradicted by the disclosure | BLOCKING | Yes | Rewritten |
| 41-46 attribution, prior, test count, sources, rounding | MINOR | Yes (prior 1.25-6.7%) | Fixed |
| 47 tests | MINOR | — | 13 tests |

## What I take from it
- **Draft 2 had the same disease as R551's first draft (L104):** a rule written as its purpose. "Exposure" was
  written as coin-years but coded as calendar days with or without a price. "The issuer" was written as R549's but
  keyed on symbols.
- **Two of the faults were silent drops** (a missing file, a missing key): the kind that makes a rate low without
  any error.
