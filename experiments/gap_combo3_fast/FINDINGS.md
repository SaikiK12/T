# FINDINGS: gap_combo3_fast (R527), look 1

**PASS at 20 common scored days, by the frozen rule. A verdict is final (PREREG), and R527's stays PASS; the 30-day
look below is the money mapping's second period, not a new verdict of R527 (addendum 2026-12-15). It releases no
money today:** the
money mapping written before any read blocks a pass at this look (`docs/archive/december_decision_20261125.md:138`,
"**R527 at 20 days (10.9%):** blocked; at 30 days its own row decides"). The pass is Kraken + Hyperliquid's: on
funding, the Deribit + Hyperliquid pair earned 1.8% a year and the Bitfinex + Binance pair nothing.

- **Read:** `python scripts/read_combined_gap3_fast.py`, run by `claude-december-reads.yml` on 2026-12-15 07:06 UTC
  (`docs/reviews/december_reads/R527_2026-12-15.json`), and again by me at 09:15 UTC on the branch head `1a6e7b9de`
  (`git archive`; R509's journal last written by the 01:25 UTC tick `723eefede`): `{"common_scored_days": 20, "look": 20, "verdict": "PASS"}`.
- **Window:** 2026-11-26..2026-12-15, the days all three lanes scored, forward, never seen before this read. The
  common window starts when Bitfinex's lane does, so it leaves out the other lanes' first days, which were negative
  (the critic's computation, `docs/reviews/room_20261215/critic_r527.md`, pass 1 §5, which I did not repeat so as
  not to widen the look into R521's window: Kraken 11-20
  −8.7 bp; Deribit 11-23 −20.3 bp, the entry cost; on all 23 Deribit days, fund −0.49 bp a day, NW t −0.51). The
  rule allows it.

## Numbers (bp of capital a day, per unit of total capital as the lanes' journals book them)
| Series | Mean, bp/day | %/yr | NW t (lag 5) | Cumulative | Positive days |
|---|---|---|---|---|---|
| **Combined fund_book (decides)** | **1.71** | 6.24 | **5.18** | +0.34% | 19 of 20 |
| Combined net_book (guard: > 0) | 2.03 | 7.40 | 1.66 | **+0.41%** | 13 of 20 |
| Kraken + Hyperliquid (R509), fund / net | 4.64 / 4.76 | 16.9 / 17.4 | 5.16 / — | +0.95% net | 14 of 20 net |
| Deribit + Hyperliquid (R520), fund / net | 0.50 / 1.29 | 1.8 / 4.7 | 1.44 / — | +0.26% net | 10 of 20 net |
| Bitfinex + Binance (R524), fund / net | −0.01 / 0.03 | −0.0 / 0.1 | −0.05 / — | +0.01% net | 8 of 20 net |

- **Kill switch:** no lane's cumulative net_book went below −3%. Lowest points of the paths: Kraken −0.18%, Deribit
  −0.24%, Bitfinex −0.09%.
- **Worst combined net day** −13.3 bp (2026-11-30), best +16.5 bp (2026-12-01).
- **First ten days against the last ten,** combined fund_book: 1.02 and 2.39 bp a day (ten days each, no test).
- **`lab.gate.go_real()`** on the daily net (n 20, 20 distinct entry days, exactly its minimum of 20; mean > 0, hit
  ≥ 0.55, worst ≥ −40%): passes on the combined net (mean +2.03 bp, hit 0.65, worst −0.13%) and on the Kraken +
  Hyperliquid net (+4.76 bp, hit 0.70, worst −0.24%). The gate is mechanical and does not override the mapping below.
- **On the stake** (2,000 € at 1x, as the yield table counts it): fund 0.34 € a day, net 0.41 €; the Kraken +
  Hyperliquid lane alone 0.93 and 0.95 €. Positive days 19 of 20 (fund) and 13 of 20 (net); twenty days hold no
  full month, so no worst month.
- **Cash** at 4.13% is 1.13 bp a day. The combined net_book beats it by 0.90 bp a day, but its NW t against zero is
  1.66: on 20 days the net is not told apart from zero, let alone from cash. The fund_book beats it by 0.58 bp a day (t 5.18); the Kraken +
  Hyperliquid lane by 3.5 (fund) or 3.6 (net). The Deribit net, 1.29 bp a day, is near cash.

## What the pass earns, by the rules written before the read
1. **The PREREG** ("What a PASS earns", line 74): a small stake through `lab.gate.go_real()`, at most $2,000 in total,
   leverage at most 2.5, placed by the owner, with R526's entry filters.
2. **The December mapping, §2** (2026-11-25): R527's stake is the same as R523's, on Kraken + Hyperliquid only; it
   adds no Bitfinex or Deribit leg. This read agrees: those two lanes' funding was 1.8% a year and nothing.
3. **The Harvey block, addendum 2026-11-26b:** a pass exactly at the bar (t 3.0 at 20 days) leaves a floor on
   P(null) of 10.9% with R527's prior (π 0.44, from F012's P 0.40 and power 0.86; `docs/METHOD_LIBRARY.md`, Harvey
   table), above 10%. The table's own line decides: "R527 at 20 days (10.9%): blocked; at 30 days its own row
   decides" (`docs/archive/december_decision_20261125.md:138`). At the observed t of 5.18 the floor is about 0.2%,
   but the block is a property of the design, chosen before the read, and no reading of the page releases money today.
4. **So:** no stake on this read. Two later reads can release stake 1 (at most the smaller of $2,000, the
   PREREGs' ceiling, and the mapping's €2,000 at the day's rate, in two-leg capital; Kraken + Hyperliquid; Kraken 1x, or 1.5x only at the EEA 5% maintenance, Hyperliquid at most 1.5x; euros
   as Kraken collateral; stop at −25%; addendum 2026-12-15, point 3):
   - **R510** (Kraken + Hyperliquid fast read, about 2026-12-19; not blocked, floor 7.4%). It also needs the owner's
     access first (addendum 12-09, point 4). **It is not blind, and I lean toward its PASS:** the critic applied
     R510's rule to R509's first 26 of its 30 days (fund mean 4.06 bp a day, NW t 4.73 against a bar of 2.5, lowest
     cumulative net −0.13%, no kill switch; `docs/reviews/room_20261215/critic_r527.md`, pass 1 §6). No probability
     goes into the forecast ledger: it would be written after 26 of the 30 days were seen. If R510 passes, the money
     decision falls on 12-19.
   - **R527's 30-day look** (about 2026-12-25, `R527-30`). The frozen reader stops at its first passing look, so it
     would keep returning this look's PASS. `scripts/read_gap3_fast_30d.py`, written today before day 21 existed and
     hashed in the mapping (addendum 2026-12-15), applies the §2 row to the first 30 common days. A pass exactly at
     the bar there leaves a floor of 9.0% at the table's π 0.44 (implied α 0.039): not blocked, but by a thin
     margin. At π 0.42 it would be 9.7%, and at π 0.40 10.5%, blocked
     (`docs/reviews/room_20261215/floor_check.txt`). π was fixed on 11-26, before any data, so 9.0% is the rule.
   - The two read the same book: the first PASS releases stake 1, the second adds nothing.
5. **The level a stake needs** (addenda 12-03 and 12-03b): 5.55% a year at 1x at real cost with no recovery after a
   venue failure, 4.23% with the 47% average recovery, and 2.9-7.9% across the model's inputs. A 20-day read cannot
   settle it (standard error about 11.6 points a year). With a prior of 5 ± 5% (assumed), the Kraken + Hyperliquid
   net of 17.4% moves the belief to about 6.9%: above the central bars of 5.55% and 4.23%, below the top of the range
   (7.9%, 100 coins, no recovery). I take the journals' unit (two-leg capital) as the bar's 1x (assumed).
   - **Which reading applies.** The 12-03b rule compares "the pass's net at measured costs" with 5.55% (4.23% with
     recovery). If the net is below, the stake is "still possible as a measurement of fills and costs, but not as an
     expected gain over cash" (`docs/archive/december_decision_20261125.md:180-182`). Here the net is above: the
     combined net is 7.40% a year, and Kraken + Hyperliquid's 17.4% shrinks to 6.9%. So, on this read, stake 1 would
     be an expected gain over cash, not only a calibration.
   - **That rests on two weak inputs:** an assumed prior and 20 days (standard error 11.6 points). It says nothing
     about when a stake starts: the 11-26b block and the reads above decide that.
   - The mapping still calls stake 1 a calibration stake for correlated reads (11-26b). Its size does not change.

## The 30-day look, `R527-30` (read 2026-12-25, 09:42 UTC)
**PASS, by the rule written on 2026-12-15 before day 21 existed: NW t 4.10 for a bar of 3.0, cumulative net +0.39%. It releases nothing new, and the
three books together earned what cash pays.** `python scripts/read_gap3_fast_30d.py`, run once by hand (the robot is often hours late); 30 common days, 26
November to 25 December. Description: [`results/look30.txt`](results/look30.txt).

| bp of capital a day | Mean | NW t | Days above zero | Worst / best day | First, second, third ten days |
|---|---|---|---|---|---|
| **Combined, payments less costs (decides)** | **1.31** | **4.10** | 27 of 30 | −1.1 / +4.2 | 1.02, 2.39, 0.51 |
| Combined, full net (guard) | 1.30 | 1.25 | 18 | −16.1 / +16.5 | 1.55, 2.51, −0.15 |
| Combined, full net less cash (1.21) | 0.09 | 0.09 | 17 | | |
| Kraken + Hyperliquid, full net | 3.45 | 2.29 | 18 | −23.7 / +28.1 | 2.76, 6.75, 0.84 |
| Deribit + Hyperliquid, full net | 0.35 | 0.19 | 14 | −26.7 / +23.0 | |
| Bitfinex + Binance, full net | 0.10 | 0.25 | 14 | −9.5 / +12.5 | |

- **On 2,000 €:** 0.26 € a day for the three together, cash 0.24 €. Kraken + Hyperliquid alone 0.69 €, and 0.17 € in the last ten days. No full calendar
  month, so no worst month; the lowest point of any lane is −0.24%.
- **The payment itself is falling.** On Kraken + Hyperliquid, before costs: 3.03, then 6.93, then 1.30 bp a day. Prices brought nothing in any ten days. The fall is
  more than noise on the payments (NW t −4.0, a split chosen after looking), not on the full net (−1.7).
- **It leans on where its window starts,** like R523's. Kraken's opening (17.5 bp, 20 November) and Deribit's (21 bp, 23 November) are outside. With
  Kraken's charged on the first day, t is 2.80 and the rule says NOT CONFIRMED; spread over the 30 days, 3.49 and PASS; with Deribit's added, it fails
  either way (1.56, 2.76). Closing is not charged.
- **What is left when the crowd leaves, a formula.** Hyperliquid's hourly rate is (P + clamp(0.01% − P, ±0.05%)) / 8 with P its premium per eight hours,
  Kraken's is P' / 8. With both premiums at zero, the short on Hyperliquid receives 0.01% every eight hours, 3 bp a day of one leg, so **1.5 bp a day of
  the capital of two legs**. The last ten days (1.30) stand at that floor. After trades (0.2 to 0.5 bp a day), the floor is no better than cash (1.21) at one
  dollar of legs per dollar.
- **Money:** the mapping's first PASS on this book was R510's, on 19 December; "the second adds nothing". Any stake still waits for the owner's access, and
  the level is the one of the allocator, not of this window. At the pace of the last ten days, opening the book would not repay its costs (17.5 bp to
  open, as much to close).
- **Critic** (Sonnet, own program from the journals, same day): every figure above confirmed; the openings and the noise of the fall are its additions.

## What could invalidate this
- **Twenty days.** The fund_book's t is large because funding minus amortized cost is smooth (19 positive days of 20);
  it says the spread is still paid, not at what level it will be paid.
- **The cost line is amortized:** fund_book is funding minus measured cost / (2 × 20), R510's convention, so each
  lane's entry cost falls on its first days, and the common window starts after Kraken's and Deribit's entries. A
  book that turns over faster pays more.
- **One venue carries it.** Deribit's and Bitfinex's lanes did not pay forward, as R533 found in sample (the floor
  contrast was Kraken's alone). The "three floorless venues" breadth behind this read did not appear.
- **A lane's kill switch after this pass still stops the stake** (addendum 12-09, point 3).
- **What was looked at beyond the frozen rule:** the per-lane split above (R527's own inputs) shows R509's 20-day
  level before R510's read on 12-19. The room's critic then went further: R510's rule on R509's first 26 days, and
  the Deribit lane on all its 23 days, which overlaps R521's window (read about 12-21). R510's and R521's rules are
  frozen and the mapping is unchanged; neither read is blind, and both are judged knowing it.

## Forecast
- F012 (2026-11-24): "R527 passes at its read", P 0.40. Resolved yes at look 1 (F161).
