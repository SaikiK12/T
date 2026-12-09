# Critic (Haiku): Pendle census, Deribit zeros, Kraken repeated values (2026-12-09)

Saved by Claude from the critic's hand-back; the critic returned its report rather than writing it. Its scratch is
`critic_cd/` in the session scratchpad. It read only held files, and ran the Deribit script unchanged, so no row from
2026-11-19 on was loaded.

## What Claude verified and applied (2026-12-09)
- **Kraken.**
  - `mass_points` counted runs of rows, not hours. It now counts runs of consecutive hours and the number of runs.
  - Re-run: the 15 values sit in 1-3 spells each (MON 2 spells, longest 977 h).
  - At 0.5% and 20 prints there are 43 values on 13 contracts, none within 2e-6 of ±1.25e-5. USDC's −4e-6 recurs in
    37 spells and −3e-6 in 34.
  - The page and `carry.md` are corrected.
- **Deribit.**
  - Re-run: BTC's monthly zero share is 16.9% in 2026-01 and 52.5% in 2026-04, down to 8.1% in 10. Zeros are 2.79% of
    prints in a contract's first 30 days and 7.68% after.
  - Claude's own count of BTC days that are zero in all 24 hours is seven, not five: 2022-09-17, 10-17, 10-19, 10-24,
    11-03, 2026-05-09 and 07-04. ETH has no zero on the five 2022 days.
  - "Resting level 0" is withdrawn from `carry.md`.
- **Pendle.**
  - The class rule now excludes non-dollar listed stables (stEUR), strips the `SY` prefix, and compares names without
    case.
  - Re-run: 405 stablecoin markets (300 listed, 105 unlisted), 74 flagged; sUSDe flagged 5 (case-folded).
  - "Healthy assets" became "assets live today": sUSDe, USDe and sUSDS have active listed markets in the lists file.
    The reason for each flag is unknown.
  - The dossier and STATUS are corrected.

## Findings (the critic's, condensed)
- **Pendle, BLOCKING.**
  - stEUR (listed, euro) was classed stable.
  - 77 listed stables carry no dollar name, so their peg is not shown. Claude counts 76 after the stEUR fix.
  - `SY`-prefixed symbols were misclassed: PT-SY USDe, PT-SY wstUSR, PT-SY-mMEV, PT-SY-mEDGE.
  - "sUSDe 3" was a case split; the case-folded count is 5.
  - "Healthy assets" cannot be read from the CSV, which has no SY, TVL, price or reason.
- **Pendle, MINOR.**
  - The table counts all 699 markets, not the frozen universe.
  - The 6 unclassed markets are all flagged "unsafe".
  - "USG" is unchecked.
  - The M508 comparison and the incident reads cannot be checked from the CSV.
- **Deribit, BLOCKING.** "Resting level is 0" overstates: 77% of BTC prints are not zero, and the zero share varies by
  regime.
- **Deribit, MINOR.**
  - Some all-zero BTC days are stale spells on one contract.
  - The "no other value ≥ 2%" claim needs its threshold named (50 prints). At 0.5% and 20, BTC and ETH each recur at
    exactly 1e-9.
- **Kraken, BLOCKING.**
  - "Each one is a single run of consecutive hours" is false for 6 of the 15: the code counted rows.
  - "No contract shows a recurring pin at any level" is false at 0.5%: USDC −3e-6 and −4e-6.
- **Verdicts before the fixes.**
  - The census counts reproduce, but the classification was not applied as written.
  - The Deribit numbers are right, but "pins at zero" and "resting level 0" are stronger than the data.
  - Kraken: "none near 1.25e-5" holds. "Single run" and "any level" do not.
