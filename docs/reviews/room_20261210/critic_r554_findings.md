# Haiku critic of R554 FINDINGS (after the run), 2026-12-10

Report as returned (the critic wrote nothing under the repo; scratch in /tmp/critic; no runner called).

VERIFIED: R549's rp.summarise on the R554 readings reproduces reading 1 -11.63, reading 2 -0.124, null q05 -1.585, q95 2.755, boot 90% -2.80/+1.80, cost 2x/3x (-0.64, -1.15), filter +1.38 / flag -4.40, median-pool -0.62, by_year, capital-days, the +0.81 sensitivity, calibration median -0.047%, |miss| 0.098%, 86% within 1%, five misses above 5% all downward; the seven per-position changes. decide(): OPEN is correct. PREREG sha256 matches. F145/F146 resolutions agree.

ISSUES
1. BLOCKING. fUSDC "anchor 0.118 inside [0.1, 10], so it counts": anchor = p_dex / (I x 10^k / ratio) and V_dex = p_dex / that same value, so the anchor equals V_dex and cannot detect a unit error. R551's accounting is 0.0217 (index 0.000217, k 2). A par-consistent unit gives E about 0.0026 and reading 2 -0.185. Still OPEN.
2. MINOR. "2 of the 97 non-failed": four quoted exits have R551 E < 0.9 (sdeUSD x2, YU, yUSD 0.867); non-failed 96, only Silo (0xbbd395d4) misses by >5%: 1/96.
3. MINOR. "three partial ones": fUSDC is E 0.118, near-total.
4. MINOR. "2026 alone carries the positive side": 2024 is +1.68.
5. MINOR. 2,408 pools: the census sums to 2,381.
6. MINOR. fUSDC token out is USDY (0x96f6ef..., 18 decimals, DefiLlama 1.06); the quote sells 46,060 tokens.
7. MINOR. Concrete quotes 0.59788 / 0.59777 (0.02% apart) counted as independent; "locked deposits" unsourced.
8. MINOR. "all of the drop": -0.937 of -0.962, say 98%.
9. MINOR. "16 exits unpriced for that reason alone" (v4): per-position pool types not saved; unverifiable.
10. MINOR. Livret A 0.47 bp unsourced in R554's files.
11. MINOR. Timeline: outputs written 22:53:15, after the 22:52 limit; the sentence is wrong (no corruption evident).
MISSING: pool types and n_quoted for the calibration exits; fUSDC token-out identity; a par-unit sensitivity; a statement that the anchor is not independent of the unit.

## My checks and answers
| Item | Checked | Answer |
|---|---|---|
| 1 | Yes: `anchor = best / acct`, `V = p / acct` (run_pendle_exit2.py); identical | FINDINGS says so; the par-unit sensitivity (-0.185, OPEN) is quoted as the critic's; lesson L108 corrected |
| 2 | Yes: yUSD is a R551 loss (E 0.867) | 1 of 96; four failures named |
| 3, 4, 8 | Yes | Rewritten |
| 5 | Yes (I had already fixed it before this report) | 2,381 |
| 6 | Not re-read by me; the critic quotes the cached response | USDY named in the table |
| 7 | Agreed; the "locked deposits" sentence had no source | Removed; the two quotes are flagged as probably one market |
| 9 | Agreed | Softened: the census of the 29 (174 of 213 v4) is the evidence, not per position |
| 10 | `docs/reviews/breadth_sweep_20261209.md:20` | Cited (17-21) |
| 11 | summary.json mtime 22:53:15 | The process ran on after the session's turn stopped; exit 0, complete log |
| Missing: pool types per calibration exit | Not saved by the frozen runner | Named as a limit in FINDINGS |
