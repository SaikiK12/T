# PREREG: R563 llm_replay_v1, I trade masked Binance perps from July to September 2026 as if live

- **Registry id:** R563. **Family:** charts (discretionary prediction from price, flow and positioning; base rate 0 of
  20 decided passes, `scripts/base_rates.py`).
- **Owner's request (2026-12-16/17):** "va trader en live… c'est toi qui trade… prends les anciennes données, les
  regarde pas entièrement et fais comme si c'était du trading live et vois ensuite si t'as été positif… tu dois être au
  max de tes capacités" ; then "réfléchis à plusieurs sur quoi changer dans les règles… les meilleurs et les plus
  réalistes". Real orders and money stay the owner's (AGENTS.md 5-6); this is a replay on held data.
- **What it answers:** does my reading of a coin's recent price, flow, open interest and funding predict its direction
  over the next one to five days well enough to trade it net of Binance costs, judged against the same trades taken in
  the opposite direction? It is not a test of a rule: the rule is me.

## 0. What the lab and the field know
- **The lab** (`scripts/seen_rounds.py --pages` on "blind replay", "discretionary", "trend", "copy trading",
  "trailing", "look-ahead"): no lab round has tested a discretionary trader on masked data. The nearest:
  - chart and pattern rules: 0 of 20 decided passes (base rates); the crowd's folk levels 0 for 10 (CLAUDE.md lenses);
    round NQ levels NULL this morning (R562);
  - R237 cross-asset time-series momentum NULL (`docs/reviews/room_20261201/miss_151_a.md:88`);
  - R561: OKX leads with the best 90-day ratio lost the most in the next 50 days; 94% average down
    (`experiments/okx_leads_v1/FINDINGS.md`);
  - L120 and rule 17: every payer the lab kept is short convexity; a convex trade's edge is its hit rate above
    (s + c)/(s + T).
- **The field** (a Haiku reader, abstracts only, not read in full; labelled as leads):
  - Glasserman and Lin (arXiv 2309.17322): with GPT on news, "the anonymized headlines outperform, indicating that the
    distraction effect has a greater impact than look-ahead bias". Masking names is the standard guard.
  - A look-ahead probe (arXiv 2512.23847) finds recall "materially positive throughout the in-sample period" and
    collapsing "right after the training-data cutoff"; a prospective test (arXiv 2612.04972) certifies "the absence of
    look-ahead with a scramble test".
  - Kaminski and Lo, "When do stop-loss rules stop losses?" (2014): stops add value when returns are serially
    correlated. The power simulation below shows it: with random directions and a trailing stop on trending paths the
    net is positive (+0.02 R a trade). That is why the decision rests on the mirror, not on the net alone.

## 1-6. The page
1. **Question.** Above: direction skill net of cost, from masked daily snapshots, on a window my training data never
   saw.
2. **Mechanism.** None fixed in advance. Whatever I use (trend persistence, crowded positioning, funding extremes,
   breadth) must show up as a mirror difference X > 0: the same entries, stops, targets and management, in the
   direction I chose against the opposite one.
3. **Barrier.** None for the information: every field shown is public. The only claim is that the reading is
   better than a coin flip.
4. **Fermi.** Costs per trade (taker 0.05% a side, Binance FAQ 360033544231 read 2026-12-17; slippage 2-5 bp a side,
   assumed) against a stop of about 2 ATR (10-20% on these coins): about 0.01-0.02 R a round trip. Power at q 0.60
   (the share of drift signs I call right in the simulation): mean X +0.08 R.
5. **What I reach.** Six masked coins a day for 81 days, with fields a discretionary trader reads; one decision a day.
6. **Cheapest decisive observation.** This replay: about 200 trades and 486 calls, scored once at the end.

## Data (sha256 pinned; the engine refuses on a mismatch)
| file | sha256 |
|---|---|
| experiments/llm_replay_v1/replay.py | 44343d156c278bbd671804b4f2aa552fc2a35cc330c98eab4de4b8f7c6bbb7a4 |
| experiments/llm_replay_v1/inputs.sha256 | 93427b5a0aa2f7c12281085eb31d9d3a79ef872098bca0b5817f19bfa42d3576 |

`inputs.sha256` holds the sha256 of the universe list (36 symbols), of the metrics manifest, and of each of the 108
files read (`data/klines_1h`, `data/metrics_r563`, `data/fundingRate`, one each per symbol). Every command verifies all
of them.

**Metrics fetched for this round** (`fetch_metrics.py`, 2026-12-17): the lab's `data/metrics_1h` holds a coin's day only
when the coin was among the most traded that day or in the next 35 days (`scripts/fetch_metrics_full.py:4-8`), so a
card showing or lacking open interest would have told the future (a practice card in March showed "n/a"). Every
archived day from 2026-03-01 to 2026-09-30 was fetched for the 38 coins of the first universe from data.binance.vision and reduced to hours
by `lab.flow.reduce_metrics` (an hour's row averages the ratios of the snapshots stamped in that hour and keeps its
last open interest, so a row stamped before the decision holds only earlier snapshots). The fetch printed counts only;
the days missing from the archive are listed in `data/metrics_r563/manifest.json`.

## Rules decided with the room (four Haiku reports, 2026-12-17; what I took, what I left)
- **Execution** (room 1). Taken: market entry at the open of the 00:00 UTC bar; Binance taker 0.05% and maker 0.02%
  (checked on the FAQ page); slippage by the coin's median daily quote volume over the 30 days before the decision,
  2 / 3 / 5 bp a side above 1 bn / 200 m / below (assumed), 1.5 times that at stops and stop entries; a gap through a
  stop fills at the open; a stop and a target inside one hour count as the stop; a trailing stop follows the extreme
  close, so the bar that sets it cannot hit it; funding paid or received at each settlement with entry ≤ settlement
  < exit, an entry at the 00:00 open paying the 00:00 settlement; equal risk: 1% of capital to the initial stop,
  notional capped at 1x a trade and 3x for the book; a coin whose data end inside a hold exits at its last close
  minus 10%. Checked myself: Binance hourly opens equal the previous close in about half the hours (0.48-0.54 on four
  coins, May-June 2026), so the open is a trade, not a carried close (L088 does not apply). Left: liquidation (at 3x
  for the book and a stop under 33% away, the stop comes first; a gap beyond it is not modelled, see blind zone).
- **Leakage** (room 2). Taken: coins masked (stable ids K01-K36, as a live trader knows what they hold), prices rebased
  to 100 at the decision, no dates, no price levels (the round-level distance of the draft is dropped, and open
  interest is shown in % changes only: its value over its size is the price); one clock: a step shows only data
  before its decision time, outcomes appear only when they happen; hash-chained orders file, committed and pushed at
  least every ten steps; no web search and no other reading of July-September 2026 data until the score.
  Left: starting on 07-31 so the lookback is past the cutoff (it halves the sample; what the lookback can reveal is
  the date, and the date alone does not give the outcome). Left: synthetic and pre-cutoff canaries mixed into the
  cards (they cost decisions; the mirror already cancels any exit or sizing artifact, and the selection measure below
  is robust to a market tilt).
- **Statistics** (room 3). Taken: the mirror X = (R(d) − R(−d)) / 2 on gross R, exact sign-flip over whole weeks
  (12 weeks, 4,096 sign vectors); the net's t clustered by week; Holm over three tests (a fourth, against momentum, dropped before the freeze); the hit rate only as a
  description (its size is 9-13% under drift dispersion); a call on every shown card for power; the learning slope
  as a description. Left: 300 snapshots (the window holds 81 trading days; the calls give the power instead).
- **Practice** (room 4). Taken: market, limit and stop entries with a 24 h life; a daily look at open positions with
  close, half and stop moves only toward the trade's favour; no adding, no averaging down; style declared (trend,
  revert, other) and scored apart; a card for every held coin; breadth across the universe; OI shown against the price
  (new longs, short covering, new shorts, longs leaving); funding and its 90-day percentile; the top-trader ratios
  labelled "one input". Left: 30-40 dates of ten coins (one decision a day over 81 days gives more dates).

## What I know about the window before the first step (disclosed)
- I have no specific memory of crypto prices or events after about June 2026.
- From the lab: BTC about 73,900 on 2026-05-31 (open interest value over size in `data/metrics_1h`, read while
  building this engine), about 80,100 on 2026-10-26 and 45,700 on 2026-12-14 (R561). The net BTC move from June to
  late October is therefore known to be modest and up (about +8%), not its path. The critic asked to delete this; it
  stays, because deleting it would hide a fact I hold, not remove it. It can bias my market timing (H1, H2): the
  market-neutral calls and the selection measure remove the day's common move, and the reading rule above applies.
- While building the engine I saw March 2026 cards (practice mode) and no card or price after 2026-06-30. The window's
  data are on disk (klines and funding for months; the metrics fetched today, counts printed only). The guard is my
  conduct, auditable in the session transcript: no command reads July-September data except `replay.py show`,
  `submit` and `score`.
- The mask can be derived: `inputs.sha256` names the symbols and the seed is in the code. I do not derive it while
  trading; if I did, it would bring knowledge from before the cutoff only (distraction, not outcomes).

## My method at the start (written before any card of the window; it may change, and each change goes in the step's note)
- **Trend (most trades).** Trade with a coin's 7- and 30-day direction when they agree with each other and with
  breadth: time-series momentum in crypto at one- to four-week horizons is documented but small. Entry: market, or a
  stop entry 0.3-0.5 ATR beyond the last close when the coin sits near its 20-day high or low. Stop 2 ATR, trail 3 ATR,
  no target, up to 120 h. These are the convex trades of rule 17.
- **Crowding (some trades).** Fade a move when positioning is stretched against it: funding in its top decile with
  price up and OI up sharply (late longs), or a fall on rising OI with funding deeply negative (late shorts), ideally
  after a volume spike. Entry: limit 0.3-0.7 ATR better, stop 1-1.5 ATR, target 1.5-2.5 ATR, up to 48 h.
- **Relative strength.** In a rising market prefer the strongest coins for longs; in a falling one the weakest for
  shorts.
- **Risk.** At most three new trades a day and usually one or two. Skip when nothing is clear. Never widen a stop.
  Move a trend trade's stop to break-even after about +1.5 R. Take half of a crowding trade at about +1.5 R. Close
  when the reason for the trade is gone.
- **Calls.** Every card gets the direction my reading favours. Confidence 3 only when trend, breadth and positioning
  agree; 1 when it is close to a coin flip.

## Universe, schedule, cards (code: `replay.py`)
- **Universe:** Binance USDT-M perps with a first hourly bar on or before 2026-04-01, data through June, and a median
  daily quote volume of at least $50 m over 2026-05-01..06-30; metals, oil, single stocks and a country fund excluded
  by name (`EXCLUDE`; MSTR and NVDA, two single-stock perps, were added after the metrics fetch listed them: a
  change made after seeing the symbol list, not any data). Whether a
  coin's data continue after June plays no part (no survivorship). 36 coins.
- **Schedule:** 81 decision times, 00:00 UTC each day from 2026-07-06 to 2026-09-24; at each, six coins drawn at random
  (seed 563 and the day) from those alive (a bar in the last hour and 90 days of history). Weeks start on Mondays.
- **A card** (data strictly before the decision time): ATR14 of daily bars as a share of the close and its 90-day
  percentile; returns 1/3/7/30/90 days; distance to the 20- and 55-day highs and lows in ATR; 30 daily and 30 four-hour
  closes rebased to 100; volume against its 30-day mean; taker buy share; OI changes 1/3/7 days with the 3-day
  quadrant; funding annualised (last three settlements, 30-day mean, 90-day percentile); account and position
  long/short ratios with their 7-day change. The market block: BTC's card in short, breadth (share above the 20-day
  mean, at 30-day highs and lows, median 7-day return, median funding).

## What I submit each step (validated; a refused file changes nothing)
- A call (L or S, confidence 1-3) on each of the six cards.
- Up to three new trades on the cards: direction, style, entry (MKT, or LIMIT / STOP at 0.1-3 ATR from the last close,
  living 24 h), stop 0.3-6 ATR, target none or 0.3-15 ATR, trail none or 0.5-8 ATR, max hold 4-120 h; at most ten
  open and a book notional of at most 3x; not on a coin already held.
- Management of open positions at the step's open: CLOSE, HALF (once), or STOP to z ATR from the entry, only toward
  the trade's favour and behind the last close.

## Scoring (after step 81 only; `replay.py score`)
- **H1** net R per filled trade at 1x cost > 0: week-clustered t, Student with weeks − 1 df, one-sided.
- **H2** mirror X per trade order > 0: gross R of the order as set at entry (entry, stop, target, trail, max hold;
  no management), against its reflection (a long becomes a short with the same distances in ATR; a limit or stop
  entry is reflected to the other side, so either side may fill; a side that does not fill counts 0); exact week
  sign-flip, one-sided. Management is left out because the mirror would copy a timing chosen on my own side of the
  path, which is not zero under no skill (the critic measured about −0.016 R with a take-profit rule on driftless
  paths); the managed X is reported beside it.
- **H3** calls: each card's call traded with a fixed order (market entry, stop 2 ATR, trail 3 ATR, no target, 120 h),
  gross mirror X > 0: exact week sign-flip.
- **Holm** over H1-H3. (A fourth test against momentum was dropped before the freeze: its statistic is not symmetric
  under a sign flip; the momentum rule's own X on my orders is reported.)
- **Trading verdict:** PASS when H1 and H2 pass after Holm, the net per day of capital at 2x cost is above 0, the mean
  X without its best week stays above 0, and the best trade is under 25% of all winning R. Else HARM when H2's lower
  tail is at or under 0.05; else LEAN when H2's raw p is at or under 0.10 and the mean net R is above 0; else
  COST-DEAD when H2's raw p is at or under 0.10 and the mean X is above 0; else NULL.
- **Calls verdict:** PREDICTS when H3 passes after Holm; ANTI when its lower tail is at or under 0.05; else none.
- **A PASS is a pilot.** It earns a forward paper replay on data after September (and a talk with the owner about a
  paper account), never money.
- **Reported, not decided:** the yield line (net per day of capital at 1x/2x/3x, € on 2,000 €, cash +1.13 bp; funding
  is not multiplied at 2x and 3x; the days run from 07-06 to 09-30, so the figure per day is about 7% conservative),
  the months, the best month's share, the max drawdown, the skew, best and worst trades, mean win and loss against
  the break-even hit rate; the managed X; always long and always short on my orders; the selection measure (my coin
  against the same order on the day's other cards); the calls with the day's mean move removed (market-neutral);
  the momentum rule's X on my orders and how often I agreed with it; results by style and by call confidence; the
  learning slope.
- **Reading rule for a leak:** a PASS or PREDICTS whose market-neutral calls and selection measure are at or below 0
  is reported as "timing, exposed to what I know of the market's path", not as skill.

## Power (`power_sim.py` → `power_sim.txt`, through the engine's own `sim_trade`, `flip_p`, `week_t`, `decide`, `calls_verdict`)

300 draws a row; 81 steps in 12 weeks, six cards a step (daily vol 3, 4.5 or 6%, a drift of ±1% a day per card),
2.5 trades a step with the fixed order and no management, fees and 3 bp slippage, no funding. q is the share of drift
signs called right; the stress row adds a weekly market drift (sd 1.5% a day) and a trader leaning one way within each
week with probability 0.8 (dependence one level above the week clustering, L118).

| scenario | mean X (R) | mean net 1x (R) | P(PASS) | P(LEAN or better) | P(HARM) | P(PREDICTS) | P(ANTI) |
|---|---|---|---|---|---|---|---|
| null | +0.004 | +0.023 | 0.050 | 0.107 | 0.033 | 0.037 | 0.057 |
| null + weekly shock 1.5%/day + lean 0.8 | +0.003 | +0.104 | 0.017 | 0.120 | 0.047 | 0.023 | 0.040 |
| q 0.55 | +0.043 | +0.064 | 0.070 | 0.257 | 0.007 | 0.137 | 0.007 |
| q 0.60 | +0.081 | +0.100 | 0.200 | 0.450 | 0.003 | 0.373 | 0.000 |
| q 0.65 | +0.127 | +0.145 | 0.507 | 0.760 | 0.000 | 0.760 | 0.000 |
| q 0.70 | +0.172 | +0.193 | 0.727 | 0.880 | 0.000 | 0.947 | 0.000 |

- Under no skill the net is positive (+0.02 R a trade, +0.10 R under a weekly trend): the trailing stop harvests
  trends whatever the direction (Kaminski-Lo). The mirror X stays near zero, so the decision rests on it.
- False alarms: PASS 1.7-5.0%, PREDICTS 2.3-3.7%, HARM 3.3-4.7%, ANTI 4.0-5.7% (Monte Carlo SE about 1.3 points).
- PASS reaches about 50% at q 0.65 and 20% at q 0.60; PREDICTS 76% and 37%. A NULL bounds q below about 0.6-0.65, not
  at 0.5.
- The trader in the simulation uses one fixed order; my trades vary in exits and size, which changes the variance
  of X.

## Forecasts (into `registry/forecasts.csv` the same hour)
Base rate (charts) 0 of 20. My prior on the edge: π(q ≥ 0.60) 0.05, π(0.55 ≤ q < 0.60) 0.15, π(q < 0.55) 0.80
(crypto time-series momentum at one-week horizons is documented but small; reading a chart is the family that has
never passed here).

| id | event | p | why |
|---|---|---|---|
| F217 | R563 trading verdict PASS | 0.06 | 0.05 × about 0.3 + 0.15 × about 0.1 + 0.80 × about 0.035 |
| F218 | R563 calls verdict PREDICTS | 0.09 | 0.05 × about 0.55 + 0.15 × about 0.25 + 0.80 × about 0.03 |
| F219 | R563 mean mirror X of my trades > 0 (any p) | 0.57 | 0.5 under no skill, about 0.85 with an edge |
| F220 | R563 net per day of capital at 1x > 0 | 0.50 | trailing exits on trends lift the net with no skill; my revert trades and costs pull it down |
| F221 | R563 trading verdict HARM | 0.04 | the false-alarm rate (3-5%) |

P(PASS) is under 10%. The cycle is still worth it: the owner asked for exactly this; it measures, for the first time
in the lab, whether my own reading has an edge at all; the calls bound q, and the trades give the realistic yield of
the way I would trade.

## Pre-mortem (it misled because…)
1. I leaned one way for weeks and the market went that way: H2's week sign-flip treats a week as one unit, and the
   always-long, always-short and selection lines show it; but with 12 weeks a lucky lean can still pass (1.7% in the
   stress row).
2. What I know about BTC's October level tilted me long: the same lines show it; the calls by coin and the selection
   measure do not depend on it.
3. My context is summarised several times over 81 steps; I trade later steps with a summary of the earlier ones, as a
   trader with a journal. Decisions may get worse with fatigue: the learning slope is reported.
4. Hourly bars: stops inside an hour are filled at the stop (plus slippage), never better; a real stop can fill worse
   in a cascade. The 2x and 3x costs show the margin.
5. The cards include BTC (K07 is the market block's coin); re-identifying a coin brings only knowledge from before
   the cutoff, which Glasserman and Lin call distraction.

## Blind zone
- PASS needs a large edge (power table). A NULL does not exclude a small edge.
- It cannot see intraday skill (one decision a day) or a trader's adding to winners (no adds); management skill is
  descriptive only.
- A gap beyond a stop larger than the book's margin (liquidation) is not modelled; the simulation's paths open at the
  previous close, so it understates gap losses.
- A ticker migration inside a hold would be treated as a delisting (last close minus 10%); I did not look for one,
  because the dates a coin's data end are window information.
- False alarms in the simulation: see the null rows of the power table.

## Runner and checks
- `replay.py` (pinned): `show`, `submit FILE`, `score`; `--practice` runs on 2026-03-02..03-21 (seen data, never
  scored); `pins` writes `inputs.sha256` once, before the freeze. Every command except `--practice` and `universe`
  refuses unless this file matches its sidecar and both pins match.
- `test_replay.py`: 43 hand-computed cases (exits, entries, funding, management, statistics, verdicts), including
  that no entry order is still pending at the next step (its 24 h life equals the spacing of steps), so pending
  orders never escape the position and notional caps (critic B4, checked).
- The full scoring path was run once end to end on an automatic practice (20 March steps, 33 orders, 120 calls),
  then its outputs were deleted.
- **Mutation pass (L116):** 35 single-line mutations of the engine on a scratch copy; 34 fail a test. The one alive is
  equivalent (an action at the very fill time cannot happen: actions come at later decision times).
- One trade of the practice run was checked by hand against the raw bars (fill 7.478 at the stop entry, stop 5.771,
  hit at 22:00 by a low of 5.762).
