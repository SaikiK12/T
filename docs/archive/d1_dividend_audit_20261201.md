# MA-D1 / M463: zero-trial audit of dividend credits on Hyperliquid HIP-3 (2026-12-01)

**Question** (`docs/reviews/open_questions.md`, row MA-D1, "D1" in the miss audit; `registry/methods.csv:370`): does
every equity-perp venue the lab can reach credit the dividend through funding, as Binance does? If one does not, long
the crediting venue and short the other across the ex-date earns about D, less costs. The method row asks for this
audit first, with 0 trials.

The lab has held HIP-3 funding since the fetch of 2026-11-20 (`data/hip3list`, from 2025-11-12 to 2026-11-19). That
removes half of the blocker.

## Numbers (code in the session scratchpad, not in the repo; inputs `data/fundingRate`, `data/hip3list/funding`)
| Item | Value |
|---|---|
| Binance dividend atoms: a second funding row within 60 s of the previous one, negative | 71 rows, 50 names, 2026-05-11..09-30. This reproduces the lens agent's count (`registry/methods.csv:370`) |
| Median atom, all names | 23.7 bp |
| Atoms on names HIP-3 also lists | 16 events on 10 names (AAPL, MSFT, NVDA, GOOGL, BABA, META, AVGO, MU, GLW, LRCX) |
| Median atom on those 16 | 10.9 bp; range 1.5-92.3 (BABA 06-11 is the 92.3) |
| HIP-3 venue-events with funding rows in the window (ex − 72 h to ex + 24 h) | 36 (dexes xyz, km, cash, flx, para; mkts and io had no rows then) |
| Of those, with any non-zero rate in the window | **27**. The other 9 windows are all zero. km, cash and flx post zero funding from about 06-10 to 07-02 to the end of the file. I did not check why |
| HIP-3 windows with a single hourly row near the atom's size | **0 of 27** |
| Most negative hourly HIP-3 rate in the window, as a share of the atom | median 0.05. The largest is MU 07-06 on xyz (1.6× a 1.5 bp atom, within noise). Next come GOOGL km and cash 06-08 (0.65×): their minimum is at 06-06 03:00 UTC, a Saturday, on all three GOOGL dexes at once. I read that as a market move, not a credit; that is an inference |

## Reading (leaning; nothing here is a return)
- **No HIP-3 dex credits the dividend as a single hourly funding row near D.** That holds on the 27 windows with
  non-zero funding. The 9 all-zero windows can show nothing.
- **A credit spread over several hours would be missed.** HIP-3 posts one row an hour, and this test looks at single
  rows. The 96-hour sum is too noisy to rule a spread credit out: (sum − typical) / atom lies beyond ±0.5 in 15 of
  the 27 windows, from −13 to +3.6 (critic's count).
- **It is not yet a trade.** Three things decide it, and none is measured:
  1. **Does the HIP-3 perp price in D before the ex-date?** If it trades at a discount of D/P while its oracle still
     shows the cum-dividend price, its own premium funding takes the gain from the short. That is the method row's
     falsifier.
  2. **Does a deployer settle D another way?** trade.xyz, the largest HIP-3 equity dex, says it does not pay it.
     Under "Trading and settlement" on its corporate-actions page (checked on the page by a second fetch,
     2026-12-01):
     - "Perpetual holders do not receive dividends directly."
     - "The dividend's economic effect is reflected in pricing and funding through arbitrage between the perpetual and
       the underlying shares."
     - "Funding payments depend on market conditions; they are not fixed dividend payments."

     A first reader also reported its oracle rules from `.../markets/stocks/us.md`; I have not checked those on the
     page. Per that reader, the oracle follows the external price while US sessions are open (some names have
     overnight coverage, from 8:05 PM ET), and an internal 30-minute EMA when markets are closed. The other dexes
     were not read.
  3. **Costs against the size.**
     - Assumed fees: taker about 4.5-5 bp a leg on both venues, four legs, about 19 bp. Hyperliquid's base taker is
       4.5 bp (`docs/reviews/open_questions.md`, row N1). Binance's equity-perp fee and the HIP-3 deployers' fees
       were not checked.
     - At that cost, the median event (10.9 bp) nets about −8 bp, and only 2 of the 16 events have D above 19 bp.
     - With maker legs (assumed about 7 bp for the four), 13 of 16 are above cost.
     - Seo et al.'s five Binance ex-dates run 6.0-21.8 bp. They call that "settlement-leg size, not an arbitrage net
       of fees" (`research/intake/cards/SRC1103-025.md`).
- **Size, assumed.**
  - Supply: 16 events from 05-11 to 09-30, about 40 a year. One short window, sparse dates.
  - The CLAUDE.md size rule (net forced trade over the liquidity in the window, stop below 0.5%) is not computed
    here.
  - In euros: the miss audit's range is 100-1,500 €/yr (§5), and nothing here narrows it.
- **Other crediting venues.** Bybit's TradFi perps pay longs a cash dividend before the ex-date (its help centre;
  secondary, not read in full). Bitget and MEXC also credit (SRC1103-025). So the non-crediting side is HIP-3, and
  OKX's standard legs per Seo et al.

## What the incumbent's rule changes (leaning; no new probability)
- **trade.xyz expects arbitrage to price D in.** On its book a short held across the ex-date should then earn about
  D in price and pay about D in funding or in an entry discount.
- **CLAUDE.md, step 3 of the page: "a gap they already price is no gap."** What stays open is only whether the
  arbitrage is complete on thin names and at the hour of Binance's atom, 20:00 ET on ex − 1.
- **No barrier keeps others out.** Anyone with a Binance and a Hyperliquid account can do it.
- **The choice P stays at the family base rate,** carry_tradfi 2/7 = 0.29 (`miss_audit_20261201.md:105`), until the
  premium path is measured.
  - My lean is lower. But a hand-set P is what the miss-audit critic corrected on N1.
  - No forecast row is written: none is due before a PREREG.
  - The queue order below S1 and E1 is a lean, not a recomputed score.

## What I saw that a later PREREG must list
- Per event, the HIP-3 hourly funding sum over the 96 h around the ex-date, and its 30-day typical level
  (scratchpad `d1/hip3_vs_atoms.csv`). This is one component of the trade's P&L: the funding the short pays or
  receives. I read it only to look for atoms. No price, premium path or net was computed.

## Next, if MA-D1 is picked again
- A frozen test: long Binance, short xyz, entered at least 1 h before the atom and closed after the US open on the
  ex-date. Decided on mean net at 2x over the events since 2026-05, with the fees checked first. Fewer than 30 events
  exist, so it would be a feasibility look, not a decision.

## Corrections after the critic (`docs/reviews/room_20261201/critic_d1.md`)
All nine were checked and accepted. Six of them ran toward a cleaner story.

| # | Finding | Change |
|---|---|---|
| 1-2 | The denominator is 27, not 28; "every matched event with data" overclaimed | 27; the 9 all-zero windows named |
| 3 | A credit spread over hours is invisible to a single-row test | Stated; claim narrowed to "single hourly row near D" |
| 4 | The file dates were wrong | 2025-11-12 to 2026-11-19 |
| 5 | The 0.5% size rule was applied to a return | Removed; the defined ratio is not computed |
| 6 | "0-10 bp net" had no fee basis | Assumed fees stated; median event nets about −8 bp at taker |
| 7 | P 0.1 had no base rate | Back to the family's 0.29; lean stated without a number |
| 8 | Quotes were not checkable | Re-fetched and checked on the page; the second quote is now the full sentence |
| 9 | "6-22 bp" attributed loosely | Their table's range, with their own words |
