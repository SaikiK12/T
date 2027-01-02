# Critic — `better_bp_20261227.md` (2026-12-27)

**VERDICT: CLEAN** (no blocking faults)

## Citations (path:line)

| Cite | Check |
|---|---|
| `yields_20261203.md:11` | OK — 1,21 bp/j, 0,24 € |
| `vol_week_v1/FINDINGS.md:8-9` | OK — +123 net, +343 brut |
| `vol_week_v1/FINDINGS.md:16` | OK — 86 bp/côté |
| `vol_week_v1/FINDINGS.md:21` | OK — ~300 vs 343 |
| `vol_week_v1/FINDINGS.md:26` | OK — +68 % bitcoin |
| `vol_week_v1/results/weekend.txt:13` | OK — +201/+91, 55 bp |
| `vol_week_v1/results/weekend.txt:15` | OK — +76/−18, 26 sem. |
| `vol_cost_v1/PREREG.md:6` | OK — 40 pb demi, ~49 pb traverser |
| `vol_cost_v1/PREREG.md:21` | OK — barre 35 bp |
| `vol_cost_v1/PREREG.md:30` | OK — pas avant 2027-01-20 |
| `vol_weekend_v1/PREREG.md:14` | OK — 2,60 €/j |
| `vol_weekend_v1/PREREG.md:34` | OK — lecture 2027-07-05 |
| `open_questions.md:350` | OK — 20–100 €/an assumé |

## Recompute

- 1,21×7 = 8,47 → note « 8,5 » : OK (arrondi).
- c_max : (343−8,5)/4 = 83,625 → 83,6 ; (300−8,5)/4 = 72,875 → 72,9 ; (201−8,5)/2 = 96,25 → 96,3 ; (76−8,5)/2 = 33,75 → 33,8 : OK.
- 4×49 = 196 ; 300−196 = 104 : OK.
- 76−2×35 = 6 < 8,5 : OK.

## Stake / 104 bp

- Pas de mise : lignes 3–4, 65–66 (« Argent réel : cash ») ; cohérent avec FINDINGS R595 « No stake ».
- 104 pb : lignes 38–40 qualifient explicitement « Ce n'est pas un net » ; pas traité comme net mesuré du contrat HL.