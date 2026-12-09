# Critic of the R550 draft (rung d, the issuer failure rate; Haiku room, 2026-12-09), with my verification

The critic read `experiments/stable_failure_v1/DRAFT.md` (draft 1), the DefiLlama reader, the Pendle dossier, R549's
PREREG and the reader's incident table. It made no DefiLlama or price call and opened no R549 result. Its verdict: not
freezable.

## Findings (condensed, its words) and my verification
| # | Finding | Verified | In draft 2 |
|---|---|---|---|
| B1 | The break-even "h* = (Y_promised − 1.52)/(s × L) in the same units" is not a rate. Expected loss per capital-day is h·s·L/365, so h* = 365·(Y − 1.52)/(10⁴·s·L) = 0.0365·(Y − 1.52)/(s·L); holding time cancels to first order. With s = 1 and L = 0.75: Y 2.0 gives 2.3%, 2.5 gives 4.8%, 3.0 gives 7.2% a year | Yes: I derive the same formula | Formula and an interval over Y 2.2-3.5, fixed before any read |
| B2 | Entry on 1 January supply drops coins born and dead within a year: the young coins are the failure class | Yes | Exposure-based entry, failures per coin-year |
| B3 | The five-name coverage check cannot see unnamed dead coins, cannot be met (deUSD has no series), mismatches names (USD0 vs USD0++; sdeUSD missing), and price-less coins can never fail | Yes (deUSD: `docs/methods/pendle_pt.md`, R549 PREREG) | Coverage measured and reported; no "reachable" verdict |
| B4 | UST (May 2022) is priced by a hard-coded 0 (`finalRes["terrausd"] = 0`), so it would count as missing | Yes, on the reader's quote. UST's collapse is general knowledge, to be checked on a primary record | Named; a constant series is reported as unmeasured |
| B5 | A rate over all peggedUSD coins is not the book's: the filter picks high-yield coins; the 100-issuer-year switch is data-dependent | Yes | Class fixed by a mechanical map from R549's accounting assets; the population rate is context only |
| B6 | 0.90 for 7 days misses USD0++'s repricing to a 0.87 floor and halted redemptions with a held mark; the two missing-day readings are not tied to a verdict | Yes | Second event class (published floor or halt) as sensitivity; readings named |
| B7 | No power, forecast, pre-mortem, cost line or trials | Yes | Added; power shows UNDECIDED is the likely verdict, so the round becomes a measurement |
| m1-m11 | Units of the question; the 1.52 bar already holds a venue-risk allowance; the per-asset supply endpoint; runs across 31 December; censoring at par; sensitivity runs are trials; clustered failures need a cluster bootstrap; the issuer unit must use R549's aliases; open items must be rules | Yes | Each folded in, or named as open |

## Its power calculation (binomial, n = 350 coin-years assumed, 95% Clopper-Pearson)
At h* = 4.8%: a true rate of 1% gives "reachable" 0.99; 3.5% gives "undecided" 0.86; 5% gives "undecided" 0.96; 7%
gives "unreachable" 0.41. With clustering the intervals are wider. With 6-10 known durable failures in 300-400
coin-years, the likely verdict is UNDECIDED.

## What I take from it
The round cannot decide the PT question at the power it has. Its value is the measurement itself: a loss rate per
coin-year with an honest interval, which is the input R549's null fitted on a handful of issuers. Draft 2 is written
as a measurement (Gate 0), not a decision.
