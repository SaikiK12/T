# What each December read will trigger, decided before any read (2026-11-25, reflection cycle 12)

- **Why now.** A decision made after seeing a result is made under its influence. Self-review 3 ranked this second
  among the unasked items.
- **What this file is:**
  - the dated forecasts of cycle 8;
  - the evidence since then: the decay of about 30% a year, the non-Kraken pairs at about zero in 2026, the stake
    rule checked on the real mixed account;
  - a fixed mapping from each read's outcome to the stake the lab will propose.
- **What it is not.** The frozen PREREGs are unchanged. Their "what a PASS earns" sets a ceiling (at most $2,000,
  leverage at most 2.5). This file chooses inside that ceiling and can only be stricter.
- **The owner places every order** (`AGENTS.md`).

## 1. What a stake can earn now (the money arithmetic, written first)
- **The base is the autumn 2026 level of the Kraken + Hyperliquid book,** not the whole year:
  - about 1% a month at 1x, gross of the halving (cycles 7-8);
  - halved for Thorp, 6% a year at 1x;
  - at the stake's leverage (Kraken 1.5x, Hyperliquid 1.5x), about 9%;
  - minus venue-failure cost (about 2% a year of the stake), 7%;
  - after the 31.4% flat tax, about 4.8%;
  - minus euro cash after tax (about 1.5%), **about +3.3% a year over cash.**
- **On €2,000 that is about €65 a year.**
  - **Corrected the same day** (room critic, verified on `experiments/xfund_eea_v1/FINDINGS.md:85`): R508's real costs are
    2-3x its 1x assumption, so the figure is about **€40-50 a year**. The decision is unchanged.
- **The first stake is a calibration, not an income.** It measures:
  - real fills against paper;
  - real funding against the recorded funding;
  - the transfer burden between the two accounts;
  - the tax paperwork.
- **The step to €10,000 needs a measured forward edge of at least about 5% a year after decay** (the stake note's
  bar). At the current trend, that bar may never be met. I state that now so a pass is not read as a promise.

## 2. The mapping (fixed; changing a row needs a written reason dated before the read)
| Read (date) | Its own rule | If it passes | If it fails or stays "not yet" |
|---|---|---|---|
| **R523** (about 12-13 / 12-23): Kraken+HL and Deribit+HL combined, fund_book | NW t ≥ 3.0, cumulative net > 0 | Propose a stake on **Kraken + Hyperliquid only**. Deribit + Hyperliquid's net was about 0 in 2026 (cycle 8), and a funding-only pass does not change that | No stake from this read; R510 still decides the Kraken sleeve |
| **R527** (about 12-15 / 12-25): three floorless venues combined | NW t ≥ 3.0, cumulative net > 0 | The same as R523, Kraken + Hyperliquid only. It adds no Bitfinex or Deribit leg | As R523 |
| **R510** (about 12-19 / 01-03): Kraken+HL, fund_book, fast | NW t ≥ 2.5 and cumulative net_book > 0; FAIL if mean ≤ 0 or R509's kill switch | **Stake 1:** €2,000 on Kraken + Hyperliquid (details below) | FAIL: no Kraken stake. The money case waits for R509's 90-day look (about February 2027). NOT YET: wait for its second look |
| **R521** (about 12-22 / 01-06): Deribit+HL, fund_book, fast | NW t ≥ 2.5, cumulative net > 0 | **No stake on this pass alone.** Funding-only reads exclude the price legs, which took the 2026 net to about 0. Wait for R520's 90-day look | Nothing changes |
| **R509, R512, R520, R524** full looks (90 and 180 scored days, February to May 2027) | per PREREG | Scale decisions, at the bar of §1 | A FAIL of R509 or its kill switch ends any Kraken stake |

- *(Added on 2026-12-22, after the read; the mapping above is unchanged.)* R523 PASS at look 2 (`experiments/gap_combo_fast/FINDINGS.md`).
  R510 had already passed; no second stake.
- **If R523 or R527 passes before R510 decides,** the stake is proposed then, at the same size. R510 is not waited
  for; the three are correlated reads of the same Kraken book.

## 3. Stake 1, specified now
- **Size:** €2,000 in all, split by `scripts/stake_ticket.py` between Kraken (EEA derivatives) and Hyperliquid.
  - Euro collateral on Kraken where its multi-collateral accepts it (`answers_20261124.md` §3).
- **Leverage:**
  - Kraken account 1.5x only at the EEA 5% maintenance, otherwise 1x;
  - Hyperliquid account at most 1.5x.
  - Checked on the real mixed account (cycle 11): worst intraday loss 4.4% of notional, against 59% room.
- **Tightened 2026-12-22 (SLOT2, `docs/reviews/open_questions.md`): 1x on both accounts, every leg brought back to its size once a
  week.** The 4.4% above was one day on one mixed account; over three and a half years of Binance + Hyperliquid a 1.5x account would
  have been liquidated.
- **Margin mode:** cross on both accounts, never isolated per leg (R280: isolated legs are liquidated by single-coin
  pumps even at 1x). Checked 2026-11-25: none of R508/R509's coins is isolated-only on Hyperliquid.
- **Daily checks:**
  - each account's net long share (above 60% of gross, apply the long-alt distance);
  - distance to liquidation on each venue's mark;
  - funding received against the recorded funding.
- **Stops:**
  - the stake is closed at a 25% loss of the stake (gate 4 proposal);
  - or at R509's kill switch (cumulative net_book below −3%);
  - or if the realized net is below +0.5% a month for two months running (the regime-adjusted decay made visible).
- **Review:** monthly, against the regime-adjusted trend (`scripts/check_gap_trend.py`). Not quarterly: at −30% a
  year, a quarter is a tenth of the rent's life.

## 4. What I will score afterwards
- **The forecasts of cycle 8:** R510 0.60, R509 0.45, R512 0.40, R523 0.45, R527 0.40, R521 0.30, R520 0.10,
  R524 0.10.
- **Whether the mapping above was followed** without a later rewrite.

## Addendum, the same cycle: pre-listing perps, counted (cycle 9's next step)
- **trade.xyz's Pre-IPO Specification Index** (`llms-full.txt`, fetched 2026-11-24) lists 10 pre-IPO markets in
  2026:
  - eight already converted at their listing: CBRS 05-14, QNT 06-04, SPCX 06-12, SKHY 07-10, CXMT 07-27, UNITREE 08-14,
    SHEIN 09-01, JIO 10-02 (anticipated dates);
  - two live: OURA (anticipated 10-28) and ANT, Anthropic (anticipated 11-20, grace to 2027-01-19).
  - That is about 10 conversion events a year on one venue.
- **The same names trade on other venues.** Anthropic is on xyz (ANT), Lighter (ANTHROPIC, a 1-billion-share unit
  that "uses the scaled ANT share price (× 17.615235684)" after the IPO), and two other HIP-3 dexes (io:ANTH,
  para:ANTH). The lab's book recorder holds all four, hourly, since 2026-11-11. No question has used them.
- **Prediction, written before looking:**
  - The xyz/Lighter spread for Anthropic, after the 17.615 scaling, averages more than 2% and moves by several %.
  - The reason: before the IPO nothing converges the venues except cross-venue capital, which faces split margin
    and an uncertain listing date. At the listing both reference the same share price, so the spread must close.
  - Below about 0.5%, the cross-venue variant is already arbitraged, and the class is a curiosity.
- **Observed** (recorded hourly books on `claude/xyz-books-data`, 2026-11-11 .. 11-25; 346 common hours):

  | Name | Venues | Ratio, median (min .. max) | Mean \|spread\| | Path |
  |---|---|---|---|---|
  | Anthropic | Lighter / (xyz × 17.615) | 0.9912 (0.9719 .. 1.0202) | 0.85% | daily median −1.41% to −1.49% through 11-16, −0.96% on 11-18, **−0.31% on 11-19, about 0 from 11-20** |
  | Anthropic | para:ANTH / xyz:ANT | 0.9988 (0.9906 .. 1.0296) | — | — |
  | Oura (not yet listed) | Lighter / xyz | 1.0001 (0.9929 .. 1.0033) | 0.08% | flat |

- **Anthropic listed on Nasdaq on 2026-11-19** (priced $83, opened $111.50, first close about $97.17; news reports,
  e.g. Al Jazeera, Fox Business, TechRepublic). The cross-venue spread closed that day.
  - That is the mechanism in one clean event: at the oracle switch both venues reference the same share price.
  - A pair long Lighter and short xyz through the pre-IPO week would have earned about 1.4% before costs.
- **The prediction failed on size.** The spread averaged 0.85%, not over 2%, and Oura's venues sat within ±0.1%.
  Cross-venue capital already aligns most pre-IPO pairs. Anthropic's 1.4% was the exception and closed at the
  listing.
- **Fermi** (step 4: capacity, the owner's capital, decay):
  - about 10 conversions a year on xyz; a spread worth trading on perhaps a third of them; about 1% gross a pair; a
    pre-IPO book of maybe $5k a side;
  - about **$0.5k a year**.
  - A curiosity for now, by the criterion written first.
- **Kept as a watch, not a lane.** The recorder already captures every pre-IPO name on four venues. A cross-venue
  spread above about 2% on a name with a dated listing is the trigger to look again. The next names are OURA and,
  on Lighter, OPENAI.

## Addendum 2026-11-26 (written before any December read): tail rules for stake 1
From `docs/archive/reflection_20261126_tail.md`, as corrected by the room's critic the same night.
- **Venue failure costs about 2% of the stake a year** (Kraken 2.9%, Hyperliquid 5.5% a year per venue). That is
  about €40 a year, already subtracted in §1's net.
  - It is linear in the deposits. **Hold on each venue only the margin its legs need**, with the buffer at the stake
    note's 30%/35% triggers (`stake_dhl_20261123.md:37-38`). Move surplus collateral off-venue.
- **Leverage:** Hyperliquid at 1.5x or less, since ADL ranks "by unrealized pnl and leverage used".
- **Entry rule:** no new position on a coin that is named on Kraken's suspensions and delistings page, flagged
  delisted on Hyperliquid, or on Hyperliquid's thinnest books (T1 checks the first two).
- **Watch:** `scripts/stake_watch.py` (T1, built 2026-11-26) runs every hour while the stake is live.
- **Action list on an ALERT:**
  1. **ADL or liquidation of one leg on Hyperliquid:** close the Kraken leg at once (Kraken is the liquid side for
     the book's coins).
  2. **Kraken delisting announced:** close both legs before the announced time, Hyperliquid first. Kraken settles at
     its own 60-minute spot TWAP, so the hedge should not be left to it.
  3. **Kraken post-only:** no close is possible there. Close nothing on Hyperliquid either until Kraken trades.
  4. **Hyperliquid coin delisted or force-settled:** close the Kraken leg at once.
- **Assumed, not measured:** that an owner acting on an alert within an hour or two closes near the alert's prices.
- The mapping in §2 is unchanged.

## Addendum 2026-11-26b (written before any December read): Bayesianized passes (Harvey 2017), corrected
- **The method.** The table is in `docs/METHOD_LIBRARY.md` (Harvey).
  - It uses the effect prior π, recovered from the ledger's P(PASS) with each lane's power and size.
  - The reference is Student's t at the look's days.
  - The floor is the SD-MBF: P(null) ≥ BF·PO/(1 + BF·PO).
- **The rule, a block only:** if a pass exactly at the bar leaves a floor above 10%, it buys a second forward period
  of the same length, not money. Below 10% the lane's own row in §2 decides; the floor licenses nothing.
- **What it does to §2** (corrected: R520 and R524 are scale decisions in §2, not "no stake"):
  - **R510 (7.4%), R523 (7.4%), R509 look 1 (5.3%): not blocked;** §2 decides.
  - **R527 at 20 days (10.9%):** blocked; at 30 days its own row decides.
  - **R521 (21%):** already "no stake on this pass alone" in §2.
    Read on 2026-12-22: FAIL (`experiments/xfund_dhl_fast/FINDINGS.md`); nothing changes, as the row says. Its "2026 net about 0" was
    wrong: 1.10 bp a day to September (R525), about cash.
  - **R520 (27% at look 1, 78% at look 2) and R524 (54%): blocked.** A pass buys a second forward period, not a
    scaling step.
  - **R530 (46% at 20 weekends, 69% at 30): blocked.** A pass buys a second forward period.
- **Correlated reads.** R509, R510, R523 and R527 read the same Kraken+Hyperliquid book, and the first pass releases
  the same €2,000. The chance of a false stake is therefore higher than any single floor. Stake 1 stays a
  calibration stake, sized to measure, not to earn.
- The PREREGs are unchanged; this only maps their outcome to money.

## Addendum 2026-11-26c (written before any December read): robust priors for scaling (self-review 4, corrected)
- **Why.** The room's audit of seven pages found 102 accepted errors, 60 of the 67 directional ones favorable.
  No lane-pass forecast has resolved yet, so the size of my bias on lane passes is unknown. The "1 in 4" rests on
  four non-lane forecasts.
- **The sensitivity.** A pass exactly at the bar leaves an SD-MBF floor (Student-t, two-sided):
  - 5.3-7.4% at my own π for R510, R523 and R509 look 1;
  - 20-27% at π/2;
  - about 5-12% at the carry family's base rate (0.43-0.64; the critic's computation).
  - Evidence at one pass is therefore not decisive; the answer depends on the prior.
- **Rule for any step beyond stake 1:** the floor must be below 10% under all three priors (mine, mine halved, and
  the family base rate), each with its α written beside its π. In practice that needs several independent passes,
  or R509's later look well above its bar, together with measured live costs.
- **Stake 1, an exception written now and priced:**
  - If the edge is null, stake 1 loses about €60-100 a year: costs at 2-3x, plus the venue-failure cost of about 2%
    of the stake. That is bounded by the spec's 25% stop (§3, a stop of the stake spec; its gate-4 origin is noted
    there).
  - It buys live fills, live funding and the tax paperwork, which any scaling decision needs and paper cannot give.
  - The exception is for that measurement, not for the edge. It does not extend to any larger amount.

## Addendum 2026-12-03 (written before any December read): the level at real cost that a stake must clear
The mapping above is unchanged. This adds one number to read beside each pass, from the reading chain's step 4
(`docs/archive/reading_chain_20261203.md` §8).
- **The break-even level.** In `scripts/stake_kelly.py`, a stake adds expected growth only if
  L × m − r > λ × (1 − recovery). Here L = 1.5 and r = 4.13%. λ is Kraken's and Hyperliquid's adjusted closure rates
  averaged (2.85% and 5.53% a year).
  - **The Kraken + Hyperliquid book must net at least 5.55% a year at 1x, at real cost** with no recovery after a
    failure, or 4.23% with the 47% average recovery.
  - Below that, the optimal stake is zero whatever the pass's t.
- **What R535 already showed** (October-November, seen through R508): +7.5% a year at 1x and +3.5% at 3x
  (`docs/STRATEGY_BOOK.md`, A1). Real costs are 2-3x the 1x assumption, so the measured autumn level sits
  near the bar, not above it.
- **What changes in the reading.** A pass of R523, R527 or R510 says the funding spread is still paid. The stake
  needs the pass's net at measured costs (the journals record them) against 5.55% (4.23% with recovery). If the net
  is below, the €2,000 calibration stake is still possible as a measurement of fills and costs, but not as an
  expected gain over cash.
- **The Kan-Zhou scaling** (estimation error in the level, `stake_kelly.kz_scale`) does not bind here. Kraken + HL's
  daily-return SD is 3.4% a year at 1x, so the uncorrected fraction is far above 1 at any level SD up to 5 points. The
  venue-failure jump binds first.

## Addendum 2026-12-03b (written before any December read): the 12-03 bar corrected after the room's critic
The critic's report is `docs/reviews/room_20261203/critic_chain_s7s8.md`. The mapping in §2 is unchanged. Four
corrections to the addendum above, each recomputed (numbers first):

| Quantity | Value | Source |
|---|---|---|
| Kraken + HL, in-sample level at 1x (R525, 2025-12..2026-09) | +22.0%/yr | `experiments/gap_breadth_v1/FINDINGS.md:31` |
| The same, monthly at 1x: Aug, Sep, Oct, Nov (17 days) | +18.7, +18.7, +8.4, +2.5 %/yr | `gap_breadth_ext_v1/results/pair_daily_net_1x.csv`, my recomputation |
| SE of a 30-day mean, %/yr | 9.3-9.8 (NW lag 5-20); SD of the eleven 30-day blocks 9.7 | the same file, 352 days |
| SE of a 60-day mean, %/yr | 6.6-6.9 | the same |
| The bar (zero stake below it) across the closure model's inputs | 3.8% (Kraken at 350 coins, 63% recovery) to 7.9% (100 coins, no recovery) | `scripts/stake_kelly.py`, L 1.5, my grid |

1. **A 30-day net cannot be compared with the bar.** Its standard error, about 9.5 points a year, is larger than
   the distance between any plausible level (3-8%) and the bar. In the model, expected log growth is linear in the
   true level for a fixed stake, so the level that enters the stake is the belief after the read (the posterior
   mean), not the read's own net.
   - With a prior near 5% and a prior SD of about 5 points (both assumed), a 30-day read moves the belief by about
     0.2 times its surprise, and a 60-day read by about 0.35.
   - So the December reads cannot settle the level. They can show a large failure, and the live costs.
   - This is what §1 and the 11-26c addendum already concluded on other grounds: stake 1 is a calibration.
2. **The bar is itself uncertain:** 3.8-7.9% across the closure rate (Kraken's coin count is a rough count, and
   the model extrapolates a per-coin hazard ratio) and the recovery (16 known cases; 31-63%). "5.55%" was one point
   of that range.
   - A count of top-20 venues (the room's reader, `room_20261203/reader_venue_failures.md`, mostly from news
     reports): four failures with customer loss since 2013 (Mt. Gox, Bitfinex 2016, BTC-e, FTX), about 1.5% a
     venue-year (0.8-2.7%), nominal recovery near 75% (0-118%). At Kraken 1.5% and 75% recovery the bar is 3.3% with
     Hyperliquid at its model rate, 3.0% with Hyperliquid at 1.5%. With no failure at all it is 2.75% (the bill at
     L 1.5). So the full range is about 2.9-7.9%. The model's rates stay in `stake_kelly.py` until a primary count
     replaces them.
3. **A venue failure goes through the 25% stop.** The stop in §3 acts on market losses. A failure of Kraken or
   Hyperliquid takes that venue's deposit at once, about half of the €2,000 split by `stake_ticket.py`.
   - The drawdown-constrained rule (Grossman-Zhou, read through Cherny-Obłój 2013, p.22; the room's reader:
     `docs/reviews/room_20261203/reader_drawdown.md`) scales the stake by the cushion above the floor. It assumes
     wealth moves without jumps, and is silent when a jump goes through the floor.
   - With a jump, a loss cap D holds only if each venue's deposit × (1 − recovery) ≤ D of the money set aside.
   - **For the owner:** set aside for stake 1 only money of which losing half at once is acceptable.
4. **The costs line stands.** The critic read "Kraken 5 bp, HL 4.5 bp" in the strategy card as the measured cost.
   Those are the taker fees. The card's measured cost on thin Kraken books is 13.5-16.5 bp a side before fees
   (`experiments/xfund_eea_v1/FINDINGS.md:84-85`, `docs/archive/recost_20261130.md:9`).

The Kan-Zhou line above is corrected too. It does not bind until a level SD of about 27 points, well above a 30-day
read's 9.5, because the pair's daily variance is small. Its "simulation test" checks the quadratic approximation of
growth, not exact log growth.

## Addendum 12-09: the mapping after a room audit of the readers (before any read)
A Haiku auditor compared each December reader with its frozen PREREG and with the backup's French page
(`docs/reviews/room_20261209/audit_december_reads.md`). The rules in the readers match the PREREGs. Four rows of the
mapping needed a dated decision, written here before the first read (12-13):
1. **R512's PASS.** Its PREREG earns "a frozen small-stake plan through `lab.gate.go_real()`, placed by the owner"
   (`experiments/xfund_eea3_fwd/PREREG.md:68`). Its monitor can pass on any scored day from 30 to 180, so the §2 row
   that groups it with the February-May full looks misdescribes it. The stricter rule holds: no stake on R512's PASS
   alone; stake 1 stays R510's. R512's FAIL ends any three-venue plan, not the Kraken + Hyperliquid stake.
2. **R514's PASS is not evidence of a maker saving.** Its frozen rule credits five-minute candles that start before
   the order (R544, L088), and it looks daily from day 30 to day 60. R546 re-evaluates it on executions and decides.
3. **A FAIL after a PASS prevails.** R523's and R527's readers apply a lane's kill switch over the whole series, even
   after a PASS, while their PREREGs say "A verdict is final." The page shows the latest verdict, and a kill switch
   stops the stake. This is the more prudent of the two.
4. **R510's PASS needs the owner's access first** (its PREREG, line 49), and its "NO EARLY PASS" at the second look
   hands the decision to R509's looks.

The full looks of R509, R520 and R524 (90 and 180 scored days) are now run by the same workflow from February to July
2027, with the §2 last row: a PASS is a scale decision at the §1 bar, never a stake by itself; a FAIL of R509 ends any
Kraken stake.

## Addendum 2026-12-15: R527's 30-day look, written after its 20-day PASS and before its day 21 existed
R527 passed at 20 common days (`experiments/gap_combo3_fast/FINDINGS.md`), and the 11-26b block holds: no stake on
that look. Four points the read showed were not written down before; the room's critic named them
(two passes, NOT READY with four and then seven blocking items; `docs/reviews/room_20261215/critic_r527.md`).
Decided here, before any day after 2026-12-15 is recorded:
1. **The 30-day look has code.** The frozen reader stops at its first passing look, so it keeps returning the 20-day
   PASS. `scripts/read_gap3_fast_30d.py` (sha256 `17802d7cc040…`) applies the §2 row to the first 30 common days,
   with the frozen reader's own `combine`, lanes and thresholds (NW t ≥ 3.0 and cumulative net_book > 0; FAIL if the
   mean is ≤ 0 or a lane's kill switch fires on any day so far). `scripts/december_reads_backup.py` runs it from
   2026-12-25 as `R527-30`. Any later edit of that script is a change of rule and is written here first.
2. **The block at 30 days.** With R527's prior (π 0.44, METHOD_LIBRARY's Harvey table), a pass exactly at t 3.0 on
   30 days (Student's t, df 29, two-sided) leaves a floor of 9.0% (`docs/reviews/room_20261215/floor_check.txt`;
   11.1% at 20 days, against the table's 10.9%, which needs π 0.445). Below 10%: not blocked, its §2 row decides.
   The margin is thin: the floor is 9.7% at π 0.42 and 10.5% at π 0.40 (implied α 0.039). π was fixed on 11-26,
   before any data, so the rule reads 9.0%.
3. **The size is the PREREGs' ceiling, in dollars.** Every PREREG that earns stake 1 says "at most $2,000" (R510's
   line 47, R523's line 45, R527's line 74). This file wrote "€2,000", and it "can only be stricter" (line 11). So
   stake 1 is at most the smaller of $2,000 and €2,000 at the day's rate, in two-leg capital; every "€2,000" above
   reads that way.
4. **One stake for correlated reads.** R510 (about 12-19) and R527-30 (about 12-25) read the same Kraken +
   Hyperliquid book. The first PASS releases stake 1 (R510's also needs the owner's access, 12-09 point 4); the
   second adds nothing. R510's read is not blind: R527's per-lane split showed R509's level on 20 days, and the
   room's critic then computed R510's rule on R509's first 26 days. Its rule is frozen and unchanged.
5. **"A verdict is final" stays true.** R527's verdict is PASS, from look 1, and does not change. `R527-30` is not a
   second verdict of R527: it is this mapping's second period, which the 11-26b block requires before money. Only
   the money depends on it. A lane's kill switch still stops a stake (12-09, point 3).

*(Added on 2026-12-24, before the 30-day read.)* The fingerprint of `scripts/read_gap3_fast_30d.py` is now `bceaf193652c…`: the move of pages of 2026-12-22 (commit `8bb7989da`) rewrote one path in its first comment. Every other line is the same and the code, compared without that comment, is identical; the rule has not changed.
