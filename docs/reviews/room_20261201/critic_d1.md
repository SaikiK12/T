# Critic report on D1 / MA-D1 audit (2026-12-01)

## ERRORS

1. **Denominator is 27, not 28.** `d1_dividend_audit_20261201.md:16` "with non-zero funding | 28"; `:17` "0 of 28". Raw hourly windows (t-72 h to t+24 h): 36 venue-events with data, 9 all-zero (MU km, AAPL km, MSFT cash, GOOGL km and cash, NVDA flx, km and cash, META cash). 36 - 9 = 27.
2. **Overclaim.** `:21` "That holds on every matched event with data." The 9 zero windows cannot show a credit. The claim covers 27 windows.
3. **Spread credits are invisible.** A Binance atom is a second row within 60 s; HIP-3 has one row per hour, so the atom definition never fires there. The audit's tests (`:17`, `:18`) are single-row. The 96 h sum is too noisy to exclude a spread credit: (sum minus typical) over the atom is beyond +/-0.5 in 15 of 27 non-zero windows (range -13 to +3.6). `:21` "No HIP-3 dex credits the dividend" should read "no single-hour credit of about D". Direction F.
4. **Wrong dates.** `:6` "Since 11-20 ... to 2026-11-20". Files start 2025-11-13 (`data/hip3list/universe.csv`, first_funding) and end 2026-11-19. Direction N.
5. **0.5% rule misapplied.** `:37-39` compares a return (about 4%/yr) with the 0.5% stop. CLAUDE.md:55 defines it as net forced trade divided by liquidity in the window, a market share, not a return. The defined ratio is never computed. Direction F.
6. **Net range has no cost basis.** `:38` "0-10 bp net each". The top equals the gross median D (10.9 bp) with zero fees, while `:35` cites four taker legs. Net is 10.9 - 4c bp; no fee figure is given. Direction F.
7. **P 0.1 has no base rate and no forecast row.** `:45`. The choice table uses carry_tradfi 2/7 = 0.29 (`docs/reviews/miss_audit_20261201.md:105`); `docs/reviews/family_ledger.md:20` says "7 (29%)" and "passed once", which does not state 2/7. `registry/forecasts.csv` has no D1 or M463 row (CLAUDE.md step 2 requires one). The move to 0.1 rests on the venue's own statement. Direction F.
8. **Quotes not checkable.** `:28-30` "I checked the quotes on the reader's report." The report is not in the repo; the quote appears only in the audit and `docs/LESSONS.md:23`. Direction N.
9. **Attribution stretch.** `:36` "Seo et al. call 6-22 bp 'not an arbitrage net of fees'." The card (`research/intake/cards/SRC1103-025.md`) has the authors calling the settlement-leg size that; 6-22 bp is the lab's range. Direction N.

## WEAK POINTS

- `:37` 16 events in five months annualised to 35-40: one window, sparse ex-dates. Through 09-30 it is about 42. Labelled "assumed", correctly.
- `:40` "a few hundred euros a year" is not tied to a capital figure; the miss audit gives 100-1,500 EUR/yr.
- `:65` "does not change its value" conflicts with lowering P at `:45`. The score is not recomputed (0.1 x 800 / 8 = 10, below E1 and S1).
- Bybit, Bitget and MEXC crediting (`:41-42`) is secondary or unread.

## VERIFIED

- 71 atoms, 50 names, 2026-05-11 to 09-30; median 23.7 bp.
- 16 overlap events on 10 names; median 10.9 bp; range 1.46-92.29 (BABA 06-11 = 92.3).
- 36 venue-events with data; dexes xyz, km, cash, flx, para; mkts and io have no rows.
- km, flx, cash go to zero about 06-10 to 07-02: "mid-June or July" is right.
- MU 1.58x and GOOGL 0.65x as stated. The 06-06 Saturday run is real: all three GOOGL dexes show their minimum at 06-06 03:00 UTC. "Not a credit" is an inference.
- Seo et al. sizes match the atoms (AAPL 9.2, MSFT 21.8, NVDA 11.7, GOOGL 6.0, META 9.1 bp).
- Arithmetic: 16 x 12/5 = 38 a year; 38 x 10 bp = 3.8%.

## VERDICT

Sound as a zero-trial look at single-hour credits, but overstated in three places: the denominator (27), "every matched event", and "no HIP-3 dex credits". Before any P or size enters a register: compute the defined ratio (item 5), state fees (item 6), cite a base rate and log the forecast (item 7). The queue move below S1 and E1 should be written as leaning.
