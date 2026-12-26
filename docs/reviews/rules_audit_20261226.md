# Nos règles de base sont-elles les meilleures ? (2026-12-26)

## Résumé pour le propriétaire
Non, pas toutes. Certaines étaient mesurées, d'autres étaient des habitudes, et une formule était fausse.

| Règle | Avant | Ce que la mesure dit | Ce qui change |
|---|---|---|---|
| Juger un test en avant : t ≥ 2,5 au 90e ou au 180e jour | en usage | sur des livres inventés qui gagnent 3,3 pb par jour, un seul examen au 180e jour passe 79 fois sur 100 au lieu de 71, mais 45 jours plus tard ([R946](../../experiments/x_ruleseq_v1/FINDINGS.md)) | les nouvelles voies ne prennent qu'un examen |
| Ce qui reste d'un gain passé : « la moitié » | habitude | 0,18 sur dix paires de carry, entre 0,05 et 0,30 ; 0,15 toutes familles ([truth_math](truth_math_20261222.md)) | la confiance des paris et les nouveaux calculs partent de la mesure |
| Coûts : 7 pb par jambe, puis fois 2 et fois 3 | convention | sur le carry, mesuré à 22 pb par jambe sur Kraken et 12 sur Hyperliquid, frais compris (84 jambes) | coûts lus dans le carnet quand on peut |
| Regarder chaque jour, passer dès t ≥ 2 (R514, R882) | en service | laisse passer 8 à 19 idées vides sur 100 au lieu de 2 | un « PASS » de ces deux voies compte moins ; plus jamais pour une nouvelle |
| Alarme « valable à tout moment » | en service | formule fausse : elle aurait dit STOP à une mise qui gagne très régulièrement (aucune mise réelle n'existe) | corrigée (`lab/anytime_v2.py`) |
| Porte de l'argent : 55 % de trades gagnants | mesurée mauvaise le 22/12 | s'ouvre pour jusqu'à 68 idées vides sur 100 | **à toi de décider** (ci-dessous) |

**La limite qui reste.** Aucune règle ne remplace les données. Si le carry ne garde que 0,18 de son passé, soit 1,23 pb
par jour, il faut environ 2 000 jours d'un seul portefeuille pour le voir 8 fois sur 10. Deux portefeuilles à la fois
ramènent à environ 1 400. Deux portefeuilles n'aident beaucoup que s'ils ne bougent pas ensemble. Ce qui raccourcit le plus, c'est
une histoire ancienne jamais lue : elle donne des années d'un coup.

**La décision qui t'attend depuis le 22/12.** La porte de l'argent proposée demande une seule chose : la pire perte que
tu peux imaginer sur la stratégie. On l'ajoute aux résultats, et on ne mise que si la moyenne reste à 2 erreurs types
au-dessus de zéro. Sur des idées vides, après 60 trades, elle s'ouvre 0 à 1 fois sur 100 (`scripts/rule_check.py gate`).
C'est aussi la seule parade testée ici contre les pertes rares qui ne sont pas encore arrivées. Prix : une bonne idée
modeste attend plus longtemps.

## Ce qui reste une habitude, jamais testée à ma connaissance
L'arrêt d'un livre à −3 %, la perte maximale de 25 % de la mise, 2 % du capital par livre, quatre lectures par
échantillon réservé, le décalage de 10 jours dans le calcul du t.

## Les règles pour les nouvelles voies
Ajoutées à [`docs/GATES_ADDENDA.md`](../GATES_ADDENDA.md). Rien de ce qui est figé ne change.

## La salle Haiku
Trois agents ont lu : les règles du labo, leur passé, la littérature. Un quatrième a critiqué cette page. Ils ont donné
une carte utile et des erreurs : une mise réelle de 2 000 € qui n'existe pas, des auteurs faux, « corrigé » alors qu'ils
ne pouvaient rien écrire, et des coûts recomptés sans les frais. Je n'ai gardé que ce que j'ai vérifié. Leurs rapports
restent hors du dépôt.

## Non vérifié
- La littérature récente sur la barre à passer quand on a fait des milliers d'essais.
- Le calcul de marge et de liquidation sur un vrai trou de cours.
- Le 0,18 vient de dix paires seulement.
