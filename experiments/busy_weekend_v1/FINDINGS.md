# R1421: the number of trades does not tell which week-end moves come back. NO HELP

[Page](PREREG.md) frozen on 2026-12-28 before the read; [output](results/read.txt), read once, by the frozen program through [run_read.py](results/run_read.py) (its freeze check pointed at the folder instead of the page and stopped it before any output; nothing else was changed).

## Résumé pour le propriétaire
- **L'idée.** Un mouvement du week-end fait par beaucoup d'échanges serait une vraie nouvelle, et resterait ; un mouvement fait par peu d'échanges serait une poussée, et reviendrait. Une formule écrite par nous corrigeait la mise : mouvement × √(échanges habituels ÷ échanges du week-end).
- **Sur les 26 week-ends qui la jugent : rien.** −0,4 pb par week-end (erreur 5). Le pari garde sa règle.
- **Neuf informations ont été essayées** sur les 16 week-ends d'apprentissage (âge du mouvement, saut ou pente douce, échanges, dollars, agitation habituelle…). Une seule sortait un peu, et elle ne tient pas. Seule la taille du mouvement garde sa place.

## Numbers (bp of the gross amount a week-end, before costs, amounts by size)
| | Learning, 16 week-ends | The 26 others | Last winter, 18 | Since 18 September, 8 |
|---|---|---|---|---|
| today's rule | +45.0 | +31.3 (t 2.4) | +46.8 (t 4.9) | −3.6 (t −0.1) |
| corrected | +52.6 | +30.8 | +43.2 | +3.0 |
| **difference** | +7.6 (t 1.8) | **−0.4 (t −0.1, deviation 24)** | −3.5 (t −1.1) | +6.6 (t 0.5) |
| today's trades, quiet / middle / busy | +60 / +37 / +20 | +21 / +22 / +18 | +33 / +42 / +34 | +16 / +9 / +9 |

Forecasts: HELPS 0.22, no; NO HELP 0.33, yes.

## What it says
- The three thirds by activity give the same gain. The learning weeks' slope (60, 37, 20) was the best of nine tries, and the page had written it as its first way to fail.
- Nine more columns on the same sixteen week-ends were nine more tries, not more knowledge. What adds knowledge is another week-end, or a fact about who pays.
- The interaction keeps its sign (+0.18, error 0.12), carried by the eight autumn week-ends; it earns nothing.

## Limits
- One form of the idea (a count of trades, a square root). Who traded, or whether a published story existed, was not looked at.
- One autumn week-end (−229) weighs on every mean of that period; the median contract hides it, the size rule does not.
