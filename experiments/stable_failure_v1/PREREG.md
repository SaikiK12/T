# PREREG: stable_failure_v1 (R550). The loss rate of dollar stablecoins per coin-year, against a PT book's break-even

**Status: frozen 2026-12-09, registered R550 (from draft 6).** Rung d of `docs/methods/pendle_pt.md`.
- Draft 1 was read by a critic (`docs/reviews/room_20261209/critic_r550_draft.md`, 7 blocking items), draft 2 by a
  second (`docs/reviews/room_20261209/critic2_r550_draft.md`, about 20 blocking items), draft 3 by a third
  (`docs/reviews/room_20261209/critic3_r550_draft.md`, 3 blocking items) and draft 4 by a fourth
  (`docs/reviews/room_20261209/critic4_r550_draft.md`, 3 blocking items). A fifth read of the fix
  (`docs/reviews/room_20261209/critic5_r550_draft.md`) found 2 blocking items, answered here (tables at the end).
- It is read only after R549's and R551's runs, because it shares their outcomes.
- **What has been read before the freeze, and only this:**
  - two coins' price charts, UST and USDN (below);
  - the list's metadata (ids, symbols, names, gecko ids, mechanisms), to build the known-failure map by id;
  - three coin files' `address` field, to check its format: "0x" and 40 hex characters.

  No supply or price value of the probe has been read.

## What the lab knows (approach item 0)
- R549 (`experiments/pendle_pt_v1/`) replays the agent's PT filter through the failures on 70 issuers. Its power table
  says a book of that size cannot estimate the issuer failure rate.
- M535 (`registry/methods.csv:442`, R488) used DefiLlama's per-coin supply (coin 146, USDe). M192 (`:193`) is a
  different question. The lab holds no stablecoin price series.
- The reader's incident table (`docs/reviews/room_20261208/reader_pendle_pt.md:120-130`): xUSD, deUSD/sdeUSD, USD0++,
  USDe's Binance print, USR.
- **UST and USDN, dated** (`docs/reviews/room_20261209/reader_ust_usdn.md`):
  - UST first printed below $0.90 on 2022-05-09 on a secondary chart (DefiLlama's `coingecko:terrausd`). The paper
    says only "Late on May 9 … the UST price dropped precipitously to $0.75. It hovered between $0.2 and $0.9 for a
    few days" (Liu, Makarov and Schoar, PDF p.29). On the chart, its 7-day run below 0.90 starts by 2022-05-11.
  - USDN's April 2022 dip lasted 2 days; its durable run below 0.90 starts 2022-12-01.
  - **Disclosed:** to date them, the reader opened DefiLlama's price charts (`coins.llama.fi/chart`) of these two
    coins, before the freeze. Both are in the KNOWN list, their failure was general knowledge, and the rule does not
    move. UST's stablecoin-API price is a set zero, so it is reported as unmeasured whatever its chart says. No other
    coin's price has been read.

## Label and why
**Gate 0, a measurement.** The critic's power calculation (binomial, 350 coin-years assumed) shows that a decision
against the break-even would read UNDECIDED most of the time (0.86-0.96 for true rates near h*). So this round
measures and reports; it decides nothing about money. Its use: the hazard input of R549's null and of any credit-like
carry, with an honest interval.

## The break-even it is compared with (critic B1)
- A failure at rate h per coin-year hits every open position on that coin (s = 1, R549's mechanism applied per
  coin) and loses L of face. The loss per capital-day is h·L/365 to first order, whatever the holding time.
- So the break-even rate is **h* = 365 × (Y_promised − 1.52) / (10⁴ × L)** per coin-year: a failure hits every
  open position on that coin (s = 1 per coin). R549 wrote it per issuer; this round's unit is the coin (below), and
  a book holding two coins of one issuer is exposed to each, so the comparison is per coin-year on both sides
  (fourth critic, B2).
- It is fixed now, before any read, as a range, not from R549's outcomes: Y_promised 2.2-3.5 bp a day (R549's
  prediction), L 0.5-0.97.

  | Y_promised \ L | 0.5 | 0.75 | 0.97 |
  |---|---|---|---|
  | 2.2 | 5.0% | 3.3% | 2.6% |
  | 2.8 | 9.3% | 6.2% | 4.8% |
  | 3.5 | 14.5% | 9.6% | 7.5% |

- The bar 1.52 holds a venue-risk allowance of 0.39 bp a day over cash (`scripts/prove_best_edge.py:44-45`). Using
  cash (1.13) instead raises each h* by 365 × 0.39 / (10⁴ × L), which is 1.5-2.9 points. Both are reported.
- **The band:** "inside the h* range" means between the table's smallest and largest cells at the bar, 2.6% and
  14.5% per coin-year (`h_star_band` in the summary). "Below" and "above" are outside it. The word is given for the point
  estimate; each interval's two ends are placed with the same three words beside it (fourth critic, B2). The Y range is R549's prediction
  (`experiments/pendle_pt_v1/PREREG.md`, "Predictions and forecast"), not R551's measured 2.76.

## Data (fetched by `probe` before the freeze, sealed, and hashed at the freeze)
- `python scripts/run_stable_failure.py probe` fetches every response the run needs into `results/probe/` and prints
  only their structure (keys, types, lengths), never a value. It runs only after R549's run (and after R551's,
  which shares R549's outcomes). The probe is too large to commit (`results/probe/` is ignored by git), so the freeze
  writes one digest over its files (`probe_digest`: name and bytes, sorted) as "Probe sha256" below, and `run`
  refuses a probe that differs. The data is fixed before the rule is frozen, and nothing in it is read until `run`.
  A coin request that fails after `get_json`'s four tries is listed by the probe, and a second probe asks again before
  the freeze. **The probe of 2026-12-09:** 365 dollar coins, every coin file present, no failed request, 174 MB,
  prices as 2,166 daily rows of {date, prices: {gecko_id: price}}, coin files with a `tokens` history of {date,
  circulating: {peggedUSD}} (`docs/reviews/room_20261209/critic2_r550_draft.md` has the printed structure).
- `run` refuses (each would otherwise drop a coin or the book silently):
  - a listed dollar coin without its coin file;
  - two dollar coins that share a gecko_id;
  - a coin body with none of the history keys (`tokens`, `totalCirculating`, `history`): a format error. The first
    non-empty list among them is used, in that order, even when a later key also holds rows;
  - a base address of the book not in the form "0x" and 40 hex characters;
  - a book that matches no coin's address: a format error, not a result.

  A coin body that has the key but no dollar supply rows cannot enter. It is listed in `no_supply_history`, not
  refused (third critic, 2).
- **Frozen inputs:** the PREREG's Inputs table hashes the runner, its tests, `scripts/run_pendle_pt.py` (whose
  `check_hashes` the runner calls), `base_map.csv`, this draft, and the room pages
  `docs/reviews/room_20261209/reader_defillama_stablecoins.md`, `reader_ust_usdn.md` and `critic_r550_draft.md` to
  `critic5_r550_draft.md`. `run` refuses if any listed file differs, and refuses a table that does not list the
  runner and `base_map.csv` (tests; fourth critic B3, fifth critic 2).
- A price that is not a finite number is not a quote; such prices are counted (`n_nonfinite_prices`).
- `run` is deterministic on the hashed probe: a second run writes the same files. Its outputs are
  `results/by_year.csv`, `results/coins.csv` (one row per dollar coin) and `results/summary.json` (strict JSON).
- `stablecoins.llama.fi/stablecoins` (the list), `/stablecoin/{id}` (each coin's supply history) and
  `/stablecoinprices` (daily prices), per the reader's report from the docs and source
  (`docs/reviews/room_20261209/reader_defillama_stablecoins.md`). The free API publishes no rate limit: a 429 waits
  and retries, and is never cached.
- Known before the freeze from the source: "Assets without a gecko_id never have a price entry", and
  `finalRes["terrausd"] = 0` is a set value. A constant series counts as unmeasured, never as a price.

## Rule
- **Population: exposure, not a 1 January census** (critic B2). A peggedUSD coin enters on the first day its supply is
  at least $10m in its own history.
- **Exposure counts quoted days only** (second critic, 10-11). A day is exposure in the main reading if the coin has a
  price that day; in the carry reading, also if the last price is carried (up to 7 days in a row). A day with no
  quote is not survival:
  - it is reported as unquoted coin-years;
  - it breaks a run in the main reading.

  A coin priced from long after its entry adds exposure only from its first quote.
- **Measured:** at least two quoted days in the window (from entry to the end) and a series that is not constant in
  that window (third critic, 1). An unmeasured coin adds neither failures nor exposure; its coin-years are reported.
  UST's set zero is constant, so UST is unmeasured. Had its window held a non-zero print, it would be measured and
  fail under the ordinary rule, dated to its zero run's start.
- **The window** runs from entry to 2026-11-30; 2026-12-01 itself is not counted.
- **Failure:** the daily price below $0.90 for at least 7 consecutive days, counted across year ends and dated to the
  run's start. In the carry reading a carried day counts toward the run like a quoted one. Exposure is the days
  strictly before the run's first day; each reading stops at its own failure (second critic, 6).
- **Quote stop:** a last quote more than 30 days before 2026-12-01.
  - If that last quote is below 0.90, it is a failure dated there. This is the one exception to the 7-day rule: a
    single print can make it.
  - Otherwise the coin is censored there, and its last quote is its last day of exposure.
- **Unquoted coin-years:** the days from entry to a coin's exit with no quote (fourth critic, B1; tests). A coin's
  exit is its failure, its quote stop, or the end:
  - a coin censored at its quote stop exits at its last quote, so its later days are counted nowhere;
  - a coin still quoted within 30 days of the end exits at the end, so its trailing days without a quote count as
    unquoted.
- **Readings** (critic B6): main and carry. Each has its own estimate and its own two intervals; no envelope is formed
  (second critic, 7).
- **Unit: the coin** (DefiLlama's id), for both classes. DefiLlama names no issuer, and R549's issuer labels name the
  wrappers' protocols, not the base coins' issuers (second critic, 14-20). So draft 2's "an issuer that fails through
  two coins fails once" is withdrawn. Two coins of one issuer count twice. Named in the pre-mortem.
- **The book class** (critic B5): the base coins in `base_map.csv`, R549's accounting assets mapped to their base
  coin by ERC-4626 `asset()`. The file has no type column; its two LP rows share USDC's base address with fUSDC, so
  they add no coin. The map is frozen:
  - base coins are matched to DefiLlama coins by the `address` field of their coin file, never by symbol (20 symbols
    repeat among DefiLlama's dollar coins);
  - an address is used only in the form seen before the freeze, "0x" and 40 hex characters, lower-cased. Any other
    form (another chain, a prefix) is counted in `n_address_not_evm` and stays unmapped (third critic, 3);
  - the row whose token calls itself Mock-USDG is a test token and is left out, which leaves 52 base addresses
    (49 distinct symbols);
  - the unmapped base addresses and their share are reported.

  DefiLlama gives one address per coin, so a coin whose listed address is on another chain stays unmapped. The match
  is by address alone, with no chain compared (`base_map.csv`'s `chain` column holds asset names, not chains).
- **Known failures, matched by DefiLlama id from the list's metadata:**

  | Coin | Id |
  |---|---|
  | UST (Terra) | 3 |
  | USDN (Neutrino) | 12 |
  | deUSD (Elixir) | 210 |
  | USD0 (Usual) | 195 |
  | USR (Resolv) | 197 |
  | USDX (Stables Labs) | 214 |

  Stream's xUSD, Elixir's sdeUSD and USD0++ are not in DefiLlama's stablecoin list, and are named as absent.
- **Coverage, reported before any rate** (critic B3, B4):
  - each known failure's entry, measured status, first and last quote, and failure day under both readings; a known
    id listed under another peg says so;
  - the number of entered coins whose last quote, over all their prices, is more than 30 days before the end
    (`n_stale_quote_entered`; a coin whose quotes end before its entry is counted; a coin never quoted is not, and
    shows among the unmeasured);
  - coins with no gecko_id, coins with no dollar supply rows (`no_supply_history`), addresses in another form;
  - unmeasured and unquoted coin-years.
- **Estimates:** failures ÷ coin-years for the book class and for all dollar coins. Each has two intervals:
  - a percentile bootstrap over coins (10,000 draws, seed 550), which undercovers when few coins fail (the count of
    failing coins is reported beside it);
  - an exact Poisson (Garwood) interval over the coin-years, the narrower reference.
- **Sensitivities, each a trial:** $1m entry, the 0.95 threshold, and the UST bound.
  - The UST bound counts UST as a failure on 2022-05-11, with its exposure from entry to that day assumed, since the
    API cannot price it. It adds one failure and all those assumed coin-years. The date's own uncertainty is about
    2 days (2022-05-11 is the latest start the reader allows).
  - `sensitivity.ust_bound.ust_bound_applied` says whether the bound fired (the top-level flag is always false). It
    cannot fire if UST entered after that date or never entered.
  - Draft 2's "second event class" (published floors and halts) is withdrawn: no primary dates were frozen for it.

## What is reported (no verdict)
1. The by-year table first: quoted coin-years, failures and the failing coins by name. It is the main reading's
   only; a carry-only failure appears in `coins.csv` and the estimates, not in this table.
2. The coverage table.
3. The loss rate per coin-year with both intervals, set against the h* table above, in words: "inside", "above" or
   "below" the h* range for the point estimate (see "The band"), each interval end placed beside it, with no money
   consequence.
4. The sensitivities: $1m entry, 0.95 threshold, the UST bound. Each is a trial.
5. The h* table at cash (1.13) beside the one at the bar. It is a second yardstick, not a trial.

## Forecast (to `registry/forecasts.csv` at the freeze)
- The lab's prior on the book class's durable-failure rate, assumed: 1.3-6.7% a year, from 5-10 known events over
  an assumed 150-400 coin-years. That overlaps the h* band (2.6-14.5%), which is why no verdict is set.
- Point forecast, assumed: the main-reading rate for the book class lies inside the h* range with probability 0.6.
- The h* table's middle row (2.8) is this draft's own midpoint; R549 gives only the range 2.2-3.5.

## Pre-mortem: it failed because…
1. The list dropped the dead coins, so the rate is survivorship-biased low. The coverage table shows it first.
2. UST and the 2022 cohort are unmeasured (a set zero, no series). Named, not counted as non-failures; the UST
   bound shows the rate with UST in.
3. Wrappers did not map to base coins, so the book class is small. The unmapped share is reported.
4. A repricing like USD0++ sits at 0.87-0.92, near the threshold, and USD0++ is not in the list. The 0.95
   sensitivity shows the threshold's weight; floors and halts are not counted.
5. Failures cluster (the 2025-11 wave), and two coins of one issuer count twice. Both intervals are too narrow
   then; the bootstrap over coins does not model a wave.

## Blind zones (L104)
- **Failures it cannot see:**
  - a coin that left DefiLlama's list before the probe (survivorship: the rate is a lower bound);
  - a coin with no gecko_id (no price);
  - a coin that failed before reaching $10m supply;
  - a run shorter than 7 days;
  - a coin whose quotes stop during its fall, and whose last quote is still at or above 0.90;
  - a coin whose quotes stop during its fall less than 30 days before the end, after fewer than 7 days below 0.90:
    the main reading counts those days as survival (the carry reading can bridge them and fail);
  - a coin with no dollar supply rows (it cannot enter; listed);
  - in the main reading, a run with one missing day inside it: the count restarts after the gap (the carry reading
    bridges it);
  - a repricing that hovers near 0.90: one print at or above 0.90 resets the run in both readings;
  - a feed constant at any value: the coin is unmeasured, never a failure;
  - a halt of redemptions or supply while the price stays near par: the rule reads the price only;
  - a coin whose quotes end before its entry: unmeasured (and counted in `n_stale_quote_entered`);
  - a failure before the first price row (about 2020-12).
  - a wrapper priced near par while its base coin depegs. The book class is keyed on base coins, which limits this.
- **False alarms it can raise:**
  - a single bad print below 0.90 as a coin's last quote counts as a quote-stop failure;
  - in the carry reading, one quoted day below 0.90 followed by six days without a quote makes a run of 7.
- **Results it cannot return:** a rate per issuer, and a rate before about 2021, since the price rows cover 2,166
  days (about 5.9 years) to the probe.

## Answers to the second critic (draft 2)
| Item | Answer |
|---|---|
| 5 quote-stop trigger | Written: 30 days before the end, below 0.90 a failure, else censored |
| 6 carry-only failure | Each reading's exposure ends at its own failure (test) |
| 7 interval envelope | Withdrawn: each reading has its own intervals |
| 8 one quote is measured | Measured needs two quoted days and a non-constant series |
| 10-11 exposure without quotes | Quoted days only; unquoted coin-years reported (test) |
| 12 missing coin file | `run` refuses (test) |
| 13 UST unbounded | The UST bound sensitivity (test) |
| 14-16 issuer and class by symbol | Book class by base address from the coin files; no wrapper symbols; Mock-USDG out |
| 17 renamed coins | Known failures by DefiLlama id (USDN is id 12 whatever its symbol) |
| 18-20 ALIASES, issuer dedupe, cluster unit | Withdrawn: the unit is the coin, said so |
| 21-22 base-map counts, mock | 53 distinct base addresses, 52 without the mock; 49 distinct symbols without it |
| 24-25 bootstrap guard, NaN | All-NaN guard; failing-coin count reported; strict JSON |
| 27 `tokens` key unverified | Checked on three coin files' keys before this draft (metadata); `parse_supply` now raises without it (test) |
| 29 second probe | One clean probe (no failed request), so no second probe |
| 30-35 blind zones | Written above |
| 36 coverage on failure dates | Coverage reports first and last quote and the failure day per reading, not a price on a date |
| 37 unmapped share | Reported |
| 38 second event class | Withdrawn |
| 39 "inside the h* range" | Defined: 2.6-14.5% at the bar |
| 40 "no price read" | Rewritten: what was read is listed at the top |
| 41-46 attribution, prior, test count, Y source, rounding | Fixed |
| 47 tests | See the third critic's table |

## Answers to the third critic (draft 3)
| Item | Answer |
|---|---|
| 1 constancy over the whole series (blocking) | Judged in the window from entry (test: 1.0 before entry, 0.0 after is unmeasured) |
| 2 empty or non-dollar body passes silently (blocking) | Listed in `no_supply_history` and reported; a body without any history key still refuses (test) |
| 3 address format unchecked (blocking) | Only "0x" + 40 hex is used, other forms are counted; `run` refuses a book that matches no coin (tests) |
| failure-day wording | "Exposure is the days strictly before the run's first day" |
| carried days in a run | Written: a carried day counts toward the run |
| single-print quote stop | Written as the one exception to the 7-day rule |
| trailing unquoted days | Defined: entry to exit; a censored coin's later days are counted nowhere |
| UST bound silent no-op | `ust_bound_applied` reported; its ~2 days of assumed exposure named |
| by_year main only | Said in "What is reported" |
| cash a sensitivity | It is a table, not a trial |
| `n_stale_quote_listed` | Renamed `n_stale_quote_entered`: it counts entered coins |
| 50 symbols | 49 without the mock |
| type-0 wording | Rewritten: the file has no type column |
| shared gecko_id untested | Tested |
| outputs not named | Named under "Data" |
| 2.8 midpoint, UST date, prior | Labelled the draft's own, ~2 days, assumed |

17 tests: the break-even formula, the 7-day rule and gaps, entry and constants, the quote stop, a fake probe end to
end, quoted exposure, the UST bound, window constancy, no-history and other-chain addresses, a body with no history
key, the Poisson interval, the command, and four refusals (a changed probe, a missing coin file, a shared gecko_id,
a book with no match), plus the refusal before the freeze.

## Answers to the fourth critic (draft 4)
| Item | Answer |
|---|---|
| B1 unquoted days, draft and code differ | Defined as entry to exit; the fresh and stale cases are tested |
| B2 issuer-year against coin-year; point or interval | Both sides per coin-year (s = 1 per coin); the word is for the point estimate, each interval end placed beside it |
| B3 base map not hashed | The Inputs table hashes it with the runner and its sources; a changed base map refuses (test) |
| book address format | `load_book_addresses` refuses any base address not "0x" + 40 hex |
| first non-empty history key | Used (test) |
| stale count misses quotes that end before entry | Counted over all prices |
| UST bound "2 days" | Rewritten: one failure plus the assumed coin-years; 2 days is the date's uncertainty |
| UST with a non-zero print | Branch written |
| NaN price resets a run | Not a quote; counted (test) |
| top-level `ust_bound_applied` | Read in the sensitivity; said so |
| known id under another peg | Shown with its peg |
| carry-only failures "in the coverage" | Corrected: in `coins.csv` and the estimates |
| 50 against 49 symbols, `chainBalances` key | Fixed |
| missing blind zones (gap inside a run, repricing, constant feed, halts, quotes ending before entry, failures before the price rows) | Added |
| window end, chain not compared | Written |

Then 21 tests: those above, plus the unquoted days of a fresh and a stale coin, a non-finite price, the first non-empty
history, and a changed base map.

## Answers to the fifth critic (the draft-4 fix)
| Item | Answer |
|---|---|
| 1 "per issuer-year" left in the break-even section (blocking) | Per coin-year there too |
| 2 the refusal depends on the freeze listing the rows (blocking) | `run` refuses a table without the runner and `base_map.csv` (test) |
| point estimate in "What is reported"; band unit | Written |
| room pages not enumerated | Listed under "Frozen inputs" |
| two non-empty history keys | The first in order is used; written |
| never-quoted coins and the stale count | Written: they show among the unmeasured |
| "counted as a quote stop" | Corrected |
| no test of the base-address refusal | Test added |
| the commit trailer | No change: the trailer follows this session's attribution instruction |

23 tests. The sixth read (`docs/reviews/room_20261209/critic6_r550_draft.md`) found no blocking item; its
minors are applied (the test count, the refusal message pinned, the room pages listed one by one in the Inputs table).

## Freeze (2026-12-09)
- Six critics read the drafts before the freeze (`docs/reviews/room_20261209/critic_r550_draft.md`,
  `critic2_r550_draft.md` to `critic6_r550_draft.md`).
- Trials: 4 (the main estimate and three sensitivities). Program trials 9,785,841 -> 9,785,845.
- Forecast: `registry/forecasts.csv`, id `R550-book-inside-hstar`, p 0.6 (assumed, above).
- `run` is deterministic on the hashed probe and runs once; its outputs are committed with the FINDINGS.

## Inputs
`run` refuses if any of these files differs from its hash.

| File | sha256 |
|---|---|
| `scripts/run_stable_failure.py` | 5344a23d335376af80130e68f222e1fb302c569ebe8ead23ffcebe3151bca083 |
| `tests/test_run_stable_failure.py` | 100958a3a20582cd89dde6ad8e3bf064fc24b6d63d31e50faaf6b179da6a5faf |
| `scripts/run_pendle_pt.py` | 8677b625f0021bf97d362fc6cb45c76e59f8b4aa50fadda12bd63f3ab26b18a0 |
| `experiments/stable_failure_v1/base_map.csv` | 83c094c8048502479735150dda5a43c862fba9b217c2c556a3bd07bdf33dbb4c |
| `experiments/stable_failure_v1/DRAFT.md` | 6b6b2e388dcc2ddf3c3349a50c5412e0c9c57cd5b4122734765c9e802f48ed0f |
| `docs/reviews/room_20261209/reader_defillama_stablecoins.md` | 8dccf27f7b1c6b1f730b0a1ccd40312f99ba4a1db3ccdb7ed1d95bdf6e403f4c |
| `docs/reviews/room_20261209/reader_ust_usdn.md` | ebd5fe93e58e6628023b92e3cd6a5e9f6d4daea853e9c332c3a3c78520fc7237 |
| `docs/reviews/room_20261209/critic_r550_draft.md` | 3af6688c20aad71dfe8b52ec9904be70473aba6b6103ae7cd183a2c396c97165 |
| `docs/reviews/room_20261209/critic2_r550_draft.md` | 91f4bbdaae118a07997983077b00d2311f997bedbd923bf5a304bd8ec81a3b3b |
| `docs/reviews/room_20261209/critic3_r550_draft.md` | 8016b4db1f1dd4eedc7ef62e7031370991ba82859349729aa530a8ae349600d7 |
| `docs/reviews/room_20261209/critic4_r550_draft.md` | fc7ce42a0bb1c710339c4fb3f36e8b177ad0803fda7be5125f6c334d8f4df30b |
| `docs/reviews/room_20261209/critic5_r550_draft.md` | fc159a57c0666891ba97ff859e54425940a49037314a93c31a9ad145471c721c |
| `docs/reviews/room_20261209/critic6_r550_draft.md` | 31843b24ed9b699f0144703f242e22290db204723879417282daac2d7e81fa44 |

Probe sha256: `4612f60db38f9823e4edf1c5a9c19335f499b73c68fba01e67fac019f2b81d77`
