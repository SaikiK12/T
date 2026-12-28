# R947: the week-end move on tokenized gold and the euro, 2021 to 2026. Gold UNDECIDED, euro HOLDS

PREREG `PREREG.md` (frozen in commit fdf9f0fb2 with F1062-F1064, before any price was looked at). Read once:
`scripts/run_x_goldweekend.py read`, output `results/read.txt`, trades in `results/trades_*.csv`.

## Résumé pour le propriétaire
- **La question.** Quand le marché officiel est fermé le week-end, le prix bouge sur un marché ouvert 24 h sur 24.
  Revient-il quand le marché rouvre ? Testé sur près de six ans, jamais lus : l'or et l'euro sous forme de jetons.
- **Oui, avant frais :** environ 0,09 % par fois sur l'or, 0,08 % sur l'euro.
- **Après frais :** l'or ne rapporte rien de prouvé. L'euro passe la barre, mais c'est minuscule : environ 0,07 € par
  jour sur 2 000 € sans levier, sous le compte à terme (0,24 €).
- **En 2026, l'effet s'est retourné sur les deux :** les mouvements du week-end ont continué au lieu de revenir. Cette
  coupe par année était prévue sans verdict : je ne sais pas si l'effet est mort ou si l'année était pleine de
  grosses nouvelles.
- **Ce que ça change :** prudence sur les paris du week-end. La chance écrite pour le cuivre ne bouge pas (règle écrite
  avant la lecture : or indécis, donc inchangée).

## Numbers (2021-01-01 to 2026-09-30, one trade at most a week)
| | Gold (PAXG), move of 20 bp or more | Euro (EUR/USDT), 10 bp or more |
|---|---|---|
| Trades | 168 | 159 |
| Before costs | +8.7 bp (t 2.08), 64% above zero | +8.3 bp (t 4.21), 66% |
| After costs (8 and 3.9 bp) | +0.7 bp (t 0.16) | +4.4 bp (t 2.24), +3.8 without the best |
| Costs twice | -7.3 bp | +0.5 bp |
| Control, a day earlier (before costs) | +2.9 bp (t 1.09) | -2.2 bp (t -1.31) |
| 2021 to 2025, after costs, by year | +0.6 to +15.9 | +0.4 to +9.9 |
| 2026, after costs | **-45.2 bp (t -3.40), 23 trades** | **-14.5 bp (t -1.88), 14 trades** |
| Winter / summer reopening | -2.2 / +2.4 | +4.0 / +4.7 |
| **Word** | **UNDECIDED** | **HOLDS** |

Forecasts: F1062 (gold HOLDS, 0.30) no; F1063 (euro HOLDS, 0.20) yes; F1064 (gold above zero before costs, 0.70) yes.

## What it says
- The give-back exists before costs on both markets over six years, and the day-earlier control does not show it, so it
  is not only the bounce of a thin market.
- It is about the size of the costs. The euro's HOLDS is at a cost of 3.9 bp (trade.xyz's contract); at twice that it is
  nothing. 4.4 bp x 28 trades a year is 1.2% a year on the amount.
- 2026 is the opposite on both, on the two markets where the bets live now. The lab had noted the deep week-end market
  for gold from July 2026 (`docs/methods/calendar_weekend.md`); the losing gold week-ends of 2026 are mostly before July,
  so that does not explain it.

## Limits
- Binance's spot market, not the perpetual contracts: no funding, another crowd. The euro is against USDT, whose own
  price moves.
- Costs are those of the contracts the bets would use; Binance spot takes 10 bp a side.
- Price check: every archive equals Binance's published checksum; the euro token is within 25 bp of the ECB's 14:15
  fix on four dates. Gold was not checked against another market (Dukascopy unreachable, LBMA refused).
- One rule, taken unchanged from R1417. No other hour or bar was tried.
