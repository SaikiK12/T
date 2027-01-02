# Critic: `open_leads_20261227.md` (2026-12-27)

Sources read: `docs/reviews/open_leads_20261227.md`, `docs/reviews/room_20261227_open/cost_20261227.txt`, `docs/reviews/room_20261227_open/orderly_bviv_book_20261227.json`, `docs/reviews/room_20261227_open/books_20261227.json`, `docs/reviews/room_20261227_open/orderly_symbols_20261227.json`, `docs/reviews/better_bp_20261227.md`, `docs/reviews/yields_20261203.md` (lines 10–12), `experiments/vol_week_v1/FINDINGS.md` (lines 13 and 21), `docs/reviews/open_questions.md` (line 350). Order book costs recomputed independently from `orderly_bviv_book_20261227.json` (scratch recompute outside repo).

## Recompute (saved book)

| Quantity | Page | `cost_20261227.txt` / recompute |
|---|---|---|
| mid | (via mark 66,217) | 66.217 |
| best ask / bid | 66,494 × 24,074 ; 65,94 × 25,373 | same |
| touch USD | 1 601 $ ; 1 673 $ | 1600.78 ; 1673.10 (display rounds ask touch to 1 601 $) |
| buy / sell 1 000 $ avg | 66,494 / 65,940 | same |
| cross bp (each side) | 41,83 pb | 41.8322 |
| side cost (mean cross + 4,5) | 46,33 pb | 46.3322 |
| four sides / two sides | 185,33 / 92,66 pb | 185.3286 / 92.6643 |
| 55 − side cost × 4 + 45 bp/week | 8,67 ; 34,7 ; ~2,28 €/jour | 8.6678 ; 34.6714 ; 79.67 bp/week → 2.276 €/day at 0,20 €/bp·jour |
| Korea €/day on 2 000 € | 0,05–0,07 | 0.0510 (0,93 %) ; 0.0679 (1,24 %) |

## Spot checks

- **CHEAP_WEEK:** 46,33 pb &lt; 72,9 pb and &gt; 33,8 pb (`better_bp_20261227.md` lines 25–27; `cost_20261227.txt` line 12). Word **CHEAP_WEEK** consistent; weekend bar correctly **not** met (46,33 &gt; 33,8), labelled « au-dessus ».
- **Base rates:** calendar 14 %, events 7 %, carry 44 % match `scripts/base_rates.py` on 2026-12-27.
- **Cash:** 1,21 bp/jour, 0,24 €, 8,5 pb/semaine match `yields_20261203.md` line 11 and `better_bp_20261227.md` line 7.
- **R595 cites:** +1,29 €/jour and +45 bp/semaine (2026, after costs) match `experiments/vol_week_v1/FINDINGS.md` line 13; bar 72,9 pb matches FINDINGS line 21 via `better_bp_20261227.md` line 25; recent weekend brut 76 pb and net −18 at 55 bp match `weekend.txt` line 15 via `better_bp_20261227.md` line 27.
- **RECIPE1 / registre:** « size not known » appears in `open_questions.md` line 350.
- **File quote:** « symbol PERP_BVIV_USDC not found » matches `books_20261227.json` key `orderly_orderbook_error`. Market count 11 437 matches `books_20261227.json` and `orderly_symbols_20261227.json`.
- **Fallback ticker:** Section 4 line 83 states the mythos symbol was used after the refusal and that the fallback sentence was not in the rule written before the first call; section 2 indeed only names `PERP_BVIV_USDC`.
- **gTrade:** max leverage 0,001 &lt; min 1,1 for BVIV/EVIV on Arbitrum and Base matches `books_20261227.json`.

## Euro figures (measured net)

- **1,29 €** (table and R596 row): attributed to R595 FINDINGS line 13 (Bitfinex 2026, measured after costs there), not to Orderly; table ties it to « si le même brut tient sur l'autre contrat ».
- **2,28 €/jour:** explicitly « transfert assumé »; not labelled measured net.
- **Korea 0,05–0,07 €/jour:** from press percentages, labelled estimation / assumée; one-shot 18,6 € and 24,8 € in §3 (table rounds to 19–25 € for display only).

No euro amount is presented as a measured net on `PERP_BVIV_USDC_mythos` or on KR200.

**VERDICT: CLEAN**