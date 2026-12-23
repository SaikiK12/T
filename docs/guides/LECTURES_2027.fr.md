# Lectures de 2027 : quelles lectures, quand, et ce que tu verras

*Pour le propriétaire : résident français, pas professionnel du trading. Écrit le 2026-12-23 (unité FWDREADS) à partir
des PREREG des six couloirs et de leurs passations. Information, pas des ordres : rien ici ne passe d'ordre, ne touche
à une clé ni ne bouge d'argent. L'argent réel reste à 100 % en cash.*

## En une phrase

Six tests « à l'aveugle » de la vague 12 ont été figés en décembre 2026. Leur résultat ne peut être lu qu'après la fin
de leur fenêtre, le **30 juin 2027** (le **1er juillet** pour R878). Un robot GitHub
(`.github/workflows/kiro-forward-reads.yml`) fait ces lectures tout seul, une seule fois chacune, même si aucune session
n'est ouverte ce jour-là.

## Le calendrier

| Couloir | La question, en mots simples | Lecture à partir de | Ce qui décide (coûts doublés : 14 pb par jambe et par sens, 24,5 pb pour R922) |
|---|---|---|---|
| R877 `x_shortsel_v1` | Le carry Kraken + Hyperliquid rapporte-t-il plus sur les cryptos dont Kraken est le seul short régulé UE ? | 2027-06-30 01:00 UTC | PASS si ces cryptos battent le livre entier (écart > 0, t ≥ 2) et gagnent de l'argent |
| R922 `x_onetrade_fwd_v1` | Long One Trading, short Hyperliquid : le carry bat-il le cash ? | 2027-06-30 01:00 UTC | PASS si le net à 2x (frais 24,5 pb) moins le cash (1,13 pb/jour) est > 0 avec t ≥ 2 |
| R923 `x_stepdecay_v1` | Le carry fond-il doucement (demi-vie de 5 à 6 mois) ou a-t-il fait une marche ? | 2027-06-30 01:00 UTC | T2 PASS si le net d'octobre à juin est ≥ 3,225 pb/jour ; au mieux PARTIAL (la marche a déjà été rejetée) |
| R924 `x_eueu_v1` | Le carry avec les deux jambes en Europe (Kraken et One Trading) bat-il le cash ? | 2027-06-30 01:00 UTC | PASS si le net à 2x est > 1,13 pb/jour avec t ≥ 2 |
| R926 `x_position_v1` | Le positionnement des comptes Kraken aide-t-il à choisir le sens du carry ? | 2027-06-30 01:00 UTC | PASS si la règle « sauter » bat le livre de base (écart > 0, t ≥ 2) et gagne de l'argent |
| R878 `x_euperps_v1` | L'écart de funding entre Bitstamp et Hyperliquid est-il réel et exploitable ? | 2027-07-01 00:00 UTC | CONFIRMED, PARTIAL ou NULL selon l'écart et le livre à 2x |

Le robot tourne chaque jour à 09:53 UTC du 30 juin au 31 juillet 2027. Un couloir déjà lu est sauté, donc les jours
suivants ne servent qu'à rattraper une lecture qui aurait échoué.

## Ce que tu verras

- **Un commentaire sur l'issue #7** de GitHub, une ligne par couloir lu : le verdict et son chiffre principal. Si
  GitHub refuse le commentaire, le même texte est déposé dans `experiments/<couloir>/results/forward_read_notice.md`.
- **Un commit par couloir**, « Forward read R877: GitHub run … [skip ci] », qui ne contient que le dossier
  `results/` du couloir (le fichier de lecture : `forward.json`, `read.json`, `t2_read.json` ou `t3_read.json`) et les
  manifestes des données utilisées (`docs/provenance/…json`, l'empreinte sha256 de chaque fichier).
- **Rien dans le registre.** Les lignes à ajouter (forecasts résolus, verdicts) sont imprimées par
  `python scripts/kiro_forward_registry.py` ; c'est l'orchestrateur qui les relit et les ajoute.

## Ce que ça change pour toi

Rien d'automatique. Un PASS n'est pas une décision d'argent : il passe ensuite par les gates du labo et par tes
propres contrôles (voir le [mode d'emploi du carry](MODE_EMPLOI_CARRY.fr.md)). Un NULL est un résultat : il dit qu'une
idée ne tient pas hors échantillon, et l'allocateur ne la compte pas.

## Si quelque chose rate

- **Les données d'abord.** R877, R923 et R926 lisent les données du couloir R509 (Kraken + Hyperliquid), gardées dans
  le cache GitHub d'un autre robot. Si ce cache a disparu, le robot les reconstruit depuis les API publiques, avec le
  même code que R509. Une lecture ne démarre que si ses données couvrent la fenêtre : sinon elle reste disponible pour
  le lendemain.
- **Une date limite.** Kraken ne garde qu'un an d'historique de funding. Les lignes du 15 août 2026 dont R877 et R923
  ont besoin disparaissent vers le **14 août 2027**. Une lecture ratée doit donc être relancée avant cette date (bouton
  « Run workflow » de l'onglet Actions).
- **Le robot doit être sur la branche par défaut** de GitHub pour se déclencher seul : c'est l'orchestrateur qui l'y
  met en fusionnant cette branche.
- **« broken »** veut dire qu'une lecture a démarré sans finir : le script figé refuse une deuxième lecture, et un
  humain doit regarder. Le robot échoue alors exprès, pour que ça se voie.
