# GE1: the LST discount on Binance, counted and re-priced at taker fills (2026-12-08, pilot, 0 registered trials)

**In one line.** As an overlay on idle capital, the regular discount adds +0.16 to +0.48 bp a day before fees at
taker fills (SE 0.05-0.12), about zero or less at Binance's regular fees; the upper bound, if every fill came at
the bid and the ask, is +0.57 to +1.14. **Open, fee-limited.** One tail event (WBETH, 2025-10-10) is worth more
than the regular capture of 3.5 years.

**The question** (register row GE1; `gemini_candidates_triage_20261208.md`). When WBETH/ETH or BNSOL/SOL trades below
its causal fair rate, does going long the LST against the underlying, closed near fair, earn more than its costs? The
rule is the Gemini agent's F4_T1/T2 (`scripts/five_family_extension_lab.py:1341-1342`): fair = the 90th percentile of
the past 168 hourly closes; enter at -15 bp (WBETH) or -25 bp (BNSOL), exit at -3 or -5 bp. I added one deeper rule per
coin (-30/-5) as the variant the cost would favour.

**Status of this page.** An unregistered pilot on seen data (to 2026-11-18, before the sealed window). It cannot pass
anything. It decides whether a frozen gate-0 and a paper lane are worth a cycle. Every number below is from
`scripts/pilot_lst_discount.py` (`count`, then `fill AGG_DIR`), run twice with identical output. The count looked at
three rules per coin; Table 2 has eight rows (two rules per coin, each with a 0 h and a 1 h delay), so its best row is a
best-of-eight.
A Haiku critic re-ran the script and checked every number (`docs/reviews/room_20261208/critic_lst_ge1.md`). Its two
blocking findings changed the reading: my first draft compared the trade with cash as if the stake were in it every
day (it is in 1.7-5.9% of hours), and mis-added the maker route. All 13 findings are applied below.

## What the lab knew (rule 0)
- `lst_queue_check_20261201.md`: stETH on its Curve pool closed no day below a 25 bp discount in 3.3 years; thinner
  LSTs (wBETH) were left open, with data.binance.vision named as the route.
- M073 (`registry/methods.csv:74`), BLOCKED: a resting bid ladder in cascades. On 2025-10-10, per Galaxy's post-mortem
  as quoted there, "wBETH and BNSOL -80-90%" on Binance, and "Binance's redemption-based pricing was not in place in
  time". Fewer than 10 episodes over all redemption-anchored pegs; spot minute history not held.

## Data
`data/lst_1h/raw/` (provenance `docs/provenance/lst_1h.json`): Binance spot 1h klines from data.binance.vision.
WBETHETH 2023-05-12..2026-11-18 (30,880 hours, none missing); BNSOLSOL 2024-10-10..2026-11-18 (18,472 hours, none
missing). For the fill check, Binance's daily aggTrades files of the entry and exit days (20 MB, kept in the scratchpad,
not in `data/`).

## Numbers

**Table 1. Episodes counted on hourly closes** (entry at the close that crosses the entry level, exit at the close that
crosses the exit level; years 2023 and 2026 are partial).

| Pair | Rule (entry/exit bp) | 2023 | 2024 | 2025 | 2026 | Median depth | Worst |
|---|---|---|---|---|---|---|---|
| WBETH/ETH | -15/-3 (Gemini) | 37 | 19 | 11 | 8 | -21.0, -26.3, -18.8, -20.0 | -1,628.8 (2025-10-10) |
| WBETH/ETH | -30/-5 | 9 | 6 | 3 | 2 | | |
| BNSOL/SOL | -25/-5 (Gemini) | — | 7 | 8 | 7 | -37.6, -37.2, -45.1 | -2,721.7 (2025) |
| BNSOL/SOL | -30/-5 | — | 6 | 6 | 6 | | |

Share of hours below -15 / -30 / -50 bp: WBETH 2.39 / 0.62 / 0.17%; BNSOL 3.59 / 0.72 / 0.22%.

**Table 2. Gross per episode, close prices against taker fills.** The taker entry is the first buyer-initiated trade
after the signal hour's close (plus the delay); the taker exit is the first seller-initiated trade after the exit
hour's close. The week of 2025-10-09..16 is left out here and shown in Table 3.

| Pair, rule | Delay | Episodes (a year) | Gross, closes | Gross, taker | Taker bp/day (SE) | Closes bp/day | Taker, 15 bp round trip | Taker, 20 bp round trip |
|---|---|---|---|---|---|---|---|---|
| WBETH -15/-3 | 0 h | 74 (21.0) | 1,460.5 bp | 622.0 bp | 0.48 (0.09) | 1.14 | -0.38 | -0.67 |
| WBETH -15/-3 | 1 h | 70 (19.9) | 1,378.2 bp | 402.6 bp | 0.31 (0.08) | 1.07 | -0.50 | -0.78 |
| WBETH -30/-5 | 0 h | 19 (5.4) | 821.5 bp | 422.3 bp | 0.33 (0.12) | 0.64 | +0.11 | +0.03 |
| WBETH -30/-5 | 1 h | 17 (4.8) | 732.9 bp | 210.6 bp | 0.16 (0.07) | 0.57 | -0.03 | -0.10 |
| BNSOL -25/-5 | 0 h | 21 (10.0) | 675.3 bp | 272.8 bp | 0.35 (0.08) | 0.88 | -0.05 | -0.19 |
| BNSOL -25/-5 | 1 h | 19 (9.0) | 594.7 bp | 229.0 bp | 0.30 (0.08) | 0.77 | -0.07 | -0.20 |
| BNSOL -30/-5 | 0 h | 17 (8.1) | 586.0 bp | 305.5 bp | 0.40 (0.10) | 0.76 | +0.07 | -0.04 |
| BNSOL -30/-5 | 1 h | 15 (7.1) | 505.5 bp | 194.0 bp | 0.25 (0.05) | 0.66 | -0.04 | -0.14 |

- **bp/day** = the sum over the window divided by its days (WBETH 3.52 years, BNSOL 2.11), on the stake the trade
  uses. The capital is in a trade during 5.85% of hours (WBETH -15/-3), 1.70% (WBETH -30/-5), 3.35% (BNSOL -25/-5) and
  2.91% (BNSOL -30/-5). It is idle otherwise, so these columns are what the trade adds over the idle capital's own
  return, less that return on the in-trade hours (at cash, at most 0.07 bp a day). Cash is 1.13 bp a day; the stake's
  break-even, which counts venue failure, is 1.52 (`yields_20261203.md:10`), so the overlay must add about 0.39 net.
- **SE**: the standard deviation of the per-episode taker gross, times the square root of the count, divided by the
  window's days (episodes treated as independent).
- **Gross, closes** runs from the signal hour's close to the exit hour's close, whatever the delay. **The 1 h rows**
  drop the episodes that exit within the delay hour (four on WBETH -15/-3), so they are not like-for-like with 0 h.
- **The bounce.** At 0 h, the close prices overstate the gross by a median of 8.4 bp per distinct episode on WBETH and
  10.5 bp on BNSOL, 48-60% of the close-basis gross. A discount printed at an hourly close is mostly a trade at the bid.
- **Gemini's F4 code** signals at the close of hour k-2 and holds from the open of hour k, that is from the close of
  hour k-1, with a 2 bp fee a side that its comment labels "maker" (`five_family_extension_lab.py:1287-1288`,
  `:1315-1323`). It is the 1 h row on the close basis: it books the bid as a buy price at a maker's fee with a taker's
  timing.

**Table 3. The tail: one episode.**

| Pair | Start (UTC) | Discount at entry | Gross, close to close | Taker, 0 h delay | Taker, 1 h delay |
|---|---|---|---|---|---|
| WBETH/ETH | 2025-10-10 21:00 | -1,628.8 bp | 1,624 bp | 1,261 bp | 657 bp |
| BNSOL/SOL | 2025-10-09 16:00 | -34.4 bp | 19.6 bp | -7.4 bp | +9.3 bp |

- **Inside the WBETH hour**, the raw trades went much lower than the close: 21,496 trades, the lowest at 0.2012 at
  21:44:21 UTC (about -80%), while the hour closed at 0.9169. That matches M073's "-80-90%". Only a bid resting that
  deep, placed before the hour, could have caught it: M073's ladder, not this rule.
- **With the tail week**, the WBETH 0 h rows earn 1.47 (-15/-3) and 1.31 (-30/-5) bp a day before fees, above cash; the
  tail alone moves WBETH -30/-5 at 15 bp from +0.11 to about +1.08. One event in 3.52 years carries that.
- **BNSOL's -2,721.7 bp hour** fell inside an episode that had started a day earlier at -34 bp, so the rule held the
  position through the crash rather than buying it. (BNSOL's raw trades of 2025-10-10 were not checked.)

## Method
- Fair rate: the 90th percentile of the previous 168 hourly closes, from hour 24 on; discount = log(close / fair) in bp.
  It is causal (only past closes) and the same as Gemini's definition (the critic checked it).
- Timestamps: Binance's 2025+ files are in microseconds; the loader divides those by 1,000.
- Gross = log(exit price / entry price) on the pair, so the staking accrual over an episode is included (it is under
  0.1 bp an hour).
- Fees are assumed, not checked: Binance spot's regular rate of 0.10% a side (20 bp round trip), or about 0.075% with
  BNB (15 bp). A promotion or a VIP tier could be lower.

## Reading
- **As an overlay on idle capital, the regular capture adds little, and the fee decides its sign.** Without the tail
  week, the eight rows add +0.16 to +0.48 bp a day before fees at taker fills (SE 0.05-0.12). At a 15-20 bp round trip
  they add between -0.78 and +0.11. None reaches the 0.39 that cash plus the overlay would need to clear the stake's
  break-even.
- **The idle capital does not earn cash.** To swap at a discount, the stake must already hold ETH or SOL, hedged with
  a short perp if it is to stay market-neutral. Its idle return is that hedge's carry (funding, plus staking if it holds
  the LST), with the perp's own costs and venue risk. That is a different book, the carry family's, with this discount
  as an overlay on it. A stake that holds cash pays two more round trips (spot and perp) per episode.
- **The maker route is the only one with room.** If every entry filled at the bid and every exit at the ask, the
  close-basis column would be the gross: up to 1.14 bp a day (WBETH -15/-3). At Binance's regular maker fee (assumed
  15 bp round trip) that becomes about 0.28; at zero fee it stays near 1.1. A resting quote does not always fill and is
  picked off when it does, so 1.14 is an upper bound.
- **The hourly-close backtest is mostly the bid-ask bounce** (48-60% of its gross at 0 h). That is L088's lesson again:
  a field (the close) means what the venue's raw records say (the last trade, here at the bid).
- **The tail is worth more than the regular capture of 3.5 years**: WBETH on 2025-10-10, 657-1,261 bp at taker fills
  after the close, and down to -80% inside the hour. M073's quote says Binance's "redemption-based pricing was not in
  place in time"; whether Binance prices WBETH and BNSOL collateral on redemption now is not checked here. If it does,
  the forced selling behind that discount is gone and the supply of such events has fallen. The brief asks the Gemini
  agent for that page (E3.1).
- **Status: open, fee-limited** (pilot, eight rows, history to 2026-11-18). The forecast is F133 in
  `registry/forecasts.csv`. The tail stays M073's question (a deep resting ladder, minute data).
- **The cheapest decisive observations, in order:** (1) Binance's fee on WBETH/ETH and BNSOL/SOL, maker and taker,
  with any promotion and its dates; (2) a maker-fill replay on the same aggTrades with the lab's rule (a fill only when
  an execution goes strictly through the resting quote, R545's method); (3) the idle book's carry. Only if (1) and (2)
  leave the WBETH -15/-3 overlay above about 0.4 bp a day is a frozen test worth a cycle.

## What could invalidate this page
- **The fill proxy.** The first opposite-side trade after the close is not the ask at the close. The pair is thin: the
  median wait for that trade is 2.3-11 minutes by rule. The price may have moved in either direction meanwhile.
- **Eight rows looked at.** The best row is a best-of-eight, which flatters the positive end of the range.
- **The fee is assumed.** It decides the sign, so it is the first thing to check.
- **The idle return.** The overlay framing credits the idle capital with its own return; the hedge that return needs
  is not costed here.
- **The window.** WBETH 2023-2026 and BNSOL 2024-2026 are short and in sample; episodes thinned from 37 in 2023 to 8 in
  2026 on WBETH -15/-3 (Table 1).
- **The tail figures rest on one event and on M073's secondary source.**

## Addendum, same day: the fee and the collateral rule, read on Binance's pages
Room reader `docs/reviews/room_20261208/reader_binance_lst_fees.md`; the two decisive pages re-fetched and checked by
me on 2026-12-08.
- **The fee.** Binance's spot fee page, regular user: "0.100% / 0.100%" (maker / taker), and "0.07500% / 0.07500%"
  with the BNB discount (https://www.binance.com/en/fee/trading; column labels inferred from the header order). The
  reader found no current promotion on WBETH/ETH or BNSOL/SOL; the only one, zero maker fee on WBETH/ETH, ran
  2023-11-23 to 2023-12-22. So a retail round trip is 15 bp (BNB) or 20 bp, maker or taker alike, as assumed above.
- **At that fee, no rung clears the bar.** The best taker row adds +0.11 bp a day at 15 bp (Table 2). The maker upper
  bound, every fill at the bid and the ask, is (1,460.5 − 15 × 74) / 1,285 days = +0.27 bp a day on WBETH -15/-3.
  Both are below the 0.39 the overlay needs.
- **The collateral rule changed the day after the crash.** "Binance Margin will update the price source of WBETH/ETH
  and BNSOL/SOL from Binance spot price to conversion ratio", "Effective from 2025-10-11 14:00 (UTC) onwards"
  (announcement published 2025-10-06, https://www.binance.com/en/support/announcement/detail/d6deec042d784b6ba5d8710a8c69d79d).
  The spot WBETHUSDT and BNSOLUSDT components went from 20% and 30% of the price index to 0%. A depeg on the spot pair
  no longer marks Margin collateral down, which removes the forced selling of 2025-10-10 on Margin. The reader found
  no page for Futures, Portfolio Margin or Loans.
- **Status: leaning closed at retail fees** for the regular capture, with the route written beside it: a fee tier near
  zero (a VIP tier this stake will not reach, or a new promotion on the pair). The tail stays M073's, with its supply
  now lower on Margin. F133 (P 0.10) stands; it resolves only if a registered test is ever run.
