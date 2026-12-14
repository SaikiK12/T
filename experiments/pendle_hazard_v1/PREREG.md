# PREREG: pendle_hazard_v1 (R556). The failure rate per coin-year of the tokens Pendle's Ethereum stablecoin PTs pay in

Registry: R556

**Status: frozen 2026-12-10, registered R556.** **Gate 0, a measurement. No money verdict.** Rung d of `docs/methods/pendle_pt.md`, re-scoped to Pendle's own
tokens ("Rung d" section of the dossier: R550's book class holds one of the four issuers that cost R551 money).

## What was seen before this freeze (all of it)
- R550's and R551's FINDINGS, summaries and `markets.csv` (read-only). So the losses of R551's six positions
  (sdeUSD ×2, xUSD, YU, yUSD, vyUSD) are **known before the freeze**. This round is not blind to them; it measures how
  many tokens beside them fail, and over how many coin-years.
- `universe.csv` (a byte copy of R551's, sha256 d5ad4111…): addresses, symbols, issuers, creation and expiry dates.
  No price.
- One format probe of DefiLlama's coins chart on USDC (`ethereum:0xa0b8…eb48`, 2022-01-01 + 500 days): keys
  `coins.{chain:addr}.{symbol, confidence, decimals, prices[{timestamp, price}]}`; 496 points in 500 days, timestamps
  at 23:5x or 00:0x UTC, 4 two-day gaps; a request above 500 points answers 400 ("exceeds the maximum of 500"). Only
  counts, keys, gap sizes and timestamp hours were printed; no price value was printed or read.
- The full probe (`probe`, 2026-12-10) printed only: 178 tokens, 152 with any price, 0 failed requests, and its
  digest. It printed only progress counts, the number of tokens with any price, failed requests, and
  its digest.

## Population (decided here, with reasons)
- **Source:** the 349 markets of R551's universe: Ethereum, the five factories, stablecoin class, matured before R549's
  read date (expiries 2024-03-28 to 2026-11-26), listed and delisted ("flagged") alike. Unit: the token address.
- **Two populations, both reported:**
  - **E (primary): the yield token** each SY holds (`yield_token`, 146 distinct). It is the token a matured PT is paid
    out in through the SY, and the price R551's exit reads (W = ratio / index × the yield token's price).
  - **A (asked): the SY's accounting asset** (`asset_addr`, `assetInfo`, 66 distinct).
- **Why E is primary.** For xUSD, yUSD and vyUSD the accounting asset is USDC (`universe.csv`), which did not fail:
  population A cannot see three of the four issuers that cost R551 money, by construction. The SY's frozen exchange
  rate keeps the accounting value at par while the token paid out is worth 5-10 cents (dossier, xUSD SY). E sees all
  four: sdeUSD, xUSD, YU, yUSD, vyUSD are yield tokens; deUSD is an accounting asset.
- **Not covered:** markets maturing after 2026-11-26 (the census file is not in this container, `data/` is absent);
  their tokens are mostly young. Other chains. Markets the factories created that the census could not see.
- **Entry:** the token's listing day, the creation day of the first universe market that names it in that role.
  Exposure runs from there to 2026-11-30 (R550's window end; 2026-12-01 not counted).

## Prices
- DefiLlama's keyless coins API, `coins.llama.fi/chart/ethereum:{addr}?start=…&span=500&period=1d&searchWidth=600`,
  three chunks of 500 days from 2022-11-01. Each timestamp is mapped to its nearest UTC midnight; a later point on the
  same day overrides. A price that is not finite and positive is not a quote.
- The responses are saved to `results/probe/` (ignored by git, archived as `results/probe.tar.gz`), and one digest
  over them (R550's `probe_digest`) is written below. `run` refuses a probe that differs or a token without its three
  chunk files.

## Rule (R550's, imported from `scripts/run_stable_failure.py`, not copied; L106)
- **Failure:** 7 days in a row below 0.90 of the reference, dated to the run's start; R550's quote-stop exception (a
  last quote more than 30 days before the end: a failure if below 0.90, else censored); exposure counts quoted days
  (main) or quoted and carried days up to 7 (carry); measured needs two quoted days and a non-constant series in the
  window. All by `r550.coin_record`, given a one-row supply on the listing day so its entry is that day.
- **Two references:**
  - **peak (primary):** each quote divided by the running maximum, from the listing day, of the trailing 7-day median
    of quotes. It judges a yield-bearing token against its own value path, not against $1: a token's share price
    rises and a fall of 10% from its own level is the failure. The median keeps one high print from lifting the peak.
  - **par:** the raw price against $1, R550's exact rule, for comparison with R550. A token whose first quote in the
    window is outside [0.5, 2] is not dollar-scaled (its unit measured against $1 at entry, L103) and is left out of
    the par reading only, listed by name.
- **Readings:** main and carry for each cell. **Cells:** {E, A} × {peak, par}, plus **live** (E and A, peak):
  exposure ends the day after the token's last market expiry, the exposure a PT holder bore. For population A this is
  the last expiry of any SY sharing the asset (USDC runs to late 2026), so the live cut matters for E only.
- **Primary:** E, peak, main.
- **Intervals:** exact Poisson (Garwood), the coin bootstrap (10,000 draws, seed 550), and a bootstrap by issuer
  (R550's `cluster_boot` keyed on the issuer of `universe.csv`).
- **Against the h* band** (R550's `h_table` at the 1.52 bar: 2.56-14.45%) in words (below, inside, above) for the
  point and each interval end; and beside R550's 2.69% (book class) and 12.6% (all dollar coins), constants quoted
  from `experiments/stable_failure_v1/FINDINGS.md` section 3.
- **Names:** an accounting asset's symbol is DefiLlama's (`universe.csv`'s `asset` names the market, not its
  accounting asset), or the address prefix when unpriced.
- **Translation, outside the measurement:** h × L / 365 × 10⁴ bp a day at L 0.5, 0.75, 0.97.

## Blind zones (L104)
- **Failures it cannot see:**
  - a token with no DefiLlama price (unjudged, listed; the rate excludes it);
  - **a token with one quote, or none, in its window** (critic item 1): R550's `coin_record` requires two quoted days
    to measure, so a one-print failure of such a token is dropped from both numerator and denominator. Their count is
    reported by reason (`unjudged_by_reason`: no price, no quote in window, one quote, constant) and each is listed
    by name; this biases the rate down;
  - the main reading is the lower side: a missing day breaks a run; carry is the upper side;
  - the peak is a running max of 7-day medians: it sits at or below the top quote, which biases toward fewer failures,
    and a rise held 4 or more days sets it for good (a false failure if it reverts by 10%);
  - the par reading leaves out tokens first quoted outside [0.5, 2], which drops any token already below 0.5 at
    listing (par only; the peak reading keeps them);
  - a token whose quotes stop during its fall above 0.90 of the reference, or less than 30 days before the end after
    fewer than 7 days below;
  - a slow bleed: the peak rule sees a cumulative fall of 10% from the running peak, so a bleed is seen once it reaches
    10%; a fall of 9% is never seen;
  - a halt of redemptions with a price near its peak;
  - a run with one missing day inside it (main reading; carry bridges it);
  - tokens only in markets maturing after 2026-11-26, other chains, and markets the factories made that the census
    missed (survivorship of a different kind than R550's: the census is from factory logs, so delisted markets are in).
- **False alarms it can raise:** a single low last print more than 30 days before the end (R550's quote-stop
  exception) on an illiquid token; a token trading at a premium that collapses to its redemption value by 10% or more
  (a premium, not a loss); a junior tranche or LP token whose price legitimately moves 10%; a thin feed with 7 low
  prints in a row.
- **Results it cannot return:** a rate per issuer; any rate before 2023 (the first listing is 2023-03-24); a
  dollar-weighted rate (equal weight per token).

## Critic before the freeze
`docs/reviews/room_20261210/critic_r556_prereg.md`: 1 blocking item (one-quote tokens), answered in the blind zones and
by `unjudged_by_reason`; minors 2-12 answered there (blind zones, live window for A, the 12.6% comparison, names,
two tests added: live window, causal peak). `check_hashes` checks every Inputs row (`scripts/run_pendle_pt.py:596-605`).

## Pre-mortem: it failed because…
1. Many young yield tokens have no DefiLlama price, so the failing ones go unjudged: coverage is reported first, and
   the four losers' status by name.
2. USDC and other majors sit in both populations with long exposure, diluting the rate: the by-year table and both
   populations show it.
3. The peak rule fires on premium collapses or tranche tokens: every failing token is listed by name and day.
4. The known November 2025 wave dominates: the by-year table, with each year's share.
5. Two tokens of one issuer (yUSD, vyUSD) count twice: the issuer bootstrap.

## Forecast (`registry/forecasts.csv`, written at the freeze)
- F156: the primary point estimate is above R550's book-class 2.69%: p 0.75 (F150 said 0.7; the known failures of
  five E tokens over an assumed 150-250 token-years give 2-3.3% from them alone, plus unknown others).
- F157: the primary point estimate is inside the h* band (2.56-14.45%): p 0.7.
- F150 is resolved by the primary cell.

## Trials
Twelve cells reported (E, A × peak, par, live × main, carry), one primary; trials 12.

## Inputs
`run` refuses if any of these differs.

| File | sha256 |
|---|---|
| `scripts/run_pendle_hazard.py` | a8ea48172caff82794645b74b7c323583a0cb226f10ae888ba9f573612baddda |
| `scripts/run_stable_failure.py` | 5344a23d335376af80130e68f222e1fb302c569ebe8ead23ffcebe3151bca083 |
| `scripts/run_pendle_pt.py` | 8677b625f0021bf97d362fc6cb45c76e59f8b4aa50fadda12bd63f3ab26b18a0 |
| `tests/test_run_pendle_hazard.py` | eb7c2891be0565c2308bf8fc628fe6b8f10f95154de82be8836854cb02e7ac14 |
| `experiments/pendle_hazard_v1/universe.csv` | d5ad4111e32a656f9d960aa5cea9818150dee95999609ffebe1e02c1d83b557f |

Probe sha256: `85fa3620a4fa0e3cd214d8b48544ad95fc84251d940b7e298b48f8f0fc281ad6`
