# WITHDRAWN before freeze (2026-12-07): draft of R548 housepair_fwd

Never frozen, never registered, no trial counted. Kept as the record of a decision.

Why withdrawn (critic `critic_r548_prereg.md`, checked):
- **Power.** The draft's 0.4 was asserted from a naive iid t. On the 224 overlapping 90-day windows of 2026 gate-0 data,
  with R446's Newey-West lag 10, EARNED came up in 14% (median t 1.05); HLP's daily series has lag-1 autocorrelation 0.83.
  CLAUDE.md step 4: under about 50% power by the last look, change the rule or the horizon. At 180 days the median t is
  still about 1.5; a horizon with even odds is about a year.
- **Nothing new to learn.** The pair's 2026 level (2.97 bp a day) is LLP's level (2.99) with HLP added; over the 12
  months HLP alone (4.50) beats it. Its only case is risk (crash complementarity), and that rests on one event
  (2025-10-10/11; monthly correlation -0.25, n 19, p about 0.3).
- **A third read of one sealed series.** Its days are R446's two books; R446 decides each at 90 and 180 days.
- **Its no-crash arithmetic was wrong:** HLP 0.80 bp a day includes an unchecked 2.1-day stub; without it 0.33, so the
  pair's excess is about +2.0 points, not +3.1.

Instead: at R446's read (2027-02-08) its FINDINGS reports the half-and-half pair as a descriptive line (not a decision),
with the daily correlation of the two books and the worst day. `experiments/dexvault_v1/results/forward_status` exists in
this tree (written weekly by R446's own workflow); it was not opened.

---

# PREREG: housepair_fwd (R548). Half HLP, half LLP: one book on R446's forward days, decided by R446's rule

Freeze with `lab.prereg.freeze()` before any forward day of either vault is read. Never edited afterwards.

- **Registry id:** R548. **Method:** M505 (a passive deposit in a perp DEX's public liquidity vault), as a pair.
- **Claim:** Claude, session on `claude/yo-9a1k5w`, 2026-12-07. **Paper only.**

## Why, and what the author has seen
- The money question for the vaults is the pair, not each vault: on the gate-0 window they earned on different nights
  (`docs/reviews/approach_yield_20261203.md` §6, post hoc on R446's gate-0 outputs, 2025-01-01..2026-11-10):
  - HLP +9.70% in the fortnight to 2025-10-15 (the 10-10 crash) and +7.00% in the fortnight to 2026-02-04; 0.80 bp a
    day over the rest of 2026;
  - LLP 2.99 bp a day in 2026 (70% of days positive), −5.35% on 2025-10-11;
  - half each: 2.97 bp a day in 2026, 3.34 over the 12 months to 2026-09-30, +2.8% in the crash fortnight; monthly
    correlation −0.25.
- That pattern rests on one crash both vaults saw. It is the reason for this lane, not evidence for it.
- **Seen:** only R446's gate-0 outputs (`experiments/dexvault_v1/results/gate0/`). **Not seen:** any HLP snapshot or
  LLP share price after 2026-11-10 (R446's and R447's forward windows). R446's weekly status reads
  (`claude-xperp-reads.yml`) write to its own results folder; this author has not opened them.

## Data and rule
- R446's forward day rows, unchanged: `scripts/run_dexvault.py` `forward_daily(data, book, "2026-11-11", end)` for
  "hlp" and "llp", from a worktree of `claude/okx-xperp-data` at the look date (R446's data branch and recorder).
- **The pair's day:** the mean of the two books' rows (net_1x, net_2x, net_3x: each book's own 10 bp a year round
  trip, R446's cost), rebalanced daily; a day is missing when either book's is.
- **Statistic and decision:** R446's gate 1 (`scripts/run_xperp_carry.py` `summary` and `decide`, 4.0%/yr hurdle,
  NW lag 10), on the pair's rows:
  - **at 90 scored days (2027-02-08):** EARNED when the 1x annualized excess ≥ +3.0 points, NW t ≥ 2.0, the 2x excess
    > 0 and the 1x cumulative drawdown above −5%; NULL (stop) when the 1x excess < 0; otherwise CONTINUE;
  - **at 180 (2027-05-09):** CONFIRMED with the same conditions and NW t ≥ 2.5; otherwise NULL.
- `scripts/run_housepair.py` refuses to run before 2027-02-08. It is run once at each look, after R446's own read.
- **Reported, not decided:** bp a day and € a day on 2,000 €, against cash (1.13 bp) and the stake's break-even
  (1.52 bp, 5.55%/yr); each vault's bp a day; their daily correlation; the worst day; by month; missing days.

## Power and forecast, before any forward read
- In 2026's gate-0 data the pair's excess over 4% is about +6.8 points (2.97 bp a day), with a daily sd of about 7 bp
  (HLP's fortnights spread evenly, so its daily sd is understated). Expected t at 90 days ≈ 1.86 / 7 × √90 ≈ 2.5.
- **But HLP's level came from crash fortnights.** If none falls in the 90 days, HLP earns about 0.8 bp a day and the
  pair about 1.9: an excess near +3.1 points, t ≈ 1.1. If one does, LLP may lose up to 5% in a day and HLP gain.
  Power to EARNED at 90 days is taken as 0.4.
- **Prior:** the vault family has 0 of 2 decided passes, Laplace (0 + 1)/(2 + 2) = 0.25 (`scripts/base_rates.py` has no
  vault rate). P(EARNED at 90) = 0.25 × 0.4 + 0.75 × 0.05 ≈ 0.14. P(CONFIRMED at 180) ≈ 0.10.
- **Break-even:** costs are 10 bp of capital a year per vault; the pair clears the owner's 1.52 bp bar if HLP and LLP
  average above about 1.55 bp a day together.

## Pre-mortem: it failed because…
1. No crash in the window: HLP earned under cash, and the pair's excess was too small to show at 90 days.
2. A crash hit LLP for more than 5% in a day and HLP did not offset it within the day: the drawdown condition fails.
3. HLP's forward days come from snapshots twice a day (R446's recorder); a missed snapshot books 0 and the pair's
   missing days grow.
4. A vault paused withdrawals or changed terms (HLP's 4-day lock-up; LLP's LIT staking terms).
5. One of the venues failed: the pair loses half its capital at once (venue risk is not in the statistic).

## Trials
One. Program trials before: 9,785,840 (after R547); after: 9,785,841.

## Order
1. This file frozen and committed with the runner and its test; a REGISTERED registry row; two forecasts.
2. On or after 2027-02-08, after R446's 90-day read: `python scripts/run_housepair.py --data <worktree>` once; again
   on or after 2027-05-09 with `--until 2027-05-09`.

## Inputs (sha256)
| Path | sha256 |
|---|---|
| `scripts/run_housepair.py` | df00985ab555ee1374f04fcbc4db469e6aa9012fafcb1135c317d02a10423ef0 |
| `tests/test_run_housepair.py` | 3c32192de03bcbdbf6e978acb08663d6079afa768799103f14c82d8797fe8a29 |
| `scripts/run_dexvault.py` | a58005353bf406cb84998f12af83384c5b451f72629f5d89356ab651b0903e0f |
| `scripts/run_xperp_carry.py` | c0e956f91ec66c6a48c0b146ab5ee0a69381c150f0cd32325ad85ea16b757184 |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
