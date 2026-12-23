# FINDINGS: x_thinbook_v1 (R927). Thin-coin Kraken funding cannot be rebuilt from public order events either

PREREG `2e332ede` frozen in a758e25c9 with F942-F945, after the fit-day calibration and the power step, before any
validation-day statistic, any out-of-time request and any gap or carry statistic. T0 read once:
`scripts/run_x_thinbook.py t0` -> `results/t0.json`. Post hoc (after T0): `scripts/x_thinbook_posthoc.py` ->
`results/posthoc.json`. No out-of-time request was made.

## Verdict
- **T0 (method): FAIL.** The frozen rebuild (book from order events after a 20-minute warm-up, impact mid at
  0.5 x Kraken's published `impactMidSize`, 30 measured minutes, middle-half mean / 24, rate set for the next hour) on
  25 validation thin coin-hours (6 contracts, 2026-01-20 + 30k days):

| Variant | n | corr with published (gate >= 0.90) | MAE bp/day | ME bp/day | sign of D right (gate >= 0.85) |
|---|---|---|---|---|---|
| **frozen** | 25 | **-0.04** | 56.3 | -2.39 | **0.80** |
| plain mid, 60 min (reported) | 25 | -0.02 | 54.6 | +0.45 | 0.76 |
| 1 x size, partial fill, 60 min (reported) | 25 | -0.09 | 81.8 | +25.4 | 0.72 |

  The published rates' mean absolute deviation on these hours is 46.8 bp/day: the rebuild is worse than predicting
  the mean. Fit days (23 hours) gave corr -0.07 (MAE 13.1) for the frozen variant and 0.74 for the plain mid, the
  latter carried by one outlier hour (BRETT 2026-04-05). **The lane stops at T0 by its PREREG.**
- **T1 and T2: not run** (T0 failed). T1 was also undecidable on this budget: on the 2026 comparator the level is
  33.7 bp/day (95% CI 18.1-53.7) against a sign-flip noise floor of 27.4, and the MDE80 over 19 out-of-time
  coin-blocks is 38.6 bp/day against a pass bar of 16.9 (`power.json`). Sampled single hours on thin coins are
  mostly hourly noise.
- **Answer to the lane's question:** the gaps that pay CARRY_KHL on small coins still have no out-of-time
  measurement. Free candles (R920, R925) and now public order events (R927) all fail to rebuild their funding.

## Why the rebuild misses (post hoc, 49 calibration windows, no new request)
- On about half the hours the public book is right: the rebuilt plain-mid premium is within 5 bp of the published
  average premium (24 x rate) on 55% of windows, median |difference| 4.4 bp. SAND, SNX, RUNE and most RSR hours
  match.
- The misses are large and one-sided in the wrong direction. Kraken's mark (1h OHLC4 against the index, R920's
  proxy) follows the published rate while the public book does not: BRETT 2026-02-04 book +9.6, mark -77.9,
  published -56.8 bp; BRETT 2026-03-06 +40.1 / -60.1 / -43.0; CATI 2026-02-04 +13.7 / -29.7 / -12.6. Kraken's own
  impact mid sat 0.4-0.9% below the index while the mid of every order the public stream shows sat above it.
- The visible book is complete as far as the stream goes: on BRETT and CATI 2026-02-04, a 12-hour warm-up gives the
  same 6 and 7 resting orders, and the same rate, as 10 or 30 minutes. The missing liquidity is not in the public
  order stream (hidden, unreported or internal orders: not identified).
- Two extremes dominate the pooled correlation: a rebuilt +1,056 bp hour (CATI 2026-02-19 03:00: 3 visible orders,
  best visible ask 0.05185 against an index of 0.03966 for most of the hour, while the published rate implies a
  normal ask; 234 events in the window) and a published hour at the +600 bp/day cap (BRETT 2026-03-21, mark -42).
- Mark vs published on the same 49 windows: corr 0.06 (within 5 bp on 55%), consistent with R920's thin-coin failure.
  Neither public price series nor the public book reproduces the thin-coin rate hour by hour.

## Static facts (step 1)
- Kraken publishes the impact size per contract: `impactMidSize` (base units) in the instruments endpoint; the spec
  page says the values are "regularly updated". Captures held (sha256 in `data/thin_book_20261223/fetch_log.jsonl`):
  live 2026-12-23 and Wayback 2024-02-09, 2024-03-15, 2024-06-13, 2025-07-10, 2025-10-09, 2026-04-30, 2026-05-08.
  Sizes move by large steps (PF_SANDUSD 330 -> 11,250 -> 30,000 -> 63,000 SAND; PF_ENSUSD 14 -> 230 -> 400 -> 600).
- Every capture to 2026-05-08 reads `fundingRateCoefficient` 24 and `maxRelativeFundingRate` 0.0025; the live one
  reads 8 and 0.005. This is the venue's own record of R920's 2026-06-02 regime change.

## Scope and deviations
- **Contracts:** 6 of the 10 selected (CATI $66/day, RSR $3.0k, BRETT $7.7k, SAND $19.9k, SNX $35.9k, RUNE $60.5k
  median 2026-01..05 Kraken volume; all under R508's $100k a day). The calibration fetch was stopped after 52 of 100
  windows at about 14 minutes of requests (0.2k to 80k events per 90-minute window); RUNE has 2 windows; MOODENG,
  LDO, TIA and POPCAT were dropped unfetched. Windows capped at 80 pages are excluded (RSR 2026-01-20 and 04-05,
  SAND 03-06). This was decided and written into the PREREG before the freeze.
- **One hour per coin-day**, not 24: the "daily" gate is on the sampled hour against the published rate of the
  same hour, which tests the rebuild itself.
- Requests: 867 order-event pages, 56 index pages and 9 spec documents, all in 2025-12-17..2026-06-02 (last
  `before` 2026-05-20T10:00Z), wall time 17:02-17:25Z.

## Costs and hurdles
No carry or gap P&L was computed (T1/T2 not run), so there is nothing to report at 1x/2x/3x. For context, R920's
liquid half of CARRY_KHL earned +1.09/+0.62/+0.14 bp/day at 7/14/21 bp per leg out of time, below cash (1.13) and the
stake bar (1.52).

## Forecasts (written at the freeze)
| Id | Event | p | Outcome |
|---|---|---|---|
| F942 | T0 PASS (frozen variant) | 0.03 | 0 |
| F943 | T0 PASS and T1 PASS | 0.01 | 0 |
| F944 | sign of D >= 0.85 on validation | 0.30 | 0 (0.80) |
| F945 | plain mid reaches validation corr >= 0.90 | 0.10 | 0 (-0.02) |

The block F942-F945 is fully used by the forecasts; the resolve rows need ids from the orchestrator.

## Read against the program
178 trials (126 calibration variants, 15 alignment cells, 30 warm-up cells, 3 T0 cells, 4 post hoc); program trials
9,787,748. A failed method gate needs no multiplicity correction to stay a failure.

## What was not checked
- Whether Kraken's order stream omits some order classes (for example orders from its own liquidity programme) or
  whether the funding index differs from the charts `spot` series on thin coins. The mark agreeing with the published
  rate where the book does not points to the book, not the index, but this is not proven.
- The four dropped contracts and the n = 8 regime.

## Next step
The only remaining public route is a forward recorder of Kraken's own published values (book snapshots via the
websocket `book` feed plus the ticker's mark and funding) on thin coins, to see what liquidity the impact mid uses;
it cannot recover 2024-2025.
