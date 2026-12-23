# EU-regulated perp books as the next Kraken carry (R878, 2026-12-23)

## Résumé pour le propriétaire
- **La question.** Le portage Kraken + Hyperliquid (CARRY_KHL) vit d'un écart de financement entre un carnet européen
  mince et un carnet mondial profond. Existe-t-il le même écart sur une autre plateforme européenne réglementée que
  vous pouvez ouvrir depuis la France ?
- **Sur les données passées (jusqu'au 30 septembre 2026), oui, deux fois, mais pas de la même façon.**
  - **One Trading** (contrats à 5 ans avec financement, ouverts aux particuliers français selon son API) : son
    financement était 6,1 points de base par jour sous celui d'Hyperliquid, sur les 10 pièces, plus fort que Kraken
    (1,1 sur les mêmes jours). La règle de portage du labo (long One Trading, court Hyperliquid) gagnait 2,9 points
    de base par jour du capital après des coûts doublés, sur 233 jours, avec 5 transactions seulement.
  - **Bitstamp** : pas d'écart commun, mais des écarts par pièce dans les deux sens, plus durables que ceux de Kraken.
    La même règle gagnait 1,3 point de base par jour après coûts doublés, sur 474 jours : au-dessus des bons du
    Trésor américains à 3 mois (1,13) mais sous la barre du labo (1,52).
  - **Coinbase Europe** : pas d'historique public sans clé API, donc rien à mesurer.
- **Ce qui change pour vous : rien pour l'instant.** Un autre travail du labo (R566) a déjà regardé octobre à
  décembre 2026 : l'écart de One Trading et la prime de Bitstamp se sont refermés. Ces gains passés ne disent donc
  pas ce que vous toucheriez aujourd'hui.
- **Quand saurons-nous ?** Le test décisif de Bitstamp est figé et se lit une seule fois à partir du 1er juillet
  2027 (fenêtre octobre 2026 à juin 2027). One Trading a besoin de son propre test à venir, à figer par le prochain
  lot ; son API garde l'historique, donc aucun enregistreur n'est nécessaire.
- Aucun ordre, aucune clé, aucun argent n'a été utilisé.

## What was done
- **T0 feasibility** for Bitstamp, One Trading and Coinbase EU from the venues' own pages and APIs, each source with
  URL, UTC and sha256 (`experiments/x_euperps_v1/t0_feasibility.json`).
- **Data:** `data/euperps_20261223/`, every time-series request bounded before 2026-10-01 at request time
  (`scripts/euperps_fetch.py`). Bitstamp serves its full funding history in 30-day windows back to 2025-02-21, not
  the 174 days MENDELEEV2 assumed; One Trading serves from 2025-03-27 (EUR perps) and 2026-01-20 (USD dated futures).
- **Freeze before statistics:** `experiments/x_euperps_v1/PREREG.md` (sha256 d0e01987, commit 8d71077c6), with a
  Kraken-calibrated power: MDE80 of the Bitstamp gap over T2's 273 days 0.50 bp/day, of the 2x book 1.04 bp/day.
- **Gate 0 (T1)** and the design table (T3) in `experiments/x_euperps_v1/FINDINGS.md`; post hoc checks in
  `results/posthoc.json`.

## Findings (seen rows, gate 0, decides nothing)
| | Bitstamp | One Trading | Kraken, same coin-days |
|---|---|---|---|
| Gap to Hyperliquid G, bp/day (NW t) | +0.15 (0.03) | -6.13 (-6.97) | -1.08 / -1.14 |
| Mean of \|coin means\| | 2.82 | 8.15 | n/r |
| Median coin AR(1); mean sign run | 0.73; 6.6 d | 0.28; 5.7 d | 0.41; 3.5 d |
| R275 book 1x / 2x / 3x, bp/day of capital | +1.49 / +1.28 / +1.07 | +3.02 / +2.92 / +2.82 | |
| Book days; trades; mean hold | 474; 21; 57 d | 233; 5; 140 d | |

- MENDELEEV2's falsifier for Bitstamp is **hit on the pooled gap** (|G| < 1) and **not hit on the book** (2x > 0).
  The pooled G is set by BTC's launch weeks (33 settlements above 0.5% per 8 h in March 2025); without each coin's
  first 30 days, G is -4.02 (t -2.23), post hoc.
- Bitstamp's retail launch (2026-04-09) did not create a common-sign gap: G -0.40 (t -0.50) after it.
- One Trading's mark sat 5.6 bp under Hyperliquid's close, which agrees with its funding sitting under Hyperliquid's.
- What makes a gap persistent (T3, descriptive): the persistent-sign gaps (Kraken, One Trading) are on venues
  without Hyperliquid's 10.95%/yr interest floor and with local books at a discount; OKX Europe X-Perps, which has the
  same floor, flipped weekly (R443). The floor gap fixes the sign, local flow the size, and R566 saw the size close
  in one quarter.

## Caveats
- **The lab already read October-December 2026** of these venues in R566 (run 2026-12-22). T2's first 82 days are
  therefore not blind for the lab; its last 191 days are. The PREREG's "not seen" list is true for this unit only.
- The frozen T2 sign condition takes gate 0's G sign (+), which BTC's launch prints set; a negative forward G fails
  the gap leg by sign. PARTIAL stays reachable through the book leg.
- No books, fills or impact were measured (live books are after the cut). One Trading's prices are its 00:00 marks.
  Bitstamp's clamp and cap were not read (Incapsula wall).
- Survivor universes; K 3 slots; access read from the venues' pages, not from a register.

## Next
- Freeze a forward lane for One Trading + Hyperliquid (M1278) on rows from 2026-12-22 (unseen by any lane), read
  with the same R569 timing; One Trading keeps its history, so no recorder.
- Read R878 T2 once from 2027-07-01: `python scripts/euperps_fetch.py forward` then
  `python scripts/run_x_euperps.py read`.
