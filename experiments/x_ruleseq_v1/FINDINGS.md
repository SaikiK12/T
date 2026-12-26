# FINDINGS: x_ruleseq_v1 (R946), is the lab's forward judging rule the best one?

PREREG `PREREG.md` (frozen in commit 920ee7de5 with F1058-F1059). Run once: `scripts/run_x_ruleseq.py`, output in
`results/`. Made-up books only; no lane's forward data was read.

## Résumé pour le propriétaire
- La règle courante (deux examens, au 90e et au 180e jour) n'était pas la meilleure des cinq. **Un seul examen, au
  180e jour,** passe une vraie bonne idée 79 fois sur 100 au lieu de 71, sans laisser passer plus d'idées vides. En
  échange, la réponse arrive 45 jours plus tard en moyenne.
- **Deux plateformes à la fois** font mieux que n'importe quelle règle : 87 sur 100.
- **Regarder tous les jours et passer au premier bon chiffre** (la règle de R514) laisse passer 8 idées vides sur 100
  au lieu de 1.
- **Aucune règle ne voit une perte rare et grosse qui n'est pas encore arrivée** : au moins 12 idées vides sur 100
  passent dans ce cas.

## Verdict
R1 (one look at day 180) beats R0 by the frozen criterion. R2 passes more often than R0 but fails the safety condition
on the hidden-loss book. R3 and R4 do not beat R0. F1058 (a challenger beats R0, 0.35): yes. F1059 (pooling beats every
single-series rule, 0.9): yes.

## Numbers (20,000 books a cell; pass rate, and mean day of the pass)
R0's pass rate at no edge was 1.4% on the calibration draw, so c = 2.224 (R1), c = 2.336 (R2), K = e^3.882 (R3),
z = 3.498 (R4).

| Rule | S, mu 0 | S, mu 3.33 | S, mu 6.65 | C, mu 0 | C, mu 3.33 | H, mu 0 |
|---|---|---|---|---|---|---|
| R0 two looks (in force) | 1.2% | 71.3% (135) | 100% (91) | 0.6% | 55.1% | 20.6% |
| R1 one look | 1.2% | **79.0%** (180) | 100% (180) | 0.7% | 67.3% | 11.9% |
| R2 five looks | 1.2% | 76.7% (138) | 100% (81) | 0.7% | 62.4% | 32.9% |
| R3 e-value daily | 1.4% | 57.5% (99) | 100% (46) | 21.3% | 41.9% | 54.3% |
| R4 posterior | 1.4% | 44.1% (100) | 100% (54) | 0.3% | 19.3% | 54.3% |
| R514 as written | 8.5% | 55.2% (37) | 98.8% (32) | 3.1% | 28.3% | 54.3% |
| Pooled, R0 | 1.9% | **87.0%** (125) | 100% (90) | | | |

mu is in bp a day; a book's sd is about 18 bp. S: the noise of R508's days. C: rare big gains. H: hidden loss.

## What it says
- **The second look costs power.** Spending part of the chance of a false pass on day 90 leaves less for day 180.
- **A strong edge is seen early by the e-value** (day 46 at 6.65 against 91), so it stays useful for a stop
  or an alarm, where time matters more than power (with the tail computed in full, see below).
- **The data, not the rule, is the limit.** For one series at 80% power and the R1 bar: about 270 days at 3.33 bp, and
  about 2,000 days at 1.23 bp (0.18 of 6.65, the share the lab measured to survive: `docs/reviews/truth_math_20261222.md`).
  Two pooled series (correlation 0.4, same bar) need about 190 and 1,400 days. These four figures are the normal approximation
  ((z_a + z_b) sd / mu)^2, not the simulation.
- **Hidden loss.** Before the first big loss arrives, the estimated variance is near zero, so every rule that estimates
  it passes such books far more often than its bar says. The guard is outside the pass rule: an imagined worst loss
  added to the record (`docs/GATES_ADDENDA.md`, 2026-12-22, proposed to the owner and not yet answered).

## A bug found while running (label, after the read)
R3's 21.3% on C comes from `lab/anytime.py`: `log_phi` floors the normal tail at 1e-300, so a steadily losing stretch
(C between two big gains) gets an enormous e-value. With the tail computed in full (`lab/anytime_v2.py`, fixed the same
day), R3 passes C at no edge 0.1% of the time and at 3.33 bp 22.2%; S is unchanged. The verdict is the same.

## Limits
- Made-up books: they compare rules and do not predict any lane's result.
- R0 here is R509's rule without its doubled-cost condition.
- The bar of R1 is calibrated on S; GATES.md already asks each lane to calibrate on its own noise.
- One correlation (0.4) and two series for pooling; the lab's carry books sat between -0.26 and +0.15 on four books
  (`docs/reviews/framework_20261123.md`), which would make pooling help more.
