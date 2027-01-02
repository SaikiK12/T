# Critic — leverage_equation_20261227

Scope: `docs/reviews/leverage_equation_20261227.md`, `docs/STATUS.md` 14–16. No edits elsewhere.

## Citation checks (path:line in note)

All opened lines match the note: OK — `yields_20261203.md` 11; `open_questions.md` 109; `measure_slot_margin.py` 3–6; `xfund_eea_fast/FINDINGS.md` 19, 26, 87; `allocator_v4_20261223.md` 14, 25; `STRATEGY_BOOK.md` 78, 80, 153, 333, 350, 353; `x_carrylife_v1/FINDINGS.md` 108; `x_carrylife_v1/PREREG.md` 48; `STATUS.md` 97, 98, 210–212; `room_20261222/morning_room.md` 332; `sizing_v2_20261223.md` 13, 24; `MODE_EMPLOI_CARRY.fr.md` 83; `rebalance_20261223.md` 29–31; `vol_week_v1/FINDINGS.md` 8; `fresh_sum.txt` 6; `one_account.txt` 13.

## Euro table recompute (0,20 €/pb)

| Base pb | 1x | 1,5x | 2x | Note |
|--------|-----|------|-----|------|
| 3,97 | 0,794→0,79 | 1,19 | 1,58 vs 1,59 | OK |
| 3,38 | 0,676→0,68 | 1,02→1,01 | 1,36 vs 1,35 | OK |
| 1,33 | 0,266→0,27 | 0,40 | 0,54 vs 0,53 | OK |
| 1,8 | 0,36 | 0,54 | 0,72 | OK |

## Four questions (quote)

1. **PREREG `x_carrylife_v1` L48 — is 2x a cost?** Yes (cost tier, not book leverage): « Costs 7 / 14 / 21 bp per leg-side (1x / 2x / 3x). »

2. **`vol_week_v1/FINDINGS` L1, L8:** Verdict: « **UNDECIDED after costs** »; €: « **+3.51** ».

3. **`STRATEGY_BOOK` L356 — is 2,17 € a proof?** No. L350 gives 2,17 € on weeks already read; L356: « **une preuve : chaque livre a été choisi sur une partie de ces semaines.** »

4. **`STATUS` L14–16 — stake or leverage >1 allowed?** No stake; stake leverage 1 only: « **Pas de mise. Levier de la mise : toujours 1.** » L1,5x/2x euros are arithmetic, « **pas un net mesuré** »; higher € lines « **Rien de tout cela n'est une mise.** »

## Verdict

**CLEAN** — no blocking faults.