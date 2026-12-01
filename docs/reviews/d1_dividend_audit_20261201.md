# MA-D1 / M463: zero-trial audit of dividend credits on Hyperliquid HIP-3 (2026-12-01)

**Question** (`docs/reviews/open_questions.md`, row MA-D1, "D1" in the miss audit; `registry/methods.csv:370`): does every equity-perp venue the
lab can reach credit the dividend through funding, as Binance does? If one does not, long the crediting venue and
short the other across the ex-date earns about D, less costs. The method row asks for this audit first, with 0
trials. Since 11-20 the lab holds HIP-3 funding (`data/hip3list`, to 2026-11-20), so half of its blocker is gone.

## Numbers (code in the session scratchpad, not in the repo; inputs `data/fundingRate`, `data/hip3list/funding`)
| Item | Value |
|---|---|
| Binance dividend atoms: a second funding row within the same second of an hour, negative | 71 rows, 50 names, 2026-05-11..09-30. This reproduces the lens agent's count (`registry/methods.csv:370`) |
| Median atom, all names | 23.7 bp |
| Atoms on names HIP-3 also lists | 16 events (AAPL, MSFT, NVDA, GOOGL, BABA, META, AVGO, MU, GLW, LRCX) |
| Median atom on those 16 | 10.9 bp; range 1.5-92.3 (BABA 06-11 is the 92.3) |
| HIP-3 venue-events with funding data | 36 (dexes xyz, km, cash, flx, para; mkts and io had no rows then) |
| Of those, with non-zero funding | 28. km, cash and flx post zero funding from mid-June or July 2026 to the end of the file. I did not check why |
| HIP-3 rows that look like an atom (one row near the atom's size, near the ex-date) | **0 of 28** |
| Largest single negative hourly HIP-3 rate in the 96 h around an ex-date, as a share of the atom | median 0.05. The largest is MU 07-06 (1.6× a 1.5 bp atom, noise). Next come GOOGL km/cash 06-08 (0.65×), which is a weekend run on 06-06 seen on all three dexes at once, not a credit |

## Reading (leaning; nothing here is a return)
- **No HIP-3 dex credits the dividend through funding.** That holds on every matched event with data. So the
  mismatch the method row describes exists between Binance and HIP-3.
- **It is not yet a trade.** Three things decide it, and none is measured:
  1. **Does the HIP-3 perp price in D before the ex-date?** If it trades at a discount of D/P while its oracle still
     shows the cum-dividend price, its own premium funding takes the gain from the short. That is the method row's
     falsifier.
  2. **Does a deployer adjust its oracle or settle D another way?** trade.xyz, the largest HIP-3 equity dex, says no.
     A web reader read its corporate-actions page in full, and I checked the quotes on the reader's report:
     - "Perpetual holders do not receive dividends directly."
     - "The dividend's economic effect is reflected in pricing and funding through arbitrage".

     Its oracle follows the external price while US sessions are open; some names have overnight coverage, from
     8:05 PM ET. When markets are closed, the oracle follows an internal EMA of its own book (30 min)
     (`docs.trade.xyz/perpetuals/corporate-actions.md`, `.../markets/stocks/us.md`). The other dexes were not read.
  3. **Costs against the size.** On the overlapping names the median D is about 11 bp. The trade has four taker legs.
     Seo et al. call 6-22 bp "not an arbitrage net of fees".
- **Size, assumed.** About 16 events in five months, so roughly 35-40 a year. At 0-10 bp net each, that is up to
  about 4% a year on the capital deployed for a day per event, which is small in euros. Below the CLAUDE.md
  0.5% stop it is not, because the capital is free between events. But the value is a few hundred euros a year
  at the owner's scale.
- **Other crediting venues to note.** Bybit's TradFi perps pay longs a cash dividend before the ex-date (its help
  centre, secondary, not read in full). Bitget and MEXC also credit (SRC1103-025). So the non-crediting side is
  HIP-3, and OKX's standard legs per Seo et al.

## What the incumbent's rule changes (leaning, P that a net gap exists about 0.1)
- **trade.xyz expects arbitrage to price D in before the ex-date.** On its book a short across the ex-date should
  then earn about D in price and pay about D in funding.
- **CLAUDE.md, step 3 of the page: "a gap they already price is no gap."** The open part is only whether the
  arbitrage is complete on thin names and at the hour of Binance's atom, 20:00 ET on ex−1. That hour is also when
  the overnight session starts on names with overnight coverage.
- **No barrier keeps others out.** Anyone with a Binance and a Hyperliquid account can do it, so someone faster is
  paid first.
- **So D1 drops from third to below S1 and E1** in the miss audit's queue (§5; rows MA-S1 and MA-E1). It stays open, not closed: the premium
  path in the 24 h before each ex-date would settle it, with a PREREG.

## What I saw that a later PREREG must list
- Per event, the HIP-3 hourly funding sum over the 96 h around the ex-date, and its 30-day typical level
  (scratchpad `d1/hip3_vs_atoms.csv`). This is one component of the trade's P&L: the funding the short pays or
  receives. I read it only to look for atoms. No price, premium path or net was computed.

## Next, if D1 is picked again
- Then a frozen test: long Binance, short xyz, entered at least 1 h before the atom and closed after the US open on
  the ex-date. Decided on mean net at 2x over the events since 2026-05. Fewer than 30 events exist, so it would be a
  feasibility look, not a decision.
- Per `docs/reviews/miss_audit_20261201.md` §5, D1 ranks third (score 29). This audit does not change its value,
  which remains small.
