# FINDINGS: R560 hl_winners_v1, what Hyperliquid's most profitable accounts held and did (10-19 to 11-06)

**This is a description, not a strategy.** No trade was simulated, and there is no yield to compare with cash. Part B's
79 accounts were chosen by their PnL, so they describe the winners of one falling month, not a style anyone can pick
in advance. Only Part A sets its population before the outcome.

- PREREG sha256 `466d7c19…` (frozen commit `cb5847313`, pushed before the run).
- Runner `run.py`, run once on 2026-12-16; log in `results/run.log` (EXIT 0).
- Post-hoc checks, written after the run: `post_hoc.py` → `results/post_hoc.txt`.

## Numbers (from `results/run.log` and `results/post_hoc.txt`; line numbers are the log's)

### The market in the window
| Item | Value | Source |
|---|---|---|
| BTC mark, 10-19 10:00 and 11-06 01:00 | 82,367 → 76,052 (−7.7%) | run.log:22-23 |

### Part A: every account with ≥ 1 M$ of equity on 10-19 (n 2,681; 124 missing on 11-06)
| Turnover class (10-19) | n (missing included) | share won, found / missing as loss | median ROI | p10 ROI | share of the population's positive PnL |
|---|---|---|---|---|---|
| idle (no volume) | 1,398 | 0.056 / 0.054 | −2.4% | −4.0% | 3.8% |
| T < 1 | 444 | 0.262 / 0.241 | −2.3% | −7.5% | 10.1% |
| 1 ≤ T < 10 | 479 | 0.390 / 0.367 | −1.4% | −27.5% | 43.5% |
| 10 ≤ T < 100 | 273 | 0.381 / 0.374 | −3.0% | −39.4% | 25.9% |
| T ≥ 100 | 87 | 0.552 / 0.552 | +3.3% | −55.4% | 16.8% |

Source: run.log:4-11.

| Persistence (found, not idle; the prior month's PnL ÷ equity against ROI 10-19→11-06) | Spearman | P(win \| won) | P(win \| lost) | gap (found / missing as loss) |
|---|---|---|---|---|
| all (n 1,215) | 0.393 | 0.521 | 0.229 | 0.292 / 0.281 |
| T ≥ 100 (n 87) | 0.626 | 0.746 | 0.219 | 0.527 / 0.527 |

Source: run.log:15, :19.

| Sanity (pre-registered) | Value | Source |
|---|---|---|
| Idle on both dates: PnL change exactly 0 / moved by > 1% of equity | 0.136 / 0.814: **"PART A UNRELIABLE" by its own rule** | run.log:21 |
| Post-hoc: those 1,037 movers, corr(change in equity, change in PnL) | 0.973; 94.7% within 1% of equity; 95.6% lost, median −3.0%. This fits mark-to-market of held exposure and fits a PnL field that counts transfers equally well: it does not clear the flag | post_hoc.txt:1-3 |

### Part B: the 79 picks of 11-06 (top 50 by month PnL ∪ top 50 by all-time PnL; equity ≥ 1 M$, month volume ≥ 10 M$)
| Group (turnover on 11-06) | n (flat) | share of the picks' positive month PnL | median leverage on the perp account | median net share | median coins | median book kept 10-19→11-06 |
|---|---|---|---|---|---|---|
| T < 10 | 36 (7) | **57.3%**; 49.2% without the largest winner, 39.9% without the two largest | 5.3 | −1.00 | 7.5 | **0.885** (n 24) |
| 10 ≤ T < 100 | 27 (7) | 29.2% | 6.0 | −0.69 | 8 | 0.495 |
| T ≥ 100 | 16 (2) | 13.5% | 2.1 | −0.30 | 61.5 | 0.597 |
| maker-like (T ≥ 100, \|net\| ≤ 0.25) | 5 (0) | 0.7% (1.3% with the 2 flat T ≥ 100 picks) | 1.5 | +0.06 | 175 | 0.669 |
| all | 79 (16) | 100% (Σ +895 M$ positive, +859 M$ net) | 5.1 | −0.90 | 8 | 0.753 |

Source: run.log:37-46, :49.

| Item | Value | Source |
|---|---|---|
| October funding received (positive = received), picks with month PnL > 0 | 26.1 M$ = **2.9%** of their month PnL; 4.8 M$ of all funding on builder dexes | run.log:49 |
| Fee band (all maker at the best rebate … all taker at the base tier, page read 12-16) | −4.95 … +74.3 M$ against Σ \|month PnL\| 931.5 M$ (net of fees, not gross); median pick 2.4% | run.log:49-50 |
| Unrealized PnL on the 11-06 book | 120.8 M$; median 3.6% of month PnL | run.log:49, :46 |
| Day hit rate over the nine snapshots (selected winners) | median 0.44 | run.log:46 |
| Largest month PnL | +142.8 M$ (equity 218 M$): net short, 23 coins, ETH the largest; book kept 0.84. Second: +116.5 M$, net short, BTC the largest. The two are 29% of all positive PnL. Third: +35.8 M$ with 1,285 M$ of month volume (T 27), **flat** at 11-06 01:00, so not a held bet. 4th and 5th: net short | run.log:51-55; part_b_picks.csv |
| Equity: perp account (E) ÷ leaderboard equity | median 0.24 (min 0, max 1.00) | run.log:57 |
| Post-hoc: gross ÷ leaderboard equity | median 1.07 (p25 0.007, p75 2.36), against 5.1 on the perp account | post_hoc.txt:4 |
| Post-hoc: picks with month PnL > 0 | 66; 77% of those holding a position are net short; median month PnL ÷ equity 36% | post_hoc.txt:5 |
| Picks with month PnL > 0 but flat at 11-06 01:00 | 10 | run.log:57 |

## What it means
1. **The largest winners of this window were levered net-short positions held across the snapshots, in a falling
   market. The share rests on two accounts.**
   - The reading rule "mostly directional holders" holds as written: picks with turnover below 10 carry 57% of the
     positive PnL, and their median book (n 24) is 89% in place after 18 days.
   - The two largest winners alone are 29% of the positive PnL. Without them, the share is 40%, under the rule's bar.
   - The third largest was flat at the snapshot, with 1.3 B$ of month volume: an active trader, not a held bet.
   - So "the winners" here means a handful of large short books plus a spread of others.
2. **What the data shows of their method** (not "patient": four snapshots measure overlap, not holding time).
   - The median pick is net short (−0.90) and about 5x on its perp account, about 1x on its whole equity.
   - It won on fewer than half of the sampled days (0.44).
   - Funding received was 2.9% of the winners' month PnL. Fees, at the base taker rate, would be at most 8% of net
     PnL.
   - The maker-like picks made 0.7% (1.3% with the flat high-turnover ones). That does not show that market makers
     lost: a market maker spread over many addresses looks like low turnover here and is invisible (pre-mortem 4).
   - This is the profile C04 warned of ("big PnL comes from a few levered directional bets"). It is not a rule a
     2,000 € account can copy blindly: BTC fell 7.7% in the window, and the winners were short.
3. **Part A (flagged unreliable by its own pre-registered check) shows winners tending to win again: "persist, common
   direction not excluded".**
   - Spearman 0.39, gap 0.29, about the same with missing counted as a loss.
   - The high-turnover class shows the most of it (Spearman 0.63, 55% won). It also has the widest spread: median
     ROI +3.3%, mean −1.1%, p10 −55%.
   - Whether the market's direction drives this is not measured. The positions of non-picks are not held, so the sign
     of each account's bet in either window is unknown.
   - These are leads for a forward test, not results.
4. **The flag stands.** Idle accounts moved with the market (95.6% lost, median −3.0%). Their PnL change equals their
   equity change, which fits mark-to-market of held exposure. A PnL field that counts transfers would look the same,
   so the post-hoc check does not clear it. Part A's numbers are reported, not relied on.

## Forecasts
| id | event | p | outcome |
|---|---|---|---|
| F180 | T < 10 picks carry > 50% of positive month PnL | 0.60 | **1** (57.3%) |
| F181 | funding > 20% of positive month PnL | 0.15 | **0** (2.9%) |
| F182 | Part A Spearman ≥ 0.2 and gap ≥ 0.15 | 0.40 | **1** (0.393, 0.292), under Part A's flag |
| F183 | T ≥ 100 has the highest share won | 0.35 | **1** (0.552 against 0.390, 0.381, 0.262), under Part A's flag |

## What could invalidate it
1. **Selection.** Part B is chosen by PnL in a month when BTC fell. Every Part B number describes the winners of that
   bet, and a rising month would likely select longs.
2. **Part A's flag** (above). And 124 accounts that fell out of the 11-06 filter have no outcome. The win shares with
   missing counted as a loss move by at most 2.3 points.
3. **Unseen positions.** The main dex only: spot, builder dexes (4.8 M$ of the picks' funding), other venues and
   other addresses are unseen. A hedged winner looks directional here, and a market maker spread over many
   addresses looks like several low-turnover accounts.
4. **Equity.** The perp account is a quarter of the leaderboard equity at the median, so "leverage" depends on which
   one is meant. Both are given.
5. **Holding.** The books are snapshots on 4 days (exact sizes). "Kept" sees a position closed and reopened between
   them as kept.
6. **One window.** 17.6 days, one regime, 79 picks.

## Not checked
- Whether the picks are funds, market makers or individuals.
- Order types, TP/SL and TWAP use. Those wait for the fills and orders after the seal (from 12-22).
- Whether copying any of them pays (C04 part B).

## Next
- **Fingerprints (TP/SL, post-only, TWAP, holding, grid), from the 12-22 seal lift.** On fills and orders
  (`historicalOrders`, `userFillsByTime`, `userTwapSliceFills`; page read 12-16):
  - for these picks and an equal seeded sample of losers;
  - outcome: forward PnL to 01-20.
- **The high-turnover class** (T ≥ 100, equity ≥ 1 M$) as a forward persistence test on fresh leaderboard snapshots,
  with each account's net direction recorded, so the common direction can be removed.
- **Critic:** read before the owner; 5 blocking and 8 minor items, all applied
  (`docs/reviews/room_20261215/critic_r560.md`).
