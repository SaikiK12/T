# Lectures de décembre : où en est chaque lecture (page écrite par le robot, en français)

Mise à jour : 2026-12-25T16:52:38Z (UTC). Cette page est réécrite à chaque passage du robot (`.github/workflows/claude-december-reads.yml`, chaque jour à 09:47 UTC du 13-12-2026 à fin juillet 2027 ; les regards complets de R509, R520 et R524 commencent en février).

- **Ce que dit un verdict.** La règle de chaque lecture et l'action sont fixées depuis le 25-11 (`docs/archive/december_decision_20261125.md`, §2). Rien ici n'est un ordre : les ordres et l'argent restent à toi.
- **La mise 1 est une calibration, pas un revenu.** Un regard de 30 jours ne fixe pas le niveau : son erreur type est d'environ 9,5 points par an (addendum 12-03b).
- **N'y mets que de l'argent dont tu acceptes de perdre la moitié d'un coup** : la faillite d'une plateforme prend son dépôt, environ la moitié de la mise.
- **Un FAIL qui suit un PASS l'emporte.** Les lecteurs de R523 et R527 appliquent le coupe-circuit d'une jambe même après un PASS, alors que leur PREREG dit qu'un verdict est final. Le plus prudent s'applique : la page montre le dernier verdict, et un coupe-circuit arrête la mise (décidé le 09-12, avant toute lecture).
- **Si une lecture plante,** son état est « erreur » ici, les autres lectures continuent, et le robot finit en échec pour que l'erreur se voie dans GitHub Actions.

| Lecture | Début | État | Jours comptés | Dernier verdict | Règle | Ce que dit la table |
|---|---|---|---|---|---|---|
| R523 | 13-12 | lue | — | PASS | Kraken+HL et Deribit+HL combinés ; règle : NW t ≥ 3,0 et net cumulé > 0 | Proposer une mise sur Kraken + Hyperliquid seulement (pas de jambe Deribit). |
| R527 | 15-12 | lue | — | PASS | Trois plateformes sans plancher combinées ; règle : NW t ≥ 3,0 et net cumulé > 0 | Pas de mise sur ce regard à 20 jours : la règle du 26-11 (Harvey) en fait une seconde période. Le regard à 30 jours (R527-30, vers le 25-12) ou R510 décide la mise 1. |
| R527-30 | 25-12 | lue | — | PASS | R527, regard à 30 jours communs (addendum du 15-12) ; règle : NW t ≥ 3,0 et net cumulé > 0 sur les 30 premiers jours ; coupe-circuit d'une jambe sur toute la série | Mise 1 sur Kraken + Hyperliquid seulement, comme R510, si R510 ne l'a pas déjà libérée : au plus le plus petit de 2 000 $ (plafond des PREREG) et 2 000 € ; Kraken 1x (1,5x seulement à la maintenance EEA de 5 %), Hyperliquid ≤ 1,5x, marge croisée ; arrêts du §3 (−25 % de la mise, coupe-circuit de R509, net réalisé sous +0,5 % par mois deux mois de suite). |
| R510 | 19-12 | lue | 36 | PASS | Kraken+HL rapide ; règle : NW t ≥ 2,5 et net cumulé > 0 ; échec si moyenne ≤ 0 ou coupe-circuit de R509 | Mise 1 : au plus le plus petit de 2 000 $ (plafond des PREREG) et 2 000 €, sur Kraken + Hyperliquid (Kraken 1x, 1,5x seulement à la maintenance EEA de 5 % ; Hyperliquid ≤ 1,5x ; marge croisée ; arrêts du §3 de la page de décision : −25 % de la mise, coupe-circuit de R509, net sous +0,5 % par mois deux mois de suite), une fois que tu as confirmé ton accès aux dérivés Kraken EEA (PREREG de R510, l. 49). |
| R512 | 19-12 | lue | 35 | RUNNING | Kraken + Hyperliquid + Aster (trois plateformes) ; son moniteur décide chaque jour, du jour 30 au jour 180 | Rien ne change. |
| R514 | 19-12 | en attente de jours | 12 | — | Ordres passifs (maker) sur Kraken : mesure d'exécution (verdict à H = 1 h) | Pas encore de verdict. |
| R521 | 21-12 | lue | 33 | FAIL | Deribit+HL rapide, financement seul ; règle : NW t ≥ 2,5 et net cumulé > 0 | Rien ne change. |
| R509 | 01-02 | pas commencée | — | — | Kraken + Hyperliquid, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 et net cumulé > 0 | Pas encore de verdict. |
| R520 | 01-02 | pas commencée | — | — | Deribit + Hyperliquid, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 au premier, ≥ 2,0 au second | Pas encore de verdict. |
| R524 | 01-02 | pas commencée | — | — | Binance + Bitfinex, regards complets (90 puis 180 jours) ; règle : NW t ≥ 2,5 et net cumulé > 0 | Pas encore de verdict. |

Le détail de chaque verdict est dans le fichier `<lecture>_<date>.json` de ce dossier.
