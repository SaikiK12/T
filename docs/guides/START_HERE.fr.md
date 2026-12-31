# Comprendre et parcourir le projet

[Accueil](../../README.md) · [Index des documents](../README.md#every-document-by-role) · [Guide technique](OPERATIONS.md)

T cherche des stratégies de trading dont le gain reste positif après les frais,
le financement et les contraintes d'exécution. Une idée, un calcul historique
et une preuve sur des jours nouveaux correspondent à des étapes différentes.

## Trouver ce qui t'intéresse

| Je veux… | Où regarder |
|---|---|
| Savoir ce qui est vrai aujourd'hui (argent, ce qui tourne, dates) | [Statut](../STATUS.md), avec son résumé en français en tête |
| Comprendre le plan jusqu'en mai 2027 et ce qu'on attend de moi | [Le plan du 17-11-2026](../reviews/plan_20261117.md) (en anglais, section 9 pour la révision) ; son résumé en français est en tête du [Statut](../STATUS.md) |
| Savoir ce que veut dire un numéro R, ou voir toutes les expériences d'un même genre | [Carte par familles](CARTE.fr.md) |
| Comprendre les priorités et mes décisions passées | [Direction du projet](../archive/DIRECTION.md) |
| Retrouver une piste précise | [Liste vivante des méthodes](../../registry/methods.csv) |
| Voir ce qu'une expérience a réellement testé | [Catalogue des expériences](../../experiments/README.md), puis ses fichiers PREREG et FINDINGS |
| Lire les sources et les hypothèses | [Dossier research](../../research/README.md) |
| Voir l'activité et les blocages récents | [Room #7](https://github.com/SaikiK12/T/issues/7) ; le [panel](../PANEL.md) est un instantané daté |
| Retrouver un reel ou une vidéo que j'ai envoyé, et ce qu'on en a conclu | [Tableau des reels et vidéos](../../research/intake/README.md#owner-sent-reels-and-videos) |
| Trouver n'importe quel document | [Index des documents, classé par rôle](../README.md#every-document-by-role) |
| Comprendre un ancien rapport | [Archive](../archive/README.md) : les anciens rapports et leurs notes d'appui |
| Installer ou lancer quelque chose | [Guide technique](OPERATIONS.md) |

## Comprendre les identifiants et les fichiers

- **M290**, par exemple, désigne une méthode dans la liste de recherche.
- **R400**, par exemple, désigne une expérience enregistrée. Plusieurs
  expériences peuvent étudier des variantes d'une même méthode.
- **PREREG.md** décrit les règles fixées avant le test ; son empreinte permet
  de vérifier qu'elles n'ont pas été changées après lecture des résultats.
- **FINDINGS.md** décrit ce qui a été fait, le résultat et ses limites.
- **NULL** concerne la règle et l'échantillon testés. **REFUSED** signifie
  que les conditions d'admission du test n'étaient pas réunies.

Une ancienne ligne « REGISTERED » ou un processus terminé ne suffit pas à
connaître le verdict actuel. Ouvre les preuves natives indiquées par la recherche.
Les notes et rapports datés conservent leur contexte historique ; les CSV du
registre et les preuves de l'expérience définissent le périmètre exact.

## Dix mots pour tout lire

| Mot | Ce qu'il veut dire ici |
|---|---|
| Perpétuel | un contrat qui suit le prix d'une monnaie ou d'une action, sans date de fin |
| Loyer (« funding ») | ce qu'un côté du contrat paie à l'autre, toutes les heures ou toutes les huit heures |
| Carnet d'ordres | la liste des acheteurs et des vendeurs qui attendent, avec leur prix |
| Ordre en attente | un prix que l'on pose et que l'on laisse ; il est « servi » si quelqu'un vient le prendre |
| Liquidation | la plateforme ferme de force la position de quelqu'un qui n'a plus assez d'argent |
| Levier 5 | 100 € déposés pour tenir une position de 500 € : les gains et les pertes sont multipliés par cinq |
| Point de base (bp) | un centième de pour cent ; 1 bp par jour sur 2 000 € fait 0,20 € |
| Papier | un essai sans argent, au fil des vrais prix |
| Figé | la règle est écrite, avec une empreinte, avant de regarder les données ; elle ne change plus |
| t | le gain divisé par ce que le hasard fait à lui seul ; à partir de 2 environ, on commence à y croire |

## Chercher dans le dépôt

Tu peux lire les documents directement dans GitHub. Si l'environnement Python
est déjà installé, ces recherches affichent des métadonnées existantes :

```sh
.venv/bin/python -m lab find funding
.venv/bin/python -m lab find --trace M290
.venv/bin/python -m lab find R400
.venv/bin/python -m lab find room_actions_20261103
```

Elles ne lancent aucune expérience. Pour modifier le projet, commence par les
[règles de travail](../../AGENTS.md) et les intervenants annoncés dans la room.
