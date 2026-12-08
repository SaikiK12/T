# Critic report: GE1 LST discount page (lst_discount_count_20261208.md)

Scope: one page, its script, its data cache, and the lab files it cites. Scratch: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/critic_ge1/ (count.txt, fill.txt, recompute.py, final.py, chk.py, idle.py). Not checked: 2025-10-09 WBETH and 2025-10-10 BNSOL aggTrades (not in the cache); Binance's own rule page for redemption pricing (no web access used); the historical cash rate for 2023-2025.

## Findings

1. **BLOCKING. Baseline error behind "does not beat cash even at zero fees".**
   - Page, line 85: "The regular capture does not beat cash even at zero fees."
   - Page, lines 57-58: "bp/day = the sum over the window divided by its days ... on a stake fully allocated to the trade. Cash is 1.13 bp a day."
   - What I found: the page divides the episode gross by the whole window, which assumes the stake is in the trade every day. It is not. The trades occupy 1.3-5.5% of the days (idle.py output: WBETH -15/-3 0 h, 70.7 of 1,285 days). The correct comparison charges cash only on the days in trade, and credits the rest with cash: excess = (sum gross - 1.13 x in-trade days) / window days. Recomputed at 0 h delay, ex tail week:

     | Row | Page bp/day pre-fee | Excess over cash pre-fee | Excess net 15 bp | Excess net 20 bp | In-trade days (share) |
     |---|---|---|---|---|---|
     | WBETH -15/-3 | 0.48 | +0.42 | -0.44 | -0.73 | 70.7 (5.5%) |
     | WBETH -30/-5 | 0.33 | +0.31 | +0.09 | +0.02 | 17.2 (1.3%) |
     | BNSOL -25/-5 | 0.35 | +0.32 | -0.09 | -0.22 | 21.1 (2.7%) |
     | BNSOL -30/-5 | 0.40 | +0.37 | +0.04 | -0.07 | 17.8 (2.3%) |

     Evidence: `.venv/bin/python -I scratchpad/critic_ge1/idle.py`; episode list from `scripts/pilot_lst_discount.py:39-51` (same state machine), with the window and cash rate from the page.
   - Consequence: at zero fees the excess is positive on all four rows. The fee (15-20 bp per roughly one-day episode) is what turns it negative. The honest reading is "positive before fees, fee-limited", not "does not beat cash even at zero fees". The page's own "1.52 bp a day" stake break-even (`docs/reviews/yields_20261203.md:10`, which counts venue failure) is also not applied consistently: the page compares with 1.13 (line 58), not with the bar for an exposed stake.
   - Fix: restate Table 2 on the excess-over-cash basis, add per-in-trade-day figures (WBETH -15/-3 0 h: 622 bp over 70.7 in-trade days = 8.8 bp per in-trade day before fees, and 15 bp x 74 episodes / 70.7 = 15.7 bp per in-trade day of fees), and state which bar applies.

2. **BLOCKING. The flip-route arithmetic is wrong, and the stated result is contradicted by the page's own table.**
   - Page, lines 97-98: "adding the spread back to Table 2's best row gives about 0.6-0.9 bp a day at zero fee, below cash."
   - What I found: Table 2's "Gross, closes" for the best row (WBETH -15/-3, 0 h) is 1,460.55 bp over the window, which is 1.137 bp/day. That is the cash rate, not 0.6-0.9. The spread it adds back is (1,460.55 - 621.98)/1,284.8 = 0.65 bp/day, and 0.48 + 0.65 = 1.13. Evidence: `scratchpad/critic_ge1/final.py` output; `scratchpad/critic_ge1/recompute.py` output row "WBETHETH -15 -3 0 ... close_bpd 1.14 spread_bpd 0.65".
   - Consequence: the only named route to a flip lands at cash, not below it. The "routes that could flip it" paragraph must be rewritten.

3. **SHOULD-FIX. "Even with it, the best rule is near cash before costs" is wrong in direction.**
   - Page, line 91: "Even with it, the best rule is near cash before costs."
   - What I found: with the tail week included (fill output, `scripts/pilot_lst_discount.py fill`, the "all n" lines), WBETH -15/-3 0 h gives 1,883.1 bp = 1.47 bp/day before fees, and WBETH -30/-5 0 h gives 1,683.4 bp = 1.31 bp/day. Both are above cash (1.13) before fees, not near it. Evidence: `scratchpad/critic_ge1/fill.txt` ("all n 75 taker sum 1883.1", "all n 20 taker sum 1683.4"); `final.py` output "with tail, WBETH -15/-3 0h: bp/day pre 1.466 net15 0.59".

4. **SHOULD-FIX. The tail week was excluded after it was counted, and that exclusion decides the sign of the positive rows.**
   - Page, line 44: "The week of 2025-10-09..16 is left out here and shown in Table 3."
   - What I found: the pilot counted the tail first (count.txt shows WBETH 2025 worst -1,628.8). Without the tail, WBETH -30/-5 0 h net-15 is +0.11; with it, the page metric is +1.08 (final.py: "WBETHETH -30 -5 0 ... bp/day pre 1.31 net15 1.08"). The page must say the window was chosen after seeing this episode, and give the with-tail table beside the without-tail table.

5. **SHOULD-FIX. The tail's depth is understated by the hourly close, and the page does not say so.**
   - Page, Table 3 line 69: "WBETH/ETH | 2025-10-10 21:00 | -1,628.8 bp" and line 73: "Only a resting bid much deeper down (M073's ladder) would have caught it."
   - What I found: the 21:00 hourly close is 0.9169 (`scripts/pilot_lst_discount.py count`, data `data/lst_1h/raw/WBETHETH-1h-2025-10.zip`). The raw aggTrades for 2025-10-10 (`scratchpad/lst_agg/WBETHETH-2025-10-10.zip`) print a minimum of 0.2012 at 21:44:21 UTC, inside the same hour (chk.py output: "21:00-22:00 min 0.2012 n 21496"). That is about -81% against the preceding closes, which sat near 1.078-1.080 (ts.py output: 1.0783 at 18:00 UTC, 1.0796 at 00:00). The fair value itself was not recomputed for this hour. This matches M073's "wBETH and BNSOL -80-90%" (registry/methods.csv:74). The close-based -15% is not the event M073 describes. The page's invalidation section (lines 101-109) does not mention this. The single-trade print should also be checked for being a bad tick (not checked).
   - BNSOL 2025-10-10 raw trades are not cached, so the BNSOL depth is not checked.

6. **SHOULD-FIX. "per M073's quote, Binance has since moved to redemption-based collateral pricing".**
   - Page, line 93. The quote in `registry/methods.csv:74` says only "Binance's redemption-based pricing was not in place in time" (on 10/10). It says nothing about a later change. The sentence that "the supply of such events has probably fallen" rests on a change the source does not state. Remove it, or mark it as an assumption with its source.

7. **SHOULD-FIX. "a median of 10.5 bp an episode on WBETH and 19.9 bp on BNSOL".**
   - Page, line 59.
   - What I found: those medians are taken over all (rule x delay) rows pooled, which counts the same episode up to four times (`final.py`: "WBETHETH ... all rows: 10.5", "BNSOLSOL ... all rows: 19.9"). Per distinct episode the medians are 8.4 (WBETH, 86 starts) and 10.5 (BNSOL, 24 starts). On 0 h rows only: 9.1 and 17.2. Rewrite as "median over rule rows" or give the per-episode figure.

8. **SHOULD-FIX. "Half or more of its gross on BNSOL is the spread" is false for one row, and the spread is not only bid-ask bounce.**
   - Page, line 88: "Half or more of its gross on BNSOL is the spread." and line 87 "The hourly-close backtest is the bid-ask bounce."
   - What I found: spread share = (close - taker)/close. BNSOL -30/-5 0 h is 47.9% (586.03 vs 305.52, `final.py`). The other BNSOL rows are 59.6%, 61.5% and 61.6%. Also the gap includes price drift over the taker wait (median 2.3-11 min per the page's own line 102-103), so "is the bid-ask bounce" is stronger than what was measured. "Mostly a trade at the bid" (line 62-63) is not measured: no quote data.

9. **SHOULD-FIX. Table 2 is not like-for-like across delays, and the code drops episodes silently.**
   - Code: `scripts/pilot_lst_discount.py:107` `if close_e <= close_s: continue` (no record).
   - What I found: with a 1 h delay, an episode that exits in the hour after entry is dropped. For WBETH -15/-3 this removes 4 episodes (0 h starts with no 1 h row: 2023-08-01 21:00, 2023-12-30 07:00, 2024-05-01 08:00, 2025-03-03 21:00; `final.py` output). BNSOL -25/-5 1 h loses 2, WBETH -30/-5 1 h loses 2, BNSOL -30/-5 1 h loses 2. So the 1 h "Gross, closes" (1,378 vs 1,461) is on a different set of episodes, which contradicts the page's "whatever the delay" (line 61). Say the drop in Table 2, and report the dropped episodes.

10. **SHOULD-FIX. The F4 claim needs its delay and its label.**
   - Page, lines 62-63: "Gemini's F4 code fills at the close with a 2 bp fee a side (`five_family_extension_lab.py:1341-1342`)."
   - What I found (lines 1265-1345 read): the return of bar k runs from open[k] to close[k] (`five_family_extension_lab.py:1323`: `ret = cl[k] / max(op[k], 1e-12) - 1.0`), and open[k] equals the close of bar k-1 (kline rule, L088). The signal is read at `:1315`: `si = k - 1 - exec_delay_h`. With `exec_delay_h=1` (calls at `:1341-1342`, default `exec_delay_h: int = 1` at `:1288`), the decision uses the close of s and the fill is the close of s+1. That is the page's **1 h row**, not its 0 h row. The fee is `fee_1x: float = 2.0e-4` (`:1287`), charged on turnover `to` (`:1322`), so 2 bp per side, as claimed. The code comment at `:1287` says "2 bp maker", which the page does not mention. The cite 1341-1342 is the call; the parameters are at 1287-1288.
   - Consequence: the page's Gemini replication should be the 1 h row (taker 403 bp, 0.31 bp/day before fees, WBETH -15/-3). Name it.

11. **SHOULD-FIX. Forecast F133 was written with its result in the note.**
   - `registry/forecasts.csv` line 134: "F133,forecast,GE1-regular-beats-cash,2026-12-08,... p 0.05 ... leaning closed after the 12-08 taker-fill pilot; best of eight rows 0.48 bp/day before fees".
   - What I found: the note records the pilot's result, so the probability is not a forecast made before the result (CLAUDE.md "Forecast before the freeze"). Score it only with a row written before the pilot, or mark it as post-result. Also, the event is about "beats cash ... net of costs", which the baseline error in finding 1 makes the wrong test.

12. **SHOULD-FIX. No standard error beside the money threshold.**
   - CLAUDE.md step 4 requires the read's SE beside any money bar. The page has none. My rough iid SE for the page metric is 0.08-0.12 bp/day (idle.py, `se_page_rate`). The excess over cash pre-fee for WBETH -15/-3 is 0.42, about 4-5 SE above zero on this rough basis. The page's "leaning closed" needs this, and the sign may not be stable.

13. **MINOR. Rounding mismatches in Table 2.**
   - Page line 50 (WBETH -30/-5, 0 h): "822 bp". Script (`final.py`): 821.47, which rounds to 821. Page line 55 (BNSOL -30/-5, 1 h): "506 bp"; script 505.45, which rounds to 505.
   - All other Table 2 closes, taker sums, episode counts (74, 70, 19, 17, 21, 19, 17, 15), per-year bp/day and net columns match the script output. I recomputed every net column with (sum - c x n)/(years x 365) and they agree to the 2 dp shown.

14. **MINOR. Table 1 and the cash-rate scope.**
   - Table 1 header (line 31): "years 2023 and 2026 are partial". BNSOL 2024 is also partial (data start 2024-10-10, `scratchpad/critic_ge1/count.txt`).
   - The count mode counts a third rule per coin (-50/-10, `pilot_lst_discount.py:44`). The page says "three rules per coin" (line 11) but Table 1 shows only two rules.
   - Cash is 1.13 bp/day from the 2026 T-bill (`docs/reviews/yields_20261203.md:8`). Applying it to 2023-2026 is an assumption; not checked against the historical rate.

15. **MINOR. Checks that passed (no action needed).**
   - Causal fair value: `disc_series` (`pilot_lst_discount.py:29-36`) uses only `p[i-168:i]` and skips i < 24. It matches `lst_fair_value_discount_bp` (`scripts/five_family_extension_lab.py:131-145`) line for line.
   - Timestamps: `pilot_lst_discount.py:25` and `:78` divide by 1000 when the value is above 1e14 (microseconds, 2025+). Output dates are sane (chk.py: 2025-10-10 21:44 UTC, and `ts.py` shows contiguous hours).
   - Buyer side: aggTrades column 6 is "buyer is maker" (`pilot_lst_discount.py:77-79`). Entry uses `buyer_maker == False` (`:87`, buyer-initiated, correct). Exit uses `True` (seller-initiated, correct).
   - Kline close: `close_s = t0[s] + 1 h (+ delay)` (`:105-106`) is correct for an open-time key.
   - Lookahead: the entry triggers on the close of bar s (known at s+1h) and fills at that close or later (`:105`). No lookahead found.
   - Silent drops at delay 0: the counts match exactly (WBETH -15/-3 75 = 75, BNSOL -25/-5 22 = 22, WBETH -30/-5 20 = 20, BNSOL -30/-5 18 = 18; `count.txt` vs `fill.txt`). Only the 1 h rows lose episodes (finding 9).
   - Hours: 30,880 (WBETH) and 18,472 (BNSOL) contiguous, zero gaps (`ts.py`: expected-hours equals length). Data cache and provenance (`docs/provenance/lst_1h.json`, 103 files) match `ls data/lst_1h/raw` (103).
   - Table 3 (tail episode): the BNSOL -2,721.7 bp hour is inside the episode that started 2025-10-09 16:00 at -34.4 bp (chk.py: exit 2025-10-14 07:00, min at 2025-10-10 21:00). The WBETH episode start, entry discount, gross and taker figures match the CSV (`recompute.py` tail output).
   - M073 quote (registry/methods.csv:74): "wBETH and BNSOL -80-90%" and "Binance's redemption-based pricing was not in place in time" match the page's quotation exactly. The status "BLOCKED" and "Fewer than 10 episodes" also match.

16. **Conclusion words stronger than the evidence.**
   - "does not beat cash even at zero fees" (line 85): contradicted under the correct baseline (finding 1).
   - "leaning closed for the regular capture (all eight rows ...)" (line 94): the all-eight-rows set excludes the one episode that makes four rows positive before fees (finding 4), and its basis is the wrong baseline. Use "open, fee-limited, unresolved" until the excess-over-cash table and a standard error are on the page.
   - "the best rule is near cash before costs" (line 91): wrong direction (finding 3).
   - "the supply of such events has probably fallen" (line 93): rests on a change the source does not state (finding 6).
   - "The hourly-close backtest is the bid-ask bounce" (line 87): stronger than the decomposition (finding 8).
   - "adds 0.51-0.98 bp a day" (line 92): arithmetic correct (657/1,284.8 = 0.51, 1,261/1,284.8 = 0.98), but it is the tail's value on a window basis (finding 1 applies).

17. **What "What could invalidate this page" is missing** (lines 101-109):
   - the baseline and idle-capital error (finding 1), which by itself can flip the headline;
   - the trade-level depth of the tail (finding 5: 0.2012 in the trades vs 0.9169 at the close);
   - the post-hoc tail-week exclusion (finding 4);
   - the 1 h delay's silent drops (finding 9);
   - the fee dominance: the page says the fee is "assumed", but the per-in-trade-day fee is 15.7 bp against 8.8 bp gross (finding 1). The sensitivity to fees is the real invalidator, not the taker fill proxy;
   - the missing standard error (finding 12);
   - the cash rate's time-variation over 2023-2026 (finding 14);
   - no test of the 2 bp maker fill that F4 assumes (finding 10).

Verdict: BLOCKING. The arithmetic in Tables 1-3 reproduces (apart from two rounding slips), but the headline "does not beat cash even at zero fees" rests on a baseline that charges cash on all days while the trade is in place 1-6% of the time. On the excess basis the zero-fee excess is positive (+0.31 to +0.42 bp/day), and fees decide the sign. The flip-route sentence and the "near cash" sentence are wrong as written. Fix the baseline, the tail framing and F133's note before any status word.
