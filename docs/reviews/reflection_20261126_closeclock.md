# Reflection 2026-11-26 (cycle 2): the US close as a forced clock for bitcoin

- **Lens:** "Follow the plumbing" and "Borrow a field": the equity literature on leveraged-ETF rebalancing and the FX
  literature on fixing windows, applied to crypto plumbing that has existed only since 2024.
- **Why this subject.** The breadth sweep of 11-26 already covered liquidation engines, stablecoins and listing
  clocks. The approach page's map of venue mechanisms lists "settlement and expiry" as partly mapped, but the
  lab's settle family (3 passes out of 7) is about funding-payment clocks, not expiries or fixing windows. Mandated
  end-of-day flows in crypto were never tested. The design-gap books are three sessions in a row of my work, so
  this cycle moves family.
- **Room:** `room_20261126c/` (AUM reader, paper reader, critic).

## 1. Numbers (from code or quoted lines; anything else says "assumed")
| # | Quantity | Value | Source |
|---|---|---|---|
| 1 | Binance BTCUSDT perp, median volume of the 15:00-16:00 New York hour (weekdays) | $781M (2024), $666M (2025), $365M (2026 to Sep) | `data/klines_1h/BTCUSDT.parquet`, computed this hour |
| 2 | The same hour against the median hour | 1.35 (2024), 1.22 (2025), 0.97 (2026); 1.01 (2021) | same |
| 3 | ETHUSDT, the same hour | $285M (2024), $588M (2025), $282M (2026) | `data/klines_1h/ETHUSDT.parquet` |
| 4 | BTC, standard deviation of the daily return between 16:00 New York bar opens | 2.73% (2024), 2.25% (2025), 2.40% (2026) | same file, computed this hour |
| 5 | BTC, standard deviation of hourly returns | 0.56% (2024), 0.47% (2025), 0.46% (2026); 0.92% (2021) | same |
| 6 | BTC days (all calendar days) with a move of 2% or more between 16:00 bar opens | 144 (2024), 122 (2025), 79 (2026 to Sep) | same |
| 7 | R528, the same rule on ES (sign of the move from the previous close to 15:00, held 15:00-16:00) | +0.78 bp a trade at 1 bp cost, NW t 0.76 (2018-2026): NULL | `experiments/closing_momentum_v1/FINDINGS.md:17-20` |
| 8 | R289: US cash-open flush and Deribit Friday 07:30-08:00 settlement window on 1-minute bars | reality check p 0.31 and 0.87: NULL | `experiments/clockflow_v1/FINDINGS.md:1-6` |
| 9 | US crypto leveraged-ETF assets and rebalancing demand, 2026-11 | bitcoin funds about $1.1bn (BITX $577M on 11/27, checked by me on the issuer page; BITU $297M; SBIT −2x $144M; BITI −1x $88M); demand about $28-34M per 1% move, gross; ether about $12-17M; MSTR about $12-22M | `room_20261126c/letf_aum.md` §1 (issuer pages read through summaries, several undated) |
| 10 | Field's best paper: US stocks 2012-2019, last 30 minutes | coefficient 33.214 (t 5.42) on the rebalancing demand; "32% of the impact of leveraged ETF rebalancing is reversed at the next open"; no decay across rolling windows | Barbon et al. 2021 (unisg WP 2021/14), checked by me in the author's copy; `room_20261126c/letf_papers.md` |
| 11 | R532 result (post 2024-01-11..2026-09-30, 675 days) | BTC close-hour slope −0.003 (t −0.30); placebo +0.017 (t 1.44); ETH +0.003 (t 0.27); money rule −11.2 bp a trade at 1x (t −3.35): NULL | `experiments/closeclock_v2/FINDINGS.md` |

## 2. The page of "How I approach a subject"
### 0. What the lab and the field already know
- **The lab:**
  - R528 tested the leveraged-ETF clock on ES and found nothing (row 7). ES is the deepest market on earth, and
    equity leveraged ETFs are a small share of its close volume. The absence there says little about bitcoin, where
    the funds are new and large relative to the close (to be sized in §2.4).
  - R289 tested two other clocks on 1-minute crypto bars, the US open and Deribit's settlement window (row 8): NULL.
  - R185's atlas looked at six clock views on 2021-23 discovery data, so the hour-of-day returns of that period are
    seen. The 2024-26 close hour conditioned on the day's move has not been examined by any round I can find.
- **The field:** the room's paper reader is reading Cheng-Madhavan, Shum et al., Ivanov-Lenkey and Barbon et al.,
  and a fixing-window paper (Evans; Melvin-Prins). The question for them: the measured close effect, the
  reversal, and how much of the gross demand is offset by fund flows.

### 1. The economic question
Since 2024, do the funds that must reset their exposure at the 16:00 New York close push bitcoin and ether in the
direction of the day's move during the last hour, and does that push reverse once the mandated trading stops?

### 2. The mechanism
- **Who must trade.** A fund promising L times the daily return holds L × NAV of exposure at the close. After the
  underlying moves r, its exposure is off by AUM × L × (L − 1) × r. A 2x fund buys 2 × AUM × r after an up day, and an
  inverse fund (L = −1) also buys 2 × AUM × r. Both trade in the direction of the day's move.
- **When.** The reset is priced at the 4:00 pm New York NAV. The swap dealers and futures hedgers who carry the
  exposure trade near that time (assumed: the prospectuses did not open, `letf_aum.md`).
- **A second flow in the same hour:** the spot ETFs' creations and redemptions, if their NAV uses a benchmark
  computed in a window before 16:00 (unverified: the methodology page says only "synchronized to … 1600 New York
  Time"). Its direction is the day's net flow, which is not
  known in real time.
- **Why bitcoin can show it:** after 16:00 nobody is mandated to trade, and bitcoin keeps trading. A pushed price
  can relax overnight, where the equity close has no market to relax in until the next open.

### 3. The barrier
- **None for knowing.** The rule, the clock and the AUM are public; anyone can compute the demand from the day's
  move. The fast are paid first: dealers pre-hedge, and front-runners trade before 16:00.
- **What is left for us is only what the fast leave:** a move large enough on big days that an hourly entry still
  catches part of it, or a reversal after 16:00 that liquidity providers did not absorb.
- **The incumbents' quote:** no one quotes a price for an intraday drift. The nearest is R528: on ES the
  incumbents leave nothing (row 7).

### 4. Fermi size (written first with an assumed $4bn; corrected with row 9)
- **Liquidity in the window:** Binance's BTC perp alone trades a median $365M in that hour in 2026 ($781M in 2024;
  row 1). The global
  hour is larger; a multiple of 3 to 4 is assumed (spot, CME, IBIT and other perps), so about $1.5-3bn.
- **Gross forced trade:** L(L−1) × AUM × r summed over funds: about $28-34M per 1% (row 9), so about $70M on a 2.4%
  day. **My first draft assumed $4bn of 2x funds and $240M on a 3% day. The 2x bitcoin funds hold about $0.9bn (4.5 times
  less); with the inverse funds, the demand on a 3% day is about $85-100M, about 2.5 times below my draft, in the
  favorable direction (L064).** On a 2.4% day (about $70M), it is about 19% of Binance's perp hour in 2026 and about 5-6% of
  the assumed global hour. The net is not measured, but even a 90% offset would leave it above the 0.5%
  stop. Against the day's global volume it is about 0.2% (assumed volume).
- **The net is the question.** Fund flows offset part of it (investors sell leveraged funds after rallies), and
  dealers spread their hedges over the day. Neither is measured here. If the net were a tenth of the gross, the
  ratio would still be about 1%.
- **Impact, assumed square-root:** ΔP/P ≈ Y × σ_day × √(Q/V_day). With Q ≈ $70M, V_day ≈ $30-36bn (assumed), σ_day
  2.4% (row 4) and Y between 0.5 and 1: about 5-12 bp on a 2.4% day, so a slope of about 0.02-0.05 (the PREREG's
  range).
- **Owner's capacity:** not binding. A €2-10k bitcoin position is nothing against the hour. The binding number is
  the edge per trade against about 11 bp of round-trip taker cost (Hyperliquid 4.5 bp a side plus about 1 bp of
  spread, assumed).

### 5. What we see or reach that others do not
Nothing they cannot see. We can hold a 24/7 perp overnight at low cost, which an equity desk cannot do on the
underlying, but crypto desks can.

### 6. The cheapest decisive observation
- **Held data, one run:** Binance hourly bars, 2021-2026, with US full trading days taken from the lab's ES bars (an ES
  bar at 15:00 New York exists only on days with a full close).
- **The test the mechanism predicts:**
  1. In 2024-26, the slope b of the 15:00-16:00 return on the return from the previous 16:00 to 15:00 is positive.
  2. It is larger than the same slope for the placebo hour before (14:00-15:00 on the move to 14:00).
  3. It rose from 2021-23, when the funds were small.
  4. Optionally, the move after 16:00 (to 09:00 the next day) reverses it.
- **Power, before any outcome is read:** the standard error of b in 2024-26 is about σ_hour / (σ_day × √N) ≈
  0.006 / (0.025 × √680) ≈ 0.009. The gross Fermi slope (0.02-0.05) gives t of about 2.2 to 5.5. With half the gross
  offset (impact then about 0.7 of it), t is about 2 to 4.5. The difference against the placebo hour has a standard
  error near 0.013, so its t is about 1.6 to 3.2. Power is decent for the slope and weak for the differences.
- **Prior (Ioannidis):** the calendar family passes 23% of decided tests, flow 17%. R528's null on the same mechanism
  and my own record (90% of my errors lean favorable) pull it down. Written π about 0.12 (to be put in the ledger
  with the PREREG).

## 3. Decision for this cycle (one sentence, written before any outcome)
The binding constraint is an idea with a payer outside the design gap. The work that moves it is one registered
read of the US-close clock on held hourly data, sized first by the room's AUM numbers, frozen before any close-hour
return is computed, and run once.

## 4. How I approached the last subject, and what I would change
- **Last cycle (maps):** I quoted a base rate for the wrong family. This time the families are looked up first:
  the read belongs to calendar (23%) as a clock; its payer is a flow (17%).
- **What I would change:** I wrote the Fermi before the AUM was fetched, labelled "assumed". The PREREG waits for row 9.

## 5. Result and what it changes (after the run)
- **R532 is NULL (row 11).** The 95% interval for BTC's close-hour slope is about −0.021 to +0.016, below most of the
  Fermi range. At today's size, bitcoin absorbs the funds' reset without a footprint in the hour.
- **The money rule loses its cost exactly:** about 0 bp gross a trade, −11 bp at 1x.
- **The venue map gains a row:** "mandated end-of-day flows (leveraged-ETF resets, NAV windows)". Its status is
  "tested on BTC/ETH at 2024-26 size: NULL". The spot ETFs' benchmark window (BRRNY, "synchronized to … 1600 New York
  Time") may fall in the same hour (its window is unverified). R532 measured the hour's price, not ETF flows, so
  that channel is not covered by this null.
- **Post hoc, not a lead:** the overnight move leaned against the day's move after 2024 (BTC t −1.95). It is a watch on
  bars no one has read, not a question.

## 6. How I approached this subject, and what I would change
- **Right:** the subject came from the venue map's unmapped row and a payer with a mandate, not from a price pattern.
  The test was one cheap run, frozen and pushed first.
- **Wrong, twice:**
  - I wrote a Fermi number ($4bn) before the reader fetched it. The demand it implied was about 2.5 times too high,
    in the favorable direction. The size step should wait for the fetched row, or be written as a range with the low end first.
  - My PREREG's metadata line did not parse, which cost a discarded v1. Run `python -m lab integrity` before the
    freeze, not after.

## Corrections after the room's critic (`room_20261126c/critic_r532.md`; checked by me)
- "A few percent of Binance's perp hour" was wrong: about 19% in 2026. That error made the flow look smaller.
- The power line still used my first Fermi range; it is now 0.02-0.05, giving t 2.2-5.5.
- The prospectus and benchmark-window claims were written as if they would be quoted. They are now marked unverified.
- "Covered by the same null" for the spot ETFs' window overclaimed; withdrawn.
- Rows 4 and 6 are relabelled as bar-open measures (close-based values differ slightly: 2.66/2.22/2.42%).
- Not accepted: the 32% reversal and BITX's $577M on 11/27 are on their pages, checked by me.
- Direction: most of these made the null look cleaner, again (L064).

