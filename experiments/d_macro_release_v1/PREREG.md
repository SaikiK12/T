# PREREG: d_macro_release_v1. Continuation or reversal after US CPI, payrolls and FOMC releases (M1050)

- **Registry id:** R750
- **Owner (single writer):** the Track D worker of campaign edge-xasset-1 (branch `kiro/edge-xasset-1`)
- **Date registered (UTC):** 2026-12-21
- **Code:** `scripts/run_d_macro_release.py`, tests `tests/test_run_d_macro_release.py`
- **Queue:** M1050, a child of M290 (scheduled-release reactions, UNTESTED). Family: events.
- **Gate:** 0 (screen). Every window here is archive data; the verdict sample overlaps the spent holdout.

Freeze with `lab.prereg.freeze()` before any statistic on event-day outcomes. After that, this file is never edited.

## Question
After a scheduled US CPI, payrolls (NFP) or FOMC statement release, does the first 15-minute move of the BTC, ETH and
SOL Binance USD-M perps continue (T1) or reverse (T2) over the next 4 hours, net of taker cost at 1x, 2x and 3x,
and by more than the same rule earns at the same New York clock time on non-release days?

## The one-page approach (CLAUDE.md)
0. **What the lab knows.**
   - M114/R185 (atlas_v1) put FOMC statement days into one clock class on hourly bars, gross only; nothing confirmed
     by a clock alone.
   - M191/R242 (tsbattery_v1) tested a pre-FOMC long from 14:00 the day before to 14:00 on the statement day, 24
     events, NULL. That window ends where this one starts, so the two do not overlap in time.
   - O3b (`docs/reviews/o3b_daily_vrp.md`) priced one-day straddles by weekday, with no event-day split.
   - The only release rounds are on EIA energy reports in TradFi perps: R368 eventdrift_v1 (first-minute
     continuation over 5 minutes on CLUSDT/NATGASUSDT, NULL), R369 eventlag_fwd (forward), R370 cmelead_v1
     (INCONCLUSIVE).
   - M290 itself is UNTESTED (`registry/methods.csv`), and no round reads crypto minute windows after a CPI, NFP or
     FOMC release (`docs/reviews/edge_xasset_1_prior_20261221.md`, section 1).
1. **Economic question.** Do crypto perps finish pricing a US macro surprise within 15 minutes, or does the first
   move keep going (slow diffusion, late or forced flow) or come back (overshoot by liquidity takers that market makers
   are paid to absorb)?
2. **Mechanism, from primary records** (abstracts read through `api.crossref.org` on 2026-12-21; full texts not
   read):
   - Yang and Wang, "Scheduled FOMC Statements and Cryptocurrency Trading Activity: Intraday Evidence from a 24/7
     Market" (SSRN 6299551; Finance Research Letters 101, 110073, 2026): over 41 FOMC statements 2021-01..2026-01,
     BTC's mean absolute hourly return rises from 0.66% in the hour before to 1.25% in the first hour after, and
     volume by a factor of 2.54. The release moves crypto; the paper does not say which way the move goes next.
   - Shen, Urquhart and Wang, "Bitcoin intraday time series momentum", Financial Review 57 (2021) 319-344: the first
     half-hour of the high-volume session predicts the last half-hour, more so in the sessions with the most volume or
     volatility, "driven by liquidity provision rather than late-informed trading". This is the continuation case.
   - Mercik and Bedowska-Sojka, "When Markets Never Sleep" (SSRN 7434697): on Binance and Coinbase 15-minute books,
     spreads jump by about 2.5-2.8 times at scheduled US releases and the chance that a 100,000 USD order cannot fill
     rises by 20 points. This is the cost case: the first minutes are expensive, which is why entry waits to t0+16.
   - Corbet, Larkin and Lucey et al., "The Impact of Macroeconomic News on Bitcoin Returns" (SSRN 3550842): CPI news
     sentiment had no significant link to daily Bitcoin returns. Daily data, so it says little about 4 hours.
3. **Barrier.** Speed. Desks trade a release within seconds; a retail taker enters 16 minutes later and pays the
   spread and the fee. Any edge left must be slow drift or slow reversal, and must clear 12 bp a round trip.
4. **Fermi** (assumed where marked). The 4 h BTC return on non-release days has sd 180 bp (power below). A rule
   needs a mean of more than 24 bp gross per event to stay positive at 2x. Over the verdict sample's 91 events in
   1,065 days (0.085 events a day), an overlay on idle capital needs 0.39 bp a day to lift cash (1.13) to the bar
   (1.52): about 4.6 bp net per event at 1x, or about 17 bp gross. To pass at 2x with t 2 it needs about 60 bp gross
   per event, about 0.33 sd of a 4 h return. That is large next to a typical 15-minute release move (assumed 50-100
   bp on BTC).
5. **What we see that others do not.** Nothing private. A dated calendar (ALFRED first vintages, Fed pages) and the
   complete Binance minute archive for three coins.
6. **Cheapest decisive observation.** This single run over 187 events on minute bars already on disk.

## Data
- **Prices:** `data/klines_1m/{BTCUSDT,ETHUSDT,SOLUSDT}.parquet`, Binance USD-M monthly 1m klines (data.binance.vision)
  2020-01-01..2026-11-30, SOL from 2020-09-14, 0 missing minutes (SOL 2022-02-26..28 and 2022-04-01..02 filled from
  daily zips). Record `docs/provenance/klines_1m_xasset.json` (4 files, combined 78070e7e…). The runner checks every
  file's sha256 against it before and after the run.
- **Calendar:** `data/macro_calendar/releases.csv` (sha256 57cc1ffc…, the same bytes as the committed
  `research/intake/macro_calendar_20261221/releases.csv`). CPI and NFP dates are ALFRED's first vintage holding each
  reference month, at 08:30 ET (the 47 releases of 2025-2026 match the archived BLS iCalendar, 0 disagreements); FOMC
  dates from federalreserve.gov at 14:00 ET (2021-2026 match `lab/sessions.FOMC`). The October 2025 CPI was never
  published; October and November 2025 payrolls came out together on 2025-12-16 (one event). Record
  `docs/provenance/macro_calendar.json`, checked file by file.
- **Window: 2021-01-01 00:00 to 2026-12-01 00:00 UTC.** 2020 is not read. Binance perps 2020 are a reserved sample
  (`docs/GATES.md:37-49`, batch reads only), so the runner never reads a minute before 2021-01-01 (coin start dates
  are 2021-01-01 and no placebo time falls before it). This replaces the planned discovery start of 2020-01. Disclosed:
  a first power run before this change read BTC's 4 h returns at 233 placebo clock times of 2020-2023, about 58 of
  them in 2020 (non-release days only, no event-day minute, no rule statistic); it gave sd 171 bp. The power below
  uses 2021-2023 only.
- **Splits** (`lab/config.py`, program version 1): discovery 2021-01-01..2023-12-31 (reported, used to choose
  nothing); verdict sample 2024-01-01..2026-11-30 (holds config's validation and holdout; the holdout is spent, so
  gate 0).

## Events
- Every scheduled row of the calendar (CPI, NFP, FOMC) with release_ts_utc in the window is a candidate; rows that
  share a timestamp are one event (only 2025-12-16 NFP+NFP in this window). t0 = release_ts_utc.
- 187 events: 96 in discovery (32 a year), 91 in the verdict sample (2024: 32, 2025: 30, 2026: 29; 34 CPI, 34 NFP,
  23 FOMC). Counts from the calendar only.
- **Release days** (for placebo choice): the New York date of every scheduled release in the file (any year), plus
  each FOMC_UNSCHEDULED date and the day after it.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| t0 | release_ts_utc | ALFRED vintages / federalreserve.gov | scheduled clock, published weeks ahead | before the event | yes: the schedule is public in advance | 2021-01..2026-11 | scheduled row without a clock stops the run |
| r0 = ln(C[t0+14] / O[t0]) | 1m open of minute t0, close of minute t0+14 | Binance USD-M perp, per coin, log return | minutes t0..t0+14, closed at t0+15:00 | t0+15 min | yes: entry is at t0+16 | each coin from 2021-01-01 | missing minute: coin absent from the event |
| side T1 = sign(r0), T2 = -sign(r0) | r0 | as above | as above | t0+15 min | yes | as above | r0 = 0: the coin does not trade |
| entry price | 1m open of minute t0+16 | as above | first trade of minute t0+16 | t0+16 min | it is the fill | as above | missing: coin absent |
| exit price | 1m open of minute t0+256 (60 min: t0+76; 24 h: t0+1456) | as above | first trade of that minute | exit time | it is the fill | as above | missing primary exit: coin absent; missing secondary: left out of that horizon |
| first-passage path | 1m high and low of minutes t0+16..t0+255 | as above | per minute | during the hold | each minute after it closes | as above | missing minute: no first-passage leg |
| placebo time | t0 in New York wall clock minus 7 and 14 days | calendar + tz database | same weekday and clock | before the event | yes | placebo times from 2021-01-01 | New York date is a release day: dropped |

All inputs are point-in-time. The calendar is the schedule as published; ALFRED's first vintage date is the day the
number became public. Single-venue, three named coins chosen before any data: no survivorship question.

## Rule (two trials)
- **T1 continuation:** per coin, side = sign(r0); gross = side × ln(exit / entry), entry at the open of t0+16
  (one minute after the signal closes), exit at the open of t0+16+240.
- **T2 reversal:** side = -sign(r0), the same prices.
- **Event return** = mean over the coins that trade of the coin's net return, so each event is one observation;
  the whole stake is split equally across the coins that trade, 1x leverage.
- T1 and T2 gross are exact negatives of each other on every event. At most one can pass, and the NULL test is the
  same for both. They are still two trials.

## Cost
Binance USD-M taker, base tier: **5 bp a side** as the lab records it (`scripts/run_carrycost_hist.py:17` "Binance
5 bp (taker, base tier)"; `scripts/forward_gatefill.py:52` `BN_TAKER_FEE_BP = 5.0`; `scripts/vrpexec_rule.py:31`
"Binance USDT-M VIP0" taker 5e-4, maker 2e-4), plus **1 bp slippage a side**. **1x = 12 bp a round trip per coin;
2x = 24; 3x = 36.** Every traded coin pays the same, so the event's cost is the multiple × 12 bp. Assumed: the
16-minute delay lets spreads mostly recover from the release-minute widening (Mercik and Bedowska-Sojka); 2x and 3x
cover the doubt.

## Placebo
For each event, the same computation (own r0, own side, same entry and exit offsets) at the same New York clock time
on the same weekday 7 and 14 days earlier, when that New York date is not a release day and the time is not before
2021-01-01. Up to two placebos per event. Event-minus-placebo difference per event = event gross minus the mean gross
of its placebos (events with no placebo leave this test). Costs cancel and are not subtracted.

## Verdict rule (verdict sample 2024-01-01..2026-11-30, each trial)
- **PASS** if all hold:
  - mean event net at **2x** > 0 with plain event-level t ≥ **2.0** (t = mean / (sd / √n), sd with ddof 1);
  - and the same mean over the sd of 10,000 Politis-Romano stationary bootstrap means over events in time order
    (`lab/inference.boot_means`, mean block 3 events, seed 750) is ≥ **2.0**. Deviation from the plan, which named
    `lab/dependent_null.py`: that module only takes a complete 273 × 3 daily panel (`sample()`), so it cannot take
    91 events. `lab/inference.py` holds the lab's stationary bootstrap;
  - the event-minus-placebo difference has t ≥ **1.5**;
  - the mean net at **1x** without the single event with the largest net at 1x stays > 0.
- **NULL** if not PASS and the gross mean (before costs) has |t| < **1.0** (a t that cannot be computed counts as NULL).
- **PARTIAL** otherwise.
- **Yield line:** net bp per day of stake = sum of event nets at 1x / 1,065 calendar days, an overlay on idle capital,
  against cash 1.13 and the bar 1.52 bp a day. Reported at 2x and 3x too.

## Reported, not decided on
- The discovery sample (2021-2023) with every number below.
- Horizons 60 minutes and 24 hours (exit at the open of t0+76 and t0+1456), gross and 1x/2x/3x.
- By event type (CPI-only, NFP-only, FOMC-only; an event counts in each type it holds), by coin, leave-one-coin-out,
  by year with the best year's share of the net sum, the largest event's share, skew, worst and best event, share of
  events with net > 0.
- **First passage (CLAUDE.md rule 17):** from the entry open, target 2|r0| in the trade's direction and stop |r0|
  against it, scanned on 1m highs and lows of minutes t0+16..t0+255; a minute that touches both counts as the stop;
  otherwise exit at the 4 h open. Fills at the level (gaps through a level are not modelled, which flatters the stop).
  Reported: target share of resolved legs against the driftless s/(s+T) = 1/3, the mean cost-adjusted break-even
  (|r0| + 12 bp) / (3|r0|), and the event-level net at 1x. Also on the placebos.

## Power (before the freeze; `python scripts/run_d_macro_release.py power`)
The sd is **not** from event days. It is the cross-sample sd of BTC's 4 h return (open t+16 to open t+256) at the
175 placebo clock times of the 2021-2023 events, which are non-release days by construction: **180.4 bp**. BTC alone
stands in for the three-coin mean (ETH and SOL are more volatile, correlation below 1; assumed about equal). Event
days are more volatile (Yang and Wang: first-hour absolute return about 1.9 times the hour before), so a 1.5x sd row
is shown. n = 91 verdict events.

| True gross per event | Net at 2x | Expected t (sd 180) | P(t ≥ 2) | Expected t (sd × 1.5) | P(t ≥ 2) |
|---|---|---|---|---|---|
| 10 bp | -14 bp | -0.74 | 0.003 | -0.49 | 0.006 |
| 20 bp | -4 bp | -0.21 | 0.014 | -0.14 | 0.016 |
| 40 bp | +16 bp | 0.85 | 0.124 | 0.56 | 0.075 |
| 60 bp | +36 bp | 1.90 | 0.461 | 1.27 | 0.232 |

Power at the 2x t alone is under 50% even at 60 bp an event; the placebo and bootstrap conditions lower it further.
The 80%-power effect is about 78 bp gross per event (sd 180) or about 104 bp (sd × 1.5). **This is a futility
screen**: it can find a large effect or rule out the gross |t| ≥ 1 region; it cannot confirm a 20 bp effect. Gross
expected t at 20 bp is 1.06, so the NULL bar (|t| < 1) is crossed by small real effects about half the time.

## Pre-mortem: "it failed because..."
1. The release is priced within seconds; after 16 minutes the 4 h return is noise around zero, and both trials are
   NULL. (Most likely.)
2. The cost: a real 15-25 bp continuation exists but dies at 24 bp a round trip, so a PARTIAL at best.
3. One event carries it (for example a 2024-2025 CPI that started a trend), and the without-largest condition fails.
4. FOMC, CPI and NFP behave differently (say FOMC reverses after the press conference at 14:30 ET, CPI continues),
   and the pooled mean cancels. The by-type table shows this but cannot decide on it.
5. The placebo days carry the same rule's sign (generic intraday momentum at 08:30 or 14:00 ET), so the difference
   t fails even with a positive net.

None changes the design.

## Look-ahead audit (written by me; no critic available)
- r0 ends with the close of minute t0+14 (time t0+15:00); entry is the open of minute t0+16, so one full minute
  passes between signal and fill. Tested (`Timing`, `Signal`).
- The side uses r0 only. The exit and first-passage path start at t0+16.
- t0 is the scheduled time, known weeks before. The FOMC 14:00 ET statement and CPI/NFP 08:30 ET are published
  clocks. A release that came out late or early would make r0 measure the wrong minutes, not see the future.
- The calendar was built from ALFRED vintage dates and Fed pages without any price data (FEAT-002); its file is
  hashed here.
- The placebo choice uses the calendar only (release days), never prices.
- The power sd reads BTC prices on placebo (non-release) days of 2021-2023 only; the 2020 read before the change of
  window is disclosed above. No event-day minute and no rule statistic was computed before this freeze; the tests run
  on synthetic data only.
- Coin start dates and the placebo floor keep every read at or after 2021-01-01 (tested).

## Self-check (no Haiku critic was available)
No critic model was available to this campaign. In its place: the pre-mortem and look-ahead audit above; three
mutations of the runner on a scratch copy outside the repo (side sign flipped, cost term fixed at 1x, entry offset
15 instead of 16), each caught by the tests (5, 4 and 4 failures; a fourth mutation of the event-level cost line
is caught by the end-to-end test); and a reading of the 2020 reserved-sample rule that changed the window before the
freeze.

## Multiplicity
Two trials (T1, T2), one decision family (M290's scheduled-release reactions). Secondary horizons, types, coins and
the first-passage version are reported, never decided on. Program trials before this round
(`lab.registry.program_trials('registry/rounds.csv')`): **9,785,964**; after: 9,785,966. The raw sum is bookkeeping,
not an independent-test count. No other variant of this rule was run. This result is exploratory beyond its own
two-trial threshold.

## Forecast (outside view, written before the freeze)
- **Family: events.** `python scripts/base_rates.py --family events`: 1 pass in 12 decided, 8% (Laplace 0.14). The
  family's one pass did not survive later confirmations, so the share overstates the prior.
- **π = 0.08** that either direction truly carries 40 bp or more gross per event over 4 hours after a 16-minute
  delay. Below the family rate: the barrier is speed, and every published result found describes volatility, volume
  and spreads, not direction.
- **Power** about 0.2 averaged over the effects that would count (0.08-0.46 from 40 to 60 bp). **α** about 0.001
  (under zero gross the 2x mean is -24 bp, expected t about -1.2, so a t ≥ 2 needs more than 3 sd of luck).
- **P(PASS of either trial) = 0.08 × 0.2 + 0.92 × 0.001 ≈ 0.02**; written as **0.03**. PPV ≈ 0.95.
- **P(both trials NULL) = 0.6** (under no effect, |t| < 1 has probability 0.68).
- **Under 10% P(PASS):** worth its cost because it is cheap (data on disk, one run) and decisive for M290's main
  branch, a payer no round has tested. A NULL closes the 16-minute taker rung; a PARTIAL with a placebo edge names
  the next rung (maker entry or a by-type lane).

## Evidence lineage and admission
- Canonical method ids: M1050 (child of M290). Parent rounds: none read these windows. R185 used FOMC days as an
  hourly clock class (gross), R242 the 24 h before FOMC.
- Decision group: M290's CPI/NFP/FOMC branch. EIA is a separate branch (R368-R370).
- Samples already seen: R185 read hourly bars including release hours, as clock bins; nobody read these
  minute windows for this question. The verdict sample is not fresh in the gate-1 sense.
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 (hashed below). Gate 1 needs
  on-time forward days or an unread archive; this lane meets neither and is gate 0. The dependent null here is a
  stationary bootstrap over events, not the gate-1 calibration; no 10-day trimming; leave-one-coin-out instead of
  leave-two-coins-out (three coins). There is no across-family selection control; the result stays exploratory.
- A PASS earns a forward paper lane (2027 releases, with the 2027 CPI/NFP dates added), not money.

## Stop rules
- One run. `results/.read_started` blocks a second.
- No new horizons, windows, coins, costs or signal lengths after the run; a changed idea is a new lane id.
- A NULL on both trials closes the 16-minute taker continuation/reversal rung of M290 for these three coins. Rungs left
  open: a maker entry, the first 1-5 minutes with a seconds clock, the FOMC press conference at 14:30 ET, and
  surprise-signed (consensus) versions, for which the lab holds no consensus data.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`). Each data folder is also checked file by file
against its provenance record before and after the run (`check_data`).

| File | sha256 |
|---|---|
| `scripts/run_d_macro_release.py` | 0be7284c25c92a4c79545a6ab17623a9a6e80f338d6f375e7f76262973d7ce6f |
| `tests/test_run_d_macro_release.py` | 17b7ef6e0993e0a171f0da94d2048c7d06f353870d42a2786e39b404f61e8e90 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/inference.py` | 96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f |
| `docs/provenance/klines_1m_xasset.json` | 101d9c58f04cbb17a049bf3e16ecfb6d63d53098dfb524434aefda2d58df9066 |
| `docs/provenance/macro_calendar.json` | d88788949872847e1aea96fc9cf77d0c4991f5ec8d9ace6620432c8c08311996 |
| `data/macro_calendar/releases.csv` | 57cc1ffcea3abb609e9edd1f164eb135bc7280812ae6050b5a3496e84019a4c5 |
| `research/intake/macro_calendar_20261221/releases.csv` | 57cc1ffcea3abb609e9edd1f164eb135bc7280812ae6050b5a3496e84019a4c5 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
