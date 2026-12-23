# FINDINGS: x_stakealts_v1 (R872-R874). Hedged staking on Kraken-staked alts with a Hyperliquid short loses money (T1 FAIL); HYPE staked and hedged on Hyperliquid beats the Livret A after tax (T2 PASS, gate 0), but only thinly in 2026; Hyperliquid's funding on staked coins sits below unstaked coins' (T3)

**Verdicts (frozen rule, `PREREG.md`):** T1 **FAIL** (R872, M1210); T2 **PASS** (R873, M1209, gate 0 on seen data); T3
"Hyperliquid hedgers eat the yield" **holds** (R874, M1223, descriptive test). A gate-0 pass on seen history is not a
money decision (`docs/GATES.md`).

- **Registry:** R872 (58 trials), R873 (19), R874 (34): 94 frozen cells (`results/summary.json` "trials") + 17 post
  hoc. Forecasts F472-F474 resolved by F475-F477 (0, 1, 1). Methods M1209, M1210 updated; M1221-M1223 new.
- **Reproduce:** PREREG sha256 `163828d0…` frozen in commit c4199b74d after power and before any outcome.
  `OMP_NUM_THREADS=1 python scripts/run_x_stakealts.py run` (one start, 21.8 s, 2026-12-23 12:38 UTC); its sha256,
  `lab/yieldtri.py`'s and the inputs' are in `results/summary.json`. Post hoc: `scripts/x_stakealts_posthoc.py` ->
  `results/posthoc.json` (decides nothing). Tests: `tests/test_x_stakealts.py` (5 known-answer tests).
- **Data:** funding and bars filtered `< 2026-10-01` in pyarrow; Kraken staking rates from
  `data/stake_hedge_20261223` (one Wayback snapshot a month, 2025-10..2026-09); static facts read live with sha256 in
  `static/static_facts.json`.

## T1: S-A, Kraken spot coin staked flexibly + Hyperliquid perp short (bp/day of capital, hazards charged; H = 0.679)
Equal weight over 20 coins, 192 coin-months (13-18 coins a month), 2025-10-01..2026-09-30, L 1 decides (power).

| Cell | 1x | **2x** | 3x | t (net - H) at 2x | 2026-01..09 at 2x |
|---|---|---|---|---|---|
| **Flexible, all coins, L 1 (decides)** | -1.21 | **-1.58** (SE 0.66) | -1.95 | **-3.43** | -1.07 (SE 0.43) |
| Flexible, alts (no BTC/ETH/SOL), L 1 | -1.42 | -1.79 | -2.16 | -3.07 | -1.15 |
| Bonded (lockup charged at H), all, L 1 | -0.98 | -1.33 | -1.68 | -2.75 | -0.66 |
| Flexible, all coins, L 2 | -4.67 | -5.35 (SE 2.11) | -6.02 | -2.85 | -3.58 |

- FAIL: t -3.43 <= -1.96. M1210's own line (net <= cash 1.13) also falsifies it.
- **Components (flexible, L 1, 2x):** staking +0.44, basis +0.22, **Hyperliquid funding -0.58** (the shorts paid on
  average), liquidations -0.52 (1 at L 1; 13 at L 2), entry/exit/reset costs -0.72 (79 resets), transfers -0.01,
  hazards -0.40. The Kraken Pro spot fee (Tier 1 0.40% maker / 0.80% taker, read live) makes a round trip cost 0.8-1.6%
  of the coin leg.
- **Per coin (L 1, 2x):** only TAO +0.37, BNB +0.36 and HYPE +0.13 (4 months) are positive, all below H. The
  highest-yield coins pay the most funding: DYM -14.43 (funding -5.24 of capital), MINA -2.04 (-2.84), ATOM -0.41
  (flexible 9.5%/yr, funding -1.77).
- **Post hoc:** without DYM -0.75 (SE 0.29, t vs H -5.01); without DYM and MINA -0.67 (t -4.86). The FAIL is not one coin.

## T2: S-B, HYPE staked natively (2.37%/yr, 7-day queue) + HYPE perp short, both on Hyperliquid
2025-01-01..2026-09-30, 638 days, Hyperliquid's hazard counted once on all the capital (0.71 bp/day).

| Cell | 1x | **2x** | 3x | NW t (net - H) at 2x | 2026-01..09 at 2x |
|---|---|---|---|---|---|
| **Native, L 1 (decides)** | 1.82 | **1.77** (NW SE 0.26) | 1.72 | **4.27** | 0.80 (SE 0.13) |
| Native, L 2 | 2.57 | 2.45 (SE 0.34) | 2.32 | 5.27 | 1.18 |
| kHYPE (DefiLlama apyBase), L 1, 2026-03..09 only | 0.64 | 0.52 | 0.41 | -0.79 | (window is 2026) |

- PASS: (i) t 4.27 >= 1.96, (ii) 3x 1.72 > 0.679, (iii) 2026 0.80 > 0.679. M1209's own line (net > cash 1.13, NW t
  vs cash 2.51 >= 2) does not falsify it.
- After the flat tax at L 1, 2x: 1.21 bp/day = **4.4%/yr vs the Livret A 1.70%** over 2025-01..2026-09; **2026 alone
  0.55 bp/day = 2.0%/yr**, just above. At L 2: 2.45 (2026 1.18 = 3.0%/yr after tax).
- **Components (L 1, 2x):** staking +0.32, **funding +2.27 (87.5% of the gross)**, costs -0.12 (8 resets, 0
  liquidations), hazard -0.71.
- **Decay (post hoc):** 2025 2.50, 2026 0.80; quarters 4.10, 2.78, 2.25, 0.90 (2025Q4), 0.66, 0.86, 0.88. On the
  kHYPE days native makes 0.81 against kHYPE's 0.52: the DEX entry and the LST hazard cost more than the 7-day queue.
- Rate sensitivity (arithmetic, not run): at kHYPE's 1.95%/yr instead of 2.37% the staking leg loses 0.058, so 2026
  would be about 0.74, still above H by 0.06.

## T3: how much of the yield Hyperliquid hedgers eat
Offset = a book coin's Hyperliquid funding minus the same day's median over HL coins Kraken did not stake.

- **Book offset -2.26 bp/day of notional (SE 0.40, t -5.61)**: 1.13 bp/day of capital at L 1 (1.51 at L 2). That is
  2.3 times the flexible yield (1.37 times the bonded/best rate): the level gap is partly composition (large PoS
  coins against a reference of smaller coins whose longs pay more).
- **Dose-response:** coin-month offset on the best staking rate, slope **-0.69** per bp/day (t -4.62; STAKEHEDGE's
  HL-level -0.59). Leave-one-out (post hoc): without ATOM -0.62 (t -3.51), without DYM -1.13 (t -7.46), without MINA
  -0.52 (t -2.83), without all three -0.72 (t -2.82). Against BTC (R884's convention) the book gap is -3.12 (t -5.02),
  where R884 found ETH -0.03 and SOL -0.31.
- Reading: on Hyperliquid, hedged staking of these coins is priced in. Each extra bp/day of staking yield comes with
  about 0.5-1.1 bp/day less funding to the short. Per-coin pi is in `results/t3_coin.csv`.

## Profile (L 1, 2x; 20,000 draws of 12 iid months)
| Structure | Months | Month skew | Worst month (bp of capital) | 1-in-20 year after tax | P(beat Livret A) |
|---|---|---|---|---|---|
| S-A flexible book | 12 | -1.72 | -228.1 (2025-11) | -9.8% | 0.0% |
| S-B HYPE native | 21 | +1.75 | **+8.4** (2026-04) | +2.8% | 99.97% |
| S-B, 2026 only | 9 | +1.08 | +8.4 | +1.5% | 81.6% |
| S-B at L 2 | 21 | +1.92 | +14.8 | +3.9% | 100% |

- iid month draws ignore the decay: the full-sample S-B row overstates the future; the 2026 row is the honest one.
- **Funding crash (R884's 2022-11 lesson):** the first month's S-A coins replayed through Binance's 2022-11 funding
  lose 226 bp of capital in that month at L 1 (SOL -3,697 bp of notional, BNB -247, TRX -211, DOT -131). HYPE did not
  exist then; its worst month in the sample was positive. A shorts-pay month is not in S-B's sample, so its tail is
  measured only by the venue hazard.

## Comparison with YIELDTRI's ETH/SOL row (R884)
| | Window | L | 2x net | 2026 at 2x |
|---|---|---|---|---|
| R884 ETH-SOL book (LST + best short) | 2023-06..2026-09 (2025-01.. 1.14) | 2 | 2.89 | 0.48 |
| S-A Kraken alts + HL short | 2025-10..2026-09 | 1 / 2 | -1.58 / -5.35 | -1.07 / -3.58 |
| S-B HYPE + HYPE perp | 2025-01..2026-09 | 1 / 2 | 1.77 / 2.45 | 0.80 / 1.18 |

S-B is the best 2026 instance of the hedged-staking cell; S-A is worse than ETH/SOL because its coins' funding is
negative (T3) and the Kraken spot fee is large.

## Allocator (proposal, not applied)
`results/population_row_proposal.csv`: HEDGED_STAKE_KRAKEN_HL (is_effect -1.21, SE 0.65, 1x, L 1) and HEDGED_STAKE_HYPE
(is_effect 1.82, NW SE 0.26, 1x, L 1). The second would need an owner check (Hyperliquid spot and staking access from
France) and a forward lane before any weight.

## Checks and second sources
- Hyperliquid's own `fundingHistory` for HYPE, 2025-06-01..07 (endTime < 2026-10-01, sha256 4ba842e7…): 168 hours,
  exact match with the panel once the API's settlement stamp is moved back one hour (max |diff| 0; unshifted, the
  median |diff| is 0.094 bp per hour: the panel stamps an hour by its start).
- Kraken spot vs Binance spot daily closes on the book coin-days: median |log diff| 7.05 bp, p95 32.5 bp (6,577).
- kHYPE apyBase median 1.95%/yr (p10 1.78, p90 2.21; net of Kinetiq's fee) against the docs' 2.37% anchor.
- Repo checks on 1bdd50bbf: tests.test_x_stakealts (5 KATs) and tests.test_x_yieldtri (8) OK; frozen-inputs,
  append-only and precommit guards clean; catalog, carte and edge_table --check OK; fast suite 5,249 run, 1 failure
  (test_rule_check: registry/headline_t.csv 151 vs 149, present at BASE) and 2 errors (no openssl). `lab integrity`:
  the baseline SIDECAR_INVALID plus 3 errors from this lane's three rounds sharing one folder (DUPLICATE_LANE, and
  REGISTRY_ID_MISMATCH for R873/R874). The checker allows one row per lane; the rows were not hand-edited (handoff).

## Not checked
- The EEA list: snapshots come from US/IN/LT/CA crawlers (one LT snapshot, 2026-01); French access to each coin's
  Kraken staking is assumed. Kraken's posted rate is a mid of a range, not the paid rate.
- HYPE's staking rate is a constant docs anchor (no total-stake history held); no Hyperliquid spot bars are held, so
  S-B's basis term is 0. Hyperliquid spot and staking access for a French resident was not checked.
- Maximum leverage is today's contract spec applied to the whole sample. Kraken spot half-spreads and book depth are
  not modelled beyond the 2x/3x rows. No EUR/USD move, no French tax treatment of staking rewards.

## Registry note (orchestrator, 2026-12-23, before merge)
- `lab integrity` allows one registry row per lane folder, so T2 and T3 are recorded as labels R873 and R874 inside
  the single row R872. That row now carries 111 trials (58 + 19 + 34) and the summary verdict PARTIAL: T1 FAIL, T2
  PASS gate 0, T3 holds. The rows R873 and R874 had been appended only on this unmerged branch and never reached
  `claude/yo-9a1k5w`. M1209, M1222 and M1223 now cite R872 with their labels.
- Label collision: R871's frozen PREREG (`experiments/x_sizing_v1`) already used "R872"-"R874" as internal labels for
  its own parts (forecasts F332-F334 and F337-F339). Those labels belong to R871. The orchestrator assigned this block
  without noticing them.
