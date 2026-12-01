# Critic review R498 (gatefill_fwd FINDINGS)
ERROR 5 (E1-E5), UNCLEAR 5 (U1-U5), OK 4 (rule, arithmetic, interim disclosure, cited Kraken/KuCoin figures).
Most important: E1. FINDINGS.md:31-32 says a fill's adverse price "is counted in the Binance hedge's move five seconds later". The code charges no Gate-side move after a fill (forward_gatefill.py:234-236), so the headline saving is optimistic on the adverse-selection channel the lane was built to measure.
Not checked: journal/ (forbidden); all journal figures taken as given. No script was run.

## Q1. Frozen rule and verdict: OK
- decide() matches PREREG. forward_gatefill.py:329-334 `if n < MIN_ORDERS or days < MIN_DAYS` / `elif mean > 0 and t >= MIN_T and med > 0 and l2co > 0`; PREREG.md:87-89 "fewer than 300 orders, or fewer than 10 distinct UTC days" and "the leave-two-contracts-out mean > 0".
- Constants: forward_gatefill.py:48 `PRIMARY_USD, PRIMARY_H = 5_000, 3600`; :53 `MAKER_FEE_BP = 2.0`; :59 `MIN_ORDERS, MIN_DAYS, MIN_T = 300, 10, 2.0`; sample filter :303-304. FINDINGS:11-17 states them correctly.
- Arithmetic: 141.8 − 34.9 = 106.9 (FINDINGS.md:14,18,19). 34.9/141.8 = 0.246, so "about a quarter" (FINDINGS.md:25) is right. 15,192 = 2 × 7,596 (FINDINGS.md:22), one row per horizon per order.
- Interim look: DEVIATIONS.md:6-7 records t 7.203 seen before the final read; FINDINGS.md:59-60 discloses it. Accepted.
- Wording only: leave-two-out drops the two contracts with the largest summed saving (forward_gatefill.py:318-319), which favours contracts with many orders. FINDINGS.md:28 calls them "its two best contracts".

## Q2. "What it says" against the table and the fill rule
- **E1 (ERROR).** FINDINGS.md:31-32: "The price of filling that way is counted in the Binance hedge's move five seconds later". The code: gate_part uses the fill price P against the t0 Gate mid (forward_gatefill.py:234); hedge_part uses only Binance mids at fill time + 5 s (:235-236). For a filled share no Gate mid is read after t0. A through-trade fills the bid at P after Gate has traded below P (:159-163), and that drop is charged only if Binance moves with it. PREREG.md:28-29 ("the Binance hedge's own move, which is where adverse selection shows up") is a design claim that holds only if Binance co-moves with Gate. The sentence should say the Gate-only move after a fill is not in the saving.
- **U1 (UNCLEAR).** FINDINGS.md:30 "by construction close to 1". A through-trade does fill the whole order (:159-163). But 0.9986 also reflects inside orders with queue 0 (:131, `0.0`) filling on any sell at their level. The share of inside orders is not reported.

## Q3. "What could invalidate it": what is missing
Present and fine: paper fills (item 1), cancellations (item 2, see U5), fee (item 3, see E4), one venue (item 4), dropped ticks (item 5), interim (item 6).
- **E1** above: Gate-side adverse selection is not charged. This is the main omission.
- **U1 cont.** Primary = inside when it exists (forward_gatefill.py:133). The touch-only placement, which is the honest queue test, is not computed (FINDINGS.md:62-64).
- **U2 (UNCLEAR), invalid rows.** Reasons are at forward_gatefill.py:223-247 (gate_tape_incomplete, bn_tape_incomplete, book_too_thin, chase_mid_missing, hedge_mid_missing). No counts are given. Derived: two primary $5k orders per contract-tick (:126-133). 7,596 orders at four to eight per contract-tick means 950-1,899 contract-ticks, so 1,900-3,798 primary $5k orders were placed. Thus 1,451 valid rows is 38-76% of them. Validity is lost on quiet tapes and thin books; PREREG.md:114-115 names only the thin books.
- Hedge priced at a Binance trade-proxy mid at fill + 5 s (:236), with the t0 walk and fee charged (:249). No executable price or spread is seen at fill + 5 s.
- Chase priced with the t0 Gate walk (:244) and the Gate mid at t0 + 60 min, neither observed later (PREREG.md:112-113).
- Universe is the contracts R390's book A holds at each tick (forward_gatefill.py:75-84, :392). R390 picks them, and delisted contracts are absent. FINDINGS does not say so.
- **U4 (UNCLEAR), tick sparsity.** 51 clusters over 15 days. The cron is 47 */2 (DEVIATIONS.md:13), about 12 ticks a day, so most scheduled ticks did not run. FINDINGS.md:57-58 says the settlement "do[es] not depend on when the tick runs", which covers tape retention only. Which contracts get orders depends on which ticks ran (:385, :392). No day-level split or day-cluster check is reported, while t is clustered by tick (:313-316) and market regime moves by day.
- Binance taker cost cancels in the saving, since both routes carry it (:248-249). It cannot inflate the saving.
- **U3 (UNCLEAR), "about a quarter".** Both totals include the Binance walk and 5 bp (forward_gatefill.py:248-249). The Gate-only maker and taker costs are not reported, yet FINDINGS.md:26-27 attributes the gap to Gate's thin book. Ask the lane's script for the per-leg split.
- **U5 (UNCLEAR), "conservative".** FINDINGS.md:52 says cancellations ahead make "fills slower than reality: conservative". Slower fills move the unfilled share into the chase term (:244), priced with the t0 walk and an unseen Gate mid. The sign of that effect is not shown. Say "direction not measured".

## E2-E5 (ERROR), other sentences
- **E2, status beyond the observation.** FINDINGS.md:39 "For the carry family, the binding cost is the thin leg." Its sources are KuCoin and Kraken snapshots: book_costs_v1/FINDINGS.md:57-58 "These are shown books, not fills, from four days of 2026-11"; xfund_eea_v1/FINDINGS.md:74 "One snapshot only." Write "leaning", with those caveats.
- **E3, unsupported venue claim (Q4).** FINDINGS.md:44-45 says the cells "trade Binance's liquid perps, where the spread is a few bp". lane_scan_20261117.md section 4 (:73-82) gives lane, round, cell and window, and no venue. The pages for those lanes (pivotfade_v1, posimpulse_v2, rnfade_v1 FINDINGS) name no Binance venue in a grep. Section 4 expects the opposite: :81-82 "That means maker fills or a lower fee tier, which R498 and the fee map ... measure"; :136 "Re-price with measured maker fills (R498's read after 2026-12-01) before any new lane." So the transfer is untested, not refuted. Q5 "stays parked" rests on the unverified venue.
- **E4, rebate caveat dropped.** FINDINGS.md:53 "the listed rates give +109.9 bp, so the fee is not what decides". The listed rate is Gate's maker_fee_rate (forward_gatefill.py:120), a negative value in practice. experiments/gatemaker_v1/FINDINGS.md:66-67 says "Whether an ordinary account receives it is UNVERIFIED". The +109.9 figure assumes that rebate; say so.
- **E5, silent omission.** PREREG.md:98 lists "fill fractions and times" as reported beside. FINDINGS.md:21 gives only the fraction. The "Not computed" list (:62-65) does not name times. Compute first_fill_s and full_fill_s (forward_gatefill.py:254-255) or list them as not computed.
- **OK:** KuCoin 79-104 bp at $5k matches book_costs_v1/FINDINGS.md:39-41 (104.1, 78.8, 88.0). Kraken 15-20 bp with fees matches xfund_eea_v1/FINDINGS.md:84-85, with the one-snapshot caveat at :74.

## Q5. Status words
- MAKER_ROUTE as the frozen verdict: OK (Q1).
- E2 above is the only status claim beyond the decided observation.
- FINDINGS.md:41-42 "A resting order on the thin leg is the lever this lane measured, on Gate only": OK, the scope is stated.
- FINDINGS.md:34-36 "becomes C14's execution cost": frozen in PREREG.md:103-104, OK. It still carries U3's Binance-leg mixing.

## Required before the status is quoted
1. Gate-side adverse-selection term, or a stated bound on it (E1).
2. Share of inside orders; touch-only figures (U1).
3. Invalid counts by reason, and the placed primary count (U2).
4. Per-leg split, and day-level clustering (U3, U4).
5. Fill times (E5). Rewrite E2, E3 and E4 as above.
